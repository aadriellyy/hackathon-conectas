"""Testes da resposta de GET /painel (issue #9). Rodar de dentro de api/:  python -m unittest -v"""

import json
import unittest
from datetime import date

from painel import ARQUIVO_EXEMPLO, CAMPOS_LANCAMENTO, gerar_exemplo, montar_painel

CHAVES = {"usuaria", "resumo", "meses", "parcela", "mapa", "lancamentos"}


class TestPainel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = gerar_exemplo()

    def test_formato_do_contrato(self):
        self.assertEqual(set(self.p), CHAVES)
        self.assertEqual(set(self.p["usuaria"]), {"nome", "mei_ativo", "cadunico"})
        for chave in ("faturamento_12m", "clientes_distintos", "nota", "nota_detalhe"):
            self.assertIn(chave, self.p["resumo"])
        self.assertEqual(len(self.p["meses"]), 12)
        for l in self.p["lancamentos"]:
            self.assertEqual(tuple(l), CAMPOS_LANCAMENTO)

    def test_joana_da_demo(self):
        r, parcela = self.p["resumo"], self.p["parcela"]
        self.assertEqual(r["faturamento_12m"], 14030.0)  # 13.950 + 80 da feira
        self.assertEqual(r["clientes_distintos"], 52)
        self.assertEqual(self.p["mapa"][0]["programa_id"], "fampe_mulher")
        self.assertEqual((parcela["meses_que_cabe"], parcela["meses_total"]), (10, 12))
        declarados = [l for l in self.p["lancamentos"] if l["origem"] == "audio"]
        self.assertEqual([l["valor"] for l in declarados], [80.0])

    def test_lancamentos_do_mais_recente_para_o_mais_antigo(self):
        datas = [l["data"] for l in self.p["lancamentos"]]
        self.assertEqual(datas, sorted(datas, reverse=True))

    def test_painel_exemplo_commitado_esta_em_dia(self):
        # Se falhar: rode "python -m painel" dentro de api/ e commite painel/painel_exemplo.json
        no_arquivo = json.loads(ARQUIVO_EXEMPLO.read_text(encoding="utf-8"))
        self.assertEqual(no_arquivo, json.loads(json.dumps(self.p)))

    def test_usuaria_sem_lancamentos_nao_quebra(self):
        p = montar_painel({"nome": "Ana", "mei_ativo": False, "cadunico": False}, [],
                          date(2026, 12, 5), programas=[])
        self.assertEqual(p["resumo"]["faturamento_12m"], 0)
        self.assertEqual(p["lancamentos"], [])
        self.assertIsNone(p["parcela"])

    def test_valor_do_banco_vira_numero(self):
        l = {"id": "1", "usuaria_id": "u", "data": "2026-11-10", "tipo": "entrada", "valor": "60",
             "escopo": "negocio", "categoria": "vendas", "pagamento": "pix", "contraparte": "cliente_1",
             "descricao": "x", "origem": "open_finance", "status": "confirmado"}
        p = montar_painel({"nome": "Ana"}, [l], date(2026, 12, 5), programas=[])
        self.assertEqual(p["lancamentos"][0]["valor"], 60.0)

    def test_lancamento_futuro_nao_aparece(self):
        l = {"id": "1", "data": "2026-12-20", "tipo": "entrada", "valor": 10, "escopo": "negocio",
             "categoria": "vendas", "origem": "audio", "status": "confirmado"}
        p = montar_painel({"nome": "Ana"}, [l], date(2026, 12, 5), programas=[])
        self.assertEqual(p["lancamentos"], [])


if __name__ == "__main__":
    unittest.main()
