"""Lê as chaves do .env na raiz do repositório."""

import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# Se o principal estiver sem cota ou ocupado, o bot tenta o reserva.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_MODEL_RESERVA = os.getenv("GEMINI_MODEL_RESERVA", "gemini-3.8-flash")
# CNPJ fictício da demo (dígito verificador errado: não existe na Receita).
# O bot responde "MEI ativa" simulado para ele, sem consultar a BrasilAPI.
CNPJ_DEMO = os.getenv("CNPJ_DEMO", "12345678000100")
API_URL = os.getenv("API_URL", "http://localhost:8000")
PAINEL_URL = os.getenv("PAINEL_URL", "http://localhost:3000")


def hoje_brasilia() -> date:
    """O servidor pode estar em UTC: depois das 21h já seria amanhã, e a venda some do painel até meia-noite."""
    return datetime.now(timezone(timedelta(hours=-3))).date()
