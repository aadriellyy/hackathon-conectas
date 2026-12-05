"""Resumo, DAS em dia, alerta do limite do MEI e Nota de Constância (issue #7).

Funções puras: recebem a lista de lançamentos (formato do CONTRATO.md) e a data
de hoje, e devolvem os blocos "resumo" e "meses" de GET /painel/{usuaria_id}.
Não dependem do Supabase: dá para testar com o JSON fictício.

Regras gerais:
- Só conta lançamento com status "confirmado" (dúvida e áudio sem 👍 ficam de fora).
- Faturamento, clientes e % da casa: últimos 12 meses ATÉ HOJE (janela móvel). Assim uma
  venda declarada hoje já sobe o faturamento. Em 05/12/2026: de 06/12/2025 a 05/12/2026.
- Tabela de meses, DAS e nota: 12 meses FECHADOS antes do mês de hoje (dez/2025 a nov/2026),
  porque comparam meses inteiros.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from statistics import mean

# Limite anual do MEI por ano-calendário. Conferido em 2026-12-05.
# 2026: R$ 81 mil (Teto do MEI, gov.br/memp)
# 2027: R$ 110 mil e 2028 em diante: R$ 140 mil (LC 238/2026, sancionada em 21/10/2026)
# Fontes: https://www.gov.br/memp/pt-br/prospera-mei/teto-do-mei
#         https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/noticias/2026/10/lula-sanciona-lei-que-amplia-beneficios-para-meis-e-envia-ao-congresso-pec-sobre-tarifa-zero-no-transporte-coletivo
LIMITE_MEI = {2026: 81_000.0, 2027: 110_000.0, 2028: 140_000.0}
# Quem abriu o MEI no meio do ano tem limite proporcional (R$ 6.750 por mês em 2026).
# Não tratamos isso aqui porque não sabemos a data de abertura.

DIA_VENCIMENTO_DAS = 20  # o DAS vence no dia 20 do mês seguinte ao da competência


def reais(valor: float, centavos: bool = True) -> str:
    """1187.92 -> 'R$ 1.187,92' (ou 'R$ 1.188' sem centavos); 47.38 -> 'R$ 47,38'."""
    s = f"{valor:,.2f}" if centavos else f"{valor:,.0f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def limite_mei(ano: int) -> float:
    if ano >= 2028:
        return LIMITE_MEI[2028]
    return LIMITE_MEI.get(ano, LIMITE_MEI[2026])


# ---------- janela de meses ----------

def mes_de(d: str) -> str:
    return d[:7]


def um_ano_antes(hoje: date) -> date:
    try:
        return hoje.replace(year=hoje.year - 1)
    except ValueError:  # 29 de fevereiro
        return hoje.replace(year=hoje.year - 1, day=28)


def janela(hoje: date, n: int = 12) -> list[str]:
    """Os n meses fechados antes do mês de hoje, do mais antigo ao mais recente."""
    meses = []
    ano, mes = hoje.year, hoje.month
    for _ in range(n):
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
        meses.append(f"{ano}-{mes:02d}")
    return meses[::-1]


def semanas_da_janela(meses: list[str]) -> set[tuple[int, int]]:
    ini = date.fromisoformat(meses[0] + "-01")
    ano, mes = map(int, meses[-1].split("-"))
    fim = date(ano + (mes == 12), mes % 12 + 1, 1) - timedelta(days=1)
    semanas, d = set(), ini
    while d <= fim:
        semanas.add(d.isocalendar()[:2])
        d += timedelta(days=1)
    return semanas


# ---------- blocos ----------

def calcular_meses(lancs: list[dict], meses: list[str]) -> list[dict]:
    soma = {m: defaultdict(float) for m in meses}
    for l in lancs:
        m = mes_de(l["data"])
        if m in soma:
            soma[m][(l["escopo"], l["tipo"])] += float(l["valor"])
    saida = []
    for m in meses:
        s = soma[m]
        ent, sai = s[("negocio", "entrada")], s[("negocio", "saida")]
        saida.append({
            "mes": m,
            "negocio_entrada": round(ent, 2),
            "negocio_saida": round(sai, 2),
            "casa": round(s[("casa", "saida")], 2),
            "sobra": round(ent - sai, 2),
        })
    return saida


def das_em_dia(lancs: list[dict], meses: list[str]) -> tuple[bool, int, list[str]]:
    """Todo mês da janela precisa ter um DAS pago até o dia 20, vindo do Open Finance
    (verificado). Devolve (em_dia, meses_em_dia, meses_sem_das_no_prazo)."""
    pagos = {mes_de(l["data"]) for l in lancs
             if l["categoria"] == "das" and l["tipo"] == "saida" and l["origem"] == "open_finance"
             and int(l["data"][8:10]) <= DIA_VENCIMENTO_DAS}
    faltam = [m for m in meses if m not in pagos]
    return not faltam, len(meses) - len(faltam), faltam


def projetar_ano(lancs: list[dict], hoje: date, meses_tab: list[dict]) -> float:
    """Faturamento do ano de hoje: o que já entrou + uma estimativa para os meses que
    faltam (o mesmo mês do ano passado; se não houver, a média). No mês de hoje, vale o
    maior entre o que já entrou e a estimativa."""
    por_mes = defaultdict(float)
    for l in lancs:
        if l["escopo"] == "negocio" and l["tipo"] == "entrada":
            por_mes[mes_de(l["data"])] += float(l["valor"])
    media = mean(m["negocio_entrada"] for m in meses_tab) if meses_tab else 0.0
    total = 0.0
    for mes in range(1, 13):
        chave = f"{hoje.year}-{mes:02d}"
        ano_passado = f"{hoje.year - 1}-{mes:02d}"
        estimativa = por_mes[ano_passado] if ano_passado in por_mes else media
        if mes < hoje.month:
            total += por_mes.get(chave, 0.0)
        elif mes == hoje.month:
            total += max(por_mes.get(chave, 0.0), estimativa)
        else:
            total += estimativa
    return round(total, 2)


def nota_constancia(lancs_janela: list[dict], todos_janela: list[dict], meses_tab: list[dict],
                    meses: list[str], das_meses_ok: int) -> tuple[int, list[dict]]:
    """Nota de 0 a 100, soma de 5 critérios. Cada um diz de onde veio o ponto."""
    n = len(meses)
    detalhe = []

    def criterio(nome: str, pontos: float, maximo: int, explicacao: str) -> None:
        # int(x + 0.5): 22,5 vira 23 (round() do Python arredondaria para o par, 22)
        detalhe.append({"criterio": nome, "pontos": int(max(0.0, min(pontos, maximo)) + 0.5),
                        "max": maximo, "explicacao": explicacao})

    # 1. Regularidade: vendeu em quantas semanas?
    semanas = semanas_da_janela(meses)
    com_venda = {date.fromisoformat(l["data"]).isocalendar()[:2] for l in lancs_janela
                 if l["escopo"] == "negocio" and l["tipo"] == "entrada"}
    s = len(com_venda & semanas)
    criterio("Regularidade", 30 * s / len(semanas), 30,
             f"Você vendeu em {s} de {len(semanas)} semanas.")

    # 2. Faturamento estável: meses com pelo menos metade da média
    media = mean(m["negocio_entrada"] for m in meses_tab)
    estaveis = sum(1 for m in meses_tab if media and m["negocio_entrada"] >= media / 2)
    criterio("Faturamento estável", 25 * estaveis / n, 25,
             f"Em {estaveis} de {n} meses você vendeu pelo menos metade da sua média "
             f"({reais(media, centavos=False)} por mês).")

    # 3. Separação casa x negócio: quanto do extrato já está na gaveta certa
    duvidas = sum(1 for l in todos_janela if l["escopo"] == "duvida")
    total = len(todos_janela)
    separados = total - duvidas
    criterio("Separação casa e negócio", 15 * separados / total if total else 0, 15,
             f"{separados} de {total} movimentos já estão na gaveta certa."
             + (f" Faltam {duvidas} para você responder." if duvidas else ""))

    # 4. Reserva: meses em que as VENDAS pagaram o negócio e a casa e ainda sobrou.
    # Dinheiro que entrou na gaveta da casa (Pix da família) não conta como sobra.
    saldo = defaultdict(float)
    for l in lancs_janela:
        if l["tipo"] == "entrada" and l["escopo"] == "negocio":
            saldo[mes_de(l["data"])] += float(l["valor"])
        elif l["tipo"] == "saida" and l["escopo"] in ("negocio", "casa"):
            saldo[mes_de(l["data"])] -= float(l["valor"])
    positivos = sum(1 for m in meses if saldo[m] > 0)
    criterio("Reserva", 15 * positivos / n, 15,
             f"Em {positivos} de {n} meses as vendas pagaram o negócio e a casa e ainda sobrou dinheiro.")

    # 5. Contas em dia: DAS no prazo; juros (cartão, cheque especial) tiram pontos.
    # Olha juros com qualquer status: responder a pergunta do bot não pode mudar a nota.
    juros = [l for l in todos_janela if l["categoria"] == "juros"]
    texto = f"DAS pago até o dia {DIA_VENCIMENTO_DAS} em {das_meses_ok} de {n} meses."
    if juros:
        cobrancas = "1 cobrança" if len(juros) == 1 else f"{len(juros)} cobranças"
        texto += f" Teve {cobrancas} de juros ({reais(sum(float(l['valor']) for l in juros))})."
    criterio("Contas em dia", 15 * das_meses_ok / n - (5 if juros else 0), 15, texto)

    return sum(d["pontos"] for d in detalhe), detalhe


# ---------- tudo junto ----------

def calcular_resumo(lancamentos: list[dict], hoje: date | None = None) -> dict:
    """Devolve {"resumo": ..., "meses": ...} no formato do CONTRATO.md."""
    hoje = hoje or date.today()
    meses = janela(hoje)
    na_janela = [l for l in lancamentos if mes_de(l["data"]) in meses]
    confirmados = [l for l in lancamentos if l.get("status") == "confirmado"
                   and l["data"] <= hoje.isoformat()]
    conf_janela = [l for l in na_janela if l.get("status") == "confirmado"]
    inicio = um_ano_antes(hoje).isoformat()
    ultimo_ano = [l for l in confirmados if l["data"] > inicio]

    meses_tab = calcular_meses(conf_janela, meses)
    faturamento = round(sum(float(l["valor"]) for l in ultimo_ano
                            if l["escopo"] == "negocio" and l["tipo"] == "entrada"), 2)

    # clientes: quem pagou venda; recorrente = comprou em 2 ou mais meses diferentes
    meses_por_cliente = defaultdict(set)
    for l in ultimo_ano:
        if l["escopo"] == "negocio" and l["tipo"] == "entrada" and l.get("contraparte"):
            meses_por_cliente[l["contraparte"]].add(mes_de(l["data"]))
    distintos = len(meses_por_cliente)
    recorrentes = sum(1 for ms in meses_por_cliente.values() if len(ms) >= 2)

    # % da casa: de tudo que saiu da conta (negócio + casa), quanto foi da casa
    casa = sum(float(l["valor"]) for l in ultimo_ano if l["escopo"] == "casa" and l["tipo"] == "saida")
    negocio_saida = sum(float(l["valor"]) for l in ultimo_ano
                        if l["escopo"] == "negocio" and l["tipo"] == "saida")
    casa_pct = round(100 * casa / (casa + negocio_saida)) if casa + negocio_saida else 0

    em_dia, das_ok, _ = das_em_dia(conf_janela, meses)
    projecao = projetar_ano(confirmados, hoje, meses_tab)
    nota, detalhe = nota_constancia(conf_janela, na_janela, meses_tab, meses, das_ok)

    return {
        "resumo": {
            "faturamento_12m": faturamento,
            "clientes_distintos": distintos,
            "clientes_recorrentes_pct": round(100 * recorrentes / distintos) if distintos else 0,
            "casa_pct": casa_pct,
            "das_em_dia": em_dia,
            "projecao_ano": projecao,
            "alerta_limite_mei": projecao > limite_mei(hoje.year),
            "nota": nota,
            "nota_detalhe": detalhe,
        },
        "meses": meses_tab,
    }
