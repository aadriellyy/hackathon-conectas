from datetime import date

import duvidas
import textos
from ia import IAOcupada
from nucleo import Entrada, Nucleo
from repositorio import RepositorioMemoria

HOJE = date(2026, 12, 5)


def lanc(id_, data, tipo, valor, contraparte, pagamento="pix"):
    return {"id": id_, "data": data, "tipo": tipo, "valor": valor, "escopo": "duvida",
            "status": "pendente", "categoria": "outros", "pagamento": pagamento,
            "contraparte": contraparte, "descricao": "Pix", "origem": "open_finance"}


def joana(classificador=None):
    """Como no banco: 3 dúvidas do Open Finance simulado."""
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, extrator=None, hoje=lambda: HOJE, classificador=classificador)
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    uid = repo.usuarias["1"]
    repo.lancamentos = [
        {**lanc("a", "2025-12-24", "saida", 120.0, "pessoa_1"), "usuaria_id": uid},
        {**lanc("b", "2026-08-06", "saida", 30.0, "cliente_47"), "usuaria_id": uid},
        {**lanc("c", "2026-11-21", "entrada", 45.0, "cliente_47"), "usuaria_id": uid},
        {**lanc("d", "2026-11-01", "entrada", 80.0, "cliente_2"), "usuaria_id": uid,
         "escopo": "negocio", "status": "confirmado"},
    ]
    return nucleo, repo


def estado(repo):
    return {l["id"]: (l["escopo"], l["status"]) for l in repo.lancamentos}


# --- texto da pergunta e resposta escrita ---

def test_texto_pergunta():
    t = duvidas.texto_pergunta(lanc("c", "2026-11-21", "entrada", 45.0, "cliente_47"), 1, 3)
    assert t == "Pergunta 1 de 3:\nPix de R$ 45,00 recebido do cliente_47 em 21/11.\nFoi venda ou coisa da casa?"
    t = duvidas.texto_pergunta(lanc("b", "2026-08-06", "saida", 30.0, None), 1, 1)
    assert t == "Pix de R$ 30,00 pago em 06/08.\nFoi gasto do negócio ou da casa?"


def test_gaveta_do_texto():
    assert duvidas.gaveta_do_texto("foi venda") == "negocio"
    assert duvidas.gaveta_do_texto("era da casa") == "casa"
    assert duvidas.gaveta_do_texto("minha mãe que mandou") == "casa"
    assert duvidas.gaveta_do_texto("vendi 60 no pix") is None  # tem valor: lançamento novo
    assert duvidas.gaveta_do_texto("não sei") is None
    assert duvidas.gaveta_do_texto("venda pra família") is None  # ambíguo
    # Negação: a palavra "venda" ou "casa" não decide sozinha.
    assert duvidas.gaveta_do_texto("não foi venda") is None
    assert duvidas.gaveta_do_texto("nao é da casa") is None
    assert duvidas.gaveta_do_texto("nem foi cliente") is None


# --- fluxo ---

def test_tres_perguntas_pelos_botoes_e_banco_atualizado():
    nucleo, repo = joana()
    r1 = nucleo.responder(Entrada("1", "dúvidas"))
    assert r1.texto.startswith("Pergunta 1 de 3:\nPix de R$ 45,00 recebido do cliente_47 em 21/11.")
    assert r1.botoes == [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_PULAR]

    r2 = nucleo.responder(Entrada("1", textos.BOTAO_NEGOCIO, ref=r1.ref))
    assert r2.texto.startswith("Anotado como negócio.")
    assert "Pergunta 2 de 3:\nPix de R$ 30,00 enviado para cliente_47 em 06/08." in r2.texto

    r3 = nucleo.responder(Entrada("1", textos.BOTAO_NEGOCIO, ref=r2.ref))
    assert "Pergunta 3 de 3:\nPix de R$ 120,00 enviado para pessoa_1 em 24/12." in r3.texto

    r4 = nucleo.responder(Entrada("1", textos.BOTAO_CASA, ref=r3.ref))
    assert textos.DUVIDAS_FIM in r4.texto
    # Nunca termina sem saída: aponta o próximo passo e traz o botão dele.
    assert textos.proximo_passo(True, 0, False) in r4.texto
    assert r4.botoes[0] == textos.BOTAO_CREDITO
    assert estado(repo) == {"a": ("casa", "confirmado"), "b": ("negocio", "confirmado"),
                            "c": ("negocio", "confirmado"), "d": ("negocio", "confirmado")}


def test_resposta_escrita():
    nucleo, repo = joana()
    nucleo.responder(Entrada("1", "perguntas"))
    nucleo.responder(Entrada("1", "foi venda"))
    assert estado(repo)["c"] == ("negocio", "confirmado")


def test_resposta_por_audio_usa_a_ia():
    chamadas = []

    def classificador(texto, audio, pergunta):
        chamadas.append((texto, audio, pergunta))
        return "casa"

    nucleo, repo = joana(classificador)
    nucleo.responder(Entrada("1", "dúvidas"))
    r = nucleo.responder(Entrada("1", audio=b"ogg"))
    assert r.texto.startswith("Anotado como casa.")
    assert estado(repo)["c"] == ("casa", "confirmado")
    assert chamadas[0][1] == b"ogg" and "cliente_47" in chamadas[0][2]


def test_resposta_com_nao_vai_para_a_ia():
    chamadas = []

    def classificador(texto, audio, pergunta):
        chamadas.append(texto)
        return "casa"

    nucleo, repo = joana(classificador)
    nucleo.responder(Entrada("1", "dúvidas"))
    nucleo.responder(Entrada("1", "não foi venda"))
    assert chamadas == ["não foi venda"]
    assert estado(repo)["c"] == ("casa", "confirmado")


def test_resposta_com_nao_sem_ia_pergunta_de_novo():
    nucleo, repo = joana()
    nucleo.responder(Entrada("1", "dúvidas"))
    r = nucleo.responder(Entrada("1", "não foi venda"))
    assert r.texto == textos.NAO_ENTENDI_GAVETA
    assert estado(repo)["c"] == ("duvida", "pendente")


def test_texto_que_nao_e_resposta_pede_de_novo():
    nucleo, repo = joana(lambda t, a, p: None)
    r1 = nucleo.responder(Entrada("1", "dúvidas"))
    r = nucleo.responder(Entrada("1", "hmm deixa eu lembrar"))
    assert r.texto == textos.NAO_ENTENDI_GAVETA
    assert r.ref == r1.ref  # os botões continuam valendo
    assert estado(repo)["c"] == ("duvida", "pendente")


def test_ia_ocupada_na_resposta():
    def ocupada(t, a, p):
        raise IAOcupada()

    nucleo, repo = joana(ocupada)
    nucleo.responder(Entrada("1", "dúvidas"))
    assert nucleo.responder(Entrada("1", audio=b"ogg")).texto == textos.IA_OCUPADA
    assert estado(repo)["c"] == ("duvida", "pendente")


def test_pular_e_depois_perguntar_de_novo():
    nucleo, repo = joana()
    r = nucleo.responder(Entrada("1", "dúvidas"))
    for _ in range(3):
        r = nucleo.responder(Entrada("1", textos.BOTAO_PULAR, ref=r.ref))
    assert r.texto == textos.DUVIDAS_PULADAS
    assert estado(repo)["c"] == ("duvida", "pendente")
    # Na próxima rodada, as puladas voltam.
    assert nucleo.responder(Entrada("1", "dúvidas")).texto.startswith("Pergunta 1 de 3:")


def test_botao_de_pergunta_antiga():
    nucleo, repo = joana()
    r1 = nucleo.responder(Entrada("1", "dúvidas"))
    nucleo.responder(Entrada("1", textos.BOTAO_NEGOCIO, ref=r1.ref))
    r = nucleo.responder(Entrada("1", textos.BOTAO_CASA, ref=r1.ref))
    assert r.texto == textos.PERGUNTA_ANTIGA
    assert estado(repo)["c"] == ("negocio", "confirmado")  # não sobrescreveu


def test_sem_duvidas():
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo)
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    assert nucleo.responder(Entrada("1", "dúvidas")).texto == textos.SEM_DUVIDAS


def test_start_oferece_as_perguntas():
    nucleo, _ = joana()
    r = nucleo.responder(Entrada("1", None))  # /start
    assert "(3 Pix esperando você)" in r.texto
    assert textos.BOTAO_DUVIDAS in r.botoes
    assert nucleo.responder(Entrada("1", textos.BOTAO_DUVIDAS)).texto.startswith("Pergunta 1 de 3:")
    assert nucleo.responder(Entrada("1", textos.BOTAO_RESPONDER)).texto.startswith("Pergunta 1 de 3:")


def test_venda_no_meio_das_perguntas_vira_lancamento():
    from ia import Extracao

    item = {"data": "2026-12-05", "tipo": "entrada", "valor": 60.0, "escopo": "negocio",
            "categoria": "vendas", "pagamento": "pix", "descricao": "bolo"}
    nucleo, repo = joana(lambda t, a, p: None)
    nucleo.extrator = lambda texto, audio, hoje: Extracao(texto or "", [dict(item)])
    nucleo.responder(Entrada("1", "dúvidas"))
    r = nucleo.responder(Entrada("1", "vendi 60 no pix"))
    assert "Entrou R$ 60,00" in r.texto  # virou resumo, não resposta
    assert estado(repo)["c"] == ("duvida", "pendente")
    r = nucleo.responder(Entrada("1", "👍"))
    # Depois de anotar, oferece de novo as 3 perguntas.
    assert textos.oferta_duvidas(3) in r.texto
