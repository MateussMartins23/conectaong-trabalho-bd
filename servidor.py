'''
API REST do ConectaONG (FastAPI + SQLAlchemy), consumida pelo frontend React.

Todo comando e SQL escrito a mao (sem ORM); o SQLAlchemy so cuida da conexao e das transacoes.
Reaproveita a conexao e as funcoes de apoio do consumo.py. Toda resposta traz a lista "sql"
com os comandos que realmente foram executados no banco, capturados por um evento do SQLAlchemy.

Rodar local:  uvicorn servidor:app --reload --port 8000
'''
from contextvars import ContextVar
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError

from consumo import (AGRUPA_VOLUNTARIO, SQL_VOLUNTARIO_CONSULTAR, engine, hash_senha, nivel_inicial,
                     proximo_id)

app = FastAPI(title="ConectaONG")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


# ----------------------------------------------------------------- captura do SQL executado
_sql_capturado: ContextVar[Optional[list]] = ContextVar("sql_capturado", default=None)


@event.listens_for(engine, "after_cursor_execute")
def _capturar(conn, cursor, statement, parameters, context, executemany):
    lista = _sql_capturado.get()
    if lista is not None:
        # cursor.query (psycopg2) = comando final, ja com os parametros aplicados
        sql = cursor.query.decode("utf-8") if getattr(cursor, "query", None) else statement
        lista.append(sql.strip())


class Recusa(Exception):
    """Regra de negocio que impede a operacao (ex.: deletar ONG com vagas)."""


def rodar(func, *args):
    '''Executa func(conexao, *args) numa transacao e devolve resultado + SQL executado.'''
    capturado = []
    token = _sql_capturado.set(capturado)
    try:
        with engine.begin() as conn:
            resultado = func(conn, *args) or {}
        return jsonable_encoder({**resultado, "sql": capturado})
    except Recusa as e:
        return JSONResponse(status_code=409, content={"detail": str(e), "sql": capturado})
    except SQLAlchemyError as e:
        msg = str(getattr(e, "orig", e)).strip()
        return JSONResponse(status_code=400, content={"detail": msg, "sql": capturado})
    finally:
        _sql_capturado.reset(token)


def tabela(res):
    return {"colunas": list(res.keys()), "linhas": [list(l) for l in res.all()]}


def busca(sql, termo, campo_id, campo_nome, ordem, agrupar=""):
    '''Monta o filtro padrao do terminal: vazio = todos, numero = id, texto = parte do nome.
    "agrupar" (GROUP BY ...) entra depois do WHERE e antes do ORDER BY.'''
    g = f" {agrupar}" if agrupar else ""
    if not termo:
        return text(f"{sql}{g} ORDER BY {ordem}"), {}
    if termo.isdigit():
        return text(f"{sql} WHERE {campo_id} = :id{g}"), {"id": int(termo)}
    return text(f"{sql} WHERE {campo_nome} ILIKE :t{g} ORDER BY {campo_nome}"), {"t": f"%{termo}%"}


# ----------------------------------------------------------------- ONG
class OngIn(BaseModel):
    nome: str
    cnpj: str
    area_atuacao: Optional[str] = None
    endereco: Optional[str] = None
    contato: Optional[str] = None


@app.get("/ongs")
def ong_consultar(termo: str = ""):
    def f(conn):
        # LEFT JOIN: ONG sem nenhuma vaga tambem aparece, com 0
        sql = """SELECT o.id_ong, o.nome, o.cnpj, o.area_atuacao, o.endereco, o.contato,
                        COUNT(v.id_vaga)                                    AS vagas,
                        COUNT(v.id_vaga) FILTER (WHERE v.status = 'aberta') AS vagas_abertas
                 FROM ong o
                 LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong"""
        return tabela(conn.execute(*busca(sql, termo.strip(), "o.id_ong", "o.nome", "o.id_ong",
                                          agrupar="GROUP BY o.id_ong")))
    return rodar(f)


@app.post("/ongs")
def ong_adicionar(dados: OngIn):
    def f(conn):
        valores = limpar(dados)
        valores["id_ong"] = proximo_id(conn, "ong")
        conn.execute(text("""INSERT INTO ong (id_ong, nome, cnpj, area_atuacao, endereco, contato)
                             VALUES (:id_ong, :nome, :cnpj, :area_atuacao, :endereco, :contato)"""), valores)
        return {"mensagem": f"ONG criada com id {valores['id_ong']}."}
    return rodar(f)


@app.put("/ongs/{id_ong}")
def ong_editar(id_ong: int, dados: OngIn):
    def f(conn):
        res = conn.execute(text("""UPDATE ong
                                   SET nome = :nome, cnpj = :cnpj, area_atuacao = :area_atuacao,
                                       endereco = :endereco, contato = :contato
                                   WHERE id_ong = :id_ong"""), {**limpar(dados), "id_ong": id_ong})
        if res.rowcount == 0:
            raise Recusa("ONG nao encontrada.")
        return {"mensagem": "ONG atualizada."}
    return rodar(f)


@app.delete("/ongs/{id_ong}")
def ong_deletar(id_ong: int):
    def f(conn):
        existe, vagas, reps = conn.execute(text(
            "SELECT EXISTS (SELECT 1 FROM ong WHERE id_ong = :id),"
            "       (SELECT COUNT(*) FROM vaga WHERE fk_ong_id_ong = :id),"
            "       (SELECT COUNT(*) FROM representante_ong WHERE fk_ong_id_ong = :id)"), {"id": id_ong}).one()
        if not existe:
            raise Recusa("ONG nao encontrada.")
        if vagas or reps:
            raise Recusa(f"Nao e possivel deletar: a ONG tem {vagas} vaga(s) e {reps} representante(s) vinculados.")
        conn.execute(text("DELETE FROM relatorio_impacto WHERE fk_ong_id_ong = :id"), {"id": id_ong})
        conn.execute(text("DELETE FROM ong WHERE id_ong = :id"), {"id": id_ong})
        return {"mensagem": "ONG deletada."}
    return rodar(f)


# ----------------------------------------------------------------- Voluntario
class VoluntarioIn(BaseModel):
    nome: str
    email: str
    data_nascimento: date
    contato: Optional[str] = None
    senha: Optional[str] = None  # obrigatoria so no cadastro


@app.get("/voluntarios")
def voluntario_consultar(termo: str = ""):
    def f(conn):
        # INNER JOIN com usuario e nivel; LEFT JOIN com candidatura para contar inclusive quem tem 0
        return tabela(conn.execute(*busca(SQL_VOLUNTARIO_CONSULTAR, termo.strip(), "v.fk_usuario_id_usuario",
                                          "v.nome", "v.fk_usuario_id_usuario",
                                          agrupar=AGRUPA_VOLUNTARIO.strip())))
    return rodar(f)


@app.post("/voluntarios")
def voluntario_adicionar(dados: VoluntarioIn):
    if not dados.senha:
        raise HTTPException(422, "Senha obrigatoria no cadastro.")

    def f(conn):
        novo = proximo_id(conn, "usuario")
        conn.execute(text("INSERT INTO usuario (id_usuario, email, senha) VALUES (:id, :email, :senha)"),
                     {"id": novo, "email": dados.email.strip(), "senha": hash_senha(dados.senha)})
        conn.execute(text("""INSERT INTO voluntario
                                 (fk_usuario_id_usuario, nome, data_nascimento, contato, pontuacao, fk_nivel_id_nivel)
                             VALUES (:id, :nome, :nasc, :contato, 0, :nivel)"""),
                     {"id": novo, "nome": dados.nome.strip(), "nasc": dados.data_nascimento,
                      "contato": vazio(dados.contato), "nivel": nivel_inicial(conn)})
        return {"mensagem": f"Voluntario criado com id {novo}."}
    return rodar(f)


@app.put("/voluntarios/{vid}")
def voluntario_editar(vid: int, dados: VoluntarioIn):
    def f(conn):
        res = conn.execute(text("""UPDATE voluntario
                                   SET nome = :nome, data_nascimento = :nasc, contato = :contato
                                   WHERE fk_usuario_id_usuario = :id"""),
                           {"nome": dados.nome.strip(), "nasc": dados.data_nascimento,
                            "contato": vazio(dados.contato), "id": vid})
        if res.rowcount == 0:
            raise Recusa("Voluntario nao encontrado.")
        conn.execute(text("UPDATE usuario SET email = :email WHERE id_usuario = :id"),
                     {"email": dados.email.strip(), "id": vid})
        return {"mensagem": "Voluntario atualizado."}
    return rodar(f)


@app.delete("/voluntarios/{vid}")
def voluntario_deletar(vid: int):
    def f(conn):
        existe, cands, resg = conn.execute(text(
            "SELECT EXISTS (SELECT 1 FROM voluntario WHERE fk_usuario_id_usuario = :id),"
            "       (SELECT COUNT(*) FROM candidatura WHERE fk_voluntario_id_usuario = :id),"
            "       (SELECT COUNT(*) FROM resgate WHERE fk_voluntario_id_usuario = :id)"), {"id": vid}).one()
        if not existe:
            raise Recusa("Voluntario nao encontrado.")
        if cands or resg:
            raise Recusa(f"Nao e possivel deletar: o voluntario tem {cands} candidatura(s) e {resg} resgate(s).")
        # deletar o usuario apaga em cascata voluntario, disponibilidade, possui e notificacoes
        conn.execute(text("DELETE FROM usuario WHERE id_usuario = :id"), {"id": vid})
        return {"mensagem": "Voluntario deletado."}
    return rodar(f)


# ----------------------------------------------------------------- Informacoes (consultas)
CRITERIOS = {"candidaturas", "horas", "certificados"}


@app.get("/info/ranking")
def ranking_top10(criterio: str = "candidaturas"):
    '''Top 10 considerando so vagas encerradas (abertas e canceladas ficam de fora).'''
    if criterio not in CRITERIOS:
        raise HTTPException(422, "Criterio invalido.")

    def f(conn):
        # criterio vem de uma lista fixa, nunca do texto enviado
        return tabela(conn.execute(text(f"""
            SELECT v.nome,
                   COUNT(c.id_candidatura)                                       AS candidaturas,
                   COALESCE(SUM(p.horas_validadas) FILTER (WHERE p.validada), 0) AS horas,
                   COUNT(ce.id_certificado)                                      AS certificados
            FROM voluntario v
            INNER JOIN candidatura c ON c.fk_voluntario_id_usuario = v.fk_usuario_id_usuario
            INNER JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga AND va.status = 'encerrada'
            LEFT JOIN presenca p     ON p.fk_candidatura_aceita_id_candidatura = c.id_candidatura
            LEFT JOIN certificado ce ON ce.fk_presenca_id_presenca = p.id_presenca
            GROUP BY v.fk_usuario_id_usuario, v.nome
            ORDER BY {criterio} DESC, v.nome
            LIMIT 10""")))
    return rodar(f)


@app.get("/info/vagas-ativas")
def vagas_ativas_por_ong(ong: Optional[int] = None):
    def f(conn):
        if ong is None:
            return tabela(conn.execute(text("""
                SELECT o.id_ong, o.nome, COUNT(v.id_vaga) AS vagas_abertas
                FROM ong o
                LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong AND v.status = 'aberta'
                GROUP BY o.id_ong, o.nome
                ORDER BY vagas_abertas DESC, o.nome""")))
        return tabela(conn.execute(text("""
            SELECT v.id_vaga, v.titulo, t.nome AS tipo, v.data_hora_inicio, v.data_hora_fim, v.local,
                   COUNT(c.id_candidatura) AS inscritos
            FROM vaga v
            INNER JOIN tipo_vaga t  ON t.id_tipo_vaga = v.fk_tipo_vaga_id_tipo_vaga
            LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = v.id_vaga AND c.status <> 'cancelada'
            WHERE v.fk_ong_id_ong = :id AND v.status = 'aberta'
            GROUP BY v.id_vaga, t.nome
            ORDER BY v.data_hora_inicio"""), {"id": ong}))
    return rodar(f)


@app.get("/info/participacao-ongs")
def participacao_por_ong():
    '''Resumo de cada ONG: vagas, candidaturas, voluntarios atendidos, horas e nota media.'''
    def f(conn):
        # Cada candidatura tem no maximo 1 presenca e 1 avaliacao feita pelo voluntario,
        # entao os LEFT JOINs nao duplicam linhas e o SUM das horas fica correto.
        return tabela(conn.execute(text("""
            SELECT o.nome                                                     AS ong,
                   COUNT(DISTINCT va.id_vaga)                                 AS vagas,
                   COUNT(c.id_candidatura)                                    AS candidaturas,
                   COUNT(DISTINCT c.fk_voluntario_id_usuario)
                         FILTER (WHERE p.validada)                            AS voluntarios_atendidos,
                   COALESCE(SUM(p.horas_validadas) FILTER (WHERE p.validada), 0) AS horas_validadas,
                   ROUND(AVG(a.nota), 2)                                      AS nota_media
            FROM ong o
            LEFT JOIN vaga va       ON va.fk_ong_id_ong = o.id_ong
            LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = va.id_vaga
            LEFT JOIN presenca p    ON p.fk_candidatura_aceita_id_candidatura = c.id_candidatura
            LEFT JOIN avaliacao a   ON a.fk_candidatura_id_candidatura = c.id_candidatura
                                    AND a.avaliador = 'Voluntário'
            GROUP BY o.id_ong, o.nome
            ORDER BY horas_validadas DESC, o.nome""")))
    return rodar(f)


# situacao = status da candidatura, mas "aprovada" se divide pelo status da vaga:
#   cumprida = aprovada em vaga encerrada | aprovada = aprovada em vaga ainda aberta
SITUACOES = ("cumprida", "aprovada", "pendente", "recusada", "cancelada")


@app.get("/info/voluntarios-ong")
def voluntarios_da_ong(ong: int, situacao: str = "todos"):
    filtro = situacao if situacao in SITUACOES else None

    def f(conn):
        return tabela(conn.execute(text("""
            SELECT * FROM (
                SELECT v.nome    AS voluntario,
                       va.titulo AS vaga,
                       va.status AS status_vaga,
                       c.status  AS status_candidatura,
                       CASE
                           WHEN c.status = 'aprovada' AND va.status = 'encerrada' THEN 'cumprida'
                           ELSE c.status
                       END AS situacao
                FROM candidatura c
                INNER JOIN vaga va      ON va.id_vaga = c.fk_vaga_id_vaga
                INNER JOIN voluntario v ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
                WHERE va.fk_ong_id_ong = :id
            ) x
            WHERE CAST(:f AS text) IS NULL OR situacao = :f
            ORDER BY situacao, voluntario"""), {"id": ong, "f": filtro}))
    return rodar(f)


@app.get("/info/certificados")
def certificados_por_voluntario(termo: str = ""):
    def f(conn):
        sql = """SELECT v.nome AS voluntario, ce.codigo_validacao, va.titulo AS vaga,
                        o.nome AS ong, p.horas_validadas
                 FROM certificado ce
                 INNER JOIN presenca p    ON p.id_presenca = ce.fk_presenca_id_presenca
                 INNER JOIN candidatura c ON c.id_candidatura = p.fk_candidatura_aceita_id_candidatura
                 INNER JOIN voluntario v  ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
                 INNER JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga
                 INNER JOIN ong o         ON o.id_ong = va.fk_ong_id_ong"""
        return tabela(conn.execute(*busca(sql, termo.strip(), "v.fk_usuario_id_usuario", "v.nome", "v.nome")))
    return rodar(f)


# ----------------------------------------------------------------- utilidades
def vazio(v):
    v = (v or "").strip()
    return v or None


def limpar(dados: BaseModel):
    return {k: (vazio(v) if isinstance(v, str) else v) for k, v in dados.model_dump().items()}
