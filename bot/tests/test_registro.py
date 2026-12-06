from datetime import date

import pytest

import textos
from ia import Extracao, validar_itens
from nucleo import Entrada, Nucleo
from repositorio import RepositorioMemoria
from testar_frases import conferir

HOJE = date(2026, 12, 5)

ITEM_BOLO = {
    "data": "2026-12-05", "tipo": "entrada", "valor": 60.0, "escopo": "negocio",
    "categoria": "vendas", "pagamento": "pix", "descricao": "3 bolos",
}


class ExtratorFalso:
    def __init__(self, itens, transcricao="vendi 3 bolos, 60 no Pix"):
        self.itens, self.transcricao = itens, transcricao
        self.chamadas = []

    def __call__(self, texto, audio, hoje):
        self.chamadas.append((texto, audio, hoje))
        return Extracao(self.transcricao, [dict(i) for i in self.itens])


def pronto(itens=(ITEM_BOLO,)):
    repo = RepositorioMemoria()
    extrator = ExtratorFalso(list(itens))
    nucleo = Nucleo(repo, extrator, hoje=lambda: HOJE)
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    return nucleo, repo, extrator


# --- fluxo no núcleo ---

def test_texto_mostra_resumo_e_nao_grava_antes_do_ok():
    nucleo, repo, _ = pronto()
    r = nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    assert "Entrou R$ 60,00 no Pix (3 bolos) · negócio" in r.texto
    assert r.botoes == [textos.BOTAO_CERTO, textos.BOTAO_CORRIGIR]
    assert repo.lancamentos == []


def test_ok_grava_com_origem_audio_e_confirmado():
    nucleo, repo, _ = pronto()
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    r = nucleo.responder(Entrada("1", textos.BOTAO_CERTO))
    assert r.texto == textos.ANOTADO + "\n" + textos.progresso_semana(1, 60.0)
    [linha] = repo.lancamentos
    assert linha["usuaria_id"] == repo.usuarias["1"]
    assert linha["origem"] == "audio"
    assert linha["status"] == "confirmado"
    assert linha["contraparte"] is None
    assert linha["valor"] == 60.0


def test_ok_duas_vezes_nao_duplica():
    nucleo, repo, _ = pronto()
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    nucleo.responder(Entrada("1", "👍"))
    r = nucleo.responder(Entrada("1", "👍"))
    assert r.texto == textos.NADA_PENDENTE
    assert len(repo.lancamentos) == 1


def test_corrigir_descarta():
    nucleo, repo, _ = pronto()
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    r = nucleo.responder(Entrada("1", textos.BOTAO_CORRIGIR))
    assert r.texto == textos.PEDIR_CORRECAO
    nucleo.responder(Entrada("1", "👍"))
    assert repo.lancamentos == []


def test_mensagem_nova_substitui_a_pendente():
    nucleo, repo, extrator = pronto()
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    extrator.itens = [{**ITEM_BOLO, "valor": 70.0}]
    nucleo.responder(Entrada("1", "não, foi 70"))
    nucleo.responder(Entrada("1", "👍"))
    assert [l["valor"] for l in repo.lancamentos] == [70.0]


def test_varios_itens_numa_frase():
    saida = {**ITEM_BOLO, "tipo": "saida", "valor": 30.0, "categoria": "insumos",
             "pagamento": None, "descricao": "embalagem"}
    nucleo, repo, _ = pronto([ITEM_BOLO, saida])
    r = nucleo.responder(Entrada("1", "vendi 60 no pix e comprei 30 de embalagem"))
    assert "1. ➕ Entrou R$ 60,00" in r.texto
    assert "2. ➖ Saiu R$ 30,00 (embalagem)" in r.texto
    nucleo.responder(Entrada("1", "certo"))
    assert len(repo.lancamentos) == 2


def test_audio_mostra_o_que_ouviu():
    nucleo, _, extrator = pronto()
    r = nucleo.responder(Entrada("1", audio=b"ogg"))
    assert '🎧 Ouvi: "vendi 3 bolos, 60 no Pix"' in r.texto
    assert extrator.chamadas[-1][1] == b"ogg"


def test_texto_sem_valor():
    nucleo, _, _ = pronto([])
    r = nucleo.responder(Entrada("1", "tudo certo por aí"))
    assert r.texto == textos.NAO_ENTENDI_VALOR


def test_sem_ia_avisa():
    nucleo = Nucleo(RepositorioMemoria())
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    assert nucleo.responder(Entrada("1", "vendi 60")).texto == textos.REGISTRO_DESLIGADO


def test_falha_no_banco_mantem_pendente():
    nucleo, repo, _ = pronto()
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    gravar = repo.gravar_lancamentos
    repo.gravar_lancamentos = lambda linhas: (_ for _ in ()).throw(RuntimeError("caiu"))
    with pytest.raises(RuntimeError):
        nucleo.responder(Entrada("1", "👍"))
    repo.gravar_lancamentos = gravar
    nucleo.responder(Entrada("1", "👍"))
    assert len(repo.lancamentos) == 1


def test_data_diferente_de_hoje_aparece_no_resumo():
    nucleo, _, _ = pronto([{**ITEM_BOLO, "data": "2026-12-04"}])
    r = nucleo.responder(Entrada("1", "ontem vendi 60"))
    assert "dia 04/12" in r.texto


# --- validação do que a IA devolve ---

def test_validar_descarta_lixo_e_corrige_campos():
    bruto = [
        {"tipo": "entrada", "valor": "60", "escopo": "x", "categoria": "y",
         "pagamento": "nao_disse", "data": "2030-01-01", "descricao": "bolo"},
        {"tipo": "entrada", "valor": 0, "data": "2026-12-05"},
        {"tipo": "presente", "valor": 10},
        {"tipo": "saida", "valor": "abc"},
        "texto solto",
    ]
    [it] = validar_itens(bruto, HOJE)
    assert it == {"data": "2026-12-05", "tipo": "entrada", "valor": 60.0, "escopo": "duvida",
                  "categoria": "outros", "pagamento": None, "descricao": "bolo"}


def test_validar_aceita_ontem():
    [it] = validar_itens([{**ITEM_BOLO, "data": "2026-12-04"}], HOJE)
    assert it["data"] == "2026-12-04"


def test_validar_entrada_que_nao_e_lista():
    assert validar_itens(None, HOJE) == []


def test_reais():
    assert textos.reais(1200.5) == "R$ 1.200,50"
    assert textos.reais(60) == "R$ 60,00"


def test_conferir_do_script_de_frases():
    assert conferir([ITEM_BOLO], [("entrada", 60, "pix", "negocio")]) == []
    assert conferir([ITEM_BOLO], [("saida", 60, None, None)]) == ["tipo entrada (esperava saida)"]


def test_ia_ocupada_avisa_e_nao_guarda():
    from ia import IAOcupada

    def ocupada(texto, audio, hoje):
        raise IAOcupada()

    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, ocupada, hoje=lambda: HOJE)
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    assert nucleo.responder(Entrada("1", "vendi 60")).texto == textos.IA_OCUPADA
    assert nucleo.pendentes == {}


# --- revisão da Dri no #17 ---

def test_boleto_com_codigo_de_barras_vira_lancamento():
    boleto = {**ITEM_BOLO, "tipo": "saida", "valor": 81.9, "categoria": "contas",
              "pagamento": "boleto", "descricao": "boleto"}
    nucleo, repo, _ = pronto([boleto])
    r = nucleo.responder(Entrada("1", "paguei o boleto, o código de barras tava borrado, deu 81,90"))
    assert "Saiu R$ 81,90" in r.texto
    assert textos.LEMBRETE_SENHA not in r.texto
    nucleo.responder(Entrada("1", "👍"))
    assert [l["valor"] for l in repo.lancamentos] == [81.9]


def test_valor_e_codigo_do_sms_registra_e_avisa():
    nucleo, _, _ = pronto()
    r = nucleo.responder(Entrada("1", "vendi 60 no pix, e me pediram o código do sms"))
    assert "Entrou R$ 60,00" in r.texto
    assert r.texto.endswith(textos.LEMBRETE_SENHA)
    assert r.botoes == [textos.BOTAO_CERTO, textos.BOTAO_CORRIGIR]


def test_so_fala_de_senha_responde_so_o_lembrete():
    nucleo, _, _ = pronto([])
    r = nucleo.responder(Entrada("1", "qual a senha?"))
    assert r.texto == textos.LEMBRETE_SENHA


def test_apagar_limpa_pendente():
    nucleo, repo, _ = pronto()
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no Pix"))
    nucleo.responder(Entrada("1", "apagar meus dados"))
    nucleo.responder(Entrada("1", textos.BOTAO_APAGAR))
    assert nucleo.pendentes == {} and repo.lancamentos == []


# --- revisão da Dri no #18 ---

def test_botao_de_resumo_antigo_nao_confirma_o_novo():
    nucleo, repo, extrator = pronto([{**ITEM_BOLO, "valor": 20.0}])
    r20 = nucleo.responder(Entrada("1", "vendi 20"))
    extrator.itens = [{**ITEM_BOLO, "valor": 30.0}]
    r30 = nucleo.responder(Entrada("1", "vendi 30"))
    assert r20.ref and r30.ref and r20.ref != r30.ref
    # Ela toca 👍 no resumo dos 20.
    r = nucleo.responder(Entrada("1", textos.BOTAO_CERTO, ref=r20.ref))
    assert r.texto == textos.RESUMO_ANTIGO
    assert repo.lancamentos == []
    # O 👍 do resumo certo grava os 30.
    nucleo.responder(Entrada("1", textos.BOTAO_CERTO, ref=r30.ref))
    assert [l["valor"] for l in repo.lancamentos] == [30.0]


def test_botao_depois_de_gravado_nao_grava_de_novo():
    nucleo, repo, _ = pronto()
    r = nucleo.responder(Entrada("1", "vendi 60"))
    nucleo.responder(Entrada("1", textos.BOTAO_CERTO, ref=r.ref))
    assert nucleo.responder(Entrada("1", textos.BOTAO_CERTO, ref=r.ref)).texto == textos.RESUMO_ANTIGO
    assert len(repo.lancamentos) == 1


ITEM_DUVIDA = {**ITEM_BOLO, "tipo": "saida", "valor": 80.0, "escopo": "duvida",
               "categoria": "juros", "pagamento": None, "descricao": "juros do cartão"}


def test_duvida_mostra_botoes_negocio_e_casa():
    nucleo, _, _ = pronto([ITEM_DUVIDA])
    r = nucleo.responder(Entrada("1", "paguei 80 de juros do cartão"))
    assert r.botoes == [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_CORRIGIR]
    assert "negócio ou da casa?" in r.texto


def test_duvida_resolvida_pelo_botao_casa():
    nucleo, repo, _ = pronto([ITEM_BOLO, ITEM_DUVIDA])
    r = nucleo.responder(Entrada("1", "vendi 60 e paguei 80 de juros"))
    nucleo.responder(Entrada("1", textos.BOTAO_CASA, ref=r.ref))
    escopos = {l["descricao"]: (l["escopo"], l["status"]) for l in repo.lancamentos}
    assert escopos == {"3 bolos": ("negocio", "confirmado"), "juros do cartão": ("casa", "confirmado")}


def test_duvida_resolvida_escrevendo():
    nucleo, repo, _ = pronto([ITEM_DUVIDA])
    nucleo.responder(Entrada("1", "paguei 80 de juros do cartão"))
    nucleo.responder(Entrada("1", "do negócio"))
    assert repo.lancamentos[0]["escopo"] == "negocio"


def test_duvida_confirmada_sem_gaveta_fica_pendente():
    nucleo, repo, _ = pronto([ITEM_BOLO, ITEM_DUVIDA])
    nucleo.responder(Entrada("1", "vendi 60 e paguei 80 de juros"))
    r = nucleo.responder(Entrada("1", "certo"))
    assert r.texto.startswith(textos.ANOTADO_COM_DUVIDA)
    assert textos.oferta_duvidas(1) in r.texto
    assert textos.BOTAO_DUVIDAS in r.botoes  # já oferece separar a dúvida
    status = {l["descricao"]: (l["escopo"], l["status"]) for l in repo.lancamentos}
    assert status == {"3 bolos": ("negocio", "confirmado"), "juros do cartão": ("duvida", "pendente")}


def test_callback_cabe_em_64_bytes_e_volta_igual():
    from canal_telegram import _ler_botao, _teclado
    from nucleo import Resposta
    rotulos = [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_CORRIGIR, textos.BOTAO_CERTO]
    teclado = _teclado(Resposta("x", rotulos, "a1b2c3"))
    for botao, rotulo in zip(teclado.inline_keyboard[0], rotulos):
        assert len(botao.callback_data.encode()) <= 64
        assert _ler_botao(botao.callback_data) == ("a1b2c3", rotulo)
    assert _ler_botao(textos.BOTAO_ACEITO) == (None, textos.BOTAO_ACEITO)
