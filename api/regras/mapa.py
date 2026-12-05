"""Mapa do Crédito Delas e parcela que cabe (issue #8).

Funções puras: recebem o perfil da usuária, os programas (programas.json), o bloco
"resumo"/"meses" de calcular_resumo e os lançamentos. Devolvem os blocos "mapa" e
"parcela" de GET /painel/{usuaria_id}.

Regra de ouro: nunca inventar taxa. A taxa mostrada é a do programas.json, que só
tem o que a fonte oficial diz; se não diz, "taxa definida pelo banco, peça o CET".
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .resumo import limite_mei, mes_de, reais

PASTA_API = Path(__file__).resolve().parents[1]
ARQUIVO_PROGRAMAS = PASTA_API / "programas.json"            # tabela oficial da Gabi
ARQUIVO_EXEMPLO = PASTA_API / "programas_exemplo.json"      # 2 programas, até a tabela chegar

TAXA_SEM_FONTE = "taxa definida pelo banco, peça o CET"

# A simulação divide o valor desejado em PRAZO_SIMULADO parcelas, SEM juros, porque não
# temos a taxa (cada banco define a sua). Isso é dito para ela em "explicacao".
PRAZO_SIMULADO = 18


def carregar_programas() -> list[dict]:
    arquivo = ARQUIVO_PROGRAMAS if ARQUIVO_PROGRAMAS.exists() else ARQUIVO_EXEMPLO
    return json.loads(arquivo.read_text(encoding="utf-8"))


# ---------- quem pode pedir ----------

def o_que_falta(programa: dict, perfil: dict, projecao_ano: float, hoje: date) -> list[str]:
    """Lista curta do que falta para ela poder pedir. Vazia = pode pedir."""
    falta = []
    if programa.get("exige_mei") and not perfil.get("mei_ativo"):
        falta.append("virar MEI" if not perfil.get("cnpj") else "deixar o MEI ativo")
    if programa.get("exige_mei") and perfil.get("mei_ativo") and projecao_ano > limite_mei(hoje.year):
        falta.append("faturar dentro do limite do MEI")
    if programa.get("exige_cadunico") and not perfil.get("cadunico"):
        falta.append("estar no CadÚnico")
    valor_max, desejado = programa.get("valor_max"), perfil.get("valor_desejado")
    if valor_max is not None and desejado and float(desejado) > float(valor_max):
        falta.append(f"pedir até {reais(float(valor_max), centavos=False)}")
    ate = programa.get("inscricao_ate")
    if ate and date.fromisoformat(ate) < hoje:
        falta.append("esperar abrir nova inscrição")
    return falta


def calcular_mapa(programas: list[dict], perfil: dict, projecao_ano: float, hoje: date) -> list[dict]:
    mapa = []
    for p in programas:
        falta = o_que_falta(p, perfil, projecao_ano, hoje)
        mapa.append({
            "programa_id": p["id"],
            "nome": p["nome"],
            "elegivel": not falta,
            "falta": falta,
            "fonte_url": p.get("fonte_url"),
            "taxa_texto": p.get("taxa_texto") or TAXA_SEM_FONTE,
        })
    # quem ela pode pedir aparece primeiro; dentro de cada grupo, a ordem do programas.json
    return sorted(mapa, key=lambda m: not m["elegivel"])


# ---------- parcela que cabe ----------

def juros_pagos(lancamentos: list[dict], meses: list[str]) -> float:
    """Juros de cartão / cheque especial na janela, com qualquer status (vêm do extrato)."""
    return round(sum(float(l["valor"]) for l in lancamentos
                     if l.get("categoria") == "juros" and l["tipo"] == "saida"
                     and mes_de(l["data"]) in meses), 2)


def calcular_parcela(programa: dict | None, perfil: dict, meses_tab: list[dict],
                     lancamentos: list[dict]) -> dict | None:
    """Testa a parcela nos 12 meses dela: cabe no mês se parcela <= sobra do negócio."""
    desejado = perfil.get("valor_desejado")
    if programa is None or not desejado or not meses_tab:
        return None

    parcela = round(float(desejado) / PRAZO_SIMULADO, 2)
    por_mes = [{"mes": m["mes"], "sobra": m["sobra"], "cabe": parcela <= m["sobra"]} for m in meses_tab]
    cabe = sum(1 for m in por_mes if m["cabe"])
    total = len(por_mes)
    taxa = programa.get("taxa_texto") or TAXA_SEM_FONTE

    valor = float(desejado)
    explicacao = (f"{reais(valor, centavos=not valor.is_integer())} em {PRAZO_SIMULADO} vezes dá "
                  f"{reais(parcela)} por mês, sem os juros do banco. ")
    if cabe == 0:
        explicacao += (f"Essa parcela não cabe na sobra do seu negócio em nenhum dos {total} meses. "
                       "Tente um valor menor ou um prazo maior.")
    else:
        explicacao += f"Essa parcela cabe na sobra do seu negócio em {cabe} de {total} meses."
    if 0 < cabe < total:
        apertados = [_nome_mes(m["mes"]) for m in por_mes if not m["cabe"]]
        if len(apertados) == 1:
            explicacao += f" No mês mais fraco ({apertados[0]}) não cabe."
        else:
            explicacao += f" Nos meses mais fracos ({_lista(apertados)}) não cabe."

    pagos = juros_pagos(lancamentos, [m["mes"] for m in meses_tab])
    if pagos:
        comparacao = (f"Nos últimos 12 meses você pagou {reais(pagos)} de juros do cartão ou do "
                      f"cheque especial. Esses juros costumam ser dos mais caros. "
                      f"No {programa['nome']}: {taxa}. Compare antes de assinar.")
    else:
        comparacao = f"No {programa['nome']}: {taxa}. Compare antes de assinar."

    return {
        "programa_id": programa["id"],
        "valor_parcela": parcela,
        "meses_que_cabe": cabe,
        "meses_total": total,
        "por_mes": por_mes,
        "prazo_meses": PRAZO_SIMULADO,
        "juros_pagos_12m": pagos,
        "explicacao": explicacao,
        "comparacao": comparacao,
    }


MESES_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
            "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _lista(itens: list[str]) -> str:
    """['janeiro', 'fevereiro', 'março'] -> 'janeiro, fevereiro e março'"""
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


def _nome_mes(mes: str) -> str:
    return MESES_PT[int(mes[5:7]) - 1]


# ---------- tudo junto ----------

def calcular_mapa_e_parcela(perfil: dict, resumo_e_meses: dict, lancamentos: list[dict],
                            hoje: date | None = None, programas: list[dict] | None = None) -> dict:
    """Devolve {"mapa": [...], "parcela": {...} | None}. A parcela é a do primeiro
    programa que ela pode pedir."""
    hoje = hoje or date.today()
    programas = programas if programas is not None else carregar_programas()
    mapa = calcular_mapa(programas, perfil, resumo_e_meses["resumo"]["projecao_ano"], hoje)
    primeiro = next((m for m in mapa if m["elegivel"]), None)
    programa = next((p for p in programas if primeiro and p["id"] == primeiro["programa_id"]), None)
    return {"mapa": mapa,
            "parcela": calcular_parcela(programa, perfil, resumo_e_meses["meses"], lancamentos)}
