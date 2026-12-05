"""Núcleo do bot: não sabe nada de Telegram.

Recebe uma Entrada (contato, texto, áudio) e devolve uma Resposta (texto e botões).
Para ir para o WhatsApp, basta escrever outro canal que monte a Entrada
e mostre a Resposta.
"""

import re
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
# Só termos de golpe: "código de barras" do boleto não conta.
MENCIONA_SENHA = re.compile(
    r"\bsenhas?\b|\btoken\b"
    r"|c[oó]digos? (?:d[oae]s? |de )?(?:banco|sms|verifica\w*|seguran\w*|acesso|confirma\w*)"
)


def _normalizar(texto: str | None) -> str:
    return (texto or "").strip().lower().rstrip("!.")


class Nucleo:
    def __init__(self, repo: Repositorio):
        self.repo = repo
        self.confirmando_apagar: set[str] = set()  # usuárias que pediram para apagar
        # Contatos que já receberam o texto de consentimento. Só eles podem aceitar:
        # um "ok" ou "sim" na primeira mensagem não vale como aceite.
        self.viu_consentimento: set[str] = set()

    def responder(self, entrada: Entrada) -> Resposta:
        usuaria_id = self.repo.usuaria_por_chat(entrada.contato)

        if usuaria_id is None:
            return self._consentimento(entrada)

        return self._conversa(usuaria_id, entrada)

    def _consentimento(self, entrada: Entrada) -> Resposta:
        if entrada.contato in self.viu_consentimento and _normalizar(entrada.texto) in PALAVRAS_ACEITE:
            self.viu_consentimento.discard(entrada.contato)
            self.repo.criar_usuaria(entrada.contato)
            return Resposta(textos.BOAS_VINDAS)
        # Primeira mensagem ou qualquer outra coisa antes do aceite: nada é guardado.
        self.viu_consentimento.add(entrada.contato)
        return Resposta(textos.CONSENTIMENTO, [textos.BOTAO_ACEITO])

    def _conversa(self, usuaria_id: str, entrada: Entrada) -> Resposta:
        texto = _normalizar(entrada.texto)

        if usuaria_id in self.confirmando_apagar:
            self.confirmando_apagar.discard(usuaria_id)
            if texto == textos.BOTAO_APAGAR.lower():
                self.repo.apagar_usuaria(usuaria_id)
                return Resposta(textos.DADOS_APAGADOS)
            if texto == textos.BOTAO_CANCELAR.lower():
                return Resposta(textos.APAGAR_CANCELADO)
            # Mandou outra coisa: não apaga e segue a conversa normal.

        if texto == textos.COMANDO_APAGAR:
            self.confirmando_apagar.add(usuaria_id)
            return Resposta(textos.CONFIRMAR_APAGAR, [textos.BOTAO_APAGAR, textos.BOTAO_CANCELAR])

        resposta = self._registrar(usuaria_id, entrada)
        # O lembrete vem junto: a mensagem nunca é descartada por citar "código".
        if MENCIONA_SENHA.search(texto):
            resposta.texto += "\n\n" + textos.LEMBRETE_SENHA
        return resposta

    def _registrar(self, usuaria_id: str, entrada: Entrada) -> Resposta:
        # Registro de lançamentos entra na issue #3.
        return Resposta("Recebi! Logo eu vou saber registrar isso para você.")
