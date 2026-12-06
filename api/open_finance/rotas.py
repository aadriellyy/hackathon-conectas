"""Rotas da tela simulada de "autorizar no app do banco".

O bot manda para ela o link {API_URL}/open-finance/autorizar/{usuaria_id}.
Ela toca em Autorizar, a API importa o extrato e ela volta para o chat e toca em "Já autorizei".
"""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from .autorizacao import pagina_consentimento, pagina_ja_conectado, pagina_pronto
from .importador import conectar_open_finance

router = APIRouter(prefix="/open-finance", tags=["open finance (simulado)"])


@router.get("/autorizar/{usuaria_id}", response_class=HTMLResponse)
def tela_autorizar(usuaria_id: UUID) -> str:
    return pagina_consentimento(acao=f"/open-finance/autorizar/{usuaria_id}")


@router.post("/autorizar/{usuaria_id}", response_class=HTMLResponse)
def autorizar(usuaria_id: UUID) -> str:
    from db import supabase

    db = supabase()
    uid = str(usuaria_id)
    achou = db.table("usuarias").select("id").eq("id", uid).limit(1).execute()
    if not achou.data:
        raise HTTPException(404, "Usuária não encontrada")
    # Tocou em Autorizar de novo: não importa outra vez, para não apagar as respostas que ela já deu.
    ja = db.table("lancamentos").select("id").eq("usuaria_id", uid).eq("origem", "open_finance").limit(1).execute()
    if ja.data:
        return pagina_ja_conectado()
    r = conectar_open_finance(uid, db)
    return pagina_pronto(r["meses"], r["lancamentos"], r["duvidas"])
