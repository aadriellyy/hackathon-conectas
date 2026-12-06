"""Duas gavetas por exceção (#4): o bot só pergunta o que ficou em dúvida.

Aqui ficam o texto da pergunta e a leitura da resposta escrita.
A resposta por áudio passa pela IA (ia.ExtratorGemini.gaveta).
"""

import re

from textos import reais

_PAGAMENTO = {"pix": "Pix", "dinheiro": "Dinheiro", "cartao": "Compra no cartão", "boleto": "Boleto"}

_NEGOCIO = {"venda", "vendas", "vendi", "negócio", "negocio", "trabalho", "cliente", "clienta",
            "encomenda", "loja", "insumo", "insumos", "material", "fornecedor", "freguesa", "freguês"}
_CASA = {"casa", "pessoal", "família", "familia", "mãe", "mae", "pai", "filho", "filha",
         "marido", "irmã", "irma", "irmão", "irmao", "particular"}
# "não foi venda" não é "venda": com negação, quem decide é a IA (ou ela toca no botão).
_NEGACAO = {"não", "nao", "nem", "nunca"}


def descrever(lanc: dict, com_descricao: bool = False) -> str:
    """'Pix de R$ 45,00 recebido do cliente_47 em 21/11.' Com descrição: 'Boleto de R$ 98,00 pago (Conta de luz) em 10/11.'"""
    meio = _PAGAMENTO.get(lanc.get("pagamento"), "Lançamento")
    linha = f"{meio} de {reais(float(lanc['valor']))}"
    quem = lanc.get("contraparte")
    if lanc["tipo"] == "entrada":
        linha += f" recebido do {quem}" if quem else " recebido"
    else:
        linha += f" enviado para {quem}" if quem else " pago"
    if com_descricao and not quem and lanc.get("descricao"):
        linha += f" ({lanc['descricao']})"
    _, mes, dia = lanc["data"].split("-")
    return f"{linha} em {dia}/{mes}."


def texto_pergunta(lanc: dict, numero: int, total: int) -> str:
    """'Pix de R$ 45,00 recebido do cliente_47 em 21/11. Foi venda ou coisa da casa?'"""
    pergunta = "Foi venda ou coisa da casa?" if lanc["tipo"] == "entrada" else "Foi gasto do negócio ou da casa?"
    cabecalho = f"Pergunta {numero} de {total}:\n" if total > 1 else ""
    return f"{cabecalho}{descrever(lanc)}\n{pergunta}"


def gaveta_do_texto(texto: str) -> str | None:
    """Resposta curta escrita: 'foi venda' -> negocio; 'da casa' -> casa; ambíguo ou com "não" -> None.

    Texto com número é um lançamento novo ('vendi 60 no pix'), não uma resposta.
    """
    if re.search(r"\d", texto):
        return None
    palavras = set(re.findall(r"\w+", texto.lower()))
    if len(palavras) > 6 or palavras & _NEGACAO:
        return None
    neg, casa = bool(palavras & _NEGOCIO), bool(palavras & _CASA)
    if neg and not casa:
        return "negocio"
    if casa and not neg:
        return "casa"
    return None
