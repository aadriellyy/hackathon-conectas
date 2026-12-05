"""Rotas da tela simulada de "autorizar no app do banco".

O bot manda para ela o link {API_URL}/open-finance/autorizar/{usuaria_id}.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from .autorizacao import pagina_consentimento, pagina_pronto
from .importador import conectar_open_finance

router = APIRouter(prefix="/open-finance", tags=["open finance (simulado)"])


@router.get("/autorizar/{usuaria_id}", response_class=HTMLResponse)
def tela_autorizar(usuaria_id: str) -> str:
    return pagina_consentimento(acao=f"/open-finance/autorizar/{usuaria_id}")


@router.post("/autorizar/{usuaria_id}", response_class=HTMLResponse)
def autorizar(usuaria_id: str) -> str:
    from db import supabase

    db = supabase()
    achou = db.table("usuarias").select("id").eq("id", usuaria_id).limit(1).execute()
    if not achou.data:
        raise HTTPException(404, "Usuária não encontrada")
    r = conectar_open_finance(usuaria_id, db)
    return pagina_pronto(r["meses"], r["lancamentos"], r["duvidas"])
