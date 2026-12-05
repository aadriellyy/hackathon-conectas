"""Núcleo do bot: não sabe nada de Telegram.

Recebe uma Entrada (contato, texto, áudio) e devolve uma Resposta (texto e botões).
Para ir para o WhatsApp, basta escrever outro canal que monte a Entrada
e mostre a Resposta.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Callable

import textos
from ia import Extracao, IAOcupada
from repositorio import Repositorio

log = logging.getLogger(__name__)


@dataclass
class Entrada:
    contato: str  # id da conversa no canal (chat_id do Telegram, número do WhatsApp)
    texto: str | None = None
    audio: bytes | None = None  # áudio .ogg, como chega do Telegram


@dataclass
class Resposta:
    texto: str
    botoes: list[str] = field(default_factory=list)  # o canal devolve o rótulo tocado como texto


# (texto, audio, hoje) -> Extracao. Em produção é o ExtratorGemini; nos testes, uma função falsa.
Extrator = Callable[[str | None, bytes | None, date], Extracao]

PALAVRAS_ACEITE = {"aceito", "aceitar", "sim", "concordo", "ok"}
PALAVRAS_CERTO = {textos.BOTAO_CERTO.lower(), "👍", "certo", "sim", "isso", "ok", "confirmo", "pode gravar"}
PALAVRAS_CORRIGIR = {textos.BOTAO_CORRIGIR.lower(), "corrigir", "não", "nao", "errado", "tá errado", "ta errado"}

# Só termos de golpe: "código de barras" do boleto não conta.
MENCIONA_SENHA = re.compile(
    r"\bsenhas?\b|\btoken\b"
    r"|c[oó]digos? (?:d[oae]s? |de )?(?:banco|sms|verifica\w*|seguran\w*|acesso|confirma\w*)"
)


def _normalizar(texto: str | None) -> str:
    return (texto or "").strip().lower().rstrip("!.")


class Nucleo:
    def __init__(self, repo: Repositorio, extrator: Extrator | None = None,
                 hoje: Callable[[], date] = date.today):
        self.repo = repo
        self.extrator = extrator
        self.hoje = hoje
        # Itens esperando o 👍, por usuária. Só vão para o banco depois da confirmação.
        self.pendentes: dict[str, list[dict]] = {}
        self.confirmando_apagar: set[str] = set()  # usuárias que pediram para apagar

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

        if usuaria_id in self.confirmando_apagar:
            self.confirmando_apagar.discard(usuaria_id)
            if texto == textos.BOTAO_APAGAR.lower():
                self.repo.apagar_usuaria(usuaria_id)
                self.pendentes.pop(usuaria_id, None)
                return Resposta(textos.DADOS_APAGADOS)
            if texto == textos.BOTAO_CANCELAR.lower():
                return Resposta(textos.APAGAR_CANCELADO)
            # Mandou outra coisa: não apaga e segue a conversa normal.

        if texto == textos.COMANDO_APAGAR:
            self.confirmando_apagar.add(usuaria_id)
            return Resposta(textos.CONFIRMAR_APAGAR, [textos.BOTAO_APAGAR, textos.BOTAO_CANCELAR])

        if not entrada.audio:
            if texto in PALAVRAS_CERTO:
                return self._confirmar(usuaria_id)
            if texto in PALAVRAS_CORRIGIR:
                self.pendentes.pop(usuaria_id, None)
                return Resposta(textos.PEDIR_CORRECAO)
            if not texto:
                return Resposta(textos.NAO_ENTENDI_VALOR)

        resposta = self._registrar(usuaria_id, entrada)

        # O lembrete vem junto: a mensagem nunca é descartada por citar "código".
        if MENCIONA_SENHA.search(texto):
            if resposta.texto == textos.NAO_ENTENDI_VALOR:
                return Resposta(textos.LEMBRETE_SENHA)  # só falou de senha, sem valor
            resposta.texto += "\n\n" + textos.LEMBRETE_SENHA
        return resposta

    def _registrar(self, usuaria_id: str, entrada: Entrada) -> Resposta:
        if self.extrator is None:
            return Resposta(textos.REGISTRO_DESLIGADO)

        hoje = self.hoje()
        try:
            extracao = self.extrator(entrada.texto, entrada.audio, hoje)
        except IAOcupada:
            return Resposta(textos.IA_OCUPADA)
        if not extracao.itens:
            return Resposta(textos.NAO_ENTENDI_VALOR)

        # Mensagem nova substitui o que estava pendente: é assim que ela corrige.
        self.pendentes[usuaria_id] = extracao.itens
        transcricao = extracao.transcricao if entrada.audio else None
        return Resposta(
            textos.resumo(extracao.itens, transcricao, hoje.isoformat()),
            [textos.BOTAO_CERTO, textos.BOTAO_CORRIGIR],
        )

    def _confirmar(self, usuaria_id: str) -> Resposta:
        itens = self.pendentes.pop(usuaria_id, None)
        if not itens:
            return Resposta(textos.NADA_PENDENTE)
        linhas = [
            {
                **it,
                "usuaria_id": usuaria_id,
                "contraparte": None,  # áudio/texto: nunca guardamos nome de cliente
                "origem": "audio",  # vale para áudio e texto (CONTRATO.md)
                "status": "confirmado",
            }
            for it in itens
        ]
        try:
            self.repo.gravar_lancamentos(linhas)
        except Exception:
            self.pendentes[usuaria_id] = itens  # deixa ela tentar o 👍 de novo
            raise
        log.info("Gravados %d lançamentos", len(linhas))
        return Resposta(textos.ANOTADO)
