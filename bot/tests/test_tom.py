"""Issue #26: tom do bot, apresentação no /start, termos e aviso opcional do DAS."""

import json
import re
from datetime import date
from pathlib import Path

import pytest

import termos
import textos
from canal_telegram import COMANDOS, MAX_LEGENDA, _teclado
from ia import Extracao
import nucleo as nucleo_mod
from nucleo import IMAGEM_BOAS_VINDAS, Entrada, Nucleo, Resposta, ler_nome
from repositorio import RepositorioMemoria
from tests.test_cnpj import DEMO, novo as novo_cnpj

HOJE = date(2026, 12, 5)  # sábado
MAPA = [
    {"programa_id": "fampe", "nome": "Fampe Mulher", "elegivel": True, "falta": []},
    {"programa_id": "acredita", "nome": "Acredita", "elegivel": False, "falta": ["estar no CadÚnico"]},
]


def todos_os_textos() -> list[str]:
    """Todas as strings de textos.py, incluindo as geradas por funções."""
    fixos = [v for k, v in vars(textos).items() if isinstance(v, str) and not k.startswith("_")]
    parcela = {"programa_id": "x", "valor_parcela": 280.0, "meses_total": 12}
    gerados = [
        textos.oferta_duvidas(1), textos.oferta_duvidas(3), textos.progresso_semana(6, 480.0),
        textos.aviso_das(HOJE),
        *(textos.parcela_no_caixa({**parcela, "meses_que_cabe": n}, "Fampe Mulher") for n in (0, 10, 12)),
        textos.boas_vindas(textos.trilha(False, 0, False), textos.o_que_eu_faco("http://painel/?id=x")),
        textos.o_que_eu_faco(None),
        *(textos.ola(textos.trilha(*s), textos.proximo_passo(*s))
          for s in [(False, 0, False), (True, 3, False), (True, 1, False), (True, 0, False), (True, 0, True)]),
        textos.mapa_credito(MAPA),
        textos.pergunta_ramo("Joana"), textos.boas_vindas_curta("Joana"), textos.duvidas_fim("Joana"),
        *(textos.como_anotar(r) for r in textos.EXEMPLOS), *(textos.nao_entendi(r) for r in textos.EXEMPLOS),
    ]
    return fixos + gerados


def pronta(termos_ajuda=None):
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, hoje=lambda: HOJE, termos_ajuda=termos_ajuda or {})
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    return nucleo, repo


# --- tom ---

@pytest.mark.parametrize("proibido", [
    "supérfluo", "superfluo", "impulso", "gastou demais", "você gastou", "irresponsável",
    "aproveite", "não perca", "imperdível",  # crédito sem empurrar
    "eu também", "já passei",  # sem fingir ser gente
    "você precisa", "você deve", "regularize", "pague", "urgente",  # amigo, não cobrança
])
def test_nenhum_texto_culpa_ou_empurra(proibido):
    padrao = re.compile(rf"\b{re.escape(proibido)}\b")  # palavra inteira: "apaguei" não é "pague"
    for t in todos_os_textos():
        assert not padrao.search(t.lower()), t


def test_se_apresenta_como_assistente_automatico():
    assert "assistente automático" in textos.CONSENTIMENTO
    assert "não uma pessoa" in textos.CONSENTIMENTO


def test_programa_liberado_sem_festa():
    t = textos.programa_liberado({"nome": "Fampe Mulher"}, None)
    assert "🎉" not in t and "!" not in t


def test_parcela_que_nao_cabe_diz_que_nao_cabe():
    p = {"programa_id": "fampe_mulher", "valor_parcela": 280.0, "meses_total": 12}
    assert "coube em todos" in textos.parcela_no_caixa({**p, "meses_que_cabe": 12}, "Fampe Mulher")
    t = textos.parcela_no_caixa({**p, "meses_que_cabe": 10}, "Fampe Mulher")
    assert "coube em 10 e não coube em 2" in t
    t = textos.parcela_no_caixa({**p, "meses_que_cabe": 0}, "Fampe Mulher")
    assert "não cabe no seu caixa" in t
    assert textos.parcela_no_caixa({**p, "meses_total": 0, "meses_que_cabe": 0}, "x") is None


def test_cnpj_mostra_parcela_e_que_nao_pegar_e_opcao(monkeypatch):
    monkeypatch.setattr("nucleo.programas", lambda: {})
    parcela = {"programa_id": "fampe_mulher", "valor_parcela": 280.0, "meses_que_cabe": 3, "meses_total": 12}
    nucleo, _ = novo_cnpj(parcela=parcela)
    r = nucleo.responder(Entrada("1", DEMO))
    assert "parcela de R$ 280,00 do Fampe Mulher" in r.texto
    assert "coube em 3 e não coube em 9" in r.texto
    assert "Não pegar crédito agora também é uma opção." in r.texto
    assert nucleo.api.chamadas == 2  # antes e depois; a parcela vem na mesma resposta


# --- elogio com números ---

def test_anotado_devolve_o_que_ela_fez_na_semana():
    from ia import Extracao

    item = {"data": "2026-12-05", "tipo": "entrada", "valor": 60.0, "escopo": "negocio",
            "categoria": "vendas", "pagamento": "pix", "descricao": "bolo"}
    nucleo, repo = pronta()
    uid = repo.usuarias["1"]
    repo.lancamentos = [
        # segunda-feira da mesma semana: conta
        {"id": "a", "usuaria_id": uid, "data": "2026-11-30", "tipo": "entrada", "valor": 420.0,
         "escopo": "negocio", "origem": "audio", "status": "confirmado"},
        # semana passada: não conta
        {"id": "b", "usuaria_id": uid, "data": "2026-11-29", "tipo": "entrada", "valor": 999.0,
         "escopo": "negocio", "origem": "audio", "status": "confirmado"},
        # veio do Open Finance: não foi ela que anotou
        {"id": "c", "usuaria_id": uid, "data": "2026-12-01", "tipo": "entrada", "valor": 50.0,
         "escopo": "negocio", "origem": "open_finance", "status": "confirmado"},
    ]
    nucleo.extrator = lambda texto, audio, hoje: Extracao(texto or "", [dict(item)])
    nucleo.responder(Entrada("1", "vendi 60 no pix"))
    r = nucleo.responder(Entrada("1", "👍"))
    assert "Essa semana você anotou 2 vendas, R$ 480,00. Isso entra na sua prova de renda." in r.texto


def test_gasto_nao_ganha_contagem_de_vendas():
    from ia import Extracao

    item = {"data": "2026-12-05", "tipo": "saida", "valor": 40.0, "escopo": "casa",
            "categoria": "familia", "pagamento": "pix", "descricao": "remédio do filho"}
    nucleo, _ = pronta()
    nucleo.extrator = lambda texto, audio, hoje: Extracao(texto or "", [dict(item)])
    nucleo.responder(Entrada("1", "paguei 40 de remédio do meu filho"))
    assert nucleo.responder(Entrada("1", "👍")).texto == textos.ANOTADO


# --- /start e menu ---

@pytest.mark.parametrize("mensagem", [None, "oi", "Menu", "bom dia!", "eai", "E aí?", "tudo bem?"])
def test_start_e_oi_mostram_a_trilha(mensagem):
    nucleo, _ = pronta()
    r = nucleo.responder(Entrada("1", mensagem))
    assert r.texto == textos.ola(textos.trilha(False, 0, False), textos.proximo_passo(False, 0, False))
    assert r.botoes[0] == textos.BOTAO_BANCO


def test_trilha_tem_3_passos():
    assert len(textos.trilha(False, 0, False).splitlines()) == 3


def test_botoes_do_menu():
    nucleo, _ = pronta()
    assert nucleo.responder(Entrada("1", textos.BOTAO_ANOTAR)).texto == textos.COMO_ANOTAR
    r = nucleo.responder(Entrada("1", textos.BOTAO_CREDITO))
    assert r.texto == textos.PEDIR_CNPJ and r.botoes == [textos.BOTAO_SEM_CNPJ]
    assert nucleo.responder(Entrada("1", textos.BOTAO_DUVIDAS)).texto == textos.SEM_DUVIDAS


def test_teclado_longo_fica_um_botao_por_linha():
    menu = _teclado(Resposta("x", list(textos.MENU)))
    assert [len(linha) for linha in menu.inline_keyboard] == [1] * len(textos.MENU)
    curto = _teclado(Resposta("x", [textos.BOTAO_CERTO, textos.BOTAO_CORRIGIR], "abc123"))
    assert [len(linha) for linha in curto.inline_keyboard] == [2]
    assert curto.inline_keyboard[0][0].callback_data == "abc123|" + textos.BOTAO_CERTO


# --- termos (texto da ajuda do painel, #25) ---

def test_pergunta_de_termo():
    assert termos.termo_perguntado("o que é das?") == "das"
    assert termos.termo_perguntado("que é o cet") == "cet"
    assert termos.termo_perguntado("o que significa prova de renda?") == "prova de renda"
    assert termos.termo_perguntado("vendi 3 bolos") is None


AJUDA = [{"grupo": "Impostos", "perguntas": [
    {"id": "das", "pergunta": "O que é o DAS?", "outros_nomes": ["DAS", "Imposto do MEI"],
     "resposta": ["É o boleto mensal do MEI.", ["Item um.", "Item dois."], "Pergunte no Sebrae."],
     "fontes": [{"nome": "Receita Federal", "url": "https://exemplo.gov.br/das", "conferido": "05/12/2026"}]},
    {"id": "capital-de-giro", "pergunta": "O que é capital de giro?", "outros_nomes": ["giro"],
     "resposta": ["Dinheiro para o dia a dia do negócio."]},
]}]


def test_termos_lidos_do_arquivo_da_ajuda(tmp_path):
    arq = tmp_path / "conteudo.json"
    arq.write_text(json.dumps(AJUDA), encoding="utf-8")
    indice = termos.carregar(arq)
    nucleo, _ = pronta(termos_ajuda=indice)
    das = nucleo.responder(Entrada("1", "O que é DAS?")).texto
    assert das.startswith("É o boleto mensal do MEI.")
    assert "• Item um.\n• Item dois." in das
    assert "Fonte: Receita Federal (https://exemplo.gov.br/das), conferido em 05/12/2026." in das
    assert nucleo.responder(Entrada("1", "o que é o imposto do mei?")).texto == das
    assert nucleo.responder(Entrada("1", "o que é capital de giro?")).texto == "Dinheiro para o dia a dia do negócio."
    assert nucleo.responder(Entrada("1", "o que é pronampe?")).texto == textos.TERMO_DESCONHECIDO


def test_le_o_arquivo_de_verdade_do_painel():
    """O caminho e o formato batem com o que o painel (#25) escreveu."""
    indice = termos.carregar()
    for termo in ("das", "mei", "cet", "fampe", "open finance", "nota de constancia"):
        assert termos.explicar(termo, indice), termo


def test_formato_desconhecido_nao_quebra(tmp_path):
    arq = tmp_path / "conteudo.json"
    arq.write_text(json.dumps([{"termo": "DAS", "texto": "formato antigo"}]), encoding="utf-8")
    assert termos.carregar(arq) == {}


def test_sem_arquivo_de_ajuda_nao_inventa(tmp_path):
    assert termos.carregar(tmp_path / "nao_existe.json") == {}
    nucleo, _ = pronta()
    assert nucleo.responder(Entrada("1", "o que é DAS?")).texto == textos.TERMO_DESCONHECIDO


@pytest.mark.parametrize("termo,esperado", [
    ("das", True), ("capital de giro", True), ("cadúnico", True),
    ("isso", False), ("esse pix", False), ("pix de 45", False),
    ("o dinheiro que entrou ontem na conta", False),
])
def test_parece_termo(termo, esperado):
    assert termos.parece_termo(termo) is esperado


@pytest.mark.parametrize("mensagem", ["o que é isso?", "o que é esse pix de 45?", "o que é esse pix?"])
def test_pergunta_sobre_a_conversa_nao_vira_termo(mensagem):
    # Não é termo: segue o fluxo normal (aqui, sem IA, o registro está desligado).
    nucleo, _ = pronta()
    assert nucleo.responder(Entrada("1", mensagem)).texto == textos.REGISTRO_DESLIGADO


# --- aviso do DAS (opcional) ---

def test_mei_ativa_recebe_a_pergunta_uma_vez():
    nucleo, _ = novo_cnpj(fora_do_ar=True)
    r = nucleo.responder(Entrada("1", DEMO))
    assert textos.PERGUNTA_AVISO_DAS in r.texto
    assert r.botoes == [textos.BOTAO_AVISO_SIM, textos.BOTAO_AVISO_NAO]
    r = nucleo.responder(Entrada("1", DEMO))
    assert textos.PERGUNTA_AVISO_DAS not in r.texto


def test_sem_pedir_nao_tem_aviso():
    nucleo, _ = pronta()
    r = nucleo.responder(Entrada("1", textos.COMANDO_AVISO_DAS))
    assert r.texto == textos.PERGUNTA_AVISO_DAS  # pergunta em vez de avisar
    assert nucleo.responder(Entrada("1", textos.BOTAO_AVISO_NAO)).texto == textos.AVISO_DAS_RECUSADO
    assert nucleo.responder(Entrada("1", textos.COMANDO_AVISO_DAS)).texto == textos.PERGUNTA_AVISO_DAS


def test_aviso_nao_diz_so_pague_e_oferece_opcoes():
    nucleo, _ = pronta()
    assert nucleo.responder(Entrada("1", textos.BOTAO_AVISO_SIM)).texto == textos.AVISO_DAS_LIGADO
    r = nucleo.responder(Entrada("1", textos.COMANDO_AVISO_DAS))
    assert "o DAS vence dia 20/12." in r.texto
    assert "Se o dinheiro estiver curto" in r.texto
    assert r.botoes == [textos.BOTAO_DAS_CURTO]
    r = nucleo.responder(Entrada("1", textos.BOTAO_DAS_CURTO))
    assert r.texto == textos.DAS_CURTO
    assert "cheque especial" in r.texto and textos.FONTE_DAS in r.texto
    assert nucleo.responder(Entrada("1", textos.COMANDO_PARAR_AVISO_DAS)).texto == textos.AVISO_DAS_PARADO
    assert nucleo.responder(Entrada("1", textos.COMANDO_AVISO_DAS)).texto == textos.PERGUNTA_AVISO_DAS


@pytest.mark.parametrize("hoje,esperado", [
    (date(2026, 12, 5), date(2026, 12, 20)),
    (date(2026, 12, 20), date(2026, 12, 20)),
    (date(2026, 12, 21), date(2027, 1, 20)),
    (date(2026, 3, 25), date(2026, 4, 20)),
])
def test_vencimento_das(hoje, esperado):
    assert textos.vencimento_das(hoje) == esperado


def test_apagar_desliga_o_aviso():
    nucleo, repo = pronta()
    nucleo.responder(Entrada("1", textos.BOTAO_AVISO_SIM))
    nucleo.responder(Entrada("1", textos.COMANDO_APAGAR))
    nucleo.responder(Entrada("1", textos.BOTAO_APAGAR))
    assert nucleo.avisar_das == set()


def test_comando_das_do_telegram_vira_texto_do_nucleo():
    assert COMANDOS["/das"] == textos.COMANDO_AVISO_DAS


# --- caminho guiado: nenhuma mensagem termina sem saída ---

class APIFalsa:
    def __init__(self, mapa, parcela=None):
        self.mapa, self.parcela = mapa, parcela

    def painel(self, usuaria_id):
        return {"mapa": self.mapa, "parcela": self.parcela, "resumo": {}}


def guiada(extrator=None, api=None):
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, extrator=extrator, hoje=lambda: HOJE, termos_ajuda={}, api=api)
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    return nucleo, repo, repo.usuarias["1"]


@pytest.mark.parametrize("mensagem", [
    textos.BOTAO_DUVIDAS,  # "não tenho nenhuma pergunta" não pode ser o fim
    "o que é pronampe?",  # termo que o bot não sabe
    textos.BOTAO_SEM_CNPJ,
    "certo",  # nada pendente
])
def test_toda_resposta_traz_proximo_passo(mensagem):
    nucleo, _, _ = guiada()
    r = nucleo.responder(Entrada("1", mensagem))
    assert r.botoes, f"sem saída depois de {mensagem!r}: {r.texto}"


def test_nao_entendi_mostra_o_que_o_bot_sabe_fazer():
    from ia import Extracao

    nucleo, _, _ = guiada(extrator=lambda texto, audio, hoje: Extracao(texto or "", []))
    r = nucleo.responder(Entrada("1", "qual a boa de hoje"))
    assert r.texto == textos.NAO_ENTENDI_VALOR
    assert r.botoes[0] == textos.BOTAO_BANCO and textos.BOTAO_ANOTAR in r.botoes


def test_respostas_que_esperam_ela_nao_trazem_botoes():
    nucleo, _, _ = guiada()
    assert nucleo.responder(Entrada("1", textos.BOTAO_ANOTAR)).botoes == []


def test_trilha_marca_o_que_ja_foi_feito():
    nucleo, repo, uid = guiada()
    repo.gravar_lancamentos([{"usuaria_id": uid, "origem": "open_finance", "data": "2026-11-01",
                              "tipo": "entrada", "valor": 50.0, "escopo": "duvida", "status": "pendente"}])
    r = nucleo.responder(Entrada("1", "menu"))
    assert "✅ 1. Ver quanto você vendeu" in r.texto
    assert "(1 Pix esperando você)" in r.texto
    assert textos.proximo_passo(True, 1, False) in r.texto
    assert r.botoes[0] == textos.BOTAO_DUVIDAS  # o passo 1 já foi: o botão dele some


def test_botoes_antigos_continuam_funcionando():
    nucleo, _, _ = guiada()
    assert nucleo.responder(Entrada("1", "🗂️ Responder dúvidas")).texto == textos.SEM_DUVIDAS
    assert nucleo.responder(Entrada("1", "🏢 Mandar meu CNPJ")).texto == textos.PEDIR_CNPJ


def test_sem_cnpj_mostra_o_mapa_sem_pressionar():
    nucleo, _, _ = guiada(api=APIFalsa(MAPA))
    r = nucleo.responder(Entrada("1", textos.BOTAO_SEM_CNPJ))
    assert r.texto.startswith(textos.SEM_CNPJ)
    assert "▫️ Acredita: falta estar no CadÚnico." in r.texto
    assert r.texto.endswith(textos.CREDITO_SEM_PRESSA)


def test_creditos_com_cnpj_pergunta_quanto_pedir():
    nucleo, repo, uid = guiada(api=APIFalsa(MAPA))
    repo.atualizar_cnpj(uid, "12345678000100", True)
    r = nucleo.responder(Entrada("1", textos.BOTAO_CREDITO))
    assert "✅ Fampe Mulher: você pode pedir." in r.texto
    assert r.texto.endswith(textos.PERGUNTA_VALOR) and r.botoes == [textos.BOTAO_AGORA_NAO]


# --- as perguntas depois do aceite: nome, o que vende, conta e CNPJ ---

def recem_chegada(api=None, painel_url=None):
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, hoje=lambda: HOJE, termos_ajuda={}, api=api, painel_url=painel_url)
    nucleo.responder(Entrada("1", "oi"))
    r = nucleo.responder(Entrada("1", "aceito"))
    return nucleo, repo, r


def pular_ate_a_conta(nucleo):
    nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))  # nome
    return nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))  # o que vende


def test_aceite_pergunta_nome_ramo_conta_e_cnpj():
    nucleo, repo, r = recem_chegada()
    uid = repo.usuarias["1"]
    assert r.texto == textos.PERGUNTA_NOME and r.botoes == [textos.BOTAO_PULAR_PERGUNTA]
    r = nucleo.responder(Entrada("1", "Joana"))
    assert r.texto == textos.pergunta_ramo("Joana") and r.texto.startswith("Prazer, Joana!")
    assert repo.situacao(uid)["nome"] == "Joana"  # vai para usuarias.nome: o painel mostra "Olá, Joana!"
    r = nucleo.responder(Entrada("1", textos.BOTAO_RAMO_BELEZA))
    assert r.texto == textos.RESPOSTA_RAMO + "\n\n" + textos.PERGUNTA_CONTA
    r = nucleo.responder(Entrada("1", textos.BOTAO_CONTA_MESMA))
    assert r.texto.startswith(textos.RESPOSTA_CONTA["mesma"])
    assert r.texto.endswith(textos.PERGUNTA_TEM_CNPJ)
    r = nucleo.responder(Entrada("1", textos.BOTAO_CNPJ_NAO_SEI))
    assert r.texto.startswith(textos.RESPOSTA_CNPJ["nao_sei"])  # "não sei" é acolhido, não é erro
    assert r.texto.endswith(textos.boas_vindas_curta("Joana"))  # legenda curta: o resto está na imagem
    assert r.imagem == IMAGEM_BOAS_VINDAS and r.imagem.exists()
    assert r.botoes == [textos.BOTAO_BANCO, textos.BOTAO_POR_QUE]  # foco no banco
    assert nucleo.perfil_inicial[uid] == {"ramo": "beleza", "conta": "mesma", "cnpj": "nao_sei"}


@pytest.mark.parametrize("escrito, nome", [
    ("joana", "Joana"), ("Me chama de Jô", "Jô"), ("meu nome é maria clara", "Maria"),
    ("sou a Dri!", "Dri"), ("pode me chamar de tati", "Tati"),
])
def test_le_o_nome_e_guarda_so_o_primeiro(escrito, nome):
    assert ler_nome(escrito) == nome


@pytest.mark.parametrize("escrito", ["oi", "certo", "não quero dizer", "vendi 50", "o que é DAS?", "👍",
                                     "hoje vendi muito bolo na feira", textos.BOTAO_ANOTAR])
def test_o_que_nao_e_nome_nao_vira_nome(escrito):
    assert ler_nome(escrito) is None


def test_nome_aparece_no_oi_e_no_fim_das_duvidas():
    nucleo, repo, _ = recem_chegada()
    nucleo.responder(Entrada("1", "Joana"))
    assert nucleo.responder(Entrada("1", "oi")).texto.startswith("Oi, Joana, que bom te ver!")
    assert textos.duvidas_fim("Joana").startswith("Pronto, separou tudo! ✅ Valeu, Joana!")


@pytest.mark.parametrize("escrito, ramo", [
    ("faço unha", "beleza"), ("vendo bolo de pote", "comida"), ("costura", "roupas"),
    ("faxina", "servicos"), ("sou professora de violão", "outro"), (textos.BOTAO_RAMO_OUTRO, "outro"),
])
def test_ramo_pelo_botao_ou_escrito(escrito, ramo):
    nucleo, repo, _ = recem_chegada()
    nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    nucleo.responder(Entrada("1", escrito))
    assert nucleo.perfil_inicial[repo.usuarias["1"]]["ramo"] == ramo


def test_exemplos_mudam_com_o_que_ela_vende():
    nucleo, _, _ = recem_chegada()
    nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    nucleo.responder(Entrada("1", textos.BOTAO_RAMO_BELEZA))
    r = nucleo.responder(Entrada("1", textos.BOTAO_ANOTAR))  # encerra as perguntas e vai ao que ela quer
    assert r.texto == textos.como_anotar("beleza")
    assert "escovas" in r.texto and "bolos" not in r.texto
    assert not r.botoes  # espera ela contar


def test_respostas_escritas_valem():
    nucleo, repo, _ = recem_chegada()
    pular_ate_a_conta(nucleo)
    nucleo.responder(Entrada("1", "não"))
    nucleo.responder(Entrada("1", "sim"))
    assert nucleo.perfil_inicial[repo.usuarias["1"]] == {"conta": "separadas", "cnpj": "sim"}


def test_da_para_pular_todas():
    nucleo, repo, _ = recem_chegada()
    r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    assert r.texto == textos.pergunta_ramo(None)  # sem "Prazer"
    r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    assert r.texto == textos.PERGUNTA_CONTA
    r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    assert r.texto == textos.PERGUNTA_TEM_CNPJ
    r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    assert r.texto == textos.boas_vindas_curta(None)
    assert nucleo.perfil_inicial[repo.usuarias["1"]] == {}
    assert repo.situacao(repo.usuarias["1"])["nome"] is None


@pytest.mark.parametrize("mensagem", [textos.BOTAO_ANOTAR, "vendi 3 bolos, 60 no pix", "o que é DAS?", "ajuda"])
def test_mandar_outra_coisa_encerra_as_perguntas(mensagem):
    nucleo, _, _ = recem_chegada()
    nucleo.responder(Entrada("1", mensagem))  # foi direto ao que queria
    assert not nucleo.apresentando


def test_quem_disse_que_nao_tem_cnpj_nao_e_perguntado_de_novo():
    nucleo, _, _ = recem_chegada(api=APIFalsa(MAPA))
    pular_ate_a_conta(nucleo)
    nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    nucleo.responder(Entrada("1", textos.BOTAO_CNPJ_NAO))
    r = nucleo.responder(Entrada("1", textos.BOTAO_CREDITO))
    assert r.texto.startswith(textos.SEM_CNPJ)  # vai direto ao que dá para fazer sem CNPJ


# --- o que o bot faz, e o painel, logo de cara ---

def test_boas_vindas_em_imagem_com_painel_e_ajuda():
    nucleo, _, _ = recem_chegada(painel_url="http://painel/")
    pular_ate_a_conta(nucleo)
    nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    assert r.imagem == IMAGEM_BOAS_VINDAS
    assert len(r.texto) <= MAX_LEGENDA  # cabe na legenda da foto
    assert r.botoes == [textos.BOTAO_BANCO, textos.BOTAO_POR_QUE]  # só o banco e o "por que"
    for passo in ["1. Conectar seu banco", "2. Separar negócio e casa", "3. Ver os créditos"]:
        assert passo in r.texto  # a legenda diz o que a imagem mostra (leitor de tela)


def test_sem_imagem_volta_ao_texto_completo(monkeypatch):
    monkeypatch.setattr(nucleo_mod, "IMAGEM_BOAS_VINDAS", Path("nao_existe.png"))
    nucleo, repo, _ = recem_chegada(painel_url="http://painel/")
    pular_ate_a_conta(nucleo)
    nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    uid = repo.usuarias["1"]
    assert r.imagem is None
    assert "Meu objetivo:" in r.texto
    assert "o que é DAS?" in r.texto  # dá para tirar dúvidas no chat
    assert f"http://painel/?id={uid}" in r.texto  # e abrir o painel desde o começo
    assert textos.trilha(False, 0, False) in r.texto
    assert r.botoes == [textos.BOTAO_BANCO, textos.BOTAO_POR_QUE]


def test_venda_anotada_avisa_que_ja_esta_no_painel():
    def extrator(texto, audio, hoje):
        return Extracao(transcricao="", itens=[{"data": HOJE.isoformat(), "tipo": "entrada", "valor": 60.0,
                                "pagamento": "pix", "escopo": "negocio", "descricao": "3 bolos"}])
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, extrator=extrator, hoje=lambda: HOJE, termos_ajuda={}, painel_url="http://painel/")
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    nucleo.responder(Entrada("1", "vendi 3 bolos, 60 no pix"))
    r = nucleo.responder(Entrada("1", textos.BOTAO_CERTO))
    assert textos.JA_NO_PAINEL in r.texto
    assert textos.BOTAO_PAINEL in r.botoes


@pytest.mark.parametrize("mensagem", ["ajuda", "o que você faz?", "Como funciona?", textos.BOTAO_AJUDA])
def test_ajuda_mostra_tudo_o_que_o_bot_faz(mensagem):
    nucleo, _ = pronta()
    r = nucleo.responder(Entrada("1", mensagem))
    assert r.texto == textos.o_que_eu_faco(None)
    assert r.botoes  # e não termina sem saída


def test_menu_tem_o_botao_de_ajuda():
    nucleo, _ = pronta()
    assert nucleo.responder(Entrada("1", "oi")).botoes[-1] == textos.BOTAO_AJUDA


# --- "Por que isso me ajuda?": letramento em pedaços pequenos ---

@pytest.mark.parametrize("mensagem", [textos.BOTAO_POR_QUE, "por que?", "pq", "Por que isso é importante?"])
def test_por_que_explica_e_oferece_assuntos(mensagem):
    nucleo, _ = pronta()
    r = nucleo.responder(Entrada("1", mensagem))
    assert r.texto == textos.POR_QUE
    assert r.botoes == textos.TEMAS_POR_QUE


@pytest.mark.parametrize("tema", textos.TEMAS_POR_QUE)
def test_cada_assunto_traz_o_proximo_passo_e_os_outros_assuntos(tema):
    nucleo, _ = pronta()
    r = nucleo.responder(Entrada("1", tema))
    assert r.texto.startswith(textos.TEXTO_TEMA[tema])
    assert r.botoes[0] == textos.BOTAO_BANCO  # o próximo passo da trilha
    assert tema not in r.botoes and len(r.botoes) == 1 + len(textos.TEMAS_POR_QUE) - 1


def test_assunto_painel_traz_o_link():
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, hoje=lambda: HOJE, termos_ajuda={}, painel_url="http://painel/")
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    r = nucleo.responder(Entrada("1", textos.BOTAO_TEMA_PAINEL))
    assert f"http://painel/?id={repo.usuarias['1']}" in r.texto


def test_por_que_esta_no_menu_na_ajuda_e_nas_boas_vindas():
    nucleo, _ = pronta()
    assert textos.BOTAO_POR_QUE in nucleo.responder(Entrada("1", "oi")).botoes
    assert textos.BOTAO_POR_QUE in nucleo.responder(Entrada("1", "ajuda")).botoes
    nucleo, _, _ = recem_chegada()
    for _ in range(4):
        r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR_PERGUNTA))
    assert r.botoes == [textos.BOTAO_BANCO, textos.BOTAO_POR_QUE]


def test_por_que_nao_vira_nome():
    assert ler_nome("por que") is None and ler_nome("pq") is None
