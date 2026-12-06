import textos
from nucleo import Entrada, Nucleo
from repositorio import RepositorioMemoria


def novo():
    repo = RepositorioMemoria()
    return Nucleo(repo), repo


def aceita():
    nucleo, repo = novo()
    nucleo.responder(Entrada(contato="1", texto="oi"))
    nucleo.responder(Entrada(contato="1", texto="aceito"))
    return nucleo, repo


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
    assert r.texto == textos.boas_vindas(textos.trilha(False, 0, False))
    assert r.botoes[0] == textos.BOTAO_BANCO  # o primeiro passo vem primeiro
    assert "1" in repo.usuarias


def test_aceite_escrito_com_pontuacao():
    nucleo, repo = novo()
    nucleo.responder(Entrada(contato="1", texto="oi"))
    nucleo.responder(Entrada(contato="1", texto="  Aceito! "))
    assert "1" in repo.usuarias


def test_depois_do_aceite_nao_pede_de_novo():
    nucleo, _ = aceita()
    r = nucleo.responder(Entrada(contato="1", texto="oi"))
    assert r.texto != textos.CONSENTIMENTO


def test_consentimento_diz_que_usa_ia_e_como_apagar():
    assert "IA do Google" in textos.CONSENTIMENTO
    assert textos.COMANDO_APAGAR in textos.CONSENTIMENTO
    assert "não passo para ninguém" not in textos.CONSENTIMENTO


def test_consentimento_avisa_do_cnpj():
    # O CNPJ é gravado em usuarias e consultado na BrasilAPI (#5).
    assert "CNPJ" in textos.CONSENTIMENTO
    assert "BrasilAPI" in textos.CONSENTIMENTO


def test_primeira_mensagem_ok_nao_conta_como_aceite():
    # Ela precisa ver o texto do consentimento antes de aceitar.
    for palavra in ("ok", "sim", "aceito"):
        nucleo, repo = novo()
        r = nucleo.responder(Entrada(contato="1", texto=palavra))
        assert r.texto == textos.CONSENTIMENTO, palavra
        assert repo.usuarias == {}, palavra


def test_depois_de_apagar_precisa_ver_o_consentimento_de_novo():
    nucleo, repo = aceita()
    nucleo.responder(Entrada(contato="1", texto="apagar meus dados"))
    nucleo.responder(Entrada(contato="1", texto=textos.BOTAO_APAGAR))
    r = nucleo.responder(Entrada(contato="1", texto="ok"))
    assert r.texto == textos.CONSENTIMENTO
    assert repo.usuarias == {}


def test_lembrete_vem_junto_e_nao_descarta_a_mensagem():
    nucleo, _ = aceita()
    r = nucleo.responder(Entrada(contato="1", texto="me mandaram um código do banco por SMS"))
    assert r.texto.endswith(textos.LEMBRETE_SENHA)
    assert r.texto != textos.LEMBRETE_SENHA  # a resposta normal veio antes


def test_codigo_de_barras_nao_e_golpe():
    nucleo, _ = aceita()
    r = nucleo.responder(Entrada(contato="1", texto="paguei o boleto, o código de barras tava borrado, deu 81,90"))
    assert textos.LEMBRETE_SENHA not in r.texto


def test_termos_de_golpe():
    from nucleo import MENCIONA_SENHA
    for frase in ("qual a senha?", "chegou um token", "código de verificação", "codigo do sms", "códigos de segurança"):
        assert MENCIONA_SENHA.search(frase), frase
    for frase in ("código de barras", "código do produto", "vendi 3 bolos"):
        assert not MENCIONA_SENHA.search(frase), frase


def test_apagar_pede_confirmacao_e_apaga():
    nucleo, repo = aceita()
    repo.gravar_lancamentos([{"usuaria_id": repo.usuarias["1"], "valor": 60}])
    r = nucleo.responder(Entrada(contato="1", texto="Apagar meus dados"))
    assert r.botoes == [textos.BOTAO_APAGAR, textos.BOTAO_CANCELAR]
    assert "1" in repo.usuarias  # ainda não apagou
    r = nucleo.responder(Entrada(contato="1", texto=textos.BOTAO_APAGAR))
    assert r.texto == textos.DADOS_APAGADOS
    assert repo.usuarias == {} and repo.lancamentos == []
    # Depois de apagar, volta ao começo: pede consentimento de novo.
    assert nucleo.responder(Entrada(contato="1", texto="oi")).texto == textos.CONSENTIMENTO


def test_apagar_cancelado():
    nucleo, repo = aceita()
    nucleo.responder(Entrada(contato="1", texto="apagar meus dados"))
    r = nucleo.responder(Entrada(contato="1", texto=textos.BOTAO_CANCELAR))
    assert r.texto == textos.APAGAR_CANCELADO
    assert "1" in repo.usuarias


def test_outra_mensagem_depois_do_pedido_nao_apaga():
    nucleo, repo = aceita()
    nucleo.responder(Entrada(contato="1", texto="apagar meus dados"))
    nucleo.responder(Entrada(contato="1", texto="vendi 60 no pix"))
    # O botão antigo não vale mais: precisa pedir de novo.
    nucleo.responder(Entrada(contato="1", texto=textos.BOTAO_APAGAR))
    assert "1" in repo.usuarias
