"""Gera o extrato FICTÍCIO da Joana no formato da API do Pluggy.

Tudo aqui é inventado: nomes, CPFs mascarados, CNPJs (com dígito verificador
propositalmente inválido) e valores. Nada vem de extrato real.

O arquivo gerado imita as respostas reais do Pluggy:
- item (conexão criada pelo Pluggy Connect)  -> GET /items/{id}
- contas                                     -> GET /accounts?itemId=...
- transações por conta                       -> GET /transactions?accountId=...
Formato de referência: https://docs.pluggy.ai (Transactions, Accounts, Items).

Uso (de dentro de api/):
    python -m open_finance.gerar_mock
"""

from __future__ import annotations

import sys
import json
import random
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SEMENTE = 2026
ARQUIVO = Path(__file__).parent / "dados" / "joana_pluggy.json"

# 12 meses fechados: dez/2025 a nov/2026
MESES = [(2025, 12)] + [(2026, m) for m in range(1, 12)]

# Sazonalidade de quem vende bolo de pote e doces (Natal e Dia das Mães fortes)
SAZONAL = {12: 1.4, 1: 0.8, 2: 0.85, 3: 0.95, 4: 1.05, 5: 1.35,
           6: 1.0, 7: 0.9, 8: 1.0, 9: 1.0, 10: 1.05, 11: 1.1}

TITULAR = "JOANA FERREIRA DA SILVA"  # fictícia
SALDO_INICIAL = 1100.00

PRIMEIROS = ["Ana", "Bruna", "Carla", "Daniela", "Elaine", "Fabiana", "Gabriela", "Helena",
             "Isabela", "Juliana", "Karina", "Larissa", "Marcia", "Natalia", "Patricia",
             "Renata", "Simone", "Tatiane", "Vanessa", "Rosana", "Claudio", "Marcos",
             "Rafael", "Thiago", "Edson", "Luana", "Priscila", "Sueli", "Joelma", "Cristiane"]
SOBRENOMES = ["Almeida", "Barbosa", "Cardoso", "Dias", "Esteves", "Freitas", "Gomes", "Lopes",
              "Machado", "Nogueira", "Oliveira", "Pereira", "Queiroz", "Rocha", "Santos",
              "Teixeira", "Vieira", "Moura", "Pinheiro", "Ribeiro"]
# Clientes pessoa jurídica (fictícios) que encomendam toda semana
EMPRESAS_CLIENTES = ["CAFE DO CERRADO LTDA", "LANCHONETE PONTO CERTO ME",
                     "SALAO BELEZA PURA ME", "ESCRITORIO CONTABIL ALVORADA LTDA"]


class Gerador:
    def __init__(self) -> None:
        self.rng = random.Random(SEMENTE)
        self.conta_corrente = self._uuid()
        self.conta_cartao = self._uuid()
        self.item_id = self._uuid()
        self.txs: list[dict] = []

    # ---------- utilidades ----------
    def _uuid(self) -> str:
        return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    def cpf_mascarado(self) -> dict:
        meio = "".join(str(self.rng.randint(0, 9)) for _ in range(6))
        return {"type": "CPF", "value": f"***.{meio[:3]}.{meio[3:]}-**"}

    def cnpj_ficticio(self) -> dict:
        """CNPJ com dígito verificador errado de propósito: não existe na Receita."""
        base = [self.rng.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]

        def dv(nums: list[int], pesos: list[int]) -> int:
            r = sum(n * p for n, p in zip(nums, pesos)) % 11
            return 0 if r < 2 else 11 - r

        d1 = dv(base, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
        d2 = dv(base + [d1], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
        d1_errado = (d1 + 1) % 10
        s = "".join(map(str, base)) + f"{d1_errado}{d2}"
        return {"type": "CNPJ", "value": f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"}

    def quando(self, ano: int, mes: int, dia: int | None = None) -> datetime:
        """Data/hora em UTC, entre 8h e 21h no horário de Brasília."""
        if dia is None:
            ultimo = (date(ano + (mes == 12), mes % 12 + 1, 1) - timedelta(days=1)).day
            dia = self.rng.randint(1, ultimo)
        hora_local = self.rng.randint(8, 20)
        return datetime(ano, mes, dia, hora_local + 3, self.rng.randint(0, 59),
                        self.rng.randint(0, 59), tzinfo=timezone.utc)

    def pessoa(self, nome: str, doc: dict) -> dict:
        return {
            "name": nome,
            "documentNumber": doc,
            "accountNumber": str(self.rng.randint(10000, 999999)),
            "branchNumber": str(self.rng.randint(1, 9999)).zfill(4),
            "routingNumber": str(self.rng.choice([1, 33, 104, 237, 260, 290, 323, 341, 380])).zfill(3),
            "routingNumberISPB": None,
        }

    def eu(self) -> dict:
        return {"name": TITULAR, "documentNumber": {"type": "CPF", "value": "***.000.000-**"},
                "accountNumber": "123456", "branchNumber": "0001", "routingNumber": "260",
                "routingNumberISPB": None}

    def tx(self, *, conta: str, quando: datetime, valor: float, tipo: str, descricao: str,
           categoria: str | None, operacao: str | None, pagamento: dict | None = None,
           comerciante: dict | None = None, cartao: dict | None = None) -> None:
        valor = round(valor, 2)
        self.txs.append({
            "id": self._uuid(),
            "accountId": conta,
            "date": quando.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "description": descricao,
            "descriptionRaw": descricao,
            "currencyCode": "BRL",
            # No Pluggy, saída aparece com valor negativo; o campo "type" diz DEBIT/CREDIT
            "amount": -valor if tipo == "DEBIT" else valor,
            "amountInAccountCurrency": None,
            "balance": None,
            "category": categoria,
            "categoryId": None,
            "providerCode": None,
            "status": "POSTED",
            "type": tipo,
            "operationType": operacao,
            "paymentData": pagamento,
            "creditCardMetadata": cartao,
            "merchant": comerciante,
            "createdAt": quando.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "updatedAt": quando.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        })

    def pix_recebido(self, quando, valor, nome, doc, categoria="Transfer - PIX"):
        self.tx(conta=self.conta_corrente, quando=quando, valor=valor, tipo="CREDIT",
                descricao=f"PIX RECEBIDO - {nome}", categoria=categoria, operacao="PIX",
                pagamento={"payer": self.pessoa(nome, doc), "receiver": self.eu(),
                           "paymentMethod": "PIX", "referenceNumber": None, "reason": None,
                           "receiverReferenceId": None})

    def pix_enviado(self, quando, valor, nome, doc, categoria="Transfer - PIX", comerciante=None):
        self.tx(conta=self.conta_corrente, quando=quando, valor=valor, tipo="DEBIT",
                descricao=f"PIX ENVIADO - {nome}", categoria=categoria, operacao="PIX",
                pagamento={"payer": self.eu(), "receiver": self.pessoa(nome, doc),
                           "paymentMethod": "PIX", "referenceNumber": None, "reason": None,
                           "receiverReferenceId": None},
                comerciante=comerciante)

    def compra_cartao(self, quando, valor, loja: dict, categoria):
        self.tx(conta=self.conta_cartao, quando=quando, valor=valor, tipo="DEBIT",
                descricao=loja["name"], categoria=categoria, operacao=None,
                comerciante=loja,
                cartao={"installmentNumber": 1, "totalInstallments": 1,
                        "totalAmount": round(valor, 2), "payeeMCC": None,
                        "purchaseDate": quando.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                        "cardNumber": "4821"})

    def loja(self, nome: str, razao: str, cnae: str, categoria: str) -> dict:
        return {"name": nome, "businessName": razao, "cnpj": self.cnpj_ficticio()["value"],
                "cnae": cnae, "category": categoria}

    # ---------- o extrato ----------
    def gerar(self) -> dict:
        rng = self.rng

        # ~50 clientes: 26 fiéis (compram quase todo mês) + 4 empresas + 20 ocasionais
        nomes = set()
        while len(nomes) < 46:
            nomes.add(f"{rng.choice(PRIMEIROS)} {rng.choice(SOBRENOMES)}".upper())
        nomes = sorted(nomes)
        rng.shuffle(nomes)
        fieis = [{"nome": n, "doc": self.cpf_mascarado(), "freq": rng.uniform(0.35, 1.3),
                  "ticket": rng.choice([15, 20, 20, 25, 30, 35, 40]),
                  "de": rng.choice([0, 0, 0, 0, 2, 4]), "ate": rng.choice([11, 11, 11, 11, 8, 9])}
                 for n in nomes[:26]]
        empresas = [{"nome": n, "doc": self.cnpj_ficticio(), "freq": rng.uniform(0.8, 1.8),
                     "ticket": rng.choice([50, 60, 80]), "de": 0, "ate": 11}
                    for n in EMPRESAS_CLIENTES]
        ocasionais = [{"nome": n, "doc": self.cpf_mascarado(),
                       "meses": rng.sample(range(12), rng.choice([1, 1, 1, 2]))}
                      for n in nomes[26:]]
        # duas ocasionais são amigas: também recebem Pix da Joana (fica ambíguo)
        amigas = ocasionais[:2]

        mae = {"nome": "LUCIA FERREIRA DA SILVA", "doc": self.cpf_mascarado()}
        irmao = {"nome": "PAULO FERREIRA DA SILVA", "doc": self.cpf_mascarado()}
        ajudante = {"nome": "MARLENE COSTA NUNES", "doc": self.cpf_mascarado()}
        dono_casa = {"nome": "GERALDO MENDES ARAUJO", "doc": self.cpf_mascarado()}

        atacado = self.loja("ATACADAO DO CERRADO", "ATACADAO DO CERRADO COMERCIO DE ALIMENTOS LTDA",
                            "4639-7/01", "Groceries")
        embalagens = self.loja("EMBALAGENS BRASILIA", "EMBALAGENS BRASILIA COMERCIO ATACADISTA LTDA",
                               "4686-9/02", "Shopping")
        mercado = self.loja("MERCADINHO DA QUADRA", "MERCADINHO DA QUADRA LTDA ME",
                            "4712-1/00", "Groceries")
        farmacia = self.loja("DROGARIA VIDA", "DROGARIA VIDA LTDA", "4771-7/01", "Pharmacy")
        roupas = self.loja("LOJA MODA CERTA", "MODA CERTA VESTUARIO LTDA", "4781-4/00", "Shopping")
        celular = self.loja("OPERADORA FALA MAIS", "FALA MAIS TELECOMUNICACOES SA",
                            "6120-5/01", "Mobile")

        fatura_anterior = 0.0
        for i, (ano, mes) in enumerate(MESES):
            k = SAZONAL[mes]

            # --- vendas (Pix recebido) ---
            for c in fieis + empresas:
                if not (c["de"] <= i <= c["ate"]):
                    continue
                n = int(c["freq"] * k + rng.random())
                for _ in range(n):
                    valor = c["ticket"] * rng.choice([1, 1, 1, 1, 2]) + rng.choice([0, 0, 5, 10])
                    self.pix_recebido(self.quando(ano, mes), valor, c["nome"], c["doc"])
            for c in ocasionais:
                if i in c["meses"]:
                    valor = rng.choice([25, 40, 45, 60, 80, 120, 150])  # encomendas de festa
                    self.pix_recebido(self.quando(ano, mes), valor, c["nome"], c["doc"])

            # --- insumos (negócio) ---
            for _ in range(rng.randint(2, 3)):
                q = self.quando(ano, mes)
                valor = rng.uniform(55, 110) * k
                if rng.random() < 0.5:
                    self.compra_cartao(q, valor, atacado, "Groceries")
                else:
                    self.pix_enviado(q, valor, atacado["businessName"],
                                     {"type": "CNPJ", "value": atacado["cnpj"]},
                                     categoria="Groceries", comerciante=atacado)
            if i % 2 == 0:  # embalagens a cada 2 meses
                self.pix_enviado(self.quando(ano, mes), rng.uniform(70, 130) * k,
                                 embalagens["businessName"],
                                 {"type": "CNPJ", "value": embalagens["cnpj"]},
                                 categoria="Shopping", comerciante=embalagens)

            # --- DAS do MEI, pago todo mês antes do dia 20 (valor fictício) ---
            self.tx(conta=self.conta_corrente, quando=self.quando(ano, mes, rng.randint(8, 19)),
                    valor=81.90, tipo="DEBIT", descricao="PAGTO DAS - SIMPLES NACIONAL MEI",
                    categoria="Taxes", operacao="CONVENIO_ARRECADACAO")

            # --- casa ---
            self.tx(conta=self.conta_corrente, quando=self.quando(ano, mes, rng.randint(5, 12)),
                    valor=rng.uniform(105, 165), tipo="DEBIT", descricao="PAGTO CONTA ENERGIA ELETRICA",
                    categoria="Electricity", operacao="CONVENIO_ARRECADACAO")
            self.tx(conta=self.conta_corrente, quando=self.quando(ano, mes, rng.randint(5, 12)),
                    valor=rng.uniform(55, 85), tipo="DEBIT", descricao="PAGTO CONTA AGUA E ESGOTO",
                    categoria="Water", operacao="CONVENIO_ARRECADACAO")
            self.tx(conta=self.conta_corrente, quando=self.quando(ano, mes, 10),
                    valor=99.90, tipo="DEBIT", descricao="PAGTO BOLETO INTERNET FIBRA",
                    categoria="Internet", operacao="BOLETO")
            self.compra_cartao(self.quando(ano, mes, 3), 49.90, celular, "Mobile")
            self.pix_enviado(self.quando(ano, mes, rng.randint(1, 5)), 650.0, dono_casa["nome"],
                             dono_casa["doc"], categoria="Rent")
            for _ in range(rng.randint(0, 2)):
                self.compra_cartao(self.quando(ano, mes), rng.uniform(18, 70), farmacia, "Pharmacy")
            if mes in (12, 5, 9):
                self.compra_cartao(self.quando(ano, mes), rng.uniform(80, 180), roupas, "Shopping")
            if i in (1, 3, 6, 8, 10):  # mercadinho: pode ser ingrediente ou casa -> dúvida
                self.compra_cartao(self.quando(ano, mes), rng.uniform(35, 90), mercado, "Groceries")

            # --- família ---
            if i in (1, 2, 5, 8):  # mãe ajuda nos meses fracos
                self.pix_recebido(self.quando(ano, mes), rng.choice([150, 200, 250, 300]),
                                  mae["nome"], mae["doc"], categoria="Third party transfers")
            if i in (0, 4, 7, 10):
                self.pix_enviado(self.quando(ano, mes), rng.choice([50, 80, 100]),
                                 irmao["nome"], irmao["doc"], categoria="Third party transfers")

            # --- Pix para pessoas (ajudante na alta temporada, amigas) -> dúvida ---
            if mes in (12, 5):
                self.pix_enviado(self.quando(ano, mes), 120.0, ajudante["nome"], ajudante["doc"])
            if i in (3, 8):
                a = amigas[i % 2]
                self.pix_enviado(self.quando(ano, mes), rng.choice([30, 45, 50]), a["nome"], a["doc"])

            # --- uma cobrança de juros do cartão (pagou só parte da fatura em junho) ---
            if (ano, mes) == (2026, 7):
                self.tx(conta=self.conta_cartao, quando=self.quando(ano, mes, 8), valor=47.38,
                        tipo="DEBIT", descricao="ENCARGOS ROTATIVO - JUROS", categoria="Interests charged",
                        operacao=None)

            # --- pagamento da fatura do cartão (movimento entre contas dela; o importador ignora) ---
            if fatura_anterior:
                pago = fatura_anterior * (0.7 if (ano, mes) == (2026, 6) else 1.0)
                self.tx(conta=self.conta_corrente, quando=self.quando(ano, mes, 10), valor=pago,
                        tipo="DEBIT", descricao="PAGAMENTO FATURA CARTAO",
                        categoria="Credit card payment", operacao="BOLETO")
                if (ano, mes) == (2026, 6):
                    fatura_anterior = fatura_anterior * 0.3
                else:
                    fatura_anterior = 0.0
            fatura_anterior += sum(-t["amount"] for t in self.txs
                                   if t["accountId"] == self.conta_cartao
                                   and t["date"].startswith(f"{ano}-{mes:02d}"))

        self._saldos()
        return self._montar()

    def _saldos(self) -> None:
        saldo = SALDO_INICIAL
        for t in sorted(self.txs, key=lambda t: t["date"]):
            if t["accountId"] == self.conta_corrente:
                saldo = round(saldo + t["amount"], 2)
                t["balance"] = saldo
        self.saldo_final = saldo

    def _montar(self) -> dict:
        # A API do Pluggy devolve do mais recente para o mais antigo
        txs = sorted(self.txs, key=lambda t: t["date"], reverse=True)
        agora = "2026-12-05T12:00:00.000Z"
        corrente = [t for t in txs if t["accountId"] == self.conta_corrente]
        cartao = [t for t in txs if t["accountId"] == self.conta_cartao]
        return {
            "_aviso": "DADOS FICTÍCIOS para demonstração. Formato das respostas da API do Pluggy "
                      "(docs.pluggy.ai). Gerado por open_finance/gerar_mock.py.",
            "item": {
                "id": self.item_id,
                "connector": {"id": 2, "name": "Banco Fictício (sandbox)", "type": "PERSONAL_BANK",
                              "country": "BR", "isOpenFinance": True},
                "status": "UPDATED",
                "executionStatus": "SUCCESS",
                "consentExpiresAt": "2027-12-05T12:00:00.000Z",
                "products": ["ACCOUNTS", "TRANSACTIONS"],
                "createdAt": agora,
                "updatedAt": agora,
                "lastUpdatedAt": agora,
            },
            "accounts": {
                "total": 2, "totalPages": 1, "page": 1,
                "results": [
                    {"id": self.conta_corrente, "itemId": self.item_id, "type": "BANK",
                     "subtype": "CHECKING_ACCOUNT", "name": "Conta corrente", "number": "0001/123456-7",
                     "owner": TITULAR, "taxNumber": "***.000.000-**", "currencyCode": "BRL",
                     "balance": self.saldo_final, "bankData": {"transferNumber": "0001/123456-7"}},
                    {"id": self.conta_cartao, "itemId": self.item_id, "type": "CREDIT",
                     "subtype": "CREDIT_CARD", "name": "Cartão de crédito", "number": "4821",
                     "owner": TITULAR, "taxNumber": "***.000.000-**", "currencyCode": "BRL",
                     "balance": round(sum(-t["amount"] for t in cartao if t["date"] >= "2026-11"), 2),
                     "creditData": {"level": "GOLD", "brand": "MASTERCARD", "creditLimit": 1500.0}},
                ],
            },
            "transactions": {
                self.conta_corrente: corrente,
                self.conta_cartao: cartao,
            },
        }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # emoji e acento no terminal do Windows
    dados = Gerador().gerar()
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    ARQUIVO.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    n = sum(len(v) for v in dados["transactions"].values())
    print(f"{n} transações fictícias gravadas em {ARQUIVO}")


if __name__ == "__main__":
    main()
