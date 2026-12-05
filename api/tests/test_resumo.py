"""Testes do resumo (issue #7). Rodar de dentro de api/:  python -m unittest -v"""

import unittest
from datetime import date

from open_finance.importador import montar_lancamentos
from open_finance.pluggy_mock import PluggyMock
from regras.resumo import calcular_resumo, das_em_dia, janela, limite_mei, nota_constancia, reais

HOJE = date(2026, 12, 5)


def joana() -> list[dict]:
    c = PluggyMock()
    return montar_lancamentos(c, c.criar_item()["id"])


def lanc(data, tipo, valor, escopo="negocio", categoria="vendas", contraparte=None,
         origem="open_finance", status="confirmado"):
    return {"data": data, "tipo": tipo, "valor": valor, "escopo": escopo, "categoria": categoria,
            "contraparte": contraparte, "origem": origem, "status": status}


class TestJoana(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = calcular_resumo(joana(), HOJE)
        cls.meses = {m["mes"]: m for m in cls.r["meses"]}

    def test_janeiro_conferido_a_mao(self):
        # python -m regras.conferir 2026-01
        jan = self.meses["2026-01"]
        self.assertEqual(jan["negocio_entrada"], 445.00)  # 150+30+150+40+45+30
        self.assertEqual(jan["negocio_saida"], 225.54)    # DAS 81,90 + insumos 72,27 + 71,37
        self.assertEqual(jan["casa"], 778.92)             # aluguel, celular, internet, luz, água
        self.assertEqual(jan["sobra"], 219.46)

    def test_fevereiro_conferido_a_mao(self):
        # python -m regras.conferir 2026-02
        fev = self.meses["2026-02"]
        self.assertEqual(fev["negocio_entrada"], 550.00)  # 12 Pix de venda
        self.assertEqual(fev["negocio_saida"], 361.94)    # DAS + 3 atacado + embalagens
        self.assertEqual(fev["casa"], 788.41)
        self.assertEqual(fev["sobra"], 188.06)

    def test_resumo_bate_com_o_roteiro_da_demo(self):
        s = self.r["resumo"]
        self.assertEqual(s["faturamento_12m"], 13950.00)  # 06/12/2025 a 05/12/2026
        self.assertEqual(s["clientes_distintos"], 52)
        self.assertEqual(s["clientes_recorrentes_pct"], 60)
        self.assertTrue(s["das_em_dia"])
        self.assertFalse(s["alerta_limite_mei"])

    def test_meses_em_ordem_e_parcela_de_280_cabe_em_10(self):
        self.assertEqual([m["mes"] for m in self.r["meses"]], janela(HOJE))
        self.assertEqual(sum(1 for m in self.r["meses"] if 280 <= m["sobra"]), 10)

    def test_nota_soma_os_criterios(self):
        s = self.r["resumo"]
        self.assertEqual(s["nota"], sum(d["pontos"] for d in s["nota_detalhe"]))
        self.assertEqual(sum(d["max"] for d in s["nota_detalhe"]), 100)
        self.assertTrue(0 <= s["nota"] <= 100)


class TestRegras(unittest.TestCase):
    def test_janela_sao_12_meses_fechados(self):
        self.assertEqual(janela(date(2026, 12, 5))[0], "2025-12")
        self.assertEqual(janela(date(2026, 12, 5))[-1], "2026-11")
        self.assertEqual(janela(date(2027, 1, 10))[-1], "2026-12")

    def test_das_atrasado_ou_faltando(self):
        meses = ["2026-01", "2026-02", "2026-03"]
        ls = [lanc("2026-01-15", "saida", 81.9, categoria="das"),
              lanc("2026-02-25", "saida", 81.9, categoria="das"),                  # depois do dia 20
              lanc("2026-03-10", "saida", 81.9, categoria="das", origem="audio")]  # declarado não vale
        em_dia, ok, faltam = das_em_dia(ls, meses)
        self.assertFalse(em_dia)
        self.assertEqual(ok, 1)
        self.assertEqual(faltam, ["2026-02", "2026-03"])

    def test_limite_por_ano(self):
        self.assertEqual(limite_mei(2026), 81_000)
        self.assertEqual(limite_mei(2027), 110_000)
        self.assertEqual(limite_mei(2030), 140_000)

    def test_alerta_quando_a_projecao_passa_do_limite(self):
        # 7.000 por mês -> 84.000 no ano > 81.000 (dezembro estimado pelo dez/2025)
        ls = [lanc(f"{m}-03", "entrada", 7000.0, contraparte="cliente_1") for m in janela(HOJE)]
        s = calcular_resumo(ls, HOJE)["resumo"]
        self.assertEqual(s["projecao_ano"], 84000.0)
        self.assertTrue(s["alerta_limite_mei"])

    def test_venda_declarada_hoje_sobe_o_faturamento(self):
        ls = joana()
        antes = calcular_resumo(ls, HOJE)["resumo"]
        ls.append(lanc("2026-12-05", "entrada", 80.0, origem="audio"))  # "vendi 80 na feira" + 👍
        depois = calcular_resumo(ls, HOJE)["resumo"]
        self.assertEqual(depois["faturamento_12m"], antes["faturamento_12m"] + 80)
        self.assertEqual(depois["nota"], antes["nota"])  # a nota usa meses fechados

    def test_reserva_nao_conta_dinheiro_da_familia(self):
        # mês fraco: vendeu 100, gastou 300 na casa, a mãe mandou 500
        ls = [lanc("2026-11-03", "entrada", 100.0, contraparte="cliente_1"),
              lanc("2026-11-05", "saida", 300.0, escopo="casa", categoria="contas"),
              lanc("2026-11-06", "entrada", 500.0, escopo="casa", categoria="familia")]
        detalhe = calcular_resumo(ls, HOJE)["resumo"]["nota_detalhe"]
        reserva = next(d for d in detalhe if d["criterio"] == "Reserva")
        self.assertEqual(reserva["pontos"], 0)

    def test_responder_a_pergunta_dos_juros_nao_muda_a_nota(self):
        ls = joana()
        antes = calcular_resumo(ls, HOJE)["resumo"]["nota"]
        for l in ls:
            if l["categoria"] == "juros":
                self.assertEqual((l["escopo"], l["status"]), ("duvida", "pendente"))
                l.update(escopo="casa", status="confirmado")
        self.assertEqual(calcular_resumo(ls, HOJE)["resumo"]["nota"], antes)

    def test_textos_com_valor_em_reais_e_plural(self):
        self.assertEqual(reais(47.38), "R$ 47,38")
        self.assertEqual(reais(1187.92, centavos=False), "R$ 1.188")
        ls = [lanc("2026-11-03", "entrada", 100.0, contraparte="cliente_1"),
              lanc("2026-10-08", "saida", 47.38, escopo="duvida", categoria="juros", status="pendente"),
              lanc("2026-11-08", "saida", 12.62, escopo="casa", categoria="juros")]
        detalhe = calcular_resumo(ls, HOJE)["resumo"]["nota_detalhe"]
        contas = next(d for d in detalhe if d["criterio"] == "Contas em dia")["explicacao"]
        self.assertIn("Teve 2 cobranças de juros (R$ 60,00).", contas)

    def test_meio_ponto_arredonda_para_cima(self):
        # Separação com 1 de 30 movimentos na gaveta: 15 * 1/30 = 0,5 ponto -> 1
        meses = ["2026-11"]
        todos = [lanc("2026-11-01", "entrada", 10.0)] +                 [lanc("2026-11-02", "entrada", 1.0, escopo="duvida", status="pendente")] * 29
        conf = todos[:1]
        tab = [{"mes": "2026-11", "negocio_entrada": 10.0, "negocio_saida": 0.0, "casa": 0.0, "sobra": 10.0}]
        _, detalhe = nota_constancia(conf, todos, tab, meses, 0)
        separacao = next(d for d in detalhe if d["criterio"] == "Separação casa e negócio")
        self.assertEqual(separacao["pontos"], 1)  # round() daria 0

    def test_pendente_nao_conta(self):
        ls = [lanc("2026-11-10", "entrada", 100.0, contraparte="cliente_1"),
              lanc("2026-11-11", "entrada", 999.0, escopo="duvida", categoria="outros", status="pendente"),
              lanc("2026-11-12", "entrada", 80.0, origem="audio", status="pendente")]
        self.assertEqual(calcular_resumo(ls, HOJE)["resumo"]["faturamento_12m"], 100.0)

    def test_recorrente_e_quem_comprou_em_2_meses(self):
        ls = [lanc("2026-10-01", "entrada", 10.0, contraparte="cliente_1"),
              lanc("2026-11-01", "entrada", 10.0, contraparte="cliente_1"),
              lanc("2026-11-02", "entrada", 10.0, contraparte="cliente_2"),
              lanc("2026-11-03", "entrada", 10.0, contraparte="cliente_2")]  # 2 vezes no mesmo mês
        s = calcular_resumo(ls, HOJE)["resumo"]
        self.assertEqual(s["clientes_distintos"], 2)
        self.assertEqual(s["clientes_recorrentes_pct"], 50)


if __name__ == "__main__":
    unittest.main()
