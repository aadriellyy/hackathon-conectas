import textos
from nucleo import Entrada, Nucleo
from repositorio import RepositorioMemoria


def novo():
    repo = RepositorioMemoria()
    return Nucleo(repo), repo


def test_primeira_mensagem_pede_consentimento_e_nao_guarda_nada():
    nucleo, repo = novo()
    r = nucleo.responder(Entrada(contato="1", texto="oi"))
    assert r.texto == textos.CONSENTIMENTO
    assert r.botoes == [textos.BOTAO_ACEITO]
    assert "nunca peço senha" in r.texto
    assert repo.usuarias == {}


def test_audio_antes_do_aceite_nao_guarda_nada():
    nucleo, repo = novo()
    r = nucleo.responder(Entrada(contato="1", audio=b"ogg"))
    assert r.texto == textos.CONSENTIMENTO
    assert repo.usuarias == {}


def test_aceite_pelo_botao_cria_usuaria():
    nucleo, repo = novo()
    nucleo.responder(Entrada(contato="1", texto="oi"))
    r = nucleo.responder(Entrada(contato="1", texto=textos.BOTAO_ACEITO))
    assert r.texto == textos.BOAS_VINDAS
    assert "1" in repo.usuarias


def test_aceite_escrito_com_pontuacao():
    nucleo, repo = novo()
    nucleo.responder(Entrada(contato="1", texto="  Aceito! "))
    assert "1" in repo.usuarias


def test_depois_do_aceite_nao_pede_de_novo():
    nucleo, _ = novo()
    nucleo.responder(Entrada(contato="1", texto="aceito"))
    r = nucleo.responder(Entrada(contato="1", texto="oi"))
    assert r.texto != textos.CONSENTIMENTO


def test_lembrete_quando_fala_de_senha():
    nucleo, _ = novo()
    nucleo.responder(Entrada(contato="1", texto="aceito"))
    r = nucleo.responder(Entrada(contato="1", texto="qual a senha?"))
    assert r.texto == textos.LEMBRETE_SENHA
