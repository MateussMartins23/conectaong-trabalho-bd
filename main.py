import os

import psycopg2

from consumo import carregar_env  # le o .env (DATABASE_URL) sem expor a senha no codigo


def main():
    carregar_env()
    conn = psycopg2.connect(os.environ["DATABASE_URL"])

    query_sql = 'SELECT VERSION()'

    cur = conn.cursor()
    cur.execute(query_sql)

    version = cur.fetchone()[0]
    print(version)


if __name__ == "__main__":
    main()
