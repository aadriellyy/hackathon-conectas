"""Lista um mês do extrato fictício, transação por transação, para conferir à mão.

Uso (de dentro de api/):
    python -m regras.conferir 2026-01

Mostra a descrição original do banco (JSON do Pluggy), o valor e a gaveta em que
o importador colocou. No fim, os totais que o resumo deve mostrar para o mês.
"""

from __future__ import annotations

import sys
from datetime import date

from open_finance.classificar import data_local
from open_finance.importador import baixar_transacoes, montar_lancamentos
from open_finance.pluggy_mock import PluggyMock
from .resumo import calcular_resumo


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        print("Uso: python -m regras.conferir AAAA-MM")
        return
    mes = sys.argv[1]
    cliente = PluggyMock()
    item = cliente.criar_item()["id"]

    # mesma ordem do importador: dá para casar a transação crua com o lançamento
    pares = baixar_transacoes(cliente, item)
    lancs = montar_lancamentos(cliente, item)
    ignoradas = [tx for tx, _ in pares if tx.get("category") == "Credit card payment"]
    crus = [tx for tx, _ in pares if tx not in ignoradas]
    assert len(crus) == len(lancs)

    print(f"{'data':10}  {'valor':>9}  {'gaveta':22}  descrição no banco")
    for tx, l in zip(crus, lancs):
        if l["data"][:7] != mes:
            continue
        sinal = "+" if l["tipo"] == "entrada" else "-"
        gaveta = f"{l['escopo']}/{l['categoria']}"
        print(f"{l['data']}  {sinal}{l['valor']:>8.2f}  {gaveta:22}  {tx['description']}")
    for tx in ignoradas:
        if data_local(tx["date"])[:7] == mes:
            print(f"{data_local(tx['date'])}  {tx['amount']:>9.2f}  {'(ignorada)':22}  {tx['description']}")

    ano, m = map(int, mes.split("-"))
    hoje = date(ano + (m == 12), m % 12 + 1, 1)  # para o mês pedido ser o último da janela
    linha = calcular_resumo(lancs, hoje)["meses"][-1]
    print()
    print(f"Entrou no negócio:  R$ {linha['negocio_entrada']:.2f}")
    print(f"Saiu do negócio:    R$ {linha['negocio_saida']:.2f}")
    print(f"Gasto da casa:      R$ {linha['casa']:.2f}")
    print(f"Sobra do negócio:   R$ {linha['sobra']:.2f}")


if __name__ == "__main__":
    main()
