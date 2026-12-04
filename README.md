# ConectaONG — painel do banco de dados

Trabalho de Banco de Dados: plataforma que conecta voluntários a ONGs (PostgreSQL na Aiven).

- `consumo.py` — menu no terminal com o CRUD de ONGs e voluntários e as consultas (SQL puro via SQLAlchemy, sem ORM).
- `servidor.py` — API REST (FastAPI) usada pelo frontend. Toda resposta traz o SQL executado.
- `frontend/` — painel web em React + Tailwind.
- `api/index.py` — entrada da API na Vercel.
- `limpar_tabelas.py` — esvazia todas as tabelas (TRUNCATE) para repopular o banco.
- `docs/CONSULTAS.md` — as 8 consultas do sistema com objetivo, SQL e resultado (gerado por `python docs/gerar_consultas.py`).

## Configuração

Crie um arquivo `.env` na raiz (ele não vai para o git):

```
DATABASE_URL=postgres://usuario:senha@host:porta/defaultdb?sslmode=require
```

## Rodar local

```bash
pip install -r requirements.txt
uvicorn servidor:app --reload --port 8000     # API

cd frontend && npm install && npm run dev      # painel em http://localhost:5173
```

Menu no terminal: `python consumo.py`

## Deploy (Vercel)

O `vercel.json` faz o build do frontend e publica a API em `/api`.
Cadastre a variável de ambiente `DATABASE_URL` no projeto da Vercel.
