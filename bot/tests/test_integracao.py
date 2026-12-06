"""Bot + API de ponta a ponta, sem Telegram, banco nem rede.

O que o bot grava (no repositório em memória) passa pelo mesmo cálculo de GET /painel
(api/painel.py) e pelo mesmo importador do Open Finance simulado (api/open_finance).
Segue o roteiro da demo: banco -> dúvidas -> áudio -> CNPJ -> quanto pedir -> painel.
"""

import json
import sys
from datetime import date
from pathlib import Path

API = Path(__file__).resolve().parents[2] / "api"
# api/ só entra no caminho durante estes imports: a api também tem "tests" e "main".
sys.path.insert(0, str(API))
try:
    from open_finance.importador import montar_lancamentos
    from open_finance.pluggy_mock import PluggyMock
    from painel import montar_painel
finally:
    sys.path.remove(str(API))
    sys.modules.pop("tests", None)  # se a api/tests entrou no lugar do bot/tests

import cnpj  # noqa: E402
import nucleo as modulo_nucleo  # noqa: E402
import textos  # noqa: E402
from ia import Extracao  # noqa: E402
from nucleo import Entrada, Nucleo, ler_valor  # noqa: E402
from repositorio import RepositorioMemoria  # noqa: E402

HOJE = date(2026, 12, 5)
PROGRAMAS = json.loads((API / "programas_exemplo.json").read_text(encoding="utf-8"))


class APIdaDri:
    """Faz o papel da API: mesma conta de GET /painel, lendo o que o bot gravou."""

    def __init__(self, repo: RepositorioMemoria):
        self.repo = repo

    def link_autorizar(self, usuaria_id):
        return f"http://api/open-finance/autorizar/{usuaria_id}"

    def tocar_em_autorizar(self, usuaria_id):
        """O que POST /open-finance/autorizar faz: importa o extrato fictício para ela."""
        c = PluggyMock()
        lancs = montar_lancamentos(c, c.criar_item()["id"])
        self.repo.gravar_lancamentos([{**l, "usuaria_id": usuaria_id} for l in lancs])

    def painel(self, usuaria_id):
        perfil = self.repo.perfis.get(usuaria_id, {})
        lancs = [l for l in self.repo.lancamentos if l["usuaria_id"] == usuaria_id]
        return montar_painel(perfil, lancs, HOJE, PROGRAMAS)


def feira(texto, audio, hoje):
    return Extracao("vendi 80 em dinheiro na feira", [{
        "data": hoje.isoformat(), "tipo": "entrada", "valor": 80.0, "escopo": "negocio",
        "categoria": "vendas", "pagamento": "dinheiro", "descricao": "Venda na feira"}])


def nova_conversa():
    repo = RepositorioMemoria()
    api = APIdaDri(repo)
    n = Nucleo(repo, extrator=feira, hoje=lambda: HOJE, api=api, painel_url="http://painel/",
               consultar_cnpj=lambda numero: cnpj.Consulta("ATIVA", True), termos_ajuda={})
    n.responder(Entrada("1", "oi"))
    n.responder(Entrada("1", "aceito"))
    return n, repo, api, repo.usuarias["1"]


def test_roteiro_da_demo(monkeypatch):
    monkeypatch.setattr(modulo_nucleo, "programas", lambda: {p["id"]: p for p in PROGRAMAS})
    n, repo, api, uid = nova_conversa()

    # 1. Conectar o banco: link da API e botão para voltar
    r = n.responder(Entrada("1", textos.BOTAO_BANCO))
    assert f"http://api/open-finance/autorizar/{uid}" in r.texto
    assert r.botoes == [textos.BOTAO_JA_AUTORIZEI]

    # tocou em "Já autorizei" antes de autorizar: não inventa número
    assert n.responder(Entrada("1", textos.BOTAO_JA_AUTORIZEI)).texto == textos.BANCO_AINDA_NAO

    api.tocar_em_autorizar(uid)
    r = n.responder(Entrada("1", textos.BOTAO_JA_AUTORIZEI))
    assert "entraram R$ 13.950,00 de vendas, de 52 clientes diferentes. 60% voltaram" in r.texto
    assert f"http://painel/?id={uid}" in r.texto
    assert r.texto.startswith("Passo 1 feito!")
    assert textos.proximo_passo(True, 4, False) in r.texto  # aponta o passo 2
    assert r.botoes[0] == textos.BOTAO_DUVIDAS  # e o botão dele vem primeiro

    # 2. Dúvidas: a resposta dela vai para o mesmo lançamento que a API lê
    r = n.responder(Entrada("1", textos.BOTAO_DUVIDAS))
    assert "Pix" in r.texto
    n.responder(Entrada("1", textos.BOTAO_CASA, ref=r.ref))
    assert len(repo.listar_duvidas(uid)) == 3

    # 3. Áudio: a venda declarada sobe o faturamento, marcada como declarada
    antes = api.painel(uid)["resumo"]["faturamento_12m"]
    n.responder(Entrada("1", audio=b"ogg"))
    n.responder(Entrada("1", "certo"))
    painel = api.painel(uid)
    assert painel["resumo"]["faturamento_12m"] == antes + 80
    assert painel["lancamentos"][0]["origem"] == "audio"

    # 4. CNPJ: Fampe liberado; sem valor desejado, pergunta quanto ela quer pedir
    r = n.responder(Entrada("1", "meu cnpj é 12.345.678/0001-00"))
    assert "pode pedir o Fampe Mulher" in r.texto
    assert r.texto.endswith(textos.PERGUNTA_VALOR) and r.botoes == [textos.BOTAO_AGORA_NAO]

    # 5. Parcela que cabe, comparada com os juros que ela já pagou
    r = n.responder(Entrada("1", "5 mil"))
    assert repo.perfis[uid]["valor_desejado"] == 5000
    assert ("Testei o Fampe Mulher no seu caixa: R$ 5.000 em 18 vezes dá R$ 277,78 por mês, "
            "sem os juros do banco. Essa parcela cabe na sobra do seu negócio em 10 de 12 meses. "
            "Nos meses mais fracos (janeiro e fevereiro) não cabe.") in r.texto
    assert "R$ 47,38" in r.texto and "peça o CET" in r.texto
    assert textos.CREDITO_SEM_PRESSA in r.texto
    assert r.botoes == [textos.BOTAO_AVISO_SIM, textos.BOTAO_AVISO_NAO]

    # 6. Painel
    assert n.responder(Entrada("1", textos.BOTAO_PAINEL)).texto == textos.link_painel(f"http://painel/?id={uid}")


def test_agora_nao_e_mudar_de_assunto_nao_gravam_valor(monkeypatch):
    monkeypatch.setattr(modulo_nucleo, "programas", lambda: {})
    n, repo, api, uid = nova_conversa()
    n.responder(Entrada("1", "12345678000100"))
    assert n.responder(Entrada("1", textos.BOTAO_AGORA_NAO)).texto.startswith(textos.VALOR_DEPOIS)
    assert "valor_desejado" not in repo.perfis[uid]

    n.perguntando_valor.add(uid)
    r = n.responder(Entrada("1", "vendi 50 de bolo"))  # é venda, não o valor do crédito
    assert "valor_desejado" not in repo.perfis[uid]
    assert r.botoes == [textos.BOTAO_CERTO, textos.BOTAO_CORRIGIR]


def test_sem_api_nem_painel():
    n = Nucleo(RepositorioMemoria(), termos_ajuda={})
    n.responder(Entrada("1", "oi"))
    n.responder(Entrada("1", "aceito"))
    assert n.responder(Entrada("1", textos.BOTAO_BANCO)).texto == textos.BANCO_SEM_API
    assert n.responder(Entrada("1", textos.BOTAO_JA_AUTORIZEI)).texto == textos.BANCO_SEM_API
    assert n.responder(Entrada("1", textos.BOTAO_PAINEL)).texto == textos.PAINEL_INDISPONIVEL


def test_ler_valor():
    assert ler_valor("5000") == 5000
    assert ler_valor("5.000") == 5000
    assert ler_valor("r$ 5.000,50") == 5000.5
    assert ler_valor("5 mil") == 5000
    assert ler_valor("3000 reais") == 3000
    assert ler_valor("vendi 50") is None
    assert ler_valor("0") is None
