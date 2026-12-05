"""Lê da API da Dri o que o bot precisa mostrar (CONTRATO.md, seção 4).

O bot nunca decide sozinho quem tem direito a qual programa: só repete o Mapa do Crédito da API.
"""

import json
import logging
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

PROGRAMAS_JSON = Path(__file__).resolve().parent.parent / "api" / "programas.json"


class ClienteAPI:
    def __init__(self, url: str):
        self.url = url.rstrip("/")

    def link_autorizar(self, usuaria_id: str) -> str:
        """Tela (simulada) do banco para ela autorizar o Open Finance. Ao autorizar, a API importa o extrato."""
        return f"{self.url}/open-finance/autorizar/{usuaria_id}"

    def painel(self, usuaria_id: str) -> dict | None:
        """A resposta de GET /painel/{id} (mapa, parcela...), ou None se a API não respondeu."""
        try:
            r = httpx.get(f"{self.url}/painel/{usuaria_id}", timeout=15)
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, ValueError) as e:
            log.warning("API do painel indisponível: %s", e)
            return None


def programas() -> dict[str, dict]:
    """api/programas.json por id (documentos, onde pedir). Vazio se o arquivo ainda não existe."""
    try:
        return {p["id"]: p for p in json.loads(PROGRAMAS_JSON.read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError):
        return {}
