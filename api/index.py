'''
Entrada da API na Vercel (funcao serverless Python).

A Vercel entrega as requisicoes com o caminho original (/api/ongs...). As rotas do
FastAPI nao tem o prefixo /api, entao ele e removido aqui antes de chegar no app.
'''
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servidor import app as _app  # noqa: E402


async def app(scope, receive, send):
    if scope["type"] in ("http", "websocket") and scope["path"].startswith("/api"):
        scope = {k: v for k, v in scope.items() if k != "raw_path"}
        scope["path"] = scope["path"][4:] or "/"
    await _app(scope, receive, send)
