"""Monta a resposta de GET /painel/{usuaria_id} (CONTRATO.md, seção 4).

montar_painel() não acessa o banco: recebe a usuária e os lançamentos. Assim o
endpoint (que lê do Supabase) e o gerador do painel_exemplo.json usam o mesmo cálculo.

Gerar o exemplo para o painel (de dentro de api/):
    python -m painel
"""

from __future__ import annotations

import json
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from regras.mapa import calcular_mapa_e_parcela
from regras.resumo import calcular_resumo, janela

FUSO_BRASILIA = timezone(timedelta(hours=-3))
ARQUIVO_EXEMPLO = Path(__file__).resolve().parents[1] / "painel" / "painel_exemplo.json"

CAMPOS_LANCAMENTO = ("id", "usuaria_id", "data", "tipo", "valor", "escopo", "categoria",
                     "pagamento", "contraparte", "descricao", "origem", "status")


def hoje_brasilia() -> date:
    """O servidor pode estar em UTC: o dia que vale é o de Brasília."""
    return datetime.now(FUSO_BRASILIA).date()


def montar_painel(usuaria: dict, lancamentos: list[dict], hoje: date | None = None,
                  programas: list[dict] | None = None) -> dict:
    hoje = hoje or hoje_brasilia()
    lancs = [{**l, "valor": float(l["valor"])} for l in lancamentos]  # numeric do Postgres
    resumo = calcular_resumo(lancs, hoje)
    mapa_parcela = calcular_mapa_e_parcela(usuaria, resumo, lancs, hoje, programas)

    # lista: do começo da janela até hoje, do mais recente para o mais antigo
    desde = janela(hoje)[0] + "-01"
    lista = sorted((l for l in lancs if desde <= l["data"] <= hoje.isoformat()),
                   key=lambda l: (l["data"], l.get("id") or ""), reverse=True)

    return {
        "usuaria": {"nome": usuaria.get("nome"), "mei_ativo": bool(usuaria.get("mei_ativo")),
                    "cadunico": bool(usuaria.get("cadunico"))},
        "resumo": resumo["resumo"],
        "meses": resumo["meses"],
        "parcela": mapa_parcela["parcela"],
        "mapa": mapa_parcela["mapa"],
        "lancamentos": [{c: l.get(c) for c in CAMPOS_LANCAMENTO} for l in lista],
    }


# ---------- painel_exemplo.json ----------

USUARIA_EXEMPLO_ID = "00000000-0000-4000-8000-000000000001"  # fictício, o mesmo do exemplo da Tarsila
DATA_EXEMPLO = date(2026, 12, 5)


def lancamentos_exemplo() -> list[dict]:
    """Extrato fictício da Joana (Open Finance simulado) + o áudio da feira da demo."""
    from open_finance.importador import montar_lancamentos
    from open_finance.pluggy_mock import PluggyMock

    cliente = PluggyMock()
    lancs = montar_lancamentos(cliente, cliente.criar_item()["id"])
    lancs.append({"data": "2026-12-04", "tipo": "entrada", "valor": 80.0, "escopo": "negocio",
                  "categoria": "vendas", "pagamento": "dinheiro", "contraparte": None,
                  "descricao": "vendi 80 em dinheiro na feira", "origem": "audio",
                  "status": "confirmado"})
    # ids estáveis: o arquivo só muda quando os dados mudam
    for i, l in enumerate(lancs):
        l["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"caixa-no-zap/joana/{i}"))
        l["usuaria_id"] = USUARIA_EXEMPLO_ID
    return lancs


def gerar_exemplo() -> dict:
    # A Joana do exemplo já passou pelo passo 4 do roteiro (o bot confirmou o MEI).
    joana = {"nome": "Joana", "mei_ativo": True, "cadunico": False, "cnpj": "00000000000000",
             "valor_desejado": 5000}
    return montar_painel(joana, lancamentos_exemplo(), DATA_EXEMPLO)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    dados = gerar_exemplo()
    ARQUIVO_EXEMPLO.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    r, p = dados["resumo"], dados["parcela"]
    print(f"Gravado {ARQUIVO_EXEMPLO}")
    print(f"Faturamento R$ {r['faturamento_12m']:.2f}, {r['clientes_distintos']} clientes, nota {r['nota']}, "
          f"{p['programa_id']} cabe em {p['meses_que_cabe']} de {p['meses_total']} meses, "
          f"{len(dados['lancamentos'])} lançamentos.")


if __name__ == "__main__":
    main()
