"""Testes do Mapa do Crédito e da parcela (issue #8). Rodar de dentro de api/:  python -m unittest -v"""

import json
import unittest
from datetime import date

from open_finance.importador import montar_lancamentos
from open_finance.pluggy_mock import PluggyMock
from regras.mapa import ARQUIVO_EXEMPLO, TAXA_SEM_FONTE, calcular_mapa_e_parcela, carregar_programas
from regras.resumo import calcular_resumo

HOJE = date(2026, 12, 5)
JOANA = {"nome": "Joana", "mei_ativo": True, "cadunico": False, "valor_desejado": 5000,
         "cnpj": "00000000000000"}


def joana():
    c = PluggyMock()
    ls = montar_lancamentos(c, c.criar_item()["id"])
    return ls, calcular_resumo(ls, HOJE)


def programa(**campos):
    base = {"id": "teste", "nome": "Programa Teste", "exige_mei": False, "exige_cadunico": False,
            "valor_max": None, "taxa_texto": None, "inscricao_ate": None, "fonte_url": "https://x"}
    return {**base, **campos}


class TestJoana(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ls, cls.resumo = joana()
        cls.r = calcular_mapa_e_parcela(JOANA, cls.resumo, cls.ls, HOJE,
                                        json.loads(ARQUIVO_EXEMPLO.read_text(encoding="utf-8")))

    def test_mapa_indica_o_fampe_mulher(self):
        primeiro = self.r["mapa"][0]
        self.assertEqual(primeiro["programa_id"], "fampe_mulher")
        self.assertTrue(primeiro["elegivel"])
        acredita = next(m for m in self.r["mapa"] if m["programa_id"] == "acredita_primeiro_passo")
        self.assertEqual(acredita["falta"], ["estar no CadÚnico"])

    def test_parcela_cabe_em_10_de_12_meses(self):
        p = self.r["parcela"]
        self.assertEqual(p["programa_id"], "fampe_mulher")
        self.assertEqual(p["valor_parcela"], 277.78)  # 5.000 / 18, sem juros
        self.assertEqual((p["meses_que_cabe"], p["meses_total"]), (10, 12))
        self.assertEqual([m["mes"] for m in p["por_mes"] if not m["cabe"]], ["2026-01", "2026-02"])
        self.assertIn("cabe na sobra do seu negócio em 10 de 12 meses", p["explicacao"])
        self.assertIn("(janeiro e fevereiro)", p["explicacao"])

    def test_compara_com_os_juros_do_cartao_sem_inventar_taxa(self):
        p = self.r["parcela"]
        self.assertEqual(p["juros_pagos_12m"], 47.38)
        self.assertIn("R$ 47,38", p["comparacao"])
        self.assertIn(TAXA_SEM_FONTE, p["comparacao"])
        self.assertNotIn("%", p["comparacao"])

    def test_sem_mei_confirmado_falta_virar_mei_e_nao_tem_parcela(self):
        r = calcular_mapa_e_parcela({**JOANA, "mei_ativo": False, "cnpj": ""}, self.resumo, self.ls, HOJE)
        fampe = next(m for m in r["mapa"] if m["programa_id"] == "fampe_mulher")
        self.assertEqual(fampe["falta"], ["virar MEI"])
        self.assertIsNone(r["parcela"])


class TestRegras(unittest.TestCase):
    def setUp(self):
        self.resumo = {"resumo": {"projecao_ano": 10_000.0},
                       "meses": [{"mes": "2026-11", "negocio_entrada": 500.0, "negocio_saida": 0.0,
                                  "casa": 0.0, "sobra": 500.0}]}

    def mapa(self, perfil, *programas, projecao=10_000.0):
        self.resumo["resumo"]["projecao_ano"] = projecao
        return calcular_mapa_e_parcela(perfil, self.resumo, [], HOJE, list(programas))

    def test_taxa_vazia_vira_peca_o_cet(self):
        r = self.mapa(JOANA, programa(taxa_texto=None))
        self.assertEqual(r["mapa"][0]["taxa_texto"], TAXA_SEM_FONTE)

    def test_taxa_da_fonte_oficial_e_mantida(self):
        r = self.mapa(JOANA, programa(taxa_texto="1% ao mês (fonte oficial)"))
        self.assertIn("1% ao mês (fonte oficial)", r["parcela"]["comparacao"])

    def test_valor_acima_do_maximo(self):
        r = self.mapa(JOANA, programa(valor_max=3000))
        self.assertEqual(r["mapa"][0]["falta"], ["pedir até R$ 3.000"])

    def test_inscricao_encerrada(self):
        r = self.mapa(JOANA, programa(inscricao_ate="2026-11-30"))
        self.assertEqual(r["mapa"][0]["falta"], ["esperar abrir nova inscrição"])

    def test_mei_acima_do_limite(self):
        r = self.mapa(JOANA, programa(exige_mei=True), projecao=90_000.0)
        self.assertEqual(r["mapa"][0]["falta"], ["faturar dentro do limite do MEI"])

    def test_elegiveis_primeiro(self):
        r = self.mapa(JOANA, programa(id="a", exige_cadunico=True), programa(id="b"))
        self.assertEqual([m["programa_id"] for m in r["mapa"]], ["b", "a"])
        self.assertEqual(r["parcela"]["programa_id"], "b")

    def test_sem_valor_desejado_nao_tem_parcela(self):
        r = self.mapa({**JOANA, "valor_desejado": None}, programa())
        self.assertIsNone(r["parcela"])

    def test_parcela_que_nao_cabe_em_nenhum_mes(self):
        r = self.mapa({**JOANA, "valor_desejado": 50_000}, programa())
        texto = r["parcela"]["explicacao"]
        self.assertIn("não cabe na sobra do seu negócio em nenhum dos 1 meses", texto)
        self.assertIn("Tente um valor menor ou um prazo maior.", texto)
        self.assertNotIn("mais fraco", texto)

    def test_um_mes_apertado_no_singular_e_centavos(self):
        self.resumo["meses"] = [{"mes": "2026-10", "sobra": 100.0}, {"mes": "2026-11", "sobra": 500.0}]
        r = self.mapa({**JOANA, "valor_desejado": 5000.50}, programa())
        texto = r["parcela"]["explicacao"]
        self.assertTrue(texto.startswith("R$ 5.000,50 em 18 vezes"))
        self.assertIn("No mês mais fraco (outubro) não cabe.", texto)
        self.assertTrue(self.mapa(JOANA, programa())["parcela"]["explicacao"].startswith("R$ 5.000 em"))

    def test_usa_o_exemplo_enquanto_nao_tem_programas_json(self):
        self.assertGreaterEqual(len(carregar_programas()), 2)


if __name__ == "__main__":
    unittest.main()
