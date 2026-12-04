'''
Esvazia TODAS as tabelas do schema public (apaga os dados, mantem a estrutura), para o banco ser repopulado.
Tabelas, colunas, PKs, FKs, CHECKs e indices continuam existindo.

ATENCAO: os dados apagados nao voltam. Faca backup antes, se precisar deles:
    pg_dump "<DATABASE_URL>" -F c -f backup.dump

Uso:
    python limpar_tabelas.py            -> mostra as tabelas (com linhas) e pede confirmacao
    python limpar_tabelas.py --listar   -> so lista, nao apaga nada
'''
import sys

from sqlalchemy import text

from consumo import engine

LISTAR = "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"


def contar(conn, tabelas):
    return {t: conn.execute(text(f'SELECT COUNT(*) FROM public."{t}"')).scalar() for t in tabelas}


def main():
    with engine.connect() as conn:
        banco = conn.execute(text("SELECT current_database()")).scalar()
        tabelas = conn.execute(text(LISTAR)).scalars().all()
        linhas = contar(conn, tabelas)

    if not tabelas:
        print(f"Nenhuma tabela no schema public do banco '{banco}'.")
        return

    print(f"Banco: {banco}  |  {len(tabelas)} tabela(s), {sum(linhas.values())} linha(s) no total:")
    for t in tabelas:
        print(f"  - {t:<22} {linhas[t]:>6} linha(s)")

    if "--listar" in sys.argv:
        return

    resposta = input(f"\nIsso APAGA todos os dados acima (a estrutura fica). Digite o nome do banco ({banco}) para confirmar: ")
    if resposta.strip() != banco:
        print("Cancelado. Nada foi apagado.")
        return

    # um TRUNCATE so com todas as tabelas: as FKs entre elas nao atrapalham a ordem.
    # RESTART IDENTITY zera sequences (se um dia as PKs virarem SERIAL/IDENTITY).
    nomes = ", ".join(f'public."{t}"' for t in tabelas)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE TABLE {nomes} RESTART IDENTITY CASCADE"))
        restantes = sum(contar(conn, tabelas).values())

    print(f"\n{len(tabelas)} tabela(s) esvaziada(s). Linhas restantes: {restantes}. Estrutura mantida.")


if __name__ == "__main__":
    main()
