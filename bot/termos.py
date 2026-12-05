"""Termos ("o que é DAS?"): o bot reaproveita o texto da ajuda do painel (#25).

O conteúdo fica num arquivo só, escrito pelo painel. O bot só lê, como faz com api/programas.json.
Formato esperado de painel/src/ajuda/termos.json:

    [{"termo": "DAS", "outros_nomes": ["imposto do mei"], "texto": "O DAS é o imposto mensal do MEI..."}]

Enquanto o arquivo não existe, o bot responde que ainda não tem a explicação.
"""

import json
import re
import unicodedata
from pathlib import Path

TERMOS_JSON = Path(__file__).resolve().parent.parent / "painel" / "src" / "ajuda" / "termos.json"

# "o que é DAS?", "que é o CET", "o que significa MEI", "o que quer dizer prova de renda"
PERGUNTA = re.compile(
    r"^(?:mas )?(?:o )?que (?:é|e|eh|significa|quer dizer) (?:o |a |os |as |um |uma |esse |essa )?(.+?)\??$"
)


def _chave(texto: str) -> str:
    """'Imposto do MEI' -> 'imposto do mei'; tira acento para 'cadúnico' achar 'cadunico'."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


def carregar(caminho: Path = TERMOS_JSON) -> dict[str, str]:
    """{nome normalizado: texto}. Vazio se o arquivo ainda não existe."""
    try:
        itens = json.loads(caminho.read_text(encoding="utf-8"))
        indice = {}
        for it in itens:
            for nome in [it["termo"], *it.get("outros_nomes", [])]:
                indice[_chave(nome)] = it["texto"]
        return indice
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def termo_perguntado(texto: str) -> str | None:
    """'o que é das?' -> 'das'. None se a mensagem não é uma pergunta de termo."""
    m = PERGUNTA.match(texto.strip().lower())
    return m.group(1).strip() if m else None


def explicar(termo: str, indice: dict[str, str]) -> str | None:
    return indice.get(_chave(termo))
