"""Transforma uma transação do Pluggy num lançamento do CONTRATO.md.

Regras simples e explicáveis. Quando não dá para ter certeza, escopo = "duvida"
e o bot pergunta para ela ("Pix de R$ 45 do cliente_12: venda ou casa?").

Privacidade: nenhum nome, CPF ou CNPJ sai daqui. A contraparte vira um apelido
(cliente_12, fornecedor_3) e a descrição é montada por nós, nunca copiada do banco.
"""

from __future__ import annotations

import unicodedata
from datetime import datetime, timedelta, timezone

FUSO_BRASILIA = timezone(timedelta(hours=-3))

# Movimentos entre contas dela mesma: não são entrada nem saída de verdade
CATEGORIAS_IGNORADAS = {"Credit card payment", "Same person transfer", "Same person transfer - PIX"}

# Contas da casa (categoria do Pluggy -> categoria nossa, descrição curta)
CASA = {
    "Electricity": ("contas", "Conta de luz"),
    "Water": ("contas", "Conta de água"),
    "Gas": ("contas", "Gás"),
    "Internet": ("contas", "Internet"),
    "Mobile": ("contas", "Celular"),
    "Telecommunications": ("contas", "Telefone"),
    "Rent": ("contas", "Aluguel"),
    "Housing": ("contas", "Moradia"),
    "Pharmacy": ("saude", "Farmácia"),
    "Healthcare": ("saude", "Saúde"),
}

PAGAMENTO = {
    "PIX": "pix",
    "BOLETO": "boleto",
    "CONVENIO_ARRECADACAO": "boleto",
    "CARTAO": "cartao",
}

# CNAE de comércio atacadista (46xx) = fornecedor de insumos
# CNAE de mercadinho/supermercado (4711, 4712) = pode ser ingrediente ou compra da casa
CNAE_ATACADO = "46"
CNAE_MERCADO = ("4711", "4712")
CNAE_ROUPA = ("4781",)


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def sobrenomes(nome: str) -> set[str]:
    partes = [p for p in _sem_acento(nome).split() if len(p) > 2]  # tira "da", "de", "dos"...
    return set(partes[1:])


def data_local(iso: str) -> str:
    """O Pluggy manda UTC; o dia que vale é o de Brasília."""
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return dt.astimezone(FUSO_BRASILIA).date().isoformat()


class Pseudonimos:
    """Dá apelidos estáveis: a mesma pessoa vira sempre o mesmo cliente_N."""

    def __init__(self) -> None:
        self._mapa: dict[tuple[str, str], str] = {}
        self._contador: dict[str, int] = {}

    def apelido(self, prefixo: str, chave: str) -> str:
        k = (prefixo, chave)
        if k not in self._mapa:
            self._contador[prefixo] = self._contador.get(prefixo, 0) + 1
            self._mapa[k] = f"{prefixo}_{self._contador[prefixo]}"
        return self._mapa[k]


def chave_contraparte(tx: dict) -> tuple[str | None, bool]:
    """Devolve (chave estável da outra ponta do Pix, é_empresa)."""
    pd = tx.get("paymentData") or {}
    outro = pd.get("payer") if tx["type"] == "CREDIT" else pd.get("receiver")
    if not outro:
        return None, False
    doc = (outro.get("documentNumber") or {})
    chave = f"{doc.get('value', '')}|{_sem_acento(outro.get('name') or '')}"
    return chave, doc.get("type") == "CNPJ"


def nome_contraparte(tx: dict) -> str:
    pd = tx.get("paymentData") or {}
    outro = pd.get("payer") if tx["type"] == "CREDIT" else pd.get("receiver")
    return (outro or {}).get("name") or ""


def classificar(tx: dict, conta: dict, ctx: dict, apelidos: Pseudonimos) -> dict | None:
    """Devolve o lançamento (sem usuaria_id) ou None se a transação deve ser ignorada.

    ctx: {"sobrenomes_titular": set, "bidirecionais": set de chaves que receberam E enviaram Pix}
    """
    if tx.get("status") != "POSTED" or tx.get("category") in CATEGORIAS_IGNORADAS:
        return None

    tipo = "entrada" if tx["type"] == "CREDIT" else "saida"
    valor = round(abs(float(tx["amount"])), 2)
    categoria_pluggy = tx.get("category") or ""
    descricao_banco = _sem_acento(tx.get("description") or "")
    comerciante = tx.get("merchant") or {}
    cnae = (comerciante.get("cnae") or "").replace("-", "").replace("/", "")
    operacao = tx.get("operationType")

    if conta.get("type") == "CREDIT":
        pagamento = "cartao"
    else:
        pagamento = PAGAMENTO.get(operacao or "", "pix")

    lanc = {
        "data": data_local(tx["date"]),
        "tipo": tipo,
        "valor": valor,
        "escopo": "duvida",
        "categoria": "outros",
        "pagamento": pagamento,
        "contraparte": None,
        "descricao": "Pix recebido" if tipo == "entrada" else "Pagamento",
        "origem": "open_finance",
    }

    def fecha(escopo: str, categoria: str, descricao: str, contraparte: str | None = None) -> dict:
        lanc.update(escopo=escopo, categoria=categoria, descricao=descricao, contraparte=contraparte)
        lanc["status"] = "pendente" if escopo == "duvida" else "confirmado"
        return lanc

    # Texto do banco só vale para guia/boleto/cartão: num Pix o texto traz o nome da
    # pessoa (ex.: "MARIA DAS DORES" não é DAS).
    texto = "" if operacao == "PIX" else descricao_banco

    # 1. DAS do MEI
    if "das" in texto.split() or "simples nacional" in texto:
        return fecha("negocio", "das", "DAS do MEI")

    # 2. Juros (cartão, cheque especial): dívida cara, a categoria juros alimenta a comparação
    if categoria_pluggy in ("Interests charged", "Interest") or "juros" in texto \
            or (operacao or "").startswith("ENCARGOS"):
        # Ela compra insumos e coisas da casa no mesmo cartão: só ela sabe de quem foram os juros.
        return fecha("duvida", "juros", "Juros do cartão" if pagamento == "cartao" else "Juros")

    # 3. Fornecedor atacadista
    if tipo == "saida" and cnae.startswith(CNAE_ATACADO):
        chave = comerciante.get("cnpj") or comerciante.get("businessName") or ""
        return fecha("negocio", "insumos", "Compra de insumos", apelidos.apelido("fornecedor", chave))

    # 4. Contas da casa
    if categoria_pluggy in CASA:
        cat, desc = CASA[categoria_pluggy]
        return fecha("casa", cat, desc)
    if tipo == "saida" and cnae.startswith(CNAE_ROUPA):
        return fecha("casa", "compras", "Roupas")

    # 5. Mercadinho: ingrediente ou compra da casa? Pergunta.
    if tipo == "saida" and cnae.startswith(CNAE_MERCADO):
        return fecha("duvida", "mercado", "Compra no mercado")

    # 6. Pix com pessoa ou empresa
    chave, empresa = chave_contraparte(tx)
    if chave and operacao == "PIX":
        nome = nome_contraparte(tx)
        if not empresa and sobrenomes(nome) & ctx["sobrenomes_titular"]:
            desc = "Pix da família" if tipo == "entrada" else "Pix para a família"
            return fecha("casa", "familia", desc, apelidos.apelido("familia", chave))
        if tipo == "entrada":
            apelido = apelidos.apelido("cliente", chave)
            if chave in ctx["bidirecionais"]:
                # ela também manda Pix para essa pessoa: pode ser amiga, não venda
                return fecha("duvida", "outros", "Pix recebido", apelido)
            return fecha("negocio", "vendas", "Venda no Pix", apelido)
        if chave in ctx["bidirecionais"]:
            return fecha("duvida", "outros", "Pix enviado", apelidos.apelido("cliente", chave))
        prefixo = "fornecedor" if empresa else "pessoa"
        return fecha("duvida", "outros", "Pix enviado", apelidos.apelido(prefixo, chave))

    # 7. O resto: pergunta
    return fecha("duvida", "outros", lanc["descricao"])
