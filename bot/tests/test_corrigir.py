"""Corrigir a gaveta pelo link "Está errado?" do painel: t.me/<bot>?start=corrigir_<id>."""

import textos
from nucleo import Entrada, Nucleo
from repositorio import RepositorioMemoria

LUZ = {"id": "11111111-2222-3333-4444-555555555555", "data": "2026-11-10", "tipo": "saida",
       "valor": 98.0, "pagamento": "boleto", "contraparte": None, "descricao": "Conta de luz",
       "escopo": "casa", "origem": "open_finance", "status": "confirmado"}


def com_lancamento(lanc=LUZ):
    repo = RepositorioMemoria()
    nucleo = Nucleo(repo, termos_ajuda={})
    nucleo.responder(Entrada("1", "oi"))
    nucleo.responder(Entrada("1", "aceito"))
    uid = repo.usuarias["1"]
    repo.lancamentos.append({**lanc, "usuaria_id": uid})
    return nucleo, repo, uid


def link(lanc=LUZ):
    return textos.PREFIXO_CORRIGIR + lanc["id"]


def test_link_do_painel_pergunta_com_a_gaveta_de_hoje():
    nucleo, _, _ = com_lancamento()
    r = nucleo.responder(Entrada("1", link()))
    assert r.texto == ("Boleto de R$ 98,00 pago (Conta de luz) em 10/11.\n"
                       "Hoje está como casa. Foi do negócio ou da casa?")
    assert r.botoes == [textos.BOTAO_NEGOCIO, textos.BOTAO_CASA, textos.BOTAO_DEIXAR]


def test_corrige_so_a_gaveta_e_o_valor_continua_verificado():
    nucleo, repo, uid = com_lancamento()
    r = nucleo.responder(Entrada("1", link()))
    r = nucleo.responder(Entrada("1", textos.BOTAO_NEGOCIO, ref=r.ref))
    assert r.texto == textos.corrigido("negocio", "open_finance")
    assert "verificados" in r.texto
    lanc = repo.lancamento(uid, LUZ["id"])
    assert (lanc["escopo"], lanc["valor"], lanc["origem"]) == ("negocio", 98.0, "open_finance")
    assert r.botoes  # e não termina sem saída


def test_deixar_como_esta_nao_muda_nada():
    nucleo, repo, uid = com_lancamento()
    r = nucleo.responder(Entrada("1", link()))
    assert nucleo.responder(Entrada("1", textos.BOTAO_DEIXAR, ref=r.ref)).texto == textos.CORRECAO_MANTIDA
    assert repo.lancamento(uid, LUZ["id"])["escopo"] == "casa"


def test_resposta_escrita_tambem_vale():
    nucleo, repo, uid = com_lancamento()
    nucleo.responder(Entrada("1", link()))
    nucleo.responder(Entrada("1", "foi do negócio"))
    assert repo.lancamento(uid, LUZ["id"])["escopo"] == "negocio"


def test_duvida_corrigida_sai_das_perguntas():
    nucleo, repo, uid = com_lancamento({**LUZ, "escopo": "duvida", "status": "pendente"})
    r = nucleo.responder(Entrada("1", link()))
    assert "Hoje está como a confirmar." in r.texto
    nucleo.responder(Entrada("1", textos.BOTAO_CASA, ref=r.ref))
    assert repo.listar_duvidas(uid) == []


def test_lancamento_de_outra_pessoa_nao_aparece():
    nucleo, repo, _ = com_lancamento()
    repo.lancamentos[0]["usuaria_id"] = "outra-pessoa"
    assert nucleo.responder(Entrada("1", link())).texto == textos.CORRECAO_NAO_ACHEI
    nucleo.responder(Entrada("1", textos.BOTAO_NEGOCIO))
    assert repo.lancamentos[0]["escopo"] == "casa"


def test_botao_antigo_nao_corrige_de_novo():
    nucleo, repo, uid = com_lancamento()
    r = nucleo.responder(Entrada("1", link()))
    nucleo.responder(Entrada("1", textos.BOTAO_NEGOCIO, ref=r.ref))
    assert nucleo.responder(Entrada("1", textos.BOTAO_CASA, ref=r.ref)).texto == textos.PERGUNTA_ANTIGA
    assert repo.lancamento(uid, LUZ["id"])["escopo"] == "negocio"


def test_mandar_outra_coisa_deixa_a_correcao_de_lado():
    nucleo, repo, uid = com_lancamento()
    nucleo.responder(Entrada("1", link()))
    assert nucleo.responder(Entrada("1", textos.BOTAO_ANOTAR)).texto == textos.COMO_ANOTAR
    assert not nucleo.corrigindo
    assert repo.lancamento(uid, LUZ["id"])["escopo"] == "casa"


def test_canal_entrega_o_link_do_start_para_o_nucleo():
    import asyncio
    from types import SimpleNamespace

    from canal_telegram import CanalTelegram

    recebidas = []
    canal = CanalTelegram.__new__(CanalTelegram)

    async def responder(update, context, entrada):
        recebidas.append(entrada.texto)

    canal._responder = responder
    for texto in [f"/start {link()}", "/start", "/start outra_coisa", "/das"]:
        msg = SimpleNamespace(text=texto, voice=None, audio=None)
        update = SimpleNamespace(effective_message=msg, effective_chat=SimpleNamespace(id=1))
        asyncio.run(canal._ao_receber(update, None))
    assert recebidas == [link(), None, None, textos.COMANDO_AVISO_DAS]
