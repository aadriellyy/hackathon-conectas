"""API da Dona do Caixa. Rodar de dentro de api/: uvicorn main:app --reload"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from open_finance.rotas import router as open_finance
from rotas_painel import router as painel

app = FastAPI(title="Dona do Caixa")

# O painel roda em outro endereço (Vite, Render...) e chama a API pelo navegador.
# CORS_ORIGINS: endereços separados por vírgula. Vazio = qualquer um (bom para a demo).
origens = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()] or ["*"]
app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["GET"], allow_headers=["*"])

app.include_router(painel)
app.include_router(open_finance)


@app.get("/")
def saude() -> dict:
    return {"ok": True}
