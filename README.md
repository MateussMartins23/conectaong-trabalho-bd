# ConectaONG — painel do banco de dados

Trabalho de Banco de Dados: aplicação web que acessa o banco da plataforma ConectaONG, que conecta voluntários a ONGs (PostgreSQL na Aiven).

A aplicação tem CRUD completo de ONGs e de voluntários e consultas de apoio à gestão (ranking de voluntários, vagas abertas, voluntários por ONG, certificados e participação por ONG). Cada operação tem o botão **Visualizar consulta**, que mostra o SQL executado no banco.

Publicada em: https://conectaong-trabalho-bd.vercel.app

## Tecnologias

- **Banco de dados:** PostgreSQL
- **API:** Python, FastAPI e SQLAlchemy (SQL escrito à mão, sem ORM)
- **Painel web:** React, Tailwind CSS e Vite

## Estrutura

- `frontend/` — painel web.
- `servidor.py` — API REST usada pelo painel.
- `consumo.py` — conexão com o banco e comandos SQL compartilhados com a API.
- `api/index.py` e `vercel.json` — publicação na Vercel.
- `docs/CONSULTAS.md` — as 8 consultas do sistema com objetivo, SQL e resultado.

## Como rodar

Requisitos: Python 3.10+ e Node.js 18+.

1. Crie um arquivo `.env` na raiz do projeto com a conexão do banco (ele não vai para o git):

   ```
   DATABASE_URL=postgres://usuario:senha@host:porta/defaultdb?sslmode=require
   ```

2. Instale as dependências e suba a API:

   ```bash
   pip install -r requirements.txt
   uvicorn servidor:app --reload --port 8000
   ```

3. Em outro terminal, suba o painel:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. Abra http://localhost:5173.

## Publicação (Vercel)

O `vercel.json` gera o painel e publica a API em `/api`. Cadastre a variável de ambiente `DATABASE_URL` no projeto da Vercel.
