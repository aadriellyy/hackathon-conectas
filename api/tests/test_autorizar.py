"""Tela simulada do Open Finance (link que o bot manda). Sem Supabase: um banco falso em memória."""

import unittest
import uuid
from unittest import mock

from fastapi import HTTPException

from open_finance import rotas


class Consulta:
    """Imita o encadeamento do supabase-py: table().select().eq()...execute()."""

    def __init__(self, db, tabela):
        self.db, self.tabela, self.filtros, self.acao, self.linhas = db, tabela, [], "select", None

    def select(self, *_):
        return self

    def delete(self):
        self.acao = "delete"
        return self

    def insert(self, linhas):
        self.acao, self.linhas = "insert", linhas
        return self

    def eq(self, campo, valor):
        self.filtros.append((campo, valor))
        return self

    def limit(self, _):
        return self

    def execute(self):
        dados = self.db[self.tabela]
        bate = [l for l in dados if all(l.get(c) == v for c, v in self.filtros)]
        if self.acao == "insert":
            dados.extend(self.linhas)
        elif self.acao == "delete":
            self.db[self.tabela] = [l for l in dados if l not in bate]
        return mock.Mock(data=bate)


class BancoFalso(dict):
    def table(self, nome):
        return Consulta(self, nome)


class TestAutorizar(unittest.TestCase):
    def setUp(self):
        self.uid = uuid.uuid4()
        self.db = BancoFalso(usuarias=[{"id": str(self.uid)}], lancamentos=[])
        self.patch = mock.patch("db.supabase", return_value=self.db)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def test_autorizar_importa_e_manda_voltar_para_o_chat(self):
        html = rotas.autorizar(self.uid)
        self.assertEqual(len(self.db["lancamentos"]), 496)
        self.assertTrue(all(l["usuaria_id"] == str(self.uid) for l in self.db["lancamentos"]))
        self.assertIn("4 movimentos a gente não soube separar", html)
        self.assertIn("Já autorizei", html)

    def test_autorizar_de_novo_nao_apaga_as_respostas(self):
        rotas.autorizar(self.uid)
        duvida = next(l for l in self.db["lancamentos"] if l["escopo"] == "duvida")
        duvida.update(escopo="casa", status="confirmado")  # ela respondeu no bot
        html = rotas.autorizar(self.uid)
        self.assertIn("já está conectado", html)
        self.assertEqual(len(self.db["lancamentos"]), 496)
        self.assertEqual(duvida["escopo"], "casa")

    def test_usuaria_que_nao_existe(self):
        with self.assertRaises(HTTPException) as erro:
            rotas.autorizar(uuid.uuid4())
        self.assertEqual(erro.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
