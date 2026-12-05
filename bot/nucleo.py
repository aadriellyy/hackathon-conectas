"""Núcleo do bot: não sabe nada de Telegram.

Recebe uma Entrada (contato, texto, áudio) e devolve uma Resposta (texto e botões).
Para ir para o WhatsApp, basta escrever outro canal que monte a Entrada
e mostre a Resposta.
"""

from dataclasses import dataclass, field

import textos
from repositorio import Repositorio


@dataclass
class Entrada:
    contato: str  # id da conversa no canal (chat_id do Telegram, número do WhatsApp)
    texto: str | None = None
    audio: bytes | None = None  # áudio .ogg, como chega do Telegram


@dataclass
class Resposta:
    texto: str
    botoes: list[str] = field(default_factory=list)  # o canal devolve o rótulo tocado como texto


PALAVRAS_ACEITE = {"aceito", "aceitar", "sim", "concordo", "ok"}
PALAVRAS_SENHA = ("senha", "código", "codigo", "token")


def _normalizar(texto: str | None) -> str:
    return (texto or "").strip().lower().rstrip("!.")


class Nucleo:
    def __init__(self, repo: Repositorio):
        self.repo = repo

    def responder(self, entrada: Entrada) -> Resposta:
        usuaria_id = self.repo.usuaria_por_chat(entrada.contato)

        if usuaria_id is None:
            return self._consentimento(entrada)

        return self._conversa(usuaria_id, entrada)

    def _consentimento(self, entrada: Entrada) -> Resposta:
        if _normalizar(entrada.texto) in PALAVRAS_ACEITE:
            self.repo.criar_usuaria(entrada.contato)
            return Resposta(textos.BOAS_VINDAS)
        # Primeira mensagem ou qualquer outra coisa antes do aceite: nada é guardado.
        return Resposta(textos.CONSENTIMENTO, [textos.BOTAO_ACEITO])

    def _conversa(self, usuaria_id: str, entrada: Entrada) -> Resposta:
        texto = _normalizar(entrada.texto)
        if any(p in texto for p in PALAVRAS_SENHA):
            return Resposta(textos.LEMBRETE_SENHA)
        # Registro de lançamentos entra na issue #3.
        return Resposta("Recebi! Logo eu vou saber registrar isso para você.")
