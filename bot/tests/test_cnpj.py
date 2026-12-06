import pytest

import cnpj
import textos
from nucleo import Entrada, Nucleo
from repositorio import RepositorioMemoria

DEMO = "12345678000100"  # fictício: dígito verificador errado


def com_dv(base12: str) -> str:
    """Gera um CNPJ com dígitos válidos a partir de uma base inventada (nada de CNPJ real no código)."""
    for fim in range(100):
        c = base12 + f"{fim:02d}"
        if cnpj.digitos_validos(c):
            return c
    raise AssertionError


VALIDO = com_dv("987654320001")


# --- módulo cnpj ---

def test_achar_cnpj_na_mensagem():
    assert cnpj.achar("meu cnpj é 12.345.678/0001-00") == DEMO
    assert cnpj.achar("12345678000100") == DEMO
    assert cnpj.achar("vendi 3 bolos, 60 no pix") is None
    assert cnpj.achar("123456780001001") is None  # 15 dígitos não é CNPJ


def test_digitos():
    assert cnpj.digitos_validos(VALIDO)
    assert not cnpj.digitos_validos(DEMO)
    assert not cnpj.digitos_validos("11111111111111")


def test_demo_nao_vai_para_a_brasilapi(monkeypatch):
    monkeypatch.setattr(cnpj.httpx, "get", lambda *a, **k: pytest.fail("não devia consultar"))
    consulta = cnpj.ConsultaBrasilAPI("12.345.678/0001-00")(DEMO)
    assert consulta.mei_ativo


def test_digito_errado_nao_vai_para_a_brasilapi(monkeypatch):
    monkeypatch.setattr(cnpj.httpx, "get", lambda *a, **k: pytest.fail("não devia consultar"))
    with pytest.raises(cnpj.CNPJInvalido):
        cnpj.ConsultaBrasilAPI(DEMO)("11222333000100")


class RespostaFalsa:
    def __init__(self, status, dados=None):
        self.status_code, self._dados = status, dados or {}

    def json(self):
        return self._dados


@pytest.mark.parametrize("status,dados,esperado", [
    (200, {"descricao_situacao_cadastral": "ATIVA", "opcao_pelo_mei": True, "razao_social": "X"}, ("ATIVA", True)),
    (200, {"descricao_situacao_cadastral": "ATIVA", "opcao_pelo_mei": False}, ("ATIVA", False)),
    (200, {"descricao_situacao_cadastral": "BAIXADA", "opcao_pelo_mei": True}, ("BAIXADA", True)),
])
def test_le_a_resposta_da_brasilapi(monkeypatch, status, dados, esperado):
    monkeypatch.setattr(cnpj.httpx, "get", lambda *a, **k: RespostaFalsa(status, dados))
    c = cnpj.ConsultaBrasilAPI(DEMO)(VALIDO)
    assert (c.situacao, c.mei) == esperado


def test_brasilapi_404_e_fora_do_ar(monkeypatch):
    monkeypatch.setattr(cnpj.httpx, "get", lambda *a, **k: RespostaFalsa(404))
    with pytest.raises(cnpj.CNPJNaoEncontrado):
        cnpj.ConsultaBrasilAPI(DEMO)(VALIDO)

    def cai(*a, **k):
        raise cnpj.httpx.ConnectTimeout("lento")

    monkeypatch.setattr(cnpj.httpx, "get", cai)
    with pytest.raises(cnpj.ConsultaFalhou):
        cnpj.ConsultaBrasilAPI(DEMO)(VALIDO)


# --- fluxo no núcleo ---

FAMPE = {"programa_id": "fampe_mulher", "nome": "Fampe Mulher", "fonte_url": "https://fonte/fampe"}
PRONAMPE = {"programa_id": "pronampe_mulher", "nome": "Pronampe Mulher", "fonte_url": "https://fonte/pronampe"}


class APIFalsa:
    """Imita GET /painel: Pronampe só é elegível para MEI ativa."""

    def __init__(self, repo, fora_do_ar=False, parcela=None):
        self.repo, self.fora_do_ar, self.parcela = repo, fora_do_ar, parcela
        self.chamadas = 0

    def painel(self, usuaria_id):
        self.chamadas += 1
        if self.fora_do_ar:
            return None
        mei = self.repo.perfis.get(usuaria_id, {}).get("mei_ativo", False)
        mapa = [{**FAMPE, "elegivel": True, "falta": []},
                {**PRONAMPE, "elegivel": mei, "falta": [] if mei else ["virar MEI"]}]
        return {"mapa": mapa, "parcela": self.parcela}


def novo(consulta=None, fora_do_ar=False, excecao=None, parcela=None):
    repo = RepositorioMemoria()

    def consultar(numero):
        if excecao:
            raise excecao
        return consulta or cnpj.Consulta("ATIVA", True)

    nucleo = Nucleo(repo, consultar_cnpj=consultar, api=APIFalsa(repo, fora_do_ar, parcela))
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    return nucleo, repo


def test_mei_ativa_libera_programa(monkeypatch):
    monkeypatch.setattr("nucleo.programas", lambda: {"pronampe_mulher": {
        "onde_pedir": "No banco", "taxa_texto": "taxa definida pelo banco, peça o CET",
        "documentos": ["CNPJ", "RG"]}})
    nucleo, repo = novo()
    r = nucleo.responder(Entrada("1", "meu cnpj é 12.345.678/0001-00"))
    assert r.texto.startswith("Você é MEI ativa, então pode pedir o Pronampe Mulher.")
    assert r.texto.endswith(textos.PERGUNTA_VALOR)  # sem valor desejado, a API ainda não testou a parcela
    assert r.botoes == [textos.BOTAO_AGORA_NAO]
    assert "Fampe" not in r.texto  # já era elegível antes: não é novidade
    assert "• CNPJ\n• RG" in r.texto and "peça o CET" in r.texto
    assert "Fonte oficial: https://fonte/pronampe" in r.texto
    assert repo.perfis[repo.usuarias["1"]] == {"cnpj": DEMO, "mei_ativo": True}


def test_sem_programas_json_mostra_nome_cet_e_fonte(monkeypatch):
    monkeypatch.setattr("nucleo.programas", lambda: {})
    nucleo, _ = novo()
    r = nucleo.responder(Entrada("1", DEMO))
    assert r.texto.startswith("Você é MEI ativa, então pode pedir o Pronampe Mulher.\n"
                              "Taxa: taxa definida pelo banco, peça o CET\n"
                              "Fonte oficial: https://fonte/pronampe\n\n" + textos.PERGUNTA_VALOR)


def test_taxa_null_na_fonte_mostra_o_cet(monkeypatch):
    # programas.json com taxa_texto = null (a fonte oficial não informa): nunca inventar.
    monkeypatch.setattr("nucleo.programas", lambda: {"pronampe_mulher": {
        "onde_pedir": "No banco", "taxa_texto": None, "documentos": ["CNPJ"]}})
    nucleo, _ = novo()
    r = nucleo.responder(Entrada("1", DEMO))
    assert "Taxa: taxa definida pelo banco, peça o CET" in r.texto


def test_taxa_da_fonte_aparece_como_esta(monkeypatch):
    monkeypatch.setattr("nucleo.programas", lambda: {"pronampe_mulher": {
        "taxa_texto": "TEXTO DA FONTE OFICIAL"}})
    nucleo, _ = novo()
    r = nucleo.responder(Entrada("1", DEMO))
    assert "Taxa: TEXTO DA FONTE OFICIAL" in r.texto
    assert "peça o CET" not in r.texto


def test_api_fora_do_ar_confirma_so_o_mei():
    nucleo, repo = novo(fora_do_ar=True)
    r = nucleo.responder(Entrada("1", DEMO))
    assert r.texto == textos.MEI_ATIVA_SEM_MAPA + "\n\n" + textos.PERGUNTA_AVISO_DAS
    assert repo.perfis[repo.usuarias["1"]]["mei_ativo"] is True


def test_ja_era_mei():
    nucleo, _ = novo()
    nucleo.responder(Entrada("1", DEMO))
    nucleo.responder(Entrada("1", textos.BOTAO_AGORA_NAO))  # aqui ela já viu a pergunta do aviso do DAS
    assert nucleo.responder(Entrada("1", DEMO)).texto == textos.MEI_ATIVA


def test_cnpj_ativo_que_nao_e_mei():
    nucleo, repo = novo(cnpj.Consulta("ATIVA", False))
    assert nucleo.responder(Entrada("1", VALIDO)).texto == textos.CNPJ_NAO_MEI
    assert repo.perfis[repo.usuarias["1"]] == {"cnpj": VALIDO, "mei_ativo": False}


def test_cnpj_baixado():
    nucleo, repo = novo(cnpj.Consulta("BAIXADA", True))
    r = nucleo.responder(Entrada("1", VALIDO))
    assert "aparece como baixada" in r.texto
    assert repo.perfis[repo.usuarias["1"]]["mei_ativo"] is False


@pytest.mark.parametrize("excecao,texto", [
    (cnpj.CNPJInvalido(), textos.CNPJ_DIGITO_ERRADO),
    (cnpj.CNPJNaoEncontrado(), textos.CNPJ_NAO_ACHEI),
    (cnpj.ConsultaFalhou(), textos.CNPJ_FALHOU),
])
def test_erros_nao_gravam_nada(excecao, texto):
    nucleo, repo = novo(excecao=excecao)
    assert nucleo.responder(Entrada("1", VALIDO)).texto == texto
    assert repo.perfis == {}


def test_apagar_meus_dados_apaga_o_cnpj():
    nucleo, repo = novo()
    nucleo.responder(Entrada("1", DEMO))
    assert repo.perfis
    nucleo.responder(Entrada("1", textos.COMANDO_APAGAR))
    nucleo.responder(Entrada("1", textos.BOTAO_APAGAR))
    assert repo.perfis == {} and repo.usuarias == {}
