"""Transcreve áudio e extrai lançamentos em JSON com o Gemini.

A IA pode errar: tudo o que ela devolve passa por validar_itens() antes de
virar lançamento, e a usuária sempre confirma antes de gravar.
"""

import json
import logging
from dataclasses import dataclass
from datetime import date

import httpx

log = logging.getLogger(__name__)

TIPOS = {"entrada", "saida"}
ESCOPOS = {"negocio", "casa", "duvida"}
PAGAMENTOS = {"pix", "dinheiro", "cartao", "boleto"}
CATEGORIAS = {
    "vendas", "insumos", "das", "juros", "aluguel", "contas",
    "transporte", "mercado", "familia", "outros",
}

PROMPT = """Você ajuda uma mulher que tem um pequeno negócio a anotar o caixa.
Ela manda uma frase (texto ou áudio) contando o que vendeu, recebeu, comprou ou pagou.
Hoje é {hoje}.

Devolva JSON com:
- "transcricao": o que ela disse, palavra por palavra (se for texto, repita o texto).
- "itens": um item para cada valor em dinheiro citado. Pode haver vários numa frase.

Cada item:
- "tipo": "entrada" (dinheiro que chegou para ela) ou "saida" (dinheiro que ela pagou).
- "valor": número em reais, positivo. "80 conto" = 80. "1 mil e 200" = 1200.
  Centavos: "15 e 50" = 15.5 e "75 e 90" = 75.9 (é UM valor só, não dois).
  Se ela diz preço unitário e quantidade ("3 bolos a 20"), o valor é o total (60).
- "escopo": "negocio" (vendas, insumos, coisas do negócio), "casa" (gastos pessoais e da família)
  ou "duvida" (se não dá para saber).
- "categoria": uma de {categorias}.
  "das" é o boleto mensal do MEI. "juros" inclui juros de cartão, cheque especial e empréstimo.
- "pagamento": "pix", "dinheiro", "cartao", "boleto", ou "nao_disse".
- "data": "AAAA-MM-DD". Use hoje, a não ser que ela diga outro dia ("ontem", "sexta").
- "descricao": curta, até 6 palavras, ex.: "3 bolos de pote". Nunca coloque nome de pessoa.

Se não houver nenhum valor em dinheiro, devolva "itens": [].
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "transcricao": {"type": "string"},
        "itens": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": sorted(TIPOS)},
                    "valor": {"type": "number"},
                    "escopo": {"type": "string", "enum": sorted(ESCOPOS)},
                    "categoria": {"type": "string", "enum": sorted(CATEGORIAS)},
                    "pagamento": {"type": "string", "enum": sorted(PAGAMENTOS) + ["nao_disse"]},
                    "data": {"type": "string"},
                    "descricao": {"type": "string"},
                },
                "required": ["tipo", "valor", "escopo", "categoria", "pagamento", "data", "descricao"],
            },
        },
    },
    "required": ["transcricao", "itens"],
}


PROMPT_GAVETA = """Uma mulher que tem um pequeno negócio está respondendo a esta pergunta:
"{pergunta}"

Diga se a resposta dela é "negocio" (venda, cliente, coisa do trabalho) ou "casa"
(família, gasto pessoal, coisa da casa).
Responda "nao_sei" se ela não respondeu a pergunta, se ficou em dúvida,
ou se ela está contando outra venda ou gasto com valor em dinheiro.
"""

SCHEMA_GAVETA = {
    "type": "object",
    "properties": {
        "transcricao": {"type": "string"},
        "gaveta": {"type": "string", "enum": ["negocio", "casa", "nao_sei"]},
    },
    "required": ["transcricao", "gaveta"],
}


@dataclass
class Extracao:
    transcricao: str
    itens: list[dict]  # já validados, prontos para virar lançamento


def mime_do_audio(nome_arquivo: str) -> str:
    ext = nome_arquivo.rsplit(".", 1)[-1].lower()
    return {
        "ogg": "audio/ogg", "oga": "audio/ogg", "opus": "audio/ogg",
        "mp3": "audio/mp3", "wav": "audio/wav", "m4a": "audio/aac",
        "aac": "audio/aac", "flac": "audio/flac",
    }.get(ext, "audio/ogg")


def validar_itens(bruto: list, hoje: date) -> list[dict]:
    """Descarta o que não faz sentido e corrige o que dá para corrigir."""
    itens = []
    for it in bruto if isinstance(bruto, list) else []:
        if not isinstance(it, dict):
            continue
        tipo = it.get("tipo")
        try:
            valor = round(float(it.get("valor")), 2)
        except (TypeError, ValueError):
            continue
        if tipo not in TIPOS or valor <= 0:
            continue

        try:
            data = date.fromisoformat(str(it.get("data")))
        except ValueError:
            data = hoje
        if data > hoje or (hoje - data).days > 365:
            data = hoje

        escopo = it.get("escopo") if it.get("escopo") in ESCOPOS else "duvida"
        categoria = it.get("categoria") if it.get("categoria") in CATEGORIAS else "outros"
        pagamento = it.get("pagamento") if it.get("pagamento") in PAGAMENTOS else None
        descricao = str(it.get("descricao") or "").strip()[:80]

        itens.append({
            "data": data.isoformat(),
            "tipo": tipo,
            "valor": valor,
            "escopo": escopo,
            "categoria": categoria,
            "pagamento": pagamento,
            "descricao": descricao,
        })
    return itens


class IAOcupada(Exception):
    """Todos os modelos deram cota estourada (429) ou servidor ocupado (503)."""


class ExtratorGemini:
    def __init__(self, chave: str, modelos: list[str]):
        from google import genai
        from google.genai import types

        # Uma tentativa por modelo, com prazo curto: se falhar, passa para o reserva
        # em vez de deixar a usuária esperando o SDK tentar de novo por minutos.
        self.client = genai.Client(
            api_key=chave,
            http_options=types.HttpOptions(timeout=30_000, retry_options=types.HttpRetryOptions(attempts=1)),
        )
        self.modelos = [m for m in modelos if m]
        self.ultimo_modelo = None

    def extrair_bruto(self, texto: str | None, audio: bytes | None, hoje: date,
                      mime: str = "audio/ogg") -> dict:
        """Chama a IA e devolve o JSON cru. Separado para os scripts de teste."""
        instrucao = PROMPT.format(hoje=hoje.isoformat(), categorias=", ".join(sorted(CATEGORIAS)))
        return self._chamar(instrucao, SCHEMA, texto, audio, mime)

    def gaveta(self, texto: str | None, audio: bytes | None, pergunta: str) -> str | None:
        """Resposta dela à pergunta das duas gavetas: 'negocio', 'casa' ou None (não deu para saber)."""
        bruto = self._chamar(PROMPT_GAVETA.format(pergunta=pergunta), SCHEMA_GAVETA, texto, audio)
        g = bruto.get("gaveta")
        return g if g in ("negocio", "casa") else None

    def _chamar(self, instrucao: str, schema: dict, texto: str | None, audio: bytes | None,
                mime: str = "audio/ogg") -> dict:
        """Uma chamada com JSON fixo; cota estourada ou servidor ocupado passa para o modelo reserva."""
        from google.genai import errors, types

        partes = []
        if audio:
            partes.append(types.Part.from_bytes(data=audio, mime_type=mime))
        if texto:
            partes.append(texto)
        config = types.GenerateContentConfig(
            system_instruction=instrucao,
            response_mime_type="application/json",
            response_json_schema=schema,
            temperature=0,
        )

        for modelo in self.modelos:
            try:
                r = self.client.models.generate_content(model=modelo, contents=partes, config=config)
                self.ultimo_modelo = modelo
                return json.loads(r.text)
            except errors.APIError as e:
                if e.code not in (429, 500, 503, 504):
                    raise
                log.warning("Modelo %s indisponível (%s), tentando o próximo", modelo, e.code)
            except httpx.TimeoutException:
                log.warning("Modelo %s demorou demais, tentando o próximo", modelo)
        raise IAOcupada()

    def __call__(self, texto: str | None, audio: bytes | None, hoje: date) -> Extracao:
        bruto = self.extrair_bruto(texto, audio, hoje)
        return Extracao(
            transcricao=str(bruto.get("transcricao") or texto or ""),
            itens=validar_itens(bruto.get("itens"), hoje),
        )


def criar_extrator():
    import config

    if not config.GEMINI_API_KEY:
        print("Aviso: sem GEMINI_API_KEY no .env. O registro por texto e áudio fica desligado.")
        return None
    return ExtratorGemini(config.GEMINI_API_KEY, [config.GEMINI_MODEL, config.GEMINI_MODEL_RESERVA])
