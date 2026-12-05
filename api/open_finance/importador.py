"""Importa o extrato do Open Finance (simulado) para a tabela lancamentos.

Uso (de dentro de api/):
    python -m open_finance.importador              # pede a autorização e grava no Supabase
    python -m open_finance.importador --sim        # autoriza sem perguntar
    python -m open_finance.importador --sem-banco  # não grava; só mostra o resumo

Rodar de novo é seguro: apaga os lançamentos open_finance da usuária e grava de novo.
"""

from __future__ import annotations

import sys
import argparse
from collections import Counter

from .classificar import Pseudonimos, chave_contraparte, classificar, sobrenomes
from .pluggy_mock import PluggyMock

CHAT_ID_DEMO = "demo-joana"
LOTE = 500


def baixar_transacoes(cliente, item_id: str) -> list[tuple[dict, dict]]:
    """Todas as transações de todas as contas do item, com paginação (igual à API real)."""
    pares = []
    for conta in cliente.listar_contas(item_id)["results"]:
        pagina = 1
        while True:
            resp = cliente.listar_transacoes(conta["id"], page=pagina)
            pares += [(tx, conta) for tx in resp["results"]]
            if pagina >= resp["totalPages"]:
                break
            pagina += 1
    pares.sort(key=lambda p: p[0]["date"])  # mais antigo primeiro: apelidos seguem a ordem do tempo
    return pares


def montar_lancamentos(cliente, item_id: str) -> list[dict]:
    pares = baixar_transacoes(cliente, item_id)

    titular = next((c.get("owner") for _, c in pares if c.get("owner")), "")
    recebeu_de, enviou_para = set(), set()
    for tx, _ in pares:
        if tx.get("operationType") == "PIX":
            chave, _ = chave_contraparte(tx)
            (recebeu_de if tx["type"] == "CREDIT" else enviou_para).add(chave)
    ctx = {"sobrenomes_titular": sobrenomes(titular), "bidirecionais": recebeu_de & enviou_para}

    apelidos = Pseudonimos()
    lancs = [classificar(tx, conta, ctx, apelidos) for tx, conta in pares]
    return [l for l in lancs if l is not None]


def garantir_usuaria(db, chat_id: str, nome: str) -> str:
    achou = db.table("usuarias").select("id").eq("chat_id", chat_id).limit(1).execute()
    if achou.data:
        return achou.data[0]["id"]
    nova = db.table("usuarias").insert({
        "chat_id": chat_id, "nome": nome, "cnpj": "", "mei_ativo": False,  # o bot confirma na BrasilAPI
       
        "cadunico": False, "valor_desejado": 5000,
    }).execute()
    return nova.data[0]["id"]


def gravar(db, usuaria_id: str, lancs: list[dict]) -> None:
    db.table("lancamentos").delete().eq("usuaria_id", usuaria_id).eq("origem", "open_finance").execute()
    linhas = [{**l, "usuaria_id": usuaria_id} for l in lancs]
    for i in range(0, len(linhas), LOTE):
        db.table("lancamentos").insert(linhas[i:i + LOTE]).execute()


def resumo(lancs: list[dict]) -> dict:
    meses = sorted({l["data"][:7] for l in lancs})
    vendas = [l for l in lancs if l["categoria"] == "vendas"]
    por_cliente = Counter(l["contraparte"] for l in vendas)
    return {
        "meses": len(meses),
        "de": meses[0] if meses else None,
        "ate": meses[-1] if meses else None,
        "lancamentos": len(lancs),
        "faturamento_pix": round(sum(l["valor"] for l in vendas), 2),
        "clientes_distintos": len(por_cliente),
        "clientes_recorrentes": sum(1 for n in por_cliente.values() if n >= 2),
        "duvidas": sum(1 for l in lancs if l["escopo"] == "duvida"),
        "por_escopo": dict(Counter(l["escopo"] for l in lancs)),
        "por_categoria": dict(Counter(l["categoria"] for l in lancs)),
    }


def conectar_open_finance(usuaria_id: str, db, cliente=None) -> dict:
    """Para o bot/API chamarem depois que ela autorizar. Devolve o resumo."""
    cliente = cliente or PluggyMock()
    item = cliente.criar_item()
    lancs = montar_lancamentos(cliente, item["id"])
    gravar(db, usuaria_id, lancs)
    return resumo(lancs)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # emoji e acento no terminal do Windows
    from .autorizacao import autorizar_no_terminal

    p = argparse.ArgumentParser(description="Importa o Open Finance simulado da Joana.")
    p.add_argument("--chat-id", default=CHAT_ID_DEMO, help="chat_id da usuária (cria se não existir)")
    p.add_argument("--usuaria-id", help="usa esta usuária em vez de procurar pelo chat_id")
    p.add_argument("--nome", default="Joana")
    p.add_argument("--sim", action="store_true", help="autoriza sem perguntar")
    p.add_argument("--sem-banco", action="store_true", help="não grava no Supabase")
    args = p.parse_args()

    if not autorizar_no_terminal(perguntar=not args.sim):
        print("Autorização cancelada. Nada foi importado.")
        return

    cliente = PluggyMock()
    item = cliente.criar_item()
    lancs = montar_lancamentos(cliente, item["id"])
    r = resumo(lancs)

    if not args.sem_banco:
        from db import supabase

        db = supabase()
        usuaria_id = args.usuaria_id or garantir_usuaria(db, args.chat_id, args.nome)
        gravar(db, usuaria_id, lancs)
        print(f"Gravado no Supabase para a usuária {usuaria_id}.")

    print(f"{r['meses']} meses ({r['de']} a {r['ate']}), {r['lancamentos']} lançamentos.")
    print(f"Vendas no Pix: R$ {r['faturamento_pix']:.2f} de {r['clientes_distintos']} clientes "
          f"({r['clientes_recorrentes']} compraram mais de uma vez).")
    print(f"Para o bot perguntar (dúvida): {r['duvidas']}.")
    print(f"Por escopo: {r['por_escopo']}")
    print(f"Por categoria: {r['por_categoria']}")


if __name__ == "__main__":
    main()
