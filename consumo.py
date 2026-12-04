'''
CRUDS : ONG e Voluntarios  (SQL escrito a mao; o SQLAlchemy so cuida da conexao e das transacoes)
Consultas:
 - Ranking top 10 de voluntarios (candidaturas / horas / certificados), so vagas encerradas
 - Vagas ativas por ONG
 - Voluntarios ligados a uma ONG (situacao: cumprida, aprovada, pendente, recusada, cancelada)
 - Certificados por voluntario
 - Participacao por ONG (vagas, candidaturas, voluntarios atendidos, horas e nota media)

Conexao: lida do arquivo .env (DATABASE_URL=...) ao lado deste script.
'''
import hashlib
import os
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool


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

# Na Vercel (serverless) cada instancia guardaria conexoes abertas e esgotaria o limite
# do banco (15 conexoes no plano da Aiven). Por isso la a conexao fecha ao fim de cada uso.
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={"client_encoding": "utf8"},
                       **({"poolclass": NullPool} if os.environ.get("VERCEL") else {}))


# ----------------------------------------------------------------- utilidades
# tabela -> coluna de id (lista fixa: os nomes nunca vem do usuario)
COLUNA_ID = {"ong": "id_ong", "usuario": "id_usuario"}


def proximo_id(conn, tabela):
    # as PKs do banco nao sao SERIAL/IDENTITY, entao geramos o proximo id na mao
    coluna = COLUNA_ID[tabela]
    return conn.execute(text(f"SELECT COALESCE(MAX({coluna}), 0) + 1 FROM {tabela}")).scalar()


def nivel_inicial(conn):
    # novo voluntario comeca no nivel de menor pontuacao
    return conn.execute(text("SELECT id_nivel FROM nivel ORDER BY pontuacao_necessaria LIMIT 1")).scalar()


def hash_senha(senha):
    return hashlib.sha256(senha.encode()).hexdigest()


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
        with engine.begin() as conn:
            func_menu(conn)
    except SQLAlchemyError as e:
        print(f"  Erro do banco: {getattr(e, 'orig', e)}")


# ----------------------------------------------------------------- CRUD ONG
SQL_ONG_CONSULTAR = """SELECT o.id_ong, o.nome, o.cnpj, o.area_atuacao, o.contato,
                COUNT(v.id_vaga)                                    AS vagas,
                COUNT(v.id_vaga) FILTER (WHERE v.status = 'aberta') AS vagas_abertas
         FROM ong o
         LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong"""


def ong_adicionar(conn):
    dados = {
        "nome": perguntar("Nome"),
        "cnpj": perguntar("CNPJ (00.000.000/0000-00)"),
        "area": perguntar("Area de atuacao", obrigatorio=False),
        "endereco": perguntar("Endereco", obrigatorio=False),
        "contato": perguntar("Contato", obrigatorio=False),
    }
    dados["id"] = proximo_id(conn, "ong")
    conn.execute(text("""INSERT INTO ong (id_ong, nome, cnpj, area_atuacao, endereco, contato)
                         VALUES (:id, :nome, :cnpj, :area, :endereco, :contato)"""), dados)
    print(f"  ONG criada com id {dados['id']}.")


def ong_consultar(conn):
    termo = perguntar("Id ou parte do nome (vazio = todas)", obrigatorio=False)
    # LEFT JOIN: ONG sem nenhuma vaga tambem aparece, com 0
    if termo is None:
        res = conn.execute(text(SQL_ONG_CONSULTAR + " GROUP BY o.id_ong ORDER BY o.id_ong"))
    elif termo.isdigit():
        res = conn.execute(text(SQL_ONG_CONSULTAR + " WHERE o.id_ong = :id GROUP BY o.id_ong"), {"id": int(termo)})
    else:
        res = conn.execute(text(SQL_ONG_CONSULTAR + " WHERE o.nome ILIKE :t GROUP BY o.id_ong ORDER BY o.nome"),
                           {"t": f"%{termo}%"})
    imprimir_resultado(res)


def ong_editar(conn):
    id_ong = int(perguntar("Id da ONG"))
    atual = conn.execute(text("SELECT nome, cnpj, area_atuacao, endereco, contato FROM ong WHERE id_ong = :id"),
                         {"id": id_ong}).mappings().first()
    if not atual:
        print("  ONG nao encontrada.")
        return
    print("  (Enter mantem o valor atual)")
    conn.execute(text("""UPDATE ong
                         SET nome = :nome, cnpj = :cnpj, area_atuacao = :area, endereco = :endereco, contato = :contato
                         WHERE id_ong = :id"""), {
        "id": id_ong,
        "nome": perguntar("Nome", atual["nome"]),
        "cnpj": perguntar("CNPJ", atual["cnpj"]),
        "area": perguntar("Area de atuacao", atual["area_atuacao"] or "") or None,
        "endereco": perguntar("Endereco", atual["endereco"] or "") or None,
        "contato": perguntar("Contato", atual["contato"] or "") or None,
    })
    print("  ONG atualizada.")  # o commit acontece ao sair de executar()


def ong_deletar(conn):
    id_ong = int(perguntar("Id da ONG"))
    existe, vagas, reps = conn.execute(text(
        "SELECT EXISTS (SELECT 1 FROM ong WHERE id_ong = :id),"
        "       (SELECT COUNT(*) FROM vaga WHERE fk_ong_id_ong = :id),"
        "       (SELECT COUNT(*) FROM representante_ong WHERE fk_ong_id_ong = :id)"), {"id": id_ong}).one()
    if not existe:
        print("  ONG nao encontrada.")
        return
    if vagas or reps:
        print(f"  Nao e possivel deletar: a ONG tem {vagas} vaga(s) e {reps} representante(s) vinculados.")
        return
    conn.execute(text("DELETE FROM relatorio_impacto WHERE fk_ong_id_ong = :id"), {"id": id_ong})
    conn.execute(text("DELETE FROM ong WHERE id_ong = :id"), {"id": id_ong})
    print("  ONG deletada.")


# ----------------------------------------------------------------- CRUD Voluntario
SQL_VOLUNTARIO_CONSULTAR = """SELECT v.fk_usuario_id_usuario AS id, v.nome, u.email, v.data_nascimento,
                v.contato, v.pontuacao, n.nome AS nivel,
                COUNT(c.id_candidatura) AS candidaturas
         FROM voluntario v
         INNER JOIN usuario u    ON u.id_usuario = v.fk_usuario_id_usuario
         INNER JOIN nivel n      ON n.id_nivel = v.fk_nivel_id_nivel
         LEFT JOIN candidatura c ON c.fk_voluntario_id_usuario = v.fk_usuario_id_usuario"""
AGRUPA_VOLUNTARIO = " GROUP BY v.fk_usuario_id_usuario, u.id_usuario, n.id_nivel"


def voluntario_adicionar(conn):
    email = perguntar("Email")
    senha = perguntar("Senha")
    nome = perguntar("Nome")
    nasc = date.fromisoformat(perguntar("Data de nascimento (AAAA-MM-DD)"))
    contato = perguntar("Contato", obrigatorio=False)

    novo = proximo_id(conn, "usuario")
    conn.execute(text("INSERT INTO usuario (id_usuario, email, senha) VALUES (:id, :email, :senha)"),
                 {"id": novo, "email": email, "senha": hash_senha(senha)})
    conn.execute(text("""INSERT INTO voluntario
                             (fk_usuario_id_usuario, nome, data_nascimento, contato, pontuacao, fk_nivel_id_nivel)
                         VALUES (:id, :nome, :nasc, :contato, 0, :nivel)"""),
                 {"id": novo, "nome": nome, "nasc": nasc, "contato": contato, "nivel": nivel_inicial(conn)})
    print(f"  Voluntario criado com id {novo}.")


def voluntario_consultar(conn):
    termo = perguntar("Id ou parte do nome (vazio = todos)", obrigatorio=False)
    # INNER JOIN com usuario e nivel; LEFT JOIN com candidatura para contar inclusive quem tem 0
    if termo is None:
        res = conn.execute(text(SQL_VOLUNTARIO_CONSULTAR + AGRUPA_VOLUNTARIO + " ORDER BY v.fk_usuario_id_usuario"))
    elif termo.isdigit():
        res = conn.execute(text(SQL_VOLUNTARIO_CONSULTAR + " WHERE v.fk_usuario_id_usuario = :id" + AGRUPA_VOLUNTARIO),
                           {"id": int(termo)})
    else:
        res = conn.execute(text(SQL_VOLUNTARIO_CONSULTAR + " WHERE v.nome ILIKE :t" + AGRUPA_VOLUNTARIO
                                + " ORDER BY v.nome"), {"t": f"%{termo}%"})
    imprimir_resultado(res)


def voluntario_editar(conn):
    vid = int(perguntar("Id do voluntario"))
    atual = conn.execute(text("""SELECT v.nome, u.email, v.data_nascimento, v.contato
                                 FROM voluntario v INNER JOIN usuario u ON u.id_usuario = v.fk_usuario_id_usuario
                                 WHERE v.fk_usuario_id_usuario = :id"""), {"id": vid}).mappings().first()
    if not atual:
        print("  Voluntario nao encontrado.")
        return
    print("  (Enter mantem o valor atual)")
    nome = perguntar("Nome", atual["nome"])
    email = perguntar("Email", atual["email"])
    nasc = date.fromisoformat(str(perguntar("Data de nascimento (AAAA-MM-DD)", atual["data_nascimento"])))
    contato = perguntar("Contato", atual["contato"] or "") or None
    conn.execute(text("UPDATE usuario SET email = :email WHERE id_usuario = :id"), {"email": email, "id": vid})
    conn.execute(text("""UPDATE voluntario SET nome = :nome, data_nascimento = :nasc, contato = :contato
                         WHERE fk_usuario_id_usuario = :id"""),
                 {"nome": nome, "nasc": nasc, "contato": contato, "id": vid})
    print("  Voluntario atualizado.")


def voluntario_deletar(conn):
    vid = int(perguntar("Id do voluntario"))
    existe, cands, resg = conn.execute(text(
        "SELECT EXISTS (SELECT 1 FROM voluntario WHERE fk_usuario_id_usuario = :id),"
        "       (SELECT COUNT(*) FROM candidatura WHERE fk_voluntario_id_usuario = :id),"
        "       (SELECT COUNT(*) FROM resgate WHERE fk_voluntario_id_usuario = :id)"), {"id": vid}).one()
    if not existe:
        print("  Voluntario nao encontrado.")
        return
    if cands or resg:
        print(f"  Nao e possivel deletar: o voluntario tem {cands} candidatura(s) e {resg} resgate(s).")
        return
    # deletar o usuario apaga em cascata (no banco) voluntario, disponibilidade, possui e notificacoes
    conn.execute(text("DELETE FROM usuario WHERE id_usuario = :id"), {"id": vid})
    print("  Voluntario deletado.")


# ----------------------------------------------------------------- Consultas
def ranking_top10(conn):
    print("  Ordenar por: 1) candidaturas  2) horas  3) certificados")
    criterio = {"1": "candidaturas", "2": "horas", "3": "certificados"}.get(input("  > ").strip(), "candidaturas")
    print("  (considera so vagas encerradas)")
    # criterio e filtro vem de dicionarios fixos, nunca do texto digitado
    imprimir_resultado(conn.execute(text(f"""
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


def vagas_ativas_por_ong(conn):
    termo = perguntar("Id da ONG (vazio = resumo de todas)", obrigatorio=False)
    if termo is None:
        res = conn.execute(text("""
            SELECT o.id_ong, o.nome, COUNT(v.id_vaga) AS vagas_abertas
            FROM ong o
            LEFT JOIN vaga v ON v.fk_ong_id_ong = o.id_ong AND v.status = 'aberta'
            GROUP BY o.id_ong, o.nome
            ORDER BY vagas_abertas DESC, o.nome"""))
    else:
        res = conn.execute(text("""
            SELECT v.id_vaga, v.titulo, t.nome AS tipo, v.data_hora_inicio, v.data_hora_fim, v.local,
                   COUNT(c.id_candidatura) AS inscritos
            FROM vaga v
            INNER JOIN tipo_vaga t  ON t.id_tipo_vaga = v.fk_tipo_vaga_id_tipo_vaga
            LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = v.id_vaga AND c.status <> 'cancelada'
            WHERE v.fk_ong_id_ong = :id AND v.status = 'aberta'
            GROUP BY v.id_vaga, t.nome
            ORDER BY v.data_hora_inicio"""), {"id": int(termo)})
    imprimir_resultado(res)


def participacao_por_ong(conn):
    # cada candidatura tem no maximo 1 presenca e 1 avaliacao do voluntario: os LEFT JOINs nao duplicam
    imprimir_resultado(conn.execute(text("""
        SELECT o.nome                                                        AS ong,
               COUNT(DISTINCT va.id_vaga)                                    AS vagas,
               COUNT(c.id_candidatura)                                       AS candidaturas,
               COUNT(DISTINCT c.fk_voluntario_id_usuario) FILTER (WHERE p.validada) AS voluntarios_atendidos,
               COALESCE(SUM(p.horas_validadas) FILTER (WHERE p.validada), 0) AS horas_validadas,
               ROUND(AVG(a.nota), 2)                                         AS nota_media
        FROM ong o
        LEFT JOIN vaga va       ON va.fk_ong_id_ong = o.id_ong
        LEFT JOIN candidatura c ON c.fk_vaga_id_vaga = va.id_vaga
        LEFT JOIN presenca p    ON p.fk_candidatura_aceita_id_candidatura = c.id_candidatura
        LEFT JOIN avaliacao a   ON a.fk_candidatura_id_candidatura = c.id_candidatura
                                AND a.avaliador = 'Voluntário'
        GROUP BY o.id_ong, o.nome
        ORDER BY horas_validadas DESC, o.nome""")))


def voluntarios_da_ong(conn):
    id_ong = int(perguntar("Id da ONG"))
    # cumprida = candidatura aprovada em vaga encerrada; aprovada = aprovada em vaga ainda aberta
    print("  Situacao: 1) cumprida  2) aprovada  3) pendente  4) recusada  5) cancelada  6) todos")
    filtro = {"1": "cumprida", "2": "aprovada", "3": "pendente",
              "4": "recusada", "5": "cancelada"}.get(input("  > ").strip())
    imprimir_resultado(conn.execute(text("""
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
        ORDER BY situacao, voluntario"""), {"id": id_ong, "f": filtro}))


def certificados_por_voluntario(conn):
    termo = perguntar("Id ou parte do nome do voluntario (vazio = todos)", obrigatorio=False)
    sql = """
        SELECT v.nome AS voluntario, ce.codigo_validacao, va.titulo AS vaga,
               o.nome AS ong, p.horas_validadas
        FROM certificado ce
        INNER JOIN presenca p    ON p.id_presenca = ce.fk_presenca_id_presenca
        INNER JOIN candidatura c ON c.id_candidatura = p.fk_candidatura_aceita_id_candidatura
        INNER JOIN voluntario v  ON v.fk_usuario_id_usuario = c.fk_voluntario_id_usuario
        INNER JOIN vaga va       ON va.id_vaga = c.fk_vaga_id_vaga
        INNER JOIN ong o         ON o.id_ong = va.fk_ong_id_ong"""
    if termo is None:
        res = conn.execute(text(sql + " ORDER BY v.nome"))
    elif termo.isdigit():
        res = conn.execute(text(sql + " WHERE v.fk_usuario_id_usuario = :id"), {"id": int(termo)})
    else:
        res = conn.execute(text(sql + " WHERE v.nome ILIKE :t ORDER BY v.nome"), {"t": f"%{termo}%"})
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
    "13": ("Participacao por ONG", participacao_por_ong),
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
