"""Núcleo do bot: não sabe nada de Telegram.

Recebe uma Entrada (contato, texto, áudio) e devolve uma Resposta (texto e botões).
Para ir para o WhatsApp, basta escrever outro canal que monte a Entrada
e mostre a Resposta.
"""

import logging
import re
import uuid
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
    ref: str | None = None  # quando ela toca um botão: o ref da Resposta que tinha o botão


@dataclass
class Resposta:
    texto: str
    botoes: list[str] = field(default_factory=list)  # o canal devolve o rótulo tocado como texto
    ref: str | None = None  # o canal devolve junto com o botão, para saber de qual resumo ele é


@dataclass
class Pendente:
    ref: str
    itens: list[dict]


# (texto, audio, hoje) -> Extracao. Em produção é o ExtratorGemini; nos testes, uma função falsa.
Extrator = Callable[[str | None, bytes | None, date], Extracao]

PALAVRAS_ACEITE = {"aceito", "aceitar", "sim", "concordo", "ok"}
PALAVRAS_CERTO = {textos.BOTAO_CERTO.lower(), "👍", "certo", "sim", "isso", "ok", "confirmo", "pode gravar"}
PALAVRAS_CORRIGIR = {textos.BOTAO_CORRIGIR.lower(), "corrigir", "não", "nao", "errado", "tá errado", "ta errado"}
PALAVRAS_GAVETA = {
    textos.BOTAO_NEGOCIO.lower(): "negocio", "negócio": "negocio", "negocio": "negocio",
    "do negócio": "negocio", "do negocio": "negocio",
    textos.BOTAO_CASA.lower(): "casa", "casa": "casa", "da casa": "casa",
}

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
        self.pendentes: dict[str, Pendente] = {}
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
                self.pendentes.pop(usuaria_id, None)
                return Resposta(textos.DADOS_APAGADOS)
            if texto == textos.BOTAO_CANCELAR.lower():
                return Resposta(textos.APAGAR_CANCELADO)
            # Mandou outra coisa: não apaga e segue a conversa normal.

        if texto == textos.COMANDO_APAGAR:
            self.confirmando_apagar.add(usuaria_id)
            return Resposta(textos.CONFIRMAR_APAGAR, [textos.BOTAO_APAGAR, textos.BOTAO_CANCELAR])

        # Botão de um resumo que já foi substituído: não confirma o resumo novo por engano.
        if entrada.ref is not None:
            atual = self.pendentes.get(usuaria_id)
            if atual is None or atual.ref != entrada.ref:
                return Resposta(textos.RESUMO_ANTIGO)

        if not entrada.audio:
            if texto in PALAVRAS_CERTO:
                return self._confirmar(usuaria_id)
            if texto in PALAVRAS_GAVETA and usuaria_id in self.pendentes:
                return self._confirmar(usuaria_id, gaveta=PALAVRAS_GAVETA[texto])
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
        # O ref novo invalida os botões do resumo anterior.
        pendente = Pendente(ref=uuid.uuid4().hex[:6], itens=extracao.itens)
        self.pendentes[usuaria_id] = pendente
        transcricao = extracao.transcricao if entrada.audio else None
        if any(it["escopo"] == "duvida" for it in extracao.itens):
            botoes = [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_CORRIGIR]
        else:
            botoes = [textos.BOTAO_CERTO, textos.BOTAO_CORRIGIR]
        return Resposta(textos.resumo(extracao.itens, transcricao, hoje.isoformat()), botoes, pendente.ref)

    def _confirmar(self, usuaria_id: str, gaveta: str | None = None) -> Resposta:
        """Grava a pendente. gaveta ('negocio' ou 'casa') resolve os itens em dúvida."""
        pendente = self.pendentes.pop(usuaria_id, None)
        if not pendente:
            return Resposta(textos.NADA_PENDENTE)
        linhas = []
        for it in pendente.itens:
            linha = {
                **it,
                "usuaria_id": usuaria_id,
                "contraparte": None,  # áudio/texto: nunca guardamos nome de cliente
                "origem": "audio",  # vale para áudio e texto (CONTRATO.md)
                "status": "confirmado",
            }
            if it["escopo"] == "duvida":
                if gaveta:
                    linha["escopo"] = gaveta
                else:
                    # Como no importador do Open Finance: dúvida fica pendente
                    # e entra nas perguntas das duas gavetas (#4).
                    linha["status"] = "pendente"
            linhas.append(linha)
        try:
            self.repo.gravar_lancamentos(linhas)
        except Exception:
            self.pendentes[usuaria_id] = pendente  # deixa ela tentar o 👍 de novo
            raise
        log.info("Gravados %d lançamentos", len(linhas))
        if any(l["status"] == "pendente" for l in linhas):
            return Resposta(textos.ANOTADO_COM_DUVIDA)
        return Resposta(textos.ANOTADO)
