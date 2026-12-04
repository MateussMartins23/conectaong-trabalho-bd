'''
CRUDS : ONG e Voluntarios  (SQLAlchemy 2.0: ORM para o CRUD, text() para as consultas)
Consultas:
 - Ranking top 10 de voluntarios (candidaturas / horas / certificados), so vagas encerradas
 - Vagas ativas por ONG
 - Voluntarios ligados a uma ONG (status da candidatura: aprovada, recusada, pendente, cancelada)
 - Certificados por voluntario

Conexao: lida do arquivo .env (DATABASE_URL=...) ao lado deste script.
'''
import hashlib
import os
from datetime import date
from pathlib import Path
from typing import Optional

from sqlalchemy import ForeignKey, String, create_engine, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship


# ----------------------------------------------------------------- conexao
def carregar_env(caminho=Path(__file__).with_name(".env")):
    # leitor simples de .env, sem precisar instalar python-dotenv
    if caminho.exists():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


carregar_env()
DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise SystemExit("Defina DATABASE_URL no arquivo .env.")
# o SQLAlchemy nao aceita o prefixo "postgres://" (usado pela Aiven)
DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={"client_encoding": "utf8"})


# ----------------------------------------------------------------- modelos (tabelas que ja existem)
class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuario"
    id_usuario: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True)
    senha: Mapped[str]


class Nivel(Base):
    __tablename__ = "nivel"
    id_nivel: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str]
    pontuacao_necessaria: Mapped[int]


class Ong(Base):
    __tablename__ = "ong"
    id_ong: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str]
    cnpj: Mapped[str] = mapped_column(unique=True)
    area_atuacao: Mapped[Optional[str]]
    endereco: Mapped[Optional[str]]
    contato: Mapped[Optional[str]]


class Voluntario(Base):
    __tablename__ = "voluntario"
    fk_usuario_id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"), primary_key=True)
    nome: Mapped[str]
    data_nascimento: Mapped[date]
    contato: Mapped[Optional[str]]
    pontuacao: Mapped[int] = mapped_column(default=0)
    fk_nivel_id_nivel: Mapped[int] = mapped_column(ForeignKey("nivel.id_nivel"))

    usuario: Mapped[Usuario] = relationship()
    nivel: Mapped[Nivel] = relationship()


# ----------------------------------------------------------------- utilidades
def proximo_id(s: Session, modelo, coluna):
    # as PKs do banco nao sao SERIAL/IDENTITY, entao geramos o proximo id na mao
    return s.scalar(select(func.coalesce(func.max(coluna), 0) + 1))


def imprimir(colunas, linhas):
    linhas = list(linhas)
    if not linhas:
        print("  (nenhum resultado)")
        return
    larg = [max(len(str(c)), *(len(str(l[i])) for l in linhas)) for i, c in enumerate(colunas)]
    print("  " + " | ".join(str(c).ljust(w) for c, w in zip(colunas, larg)))
    print("  " + "-+-".join("-" * w for w in larg))
    for l in linhas:
        print("  " + " | ".join(str(v).ljust(w) for v, w in zip(l, larg)))


def imprimir_resultado(res):
    imprimir(list(res.keys()), res.all())


def perguntar(texto, atual=None, obrigatorio=True):
    sufixo = f" [{atual}]" if atual is not None else ""
    while True:
        v = input(f"{texto}{sufixo}: ").strip()
        if v:
            return v
        if atual is not None:
            return atual
        if not obrigatorio:
            return None
        print("  Campo obrigatorio.")


def executar(func_menu):
    # cada opcao roda numa transacao: commit no fim, rollback se der erro
    try:
        with Session(engine) as s, s.begin():
            func_menu(s)
    except SQLAlchemyError as e:
        print(f"  Erro do banco: {getattr(e, 'orig', e)}")


# ----------------------------------------------------------------- CRUD ONG
def ong_adicionar(s: Session):
    ong = Ong(
        nome=perguntar("Nome"),
        cnpj=perguntar("CNPJ (00.000.000/0000-00)"),
        area_atuacao=perguntar("Area de atuacao", obrigatorio=False),
        endereco=perguntar("Endereco", obrigatorio=False),
        contato=perguntar("Contato", obrigatorio=False),
    )
    ong.id_ong = proximo_id(s, Ong, Ong.id_ong)
    s.add(ong)
    s.flush()
    print(f"  ONG criada com id {ong.id_ong}.")


def ong_consultar(s: Session):
    termo = perguntar("Id ou parte do nome (vazio = todas)", obrigatorio=False)
    sql = """SELECT o.id_ong, o.nome, o.cnpj, o.area_atuacao, o.contato,
                    (SELECT COUNT(*) FROM vaga v WHERE v.fk_ong_id_ong = o.id_ong) AS vagas
             FROM ong o"""
    if termo is None:
        res = s.execute(text(sql + " ORDER BY o.id_ong"))
    elif termo.isdigit():
        res = s.execute(text(sql + " WHERE o.id_ong = :id"), {"id": int(termo)})
    else:
        res = s.execute(text(sql + " WHERE o.nome ILIKE :t ORDER BY o.nome"), {"t": f"%{termo}%"})
    imprimir_resultado(res)


def ong_editar(s: Session):
    ong = s.get(Ong, int(perguntar("Id da ONG")))
    if not ong:
        print("  ONG nao encontrada.")
        return
    print("  (Enter mantem o valor atual)")
    ong.nome = perguntar("Nome", ong.nome)
    ong.cnpj = perguntar("CNPJ", ong.cnpj)
    ong.area_atuacao = perguntar("Area de atuacao", ong.area_atuacao or "") or None
    ong.endereco = perguntar("Endereco", ong.endereco or "") or None
    ong.contato = perguntar("Contato", ong.contato or "") or None
    print("  ONG atualizada.")  # o commit acontece ao sair de executar()


def ong_deletar(s: Session):
    id_ong = int(perguntar("Id da ONG"))
    ong = s.get(Ong, id_ong)
    if not ong:
        print("  ONG nao encontrada.")
        return
    vagas, reps = s.execute(text(
        "SELECT (SELECT COUNT(*) FROM vaga WHERE fk_ong_id_ong = :id),"
        "       (SELECT COUNT(*) FROM representante_ong WHERE fk_ong_id_ong = :id)"), {"id": id_ong}).one()
    if vagas or reps:
        print(f"  Nao e possivel deletar: a ONG tem {vagas} vaga(s) e {reps} representante(s) vinculados.")
        return
    s.execute(text("DELETE FROM relatorio_impacto WHERE fk_ong_id_ong = :id"), {"id": id_ong})
    s.delete(ong)
    print("  ONG deletada.")


# ----------------------------------------------------------------- CRUD Voluntario
def voluntario_adicionar(s: Session):
    email = perguntar("Email")
    senha = perguntar("Senha")
    nome = perguntar("Nome")
    nasc = date.fromisoformat(perguntar("Data de nascimento (AAAA-MM-DD)"))
    contato = perguntar("Contato", obrigatorio=False)

    novo = proximo_id(s, Usuario, Usuario.id_usuario)
    usuario = Usuario(id_usuario=novo, email=email, senha=hashlib.sha256(senha.encode()).hexdigest())
    # novo voluntario comeca com 0 pontos, no nivel de menor pontuacao
    nivel_inicial = s.scalars(select(Nivel).order_by(Nivel.pontuacao_necessaria).limit(1)).first()
    s.add(Voluntario(usuario=usuario, fk_usuario_id_usuario=novo, nome=nome, data_nascimento=nasc,
                     contato=contato, pontuacao=0, nivel=nivel_inicial))
    s.flush()
    print(f"  Voluntario criado com id {novo}.")


def voluntario_consultar(s: Session):
    termo = perguntar("Id ou parte do nome (vazio = todos)", obrigatorio=False)
    q = (select(Voluntario.fk_usuario_id_usuario.label("id"), Voluntario.nome, Usuario.email,
                Voluntario.data_nascimento, Voluntario.contato, Voluntario.pontuacao,
                Nivel.nome.label("nivel"))
         .join(Voluntario.usuario).join(Voluntario.nivel))
    if termo is None:
        q = q.order_by(Voluntario.fk_usuario_id_usuario)
    elif termo.isdigit():
        q = q.where(Voluntario.fk_usuario_id_usuario == int(termo))
    else:
        q = q.where(Voluntario.nome.ilike(f"%{termo}%")).order_by(Voluntario.nome)
    imprimir_resultado(s.execute(q))


def voluntario_editar(s: Session):
    v = s.get(Voluntario, int(perguntar("Id do voluntario")))
    if not v:
        print("  Voluntario nao encontrado.")
        return
    print("  (Enter mantem o valor atual)")
    v.nome = perguntar("Nome", v.nome)
    v.usuario.email = perguntar("Email", v.usuario.email)
    v.data_nascimento = date.fromisoformat(str(perguntar("Data de nascimento (AAAA-MM-DD)", v.data_nascimento)))
    v.contato = perguntar("Contato", v.contato or "") or None
    print("  Voluntario atualizado.")


def voluntario_deletar(s: Session):
    vid = int(perguntar("Id do voluntario"))
    v = s.get(Voluntario, vid)
    if not v:
        print("  Voluntario nao encontrado.")
        return
    cands, resg = s.execute(text(
        "SELECT (SELECT COUNT(*) FROM candidatura WHERE fk_voluntario_id_usuario = :id),"
        "       (SELECT COUNT(*) FROM resgate WHERE fk_voluntario_id_usuario = :id)"), {"id": vid}).one()
    if cands or resg:
        print(f"  Nao e possivel deletar: o voluntario tem {cands} candidatura(s) e {resg} resgate(s).")
        return
    # deletar o usuario apaga em cascata (no banco) voluntario, disponibilidade, possui e notificacoes
    s.execute(text("DELETE FROM usuario WHERE id_usuario = :id"), {"id": vid})
    print("  Voluntario deletado.")


# ----------------------------------------------------------------- Consultas
def ranking_top10(s: Session):
    print("  Ordenar por: 1) candidaturas  2) horas  3) certificados")
    criterio = {"1": "candidaturas", "2": "horas", "3": "certificados"}.get(input("  > ").strip(), "candidaturas")
    print("  (considera so vagas encerradas)")
    # criterio e filtro vem de dicionarios fixos, nunca do texto digitado
    imprimir_resultado(s.execute(text(f"""
        SELECT v.nome,
               COUNT(c.id_candidatura)                                       AS candidaturas,
               COALESCE(SUM(p.horas_validadas) FILTER (WHERE p.validada), 0) AS horas,
               COUNT(ce.id_certificado)                                      AS certificados
        FROM voluntario v
        JOIN candidatura c  ON c.fk_voluntario_id_usuario = v.fk_usuario_id_usuario
        JOIN vaga va        ON va.id_vaga = c.fk_vaga_id_vaga AND va.status = 'encerrada'
        LEFT JOIN presenca p     ON p.fk_candidatura_aceita_id_candidatura = c.id_candidatura
        LEFT JOIN certificado ce ON ce.fk_presenca_id_presenca = p.id_presenca
        GROUP BY v.fk_usuario_id_usuario, v.nome
        ORDER BY {criterio} DESC, v.nome
        LIMIT 10""")))


def vagas_ativas_por_ong(s: Session):
    termo = perguntar("Id da ONG (vazio = resumo de todas)", obrigatorio=False)
    if termo is None:
        res = s.execute(text("""
            SELECT o.id_ong, o.nome, COUNT(v.id_vaga) AS vagas_abertas
            FROM ong o
            LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong AND v.status = 'aberta'
            GROUP BY o.id_ong, o.nome
            ORDER BY vagas_abertas DESC, o.nome"""))
    else:
        res = s.execute(text("""
            SELECT v.id_vaga, v.titulo, t.nome AS tipo, v.data_hora_inicio, v.data_hora_fim, v.local
            FROM vaga v JOIN tipo_vaga t ON t.id_tipo_vaga = v.fk_tipo_vaga_id_tipo_vaga
            WHERE v.fk_ong_id_ong = :id AND v.status = 'aberta'
            ORDER BY v.data_hora_inicio"""), {"id": int(termo)})
    imprimir_resultado(res)


def voluntarios_da_ong(s: Session):
    id_ong = int(perguntar("Id da ONG"))
    # cumprida = candidatura aprovada em vaga encerrada; aprovada = aprovada em vaga ainda aberta
    print("  Situacao: 1) cumprida  2) aprovada  3) pendente  4) recusada  5) cancelada  6) todos")
    filtro = {"1": "cumprida", "2": "aprovada", "3": "pendente",
              "4": "recusada", "5": "cancelada"}.get(input("  > ").strip())
    imprimir_resultado(s.execute(text("""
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
            JOIN vaga va      ON va.id_vaga = c.fk_vaga_id_vaga
            JOIN voluntario v ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
            WHERE va.fk_ong_id_ong = :id
        ) x
        WHERE CAST(:f AS text) IS NULL OR situacao = :f
        ORDER BY situacao, voluntario"""), {"id": id_ong, "f": filtro}))


def certificados_por_voluntario(s: Session):
    termo = perguntar("Id ou parte do nome do voluntario (vazio = todos)", obrigatorio=False)
    sql = """
        SELECT v.nome AS voluntario, ce.codigo_validacao, va.titulo AS vaga,
               o.nome AS ong, p.horas_validadas
        FROM certificado ce
        JOIN presenca p    ON p.id_presenca = ce.fk_presenca_id_presenca
        JOIN candidatura c ON c.id_candidatura = p.fk_candidatura_aceita_id_candidatura
        JOIN voluntario v  ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
        JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga
        JOIN ong o         ON o.id_ong = va.fk_ong_id_ong"""
    if termo is None:
        res = s.execute(text(sql + " ORDER BY v.nome"))
    elif termo.isdigit():
        res = s.execute(text(sql + " WHERE v.fk_usuario_id_usuario = :id"), {"id": int(termo)})
    else:
        res = s.execute(text(sql + " WHERE v.nome ILIKE :t ORDER BY v.nome"), {"t": f"%{termo}%"})
    imprimir_resultado(res)


# ----------------------------------------------------------------- Menu
MENU = {
    "1": ("Adicionar ONG", ong_adicionar),
    "2": ("Consultar ONG", ong_consultar),
    "3": ("Editar ONG", ong_editar),
    "4": ("Deletar ONG", ong_deletar),
    "5": ("Adicionar voluntario", voluntario_adicionar),
    "6": ("Consultar voluntario", voluntario_consultar),
    "7": ("Editar voluntario", voluntario_editar),
    "8": ("Deletar voluntario", voluntario_deletar),
    "9": ("Ranking top 10 de voluntarios", ranking_top10),
    "10": ("Vagas ativas por ONG", vagas_ativas_por_ong),
    "11": ("Voluntarios ligados a uma ONG", voluntarios_da_ong),
    "12": ("Certificados por voluntario", certificados_por_voluntario),
}
SECOES = {"1": "-- ONG", "5": "-- Voluntarios", "9": "-- Consultas"}


def main():
    try:
        while True:
            print("\n===== ConectaONG =====")
            for k, (nome, _) in MENU.items():
                if k in SECOES:
                    print(SECOES[k])
                print(f"  {k:>2}) {nome}")
            print("   0) Sair")
            op = input("Opcao: ").strip()
            if op == "0":
                break
            if op not in MENU:
                print("  Opcao invalida.")
                continue
            try:
                executar(MENU[op][1])
            except ValueError:
                print("  Valor invalido (verifique numeros e datas).")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
