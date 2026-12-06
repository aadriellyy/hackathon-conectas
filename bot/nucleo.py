"""Núcleo do bot: não sabe nada de Telegram.

Recebe uma Entrada (contato, texto, áudio) e devolve uma Resposta (texto e botões).
Para ir para o WhatsApp, basta escrever outro canal que monte a Entrada
e mostre a Resposta.
"""

import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Callable

import cnpj
import duvidas
import termos
import textos
from api_cliente import programas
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
    espera_ela: bool = False  # pede que ela escreva ou fale: não leva botões de próximo passo
    imagem: Path | None = None  # o canal manda como foto, com o texto de legenda


@dataclass
class Pendente:
    ref: str
    itens: list[dict]


@dataclass
class Pergunta:
    ref: str
    lancamento: dict  # o lançamento em dúvida que está sendo perguntado
    numero: int
    total: int


# (texto, audio, hoje) -> Extracao. Em produção é o ExtratorGemini; nos testes, uma função falsa.
Extrator = Callable[[str | None, bytes | None, date], Extracao]
# (texto, audio, pergunta) -> 'negocio' | 'casa' | None. Em produção é ExtratorGemini.gaveta.
Classificador = Callable[[str | None, bytes | None, str], str | None]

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


BOTOES_RAMO = [textos.BOTAO_RAMO_COMIDA, textos.BOTAO_RAMO_BELEZA, textos.BOTAO_RAMO_ROUPAS,
               textos.BOTAO_RAMO_SERVICOS, textos.BOTAO_RAMO_OUTRO, textos.BOTAO_PULAR_PERGUNTA]
# O que ela vende, pelo botão ou por escrito ("faço unha", "vendo bolo de pote").
PALAVRAS_RAMO = {
    "comida": {"comida", "bolo", "bolos", "doce", "doces", "salgado", "salgados", "marmita", "marmitas",
               "lanche", "lanches", "brigadeiro", "brigadeiros", "pão", "pães", "torta", "tortas",
               "quentinha", "quentinhas", "açaí", "acai", "salgadinho", "salgadinhos", "pastel", "trufa", "trufas"},
    "beleza": {"beleza", "unha", "unhas", "manicure", "cabelo", "cabelos", "cabeleireira", "escova", "escovas",
               "trança", "tranças", "tranca", "trancas", "maquiagem", "sobrancelha", "sobrancelhas",
               "cílios", "cilios", "estética", "estetica", "depilação", "depilacao"},
    "roupas": {"roupa", "roupas", "artesanato", "costura", "costureira", "crochê", "croche", "bordado",
               "bordados", "brechó", "brecho", "bijuteria", "bijuterias", "blusa", "blusas", "moda", "bolsa", "bolsas"},
    "servicos": {"serviço", "serviços", "servico", "servicos", "faxina", "faxinas", "diarista", "limpeza",
                 "conserto", "consertos", "aula", "aulas", "cuidadora", "babá", "baba", "passadeira"},
}
BOTOES_RAMO_LIDOS = {
    textos.BOTAO_RAMO_COMIDA.lower(): "comida", textos.BOTAO_RAMO_BELEZA.lower(): "beleza",
    textos.BOTAO_RAMO_ROUPAS.lower(): "roupas", textos.BOTAO_RAMO_SERVICOS.lower(): "servicos",
    textos.BOTAO_RAMO_OUTRO.lower(): "outro",
}

BOTOES_CONTA = [textos.BOTAO_CONTA_MESMA, textos.BOTAO_CONTA_SEPARADA, textos.BOTAO_CONTA_AS_VEZES,
                textos.BOTAO_PULAR_PERGUNTA]
BOTOES_TEM_CNPJ = [textos.BOTAO_CNPJ_SIM, textos.BOTAO_CNPJ_NAO, textos.BOTAO_CNPJ_NAO_SEI,
                   textos.BOTAO_PULAR_PERGUNTA]
# Respostas escritas também valem: "sim", "mesma", "não sei"...
RESPOSTAS_CONTA = {
    textos.BOTAO_CONTA_MESMA.lower(): "mesma", "sim": "mesma", "mesma": "mesma", "a mesma": "mesma",
    textos.BOTAO_CONTA_SEPARADA.lower(): "separadas", "não": "separadas", "nao": "separadas",
    "separadas": "separadas", "separada": "separadas",
    textos.BOTAO_CONTA_AS_VEZES.lower(): "as_vezes", "às vezes": "as_vezes", "as vezes": "as_vezes",
}
RESPOSTAS_TEM_CNPJ = {
    textos.BOTAO_CNPJ_SIM.lower(): "sim", "sim": "sim", "tenho": "sim", "sou mei": "sim",
    textos.BOTAO_CNPJ_NAO.lower(): "nao", "não": "nao", "nao": "nao", "nao tenho": "nao",
    textos.BOTAO_CNPJ_NAO_SEI.lower(): "nao_sei", "nao sei": "nao_sei",
}


# Os 3 passos e o que o bot faz, numa imagem no estilo do painel (gerada por imagens/gerar.py).
IMAGEM_BOAS_VINDAS = Path(__file__).resolve().parent / "imagens" / "boas_vindas.png"

BOTOES_DO_MENU = {b.lower() for b in [*textos.MENU, textos.BOTAO_AJUDA, textos.BOTAO_SEM_CNPJ,
                                        textos.BOTAO_POR_QUE, *textos.TEMAS_POR_QUE]}
TEMAS = {b.lower(): b for b in textos.TEMAS_POR_QUE}

# Link do painel: t.me/<bot>?start=corrigir_<id do lançamento>. O canal entrega "corrigir_<id>".
CORRIGIR = re.compile(re.escape(textos.PREFIXO_CORRIGIR) + r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")


# "me chama de Jô", "meu nome é Joana", "sou a Joana": fica só o nome.
_ANTES_DO_NOME = re.compile(
    r"^(?:(?:pode )?me cham(?:a|e|ar) de|meu nome (?:é|e)|(?:eu )?sou (?:a )?|é |e )\s*", re.IGNORECASE)
_NOME = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'-]*")


# Palavras que o bot já entende como pedido: não viram nome.
_NAO_E_NOME = (textos.PALAVRAS_MENU | textos.PALAVRAS_AJUDA | textos.PALAVRAS_POR_QUE | textos.PALAVRAS_DUVIDAS | textos.PALAVRAS_JA_AUTORIZEI
               | textos.PALAVRAS_DAS_CURTO | PALAVRAS_ACEITE | PALAVRAS_CERTO | PALAVRAS_CORRIGIR
               | set(PALAVRAS_GAVETA) | {textos.COMANDO_APAGAR, textos.COMANDO_AVISO_DAS, "ajuda", "pular"})


def ler_nome(texto: str | None) -> str | None:
    """'meu nome é joana' -> 'Joana'. Guarda só o primeiro nome (CONTRATO.md). None se não parece um nome."""
    t = _ANTES_DO_NOME.sub("", (texto or "").strip().rstrip("!.")).strip()
    palavras = t.split()
    if not palavras or len(palavras) > 3 or len(t) > 30:
        return None
    if not all(_NOME.fullmatch(p) for p in palavras):
        return None  # número, emoji, pontuação: não é nome
    if "?" in t or t.lower().rstrip("! ") in _NAO_E_NOME:
        return None
    primeiro = palavras[0]
    if primeiro.lower() in {"não", "nao", "sim", "prefiro", "pular", "nenhum"}:
        return None  # "não quero dizer" não é nome
    return primeiro[0].upper() + primeiro[1:].lower()


def ler_ramo(texto: str) -> str | None:
    """Botão ou resposta escrita. Algo que não conhece vira 'outro'; None se não parece resposta."""
    if texto in BOTOES_RAMO_LIDOS:
        return BOTOES_RAMO_LIDOS[texto]
    palavras = set(re.findall(r"\w+", texto))
    if not palavras or len(palavras) > 8 or re.search(r"\d", texto):
        return None
    if "?" in texto or texto.rstrip("! ") in _NAO_E_NOME:
        return None  # "oi", "ajuda", "o que é DAS?": não é o que ela vende
    for ramo, chaves in PALAVRAS_RAMO.items():
        if palavras & chaves:
            return ramo
    return "outro"


def _normalizar(texto: str | None) -> str:
    return (texto or "").strip().lower().rstrip("!.")


# "5000", "5.000", "R$ 5.000,00", "5 mil", "5000 reais". Só o valor: "vendi 50" não é resposta.
VALOR_SOZINHO = re.compile(r"^(?:r\$\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?\s*(mil)?\s*(?:reais)?$")


def ler_valor(texto: str) -> float | None:
    m = VALOR_SOZINHO.match(texto)
    if not m:
        return None
    valor = float(m.group(1).replace(".", "") + "." + (m.group(2) or "0"))
    if m.group(3):
        valor *= 1000
    return valor or None


class Nucleo:
    def __init__(self, repo: Repositorio, extrator: Extrator | None = None,
                 hoje: Callable[[], date] = date.today, classificador: Classificador | None = None,
                 consultar_cnpj: Callable[[str], cnpj.Consulta] | None = None, api=None,
                 termos_ajuda: dict[str, str] | None = None, painel_url: str | None = None):
        self.repo = repo
        self.painel_url = painel_url.rstrip("/") if painel_url else None
        # Usuárias a quem o bot perguntou quanto querem pedir (usuarias.valor_desejado).
        self.perguntando_valor: set[str] = set()
        # Explicações dos termos, do mesmo arquivo da ajuda do painel (#25).
        self.termos = termos.carregar() if termos_ajuda is None else termos_ajuda
        self.consultar_cnpj = consultar_cnpj
        self.api = api  # ClienteAPI: lê o Mapa do Crédito; None = API ainda não existe
        self.extrator = extrator
        self.classificador = classificador
        self.hoje = hoje
        # Itens esperando o 👍, por usuária. Só vão para o banco depois da confirmação.
        self.pendentes: dict[str, Pendente] = {}
        self.confirmando_apagar: set[str] = set()  # usuárias que pediram para apagar
        # Contatos que já receberam o texto de consentimento. Só eles podem aceitar:
        # um "ok" ou "sim" na primeira mensagem não vale como aceite.
        self.viu_consentimento: set[str] = set()
        # Duas gavetas (#4): pergunta aberta, perguntas puladas nesta rodada e refs já usados.
        self.perguntando: dict[str, Pergunta] = {}
        self.pulados: dict[str, set[str]] = {}
        self.refs_pergunta: set[str] = set()
        # Aviso do DAS (#26): só para quem pediu. Fica na memória do bot (demo).
        self.avisar_das: set[str] = set()
        self.perguntou_das: set[str] = set()
        # As perguntas depois do aceite: em qual ela está ("nome", "ramo", "conta" ou "cnpj")
        # e o que respondeu. O nome vai para usuarias.nome; o resto fica na memória do bot (demo).
        self.apresentando: dict[str, str] = {}
        self.perfil_inicial: dict[str, dict] = {}
        # Correção de gaveta pedida pelo painel ("Está errado?"): (ref, lançamento) por usuária.
        self.corrigindo: dict[str, tuple[str, dict]] = {}
        self.nomes: dict[str, str | None] = {}  # cache de usuarias.nome

    def responder(self, entrada: Entrada) -> Resposta:
        usuaria_id = self.repo.usuaria_por_chat(entrada.contato)

        if usuaria_id is None:
            return self._consentimento(entrada)

        return self._conversa(usuaria_id, entrada)

    def _consentimento(self, entrada: Entrada) -> Resposta:
        if entrada.contato in self.viu_consentimento and _normalizar(entrada.texto) in PALAVRAS_ACEITE:
            self.viu_consentimento.discard(entrada.contato)
            usuaria_id = self.repo.criar_usuaria(entrada.contato)
            self.apresentando[usuaria_id] = "nome"
            return Resposta(textos.PERGUNTA_NOME, [textos.BOTAO_PULAR_PERGUNTA])
        # Primeira mensagem ou qualquer outra coisa antes do aceite: nada é guardado.
        self.viu_consentimento.add(entrada.contato)
        return Resposta(textos.CONSENTIMENTO, [textos.BOTAO_ACEITO])

    # --- Caminho: nenhuma mensagem termina sem saída ---

    def _nome(self, usuaria_id: str) -> str | None:
        if usuaria_id not in self.nomes:
            self.nomes[usuaria_id] = self.repo.situacao(usuaria_id).get("nome")
        return self.nomes[usuaria_id]

    def _ramo(self, usuaria_id: str) -> str | None:
        return self.perfil_inicial.get(usuaria_id, {}).get("ramo")

    def _situacao(self, usuaria_id: str) -> tuple[bool, int, bool]:
        s = self.repo.situacao(usuaria_id)
        return s["tem_extrato"], len(self.repo.listar_duvidas(usuaria_id)), bool(s["cnpj"])

    def _proximos(self, usuaria_id: str) -> list[str]:
        """Até 4 botões: primeiro o próximo passo da trilha, depois o que mais faz sentido agora."""
        tem_extrato, n_duvidas, tem_cnpj = self._situacao(usuaria_id)
        botoes = []
        if not tem_extrato:
            botoes.append(textos.BOTAO_BANCO)
        if n_duvidas:
            botoes.append(textos.BOTAO_DUVIDAS)
        botoes.append(textos.BOTAO_CREDITO)
        botoes.append(textos.BOTAO_ANOTAR)
        if self.painel_url:
            botoes.append(textos.BOTAO_PAINEL)
        return botoes[:5]

    def _funcoes(self, usuaria_id: str) -> str:
        return textos.o_que_eu_faco(self._link(usuaria_id))

    def _link(self, usuaria_id: str) -> str | None:
        return f"{self.painel_url}/?id={usuaria_id}" if self.painel_url else None

    def _texto_proximo(self, usuaria_id: str) -> str:
        return textos.proximo_passo(*self._situacao(usuaria_id))

    def _conversa(self, usuaria_id: str, entrada: Entrada) -> Resposta:
        resposta = self._conversa_passo(usuaria_id, entrada)
        aberta = (usuaria_id in self.perguntando_valor or usuaria_id in self.confirmando_apagar
                  or usuaria_id in self.pendentes or usuaria_id in self.perguntando
                  or usuaria_id in self.corrigindo)
        if not resposta.botoes and not aberta and not resposta.espera_ela:
            resposta.botoes = self._proximos(usuaria_id)
        return resposta

    def _conversa_passo(self, usuaria_id: str, entrada: Entrada) -> Resposta:
        texto = _normalizar(entrada.texto)
        texto = textos.ROTULOS_ANTIGOS.get(texto, "").lower() or texto

        if usuaria_id in self.confirmando_apagar:
            self.confirmando_apagar.discard(usuaria_id)
            if texto == textos.BOTAO_APAGAR.lower():
                self.repo.apagar_usuaria(usuaria_id)
                self.pendentes.pop(usuaria_id, None)
                self.perguntando.pop(usuaria_id, None)
                self.avisar_das.discard(usuaria_id)
                self.perguntou_das.discard(usuaria_id)
                self.perguntando_valor.discard(usuaria_id)
                self.apresentando.pop(usuaria_id, None)
                self.perfil_inicial.pop(usuaria_id, None)
                self.corrigindo.pop(usuaria_id, None)
                self.nomes.pop(usuaria_id, None)
                return Resposta(textos.DADOS_APAGADOS, espera_ela=True)
            if texto == textos.BOTAO_CANCELAR.lower():
                return Resposta(textos.APAGAR_CANCELADO)
            # Mandou outra coisa: não apaga e segue a conversa normal.

        if texto == textos.COMANDO_APAGAR:
            self.confirmando_apagar.add(usuaria_id)
            return Resposta(textos.CONFIRMAR_APAGAR, [textos.BOTAO_APAGAR, textos.BOTAO_CANCELAR])

        pedido = CORRIGIR.fullmatch(texto)
        if pedido:
            return self._pedir_correcao(usuaria_id, pedido.group(1))
        if usuaria_id in self.corrigindo:
            resposta = self._correcao(usuaria_id, entrada, texto)
            if resposta:
                return resposta

        if usuaria_id in self.apresentando and not entrada.audio:
            resposta = self._apresentacao(usuaria_id, texto, entrada.texto)
            if resposta:
                return resposta

        # Botões: cada resumo e cada pergunta têm um ref. Botão antigo não age sobre o atual.
        if entrada.ref is not None:
            pergunta = self.perguntando.get(usuaria_id)
            if pergunta and pergunta.ref == entrada.ref:
                if texto == textos.BOTAO_PULAR.lower():
                    return self._responder_pergunta(usuaria_id, None)
                return self._responder_pergunta(usuaria_id, PALAVRAS_GAVETA.get(texto))
            atual = self.pendentes.get(usuaria_id)
            if atual is None or atual.ref != entrada.ref:
                if entrada.ref in self.refs_pergunta:
                    return Resposta(textos.PERGUNTA_ANTIGA)
                return Resposta(textos.RESUMO_ANTIGO)

        if not entrada.audio:
            numero_cnpj = cnpj.achar(texto)
            if numero_cnpj and self.consultar_cnpj:
                return self._cnpj(usuaria_id, numero_cnpj)
            if not texto or texto.rstrip("?! ") in textos.PALAVRAS_MENU:  # /start, "oi", "eai", "menu"
                return self._menu(usuaria_id)
            if texto == textos.BOTAO_AJUDA.lower() or texto.rstrip("?! ") in textos.PALAVRAS_AJUDA:
                return Resposta(self._funcoes(usuaria_id), self._proximos(usuaria_id) + [textos.BOTAO_POR_QUE])
            if texto == textos.BOTAO_POR_QUE.lower() or texto.rstrip("?! ") in textos.PALAVRAS_POR_QUE:
                return Resposta(textos.POR_QUE, textos.TEMAS_POR_QUE)
            if texto in TEMAS:
                return self._tema(usuaria_id, TEMAS[texto])
            if usuaria_id in self.perguntando_valor:
                resposta = self._valor_desejado(usuaria_id, texto)
                if resposta:
                    return resposta
            if texto == textos.BOTAO_BANCO.lower():
                return self._conectar_banco(usuaria_id)
            if texto == textos.BOTAO_JA_AUTORIZEI.lower() or texto in textos.PALAVRAS_JA_AUTORIZEI:
                return self._extrato_lido(usuaria_id)
            if texto == textos.BOTAO_PAINEL.lower():
                return Resposta(self._texto_link_painel(usuaria_id) or textos.PAINEL_INDISPONIVEL)
            if texto == textos.BOTAO_ANOTAR.lower():
                return Resposta(textos.como_anotar(self._ramo(usuaria_id)), espera_ela=True)
            if texto == textos.BOTAO_CREDITO.lower():
                return self._creditos(usuaria_id)
            if texto == textos.BOTAO_SEM_CNPJ.lower():
                return self._sem_cnpj(usuaria_id)
            resposta = self._aviso_das(usuaria_id, texto)
            if resposta:
                return resposta
            termo = termos.termo_perguntado(texto)
            if termo:
                explicacao = termos.explicar(termo, self.termos)
                if explicacao:
                    return Resposta(explicacao)
                if termos.parece_termo(termo):
                    return Resposta(textos.TERMO_DESCONHECIDO)
                # "o que é esse pix de 45?": não é termo, segue o fluxo normal.
            if texto in PALAVRAS_CERTO:
                return self._confirmar(usuaria_id)
            if texto in PALAVRAS_GAVETA and usuaria_id in self.pendentes:
                return self._confirmar(usuaria_id, gaveta=PALAVRAS_GAVETA[texto])
            if texto in PALAVRAS_CORRIGIR:
                self.pendentes.pop(usuaria_id, None)
                return Resposta(textos.PEDIR_CORRECAO, espera_ela=True)
            if texto in textos.PALAVRAS_DUVIDAS or texto in (textos.BOTAO_RESPONDER.lower(),
                                                              textos.BOTAO_DUVIDAS.lower()):
                return self._comecar_perguntas(usuaria_id)

        # Pergunta das gavetas aberta: vê se a mensagem é a resposta dela.
        if usuaria_id in self.perguntando and usuaria_id not in self.pendentes:
            resposta = self._tentar_resposta(usuaria_id, entrada, texto)
            if resposta:
                return resposta

        resposta = self._registrar(usuaria_id, entrada)

        # O lembrete vem junto: a mensagem nunca é descartada por citar "código".
        if MENCIONA_SENHA.search(texto):
            if resposta.texto == textos.nao_entendi(self._ramo(usuaria_id)):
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
            return Resposta(textos.nao_entendi(self._ramo(usuaria_id)))

        # Mensagem nova substitui o que estava pendente: é assim que ela corrige.
        # O ref novo invalida os botões do resumo anterior.
        pendente = Pendente(ref=uuid.uuid4().hex[:6], itens=extracao.itens)
        self.pendentes[usuaria_id] = pendente
        self.perguntando.pop(usuaria_id, None)  # contou algo novo: as perguntas ficam para depois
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
        texto = textos.ANOTADO_COM_DUVIDA if any(l["status"] == "pendente" for l in linhas) else textos.ANOTADO
        if any(l["tipo"] == "entrada" and l["escopo"] == "negocio" for l in linhas):
            texto += "\n" + self._progresso(usuaria_id)
        if self.painel_url:
            texto += "\n" + textos.JA_NO_PAINEL  # o botão do painel vem de _proximos
        return self._com_oferta(usuaria_id, Resposta(texto))

    def _progresso(self, usuaria_id: str) -> str:
        """Devolve para ela o que ela já fez: vendas anotadas desde segunda-feira."""
        hoje = self.hoje()
        segunda = (hoje - timedelta(days=hoje.weekday())).isoformat()
        vendas = self.repo.vendas_anotadas(usuaria_id, segunda)
        return textos.progresso_semana(len(vendas), sum(vendas))

    def _menu(self, usuaria_id: str) -> Resposta:
        situacao = self._situacao(usuaria_id)
        texto = textos.ola(textos.trilha(*situacao), textos.proximo_passo(*situacao), self._nome(usuaria_id))
        return Resposta(texto, self._proximos(usuaria_id) + [textos.BOTAO_POR_QUE, textos.BOTAO_AJUDA])

    def _tema(self, usuaria_id: str, botao: str) -> Resposta:
        """Um assunto do "Por que isso me ajuda?". Botões: o próximo passo e os outros assuntos."""
        texto = textos.TEXTO_TEMA[botao]
        if botao == textos.BOTAO_TEMA_PAINEL and self.painel_url:
            texto += "\n\n" + self._texto_link_painel(usuaria_id)
        outros = [t for t in textos.TEMAS_POR_QUE if t != botao]
        return Resposta(texto, self._proximos(usuaria_id)[:1] + outros)

    # --- Corrigir a gaveta de um lançamento (link "Está errado?" do painel) ---

    def _pedir_correcao(self, usuaria_id: str, lancamento_id: str) -> Resposta:
        lanc = self.repo.lancamento(usuaria_id, lancamento_id)  # só acha se for dela
        if not lanc:
            return Resposta(textos.CORRECAO_NAO_ACHEI)
        ref = uuid.uuid4().hex[:6]
        self.corrigindo[usuaria_id] = (ref, lanc)
        self.refs_pergunta.add(ref)
        texto = textos.pergunta_correcao(duvidas.descrever(lanc, com_descricao=True), lanc["escopo"])
        return Resposta(texto, [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_DEIXAR], ref)

    def _correcao(self, usuaria_id: str, entrada: Entrada, texto: str) -> Resposta | None:
        """Resposta à correção. None se ela mandou outra coisa: aí a correção é deixada de lado."""
        ref, lanc = self.corrigindo[usuaria_id]
        if entrada.ref is not None and entrada.ref != ref:
            return None  # botão de outra mensagem: segue o fluxo normal (que avisa se é antigo)
        if texto == textos.BOTAO_DEIXAR.lower():
            self.corrigindo.pop(usuaria_id)
            return Resposta(textos.CORRECAO_MANTIDA)
        self.corrigindo.pop(usuaria_id)
        if texto in BOTOES_DO_MENU:
            return None  # "📝 Anotar venda ou gasto" tem "venda", mas é o menu, não a resposta
        gaveta = PALAVRAS_GAVETA.get(texto) or (None if entrada.audio else duvidas.gaveta_do_texto(texto))
        if not gaveta:
            return None
        self.repo.corrigir_gaveta(usuaria_id, lanc["id"], gaveta)
        return Resposta(textos.corrigido(gaveta, lanc.get("origem", "")))

    # --- As perguntas depois do aceite: nome, o que vende, conta e CNPJ ---

    def _apresentacao(self, usuaria_id: str, texto: str, original: str | None) -> Resposta | None:
        """Resposta às perguntas do começo. None se ela mandou outra coisa: aí a apresentação acaba."""
        etapa = self.apresentando[usuaria_id]
        perfil = self.perfil_inicial.setdefault(usuaria_id, {})
        pulou = texto == textos.BOTAO_PULAR_PERGUNTA.lower()
        # Botão do menu, pedido de ajuda ou valor ("vendi 50"): ela foi direto ao que queria.
        pedido = texto.rstrip("?! ")
        if (texto in BOTOES_DO_MENU or pedido in textos.PALAVRAS_AJUDA or pedido in textos.PALAVRAS_POR_QUE
                or re.search(r"\d", texto)):
            self.apresentando.pop(usuaria_id)
            return None

        if etapa == "nome":
            nome = None if pulou else ler_nome(original)
            if not nome and not pulou:
                self.apresentando.pop(usuaria_id)  # "oi", "o que é DAS?": segue a conversa normal
                return None
            if nome:
                self.repo.atualizar_nome(usuaria_id, nome)
                self.nomes[usuaria_id] = nome
            self.apresentando[usuaria_id] = "ramo"
            return Resposta(textos.pergunta_ramo(nome), BOTOES_RAMO)

        if etapa == "ramo":
            ramo = None if pulou else ler_ramo(texto)
            if not ramo and not pulou:
                self.apresentando.pop(usuaria_id)
                return None
            self.apresentando[usuaria_id] = "conta"
            antes = ""
            if ramo:
                perfil["ramo"] = ramo
                if ramo != "outro":
                    antes = textos.RESPOSTA_RAMO + "\n\n"
            return Resposta(antes + textos.PERGUNTA_CONTA, BOTOES_CONTA)

        if etapa == "conta":
            conta = RESPOSTAS_CONTA.get(texto)
            if not conta and not pulou:
                self.apresentando.pop(usuaria_id)
                return None
            self.apresentando[usuaria_id] = "cnpj"
            antes = textos.RESPOSTA_CONTA[conta] + "\n\n" if conta else ""
            if conta:
                perfil["conta"] = conta
            return Resposta(antes + textos.PERGUNTA_TEM_CNPJ, BOTOES_TEM_CNPJ)

        tem_cnpj = RESPOSTAS_TEM_CNPJ.get(texto)
        if not tem_cnpj and not pulou:
            self.apresentando.pop(usuaria_id)
            return None
        self.apresentando.pop(usuaria_id)
        antes = ""
        if tem_cnpj:
            perfil["cnpj"] = tem_cnpj
            antes = textos.RESPOSTA_CNPJ[tem_cnpj] + "\n\n"
        passos = textos.trilha(*self._situacao(usuaria_id))
        # Só dois botões: o próximo passo (conectar o banco) e o "por que", que ajuda a decidir conectar.
        # Os outros voltam no resto da conversa e no menu do "oi".
        botoes = self._proximos(usuaria_id)[:1] + [textos.BOTAO_POR_QUE]
        if IMAGEM_BOAS_VINDAS.exists():
            # A legenda diz o mesmo que a imagem, para quem usa leitor de tela.
            legenda = antes + textos.boas_vindas_curta(self._nome(usuaria_id))
            return Resposta(legenda, botoes, imagem=IMAGEM_BOAS_VINDAS)
        boas_vindas = textos.boas_vindas(passos, self._funcoes(usuaria_id), self._nome(usuaria_id))
        return Resposta(antes + boas_vindas, botoes)

    # --- Créditos: o passo 3 ---

    def _creditos(self, usuaria_id: str) -> Resposta:
        """Sem CNPJ: explica por que pedir e oferece "Não tenho CNPJ". Com CNPJ: mostra o mapa e a parcela."""
        if not self.repo.situacao(usuaria_id)["cnpj"]:
            if self.perfil_inicial.get(usuaria_id, {}).get("cnpj") == "nao":
                return self._sem_cnpj(usuaria_id)  # ela já disse que não tem: não pergunta de novo
            return Resposta(textos.PEDIR_CNPJ, [textos.BOTAO_SEM_CNPJ])
        painel = self.api.painel(usuaria_id) if self.api else None
        if not painel or not painel.get("mapa"):
            return Resposta(textos.CREDITOS_SEM_API)
        partes = [textos.mapa_credito(painel["mapa"])]
        if any(p.get("elegivel") for p in painel["mapa"]) and painel.get("parcela") is None:
            self.perguntando_valor.add(usuaria_id)
            partes.append(textos.PERGUNTA_VALOR)
            return Resposta("\n\n".join(partes), [textos.BOTAO_AGORA_NAO])
        partes += self._partes_parcela(painel)
        return Resposta("\n\n".join(partes))

    def _sem_cnpj(self, usuaria_id: str) -> Resposta:
        painel = self.api.painel(usuaria_id) if self.api else None
        partes = [textos.SEM_CNPJ]
        if painel and painel.get("mapa"):
            partes.append(textos.mapa_credito(painel["mapa"]))
        partes.append(textos.CREDITO_SEM_PRESSA)
        return Resposta("\n\n".join(partes))

    # --- CNPJ e programa liberado (#5) ---

    def _cnpj(self, usuaria_id: str, numero: str) -> Resposta:
        try:
            consulta = self.consultar_cnpj(numero)
        except cnpj.CNPJInvalido:
            return Resposta(textos.CNPJ_DIGITO_ERRADO)
        except cnpj.CNPJNaoEncontrado:
            return Resposta(textos.CNPJ_NAO_ACHEI)
        except cnpj.ConsultaFalhou:
            return Resposta(textos.CNPJ_FALHOU)

        # O mapa de antes e o de depois dizem quais programas ficaram liberados agora.
        # Uma chamada antes e uma depois: o mapa e a parcela vêm da mesma resposta.
        painel_antes = self.api.painel(usuaria_id) if self.api else None
        antes = (painel_antes or {}).get("mapa")
        self.repo.atualizar_cnpj(usuaria_id, numero, consulta.mei_ativo)

        if consulta.situacao != "ATIVA":
            return Resposta(textos.CNPJ_NAO_ATIVO.format(situacao=consulta.situacao.lower() or "inativo"))
        if not consulta.mei:
            return Resposta(textos.CNPJ_NAO_MEI)

        painel = self.api.painel(usuaria_id) if self.api else None
        depois = (painel or {}).get("mapa")
        if depois is None:
            return self._oferecer_aviso_das(usuaria_id, Resposta(textos.MEI_ATIVA_SEM_MAPA))
        ja_eram = {p["programa_id"] for p in (antes or []) if p.get("elegivel")}
        liberados = [p for p in depois if p.get("elegivel") and p["programa_id"] not in ja_eram]
        if not liberados:
            return self._oferecer_aviso_das(usuaria_id, Resposta(textos.MEI_ATIVA))
        detalhes = programas()
        partes = [textos.programa_liberado(p, detalhes.get(p["programa_id"])) for p in liberados]
        if painel.get("parcela") is None:
            # A API só testa a parcela quando sabe quanto ela quer pedir (usuarias.valor_desejado).
            self.perguntando_valor.add(usuaria_id)
            partes.append(textos.PERGUNTA_VALOR)
            return Resposta("\n\n".join(partes), [textos.BOTAO_AGORA_NAO])
        partes += self._partes_parcela(painel)
        return self._oferecer_aviso_das(usuaria_id, Resposta("\n\n".join(partes)))

    def _partes_parcela(self, painel: dict) -> list[str]:
        """A parcela testada nos meses dela, a comparação com os juros que ela já pagou e o 'sem pressa'."""
        partes = []
        parcela = painel.get("parcela")
        if parcela:
            nome = next((p["nome"] for p in painel.get("mapa") or []
                         if p["programa_id"] == parcela.get("programa_id")), "crédito")
            # A explicação da API diz o prazo, que é sem os juros do banco e quais meses ficam apertados.
            if parcela.get("explicacao"):
                texto_parcela = f"Testei o {nome} no seu caixa: {parcela['explicacao']}"
            else:
                texto_parcela = textos.parcela_no_caixa(parcela, nome)
            if texto_parcela:
                partes.append(texto_parcela)
            if parcela.get("comparacao"):
                partes.append(parcela["comparacao"])
        partes.append(textos.CREDITO_SEM_PRESSA)
        return partes

    def _valor_desejado(self, usuaria_id: str, texto: str) -> Resposta | None:
        """Resposta a 'quanto você pensa em pedir?'. None se a mensagem é outra coisa."""
        if texto == textos.BOTAO_AGORA_NAO.lower():
            self.perguntando_valor.discard(usuaria_id)
            return self._oferecer_aviso_das(usuaria_id, Resposta(textos.VALOR_DEPOIS))
        valor = ler_valor(texto)
        if valor is None:
            self.perguntando_valor.discard(usuaria_id)  # mudou de assunto: segue a conversa normal
            return None
        self.perguntando_valor.discard(usuaria_id)
        self.repo.atualizar_valor_desejado(usuaria_id, valor)
        painel = self.api.painel(usuaria_id) if self.api else None
        if not painel or not painel.get("parcela"):
            return self._oferecer_aviso_das(usuaria_id, Resposta(textos.VALOR_SEM_API))
        return self._oferecer_aviso_das(usuaria_id, Resposta("\n\n".join(self._partes_parcela(painel))))

    # --- Open Finance e painel ---

    def _conectar_banco(self, usuaria_id: str) -> Resposta:
        if not self.api:
            return Resposta(textos.BANCO_SEM_API)
        return Resposta(textos.conectar_banco(self.api.link_autorizar(usuaria_id)), [textos.BOTAO_JA_AUTORIZEI])

    def _extrato_lido(self, usuaria_id: str) -> Resposta:
        """Depois que ela autoriza na tela do banco, a API já importou: lê o resumo em GET /painel."""
        painel = self.api.painel(usuaria_id) if self.api else None
        if painel is None:
            return Resposta(textos.BANCO_SEM_API)
        resumo = painel.get("resumo") or {}
        if not resumo.get("faturamento_12m"):
            return Resposta(textos.BANCO_AINDA_NAO, [textos.BOTAO_JA_AUTORIZEI])
        texto = "Passo 1 feito! ✅\n" + textos.extrato_lido(resumo)
        link = self._texto_link_painel(usuaria_id)
        if link:
            texto += "\n\n" + link
        return Resposta(texto + "\n\n" + self._texto_proximo(usuaria_id))

    def _texto_link_painel(self, usuaria_id: str) -> str | None:
        if not self.painel_url:
            return None
        return textos.link_painel(f"{self.painel_url}/?id={usuaria_id}")

    # --- Aviso do DAS (#26): opcional, só para quem pedir ---

    def _oferecer_aviso_das(self, usuaria_id: str, resposta: Resposta) -> Resposta:
        """MEI ativa: pergunta uma vez se ela quer o aviso. Ela escolhe; nada é ligado sozinho."""
        if usuaria_id in self.perguntou_das or usuaria_id in self.avisar_das:
            return resposta
        self.perguntou_das.add(usuaria_id)
        resposta.texto += "\n\n" + textos.PERGUNTA_AVISO_DAS
        resposta.botoes = [textos.BOTAO_AVISO_SIM, textos.BOTAO_AVISO_NAO]
        return resposta

    def _aviso_das(self, usuaria_id: str, texto: str) -> Resposta | None:
        """Botões e comandos do aviso. None se a mensagem não é sobre o aviso."""
        if texto == textos.BOTAO_AVISO_SIM.lower():
            self.avisar_das.add(usuaria_id)
            return Resposta(textos.AVISO_DAS_LIGADO)
        if texto == textos.BOTAO_AVISO_NAO.lower():
            self.avisar_das.discard(usuaria_id)
            return Resposta(textos.AVISO_DAS_RECUSADO)
        if texto == textos.COMANDO_PARAR_AVISO_DAS:
            self.avisar_das.discard(usuaria_id)
            return Resposta(textos.AVISO_DAS_PARADO)
        if texto == textos.COMANDO_AVISO_DAS:
            # Na demo, este comando faz o papel do envio agendado antes do dia 20.
            if usuaria_id not in self.avisar_das:
                self.perguntou_das.add(usuaria_id)
                return Resposta(textos.PERGUNTA_AVISO_DAS, [textos.BOTAO_AVISO_SIM, textos.BOTAO_AVISO_NAO])
            return Resposta(textos.aviso_das(self.hoje()), [textos.BOTAO_DAS_CURTO])
        if texto == textos.BOTAO_DAS_CURTO.lower() or texto in textos.PALAVRAS_DAS_CURTO:
            return Resposta(textos.DAS_CURTO)
        return None

    # --- Duas gavetas (#4) ---

    def _com_oferta(self, usuaria_id: str, resposta: Resposta) -> Resposta:
        """Se há Pix para separar, avisa no fim da resposta. O botão vem de _proximos."""
        if usuaria_id in self.perguntando or resposta.botoes:
            return resposta
        n = len(self.repo.listar_duvidas(usuaria_id))
        if n:
            resposta.texto += "\n\n" + textos.oferta_duvidas(n)
        return resposta

    def _comecar_perguntas(self, usuaria_id: str) -> Resposta:
        self.pulados[usuaria_id] = set()
        duvidas = self.repo.listar_duvidas(usuaria_id)
        if not duvidas:
            return Resposta(textos.SEM_DUVIDAS)
        return self._perguntar(usuaria_id, duvidas[0], 1, len(duvidas))

    def _perguntar(self, usuaria_id: str, lanc: dict, numero: int, total: int) -> Resposta:
        p = Pergunta(ref=uuid.uuid4().hex[:6], lancamento=lanc, numero=numero, total=total)
        self.perguntando[usuaria_id] = p
        self.refs_pergunta.add(p.ref)
        return Resposta(
            duvidas.texto_pergunta(lanc, numero, total),
            [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_PULAR],
            p.ref,
        )

    def _tentar_resposta(self, usuaria_id: str, entrada: Entrada, texto: str) -> Resposta | None:
        """Devolve a próxima pergunta se a mensagem respondeu; None se é outra coisa (ex.: venda nova)."""
        if not entrada.audio:
            if texto == textos.BOTAO_PULAR.lower():
                return self._responder_pergunta(usuaria_id, None)
            gaveta = duvidas.gaveta_do_texto(texto)
            if gaveta:
                return self._responder_pergunta(usuaria_id, gaveta)
            if re.search(r"\d", texto):
                return None  # tem valor: é um lançamento novo
        if self.classificador is None:
            return None if entrada.audio else Resposta(textos.NAO_ENTENDI_GAVETA)

        pergunta = self.perguntando[usuaria_id]
        enunciado = duvidas.texto_pergunta(pergunta.lancamento, pergunta.numero, pergunta.total)
        try:
            gaveta = self.classificador(entrada.texto, entrada.audio, enunciado)
        except IAOcupada:
            return Resposta(textos.IA_OCUPADA)
        if gaveta:
            return self._responder_pergunta(usuaria_id, gaveta)
        if entrada.audio:
            return None  # áudio que não é resposta: pode ser uma venda ou gasto novo
        return Resposta(textos.NAO_ENTENDI_GAVETA, [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_PULAR],
                        pergunta.ref)

    def _responder_pergunta(self, usuaria_id: str, gaveta: str | None) -> Resposta:
        """gaveta 'negocio'/'casa' grava a resposta; None pula a pergunta."""
        pergunta = self.perguntando.pop(usuaria_id)
        lanc_id = pergunta.lancamento["id"]
        pulados = self.pulados.setdefault(usuaria_id, set())
        if gaveta:
            self.repo.resolver_duvida(lanc_id, gaveta)
            prefixo = textos.anotado_gaveta(gaveta)
        else:
            pulados.add(lanc_id)
            prefixo = ""

        restantes = [d for d in self.repo.listar_duvidas(usuaria_id) if d["id"] not in pulados]
        if not restantes:
            if pulados:
                return Resposta(f"{prefixo}\n\n{textos.DUVIDAS_PULADAS}".strip())
            fim = f"{textos.duvidas_fim(self._nome(usuaria_id))}\n\n{self._texto_proximo(usuaria_id)}"
            return Resposta(f"{prefixo}\n\n{fim}".strip())
        numero = pergunta.numero + 1
        proxima = self._perguntar(usuaria_id, restantes[0], numero, max(pergunta.total, numero))
        if prefixo:
            proxima.texto = f"{prefixo}\n\n{proxima.texto}"
        return proxima
