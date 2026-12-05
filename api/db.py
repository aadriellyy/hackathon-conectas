"""Conexão com o Supabase. As chaves vêm do .env na raiz do repositório."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def supabase():
    from supabase import create_client

    url = os.getenv("SUPABASE_URL")
    chave = os.getenv("SUPABASE_SERVICE_KEY")
    if not url or not chave:
        raise RuntimeError("Preencha SUPABASE_URL e SUPABASE_SERVICE_KEY no .env (veja o .env.example).")
    return create_client(url, chave)
