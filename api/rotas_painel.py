"""GET /painel/{usuaria_id}: o que o painel, o dossiê e o bot leem."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from painel import montar_painel

router = APIRouter(tags=["painel"])
LOTE = 1000  # o Supabase devolve no máximo 1.000 linhas por pedido


def ler_lancamentos(db, usuaria_id: str) -> list[dict]:
    linhas, inicio = [], 0
    while True:
        r = (db.table("lancamentos").select("*").eq("usuaria_id", usuaria_id)
             .order("data").order("id").range(inicio, inicio + LOTE - 1).execute())
        linhas += r.data
        if len(r.data) < LOTE:
            return linhas
        inicio += LOTE


@router.get("/painel/{usuaria_id}")
def painel(usuaria_id: UUID,
           hoje: date | None = Query(None, description="Só para testes e demo: calcula como se hoje fosse esta data")) -> dict:
    from db import supabase

    db = supabase()
    achou = db.table("usuarias").select("*").eq("id", str(usuaria_id)).limit(1).execute()
    if not achou.data:
        raise HTTPException(404, "Usuária não encontrada")
    return montar_painel(achou.data[0], ler_lancamentos(db, str(usuaria_id)), hoje)
