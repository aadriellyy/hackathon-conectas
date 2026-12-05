"""Textos que a usuária lê. Português simples, frases curtas."""

BOTAO_ACEITO = "Aceito"
COMANDO_APAGAR = "apagar meus dados"
BOTAO_APAGAR = "Apagar tudo"
BOTAO_CANCELAR = "Cancelar"

CONSENTIMENTO = (
    "Oi! Eu sou o Caixa no Zap. 👋\n"
    "Eu ajudo você a organizar o caixa do seu negócio "
    "e a mostrar para o banco que você é boa pagadora.\n\n"
    "Antes de começar:\n"
    "• Eu guardo o que você me contar sobre vendas e gastos.\n"
    "• Não guardo o nome dos seus clientes.\n"
    "• Se você me mandar seu CNPJ, eu guardo o número e confiro na Receita "
    "por um serviço público na internet (BrasilAPI).\n"
    "• Para entender seus áudios e mensagens, uso uma IA do Google. "
    "Nesta versão de teste, o Google pode usar o que você manda para melhorar a IA dele.\n"
    "• Seus dados não são vendidos.\n"
    f"• Para apagar tudo, é só escrever: {COMANDO_APAGAR}\n\n"
    "⚠️ Eu nunca peço senha, código do banco ou código que chega por SMS. "
    "Se alguém pedir em meu nome, é golpe.\n\n"
    f"Para continuar, toque em \"{BOTAO_ACEITO}\" ou escreva aceito."
)

BOAS_VINDAS = (
    "Combinado! ✅\n"
    "Agora é só me contar o que entrou e o que saiu. "
    "Pode escrever ou mandar áudio.\n"
    "Exemplo: \"vendi 3 bolos, 60 no Pix\".\n\n"
    "Se você tem CNPJ, me mande o número: eu confiro na Receita se você é MEI "
    "e vejo quais programas de crédito estão liberados para você."
)

AINDA_SEM_ACEITE = (
    "Preciso do seu aceite antes de guardar qualquer coisa.\n"
    f"Toque em \"{BOTAO_ACEITO}\" ou escreva aceito."
)

LEMBRETE_SENHA = (
    "🔒 Lembrete: eu nunca peço senha nem código do banco ou do SMS. "
    "Não mande para ninguém."
)

CONFIRMAR_APAGAR = (
    "Isso apaga tudo o que você me contou e não dá para desfazer.\n"
    f"Para confirmar, toque em \"{BOTAO_APAGAR}\"."
)

DADOS_APAGADOS = "Pronto, apaguei tudo. Se quiser voltar, é só mandar oi."

APAGAR_CANCELADO = "Tudo bem, não apaguei nada."

ERRO_GERAL = "Ops, algo deu errado do meu lado. Tente de novo daqui a pouco."

# Registro por áudio e texto (issue #3)

BOTAO_CERTO = "👍 Certo"
BOTAO_CORRIGIR = "✏️ Corrigir"
BOTAO_NEGOCIO = "💼 Negócio"
BOTAO_CASA = "🏠 Casa"

RESUMO_ANTIGO = (
    "Esse resumo é antigo e eu não gravei nada dele. "
    "Confira o último resumo que mandei."
)

ANOTADO_COM_DUVIDA = (
    "Anotado! ✅\n"
    "Depois eu pergunto se o que ficou em dúvida foi do negócio ou da casa."
)

IA_OCUPADA = (
    "Estou com muita gente falando comigo agora. 😅\n"
    "Me manda de novo daqui a 1 minuto?"
)

REGISTRO_DESLIGADO = "Ainda não consigo anotar valores. Tente de novo mais tarde."

NAO_ENTENDI_VALOR = (
    "Não achei nenhum valor nessa mensagem. 🤔\n"
    "Tente assim: \"vendi 3 bolos, 60 no Pix\" "
    "ou \"paguei 80 de juros do cartão\"."
)

ANOTADO = "Anotado! ✅ Pode mandar o próximo quando quiser."

PEDIR_CORRECAO = (
    "Tudo bem. Me conte de novo, do jeito certo.\n"
    "Pode ser por escrito ou por áudio."
)

NADA_PENDENTE = "Não tenho nada esperando confirmação. Me conte uma venda ou um gasto."

# Duas gavetas: perguntas sobre o que ficou em dúvida (issue #4)

BOTAO_RESPONDER = "Responder"
BOTAO_PULAR = "Pular"
PALAVRAS_DUVIDAS = {"dúvidas", "duvidas", "dúvida", "duvida", "perguntas", "pergunta"}


def oferta_duvidas(n: int) -> str:
    if n == 1:
        return "Tenho 1 pergunta rápida sobre o seu extrato. Toque em \"Responder\" quando puder."
    return f"Tenho {n} perguntas rápidas sobre o seu extrato. Toque em \"Responder\" quando puder."


OLA = "Oi! Me conte uma venda ou um gasto. Pode escrever ou mandar áudio."

SEM_DUVIDAS ="Não tenho nenhuma pergunta para você agora. Pode me contar uma venda ou um gasto."

DUVIDAS_FIM = "Pronto, respondeu tudo! ✅ Seu painel já está atualizado."

DUVIDAS_PULADAS = (
    "Por agora é só. As que você pulou ficam para depois: "
    "é só escrever \"dúvidas\" quando quiser responder."
)

PERGUNTA_ANTIGA ="Essa pergunta já foi respondida ou pulada."

NAO_ENTENDI_GAVETA = "Não entendi. Foi do negócio ou da casa? Pode tocar num botão."

_GAVETA = {"negocio": "negócio", "casa": "casa"}


def anotado_gaveta(escopo: str) -> str:
    return f"Anotado como {_GAVETA[escopo]}. ✅"


# CNPJ e programa liberado (issue #5)

CNPJ_DIGITO_ERRADO = "Esse CNPJ tem algum número errado. Confere e me manda de novo?"
CNPJ_NAO_ACHEI = "Não achei esse CNPJ na Receita. Confere os números e me manda de novo?"
CNPJ_FALHOU = "Não consegui consultar a Receita agora. Tente de novo daqui a pouco."
CNPJ_NAO_ATIVO = (
    "Seu CNPJ aparece como {situacao} na Receita.\n"
    "Para pedir os programas de crédito, ele precisa estar ativo. "
    "Você pode regularizar no Portal do Empreendedor (gov.br/mei)."
)
CNPJ_NAO_MEI = (
    "Seu CNPJ está ativo, mas não aparece como MEI.\n"
    "Alguns programas de crédito são só para MEI. Os outros eu mostro no seu painel."
)
MEI_ATIVA = "Confirmei na Receita: você é MEI ativa. ✅"
MEI_ATIVA_SEM_MAPA = (
    MEI_ATIVA + "\nIsso abre portas para crédito mais barato. "
    "Logo eu te mostro os programas que você pode pedir."
)


# Regra do projeto: se a fonte oficial não diz a taxa, é isto que aparece.
TAXA_SEM_FONTE = "taxa definida pelo banco, peça o CET"


def programa_liberado(prog: dict, detalhes: dict | None) -> str:
    """prog vem do mapa da API; detalhes, do api/programas.json. Nada aqui é inventado."""
    linhas = [f"🎉 Você é MEI ativa: o {prog['nome']} está liberado para você!"]
    if detalhes and detalhes.get("onde_pedir"):
        linhas.append(f"Onde pedir: {detalhes['onde_pedir']}")
    # A taxa sempre aparece: a da fonte oficial ou o aviso do CET. Nunca uma estimativa.
    linhas.append(f"Taxa: {(detalhes or {}).get('taxa_texto') or TAXA_SEM_FONTE}")
    if detalhes:
        if detalhes.get("documentos"):
            linhas.append("O que levar:")
            linhas += [f"• {d}" for d in detalhes["documentos"]]
    if prog.get("fonte_url"):
        linhas.append(f"Fonte oficial: {prog['fonte_url']}")
    return "\n".join(linhas)


_ESCOPO = {"negocio": "negócio", "casa": "casa", "duvida": "negócio ou casa?"}
_PAGAMENTO = {"pix": "no Pix", "dinheiro": "em dinheiro", "cartao": "no cartão", "boleto": "no boleto"}


def reais(valor: float) -> str:
    """60 -> 'R$ 60,00'; 1200.5 -> 'R$ 1.200,50'"""
    s = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def resumo(itens: list[dict], transcricao: str | None = None, hoje: str | None = None) -> str:
    linhas = []
    if transcricao:
        linhas.append(f"🎧 Ouvi: \"{transcricao}\"\n")
    linhas.append("Entendi assim:")
    for i, it in enumerate(itens, 1):
        sinal = "➕ Entrou" if it["tipo"] == "entrada" else "➖ Saiu"
        partes = [f"{i}. {sinal} {reais(it['valor'])}"]
        if it.get("pagamento"):
            partes.append(_PAGAMENTO[it["pagamento"]])
        if it.get("descricao"):
            partes.append(f"({it['descricao']})")
        linha = " ".join(partes) + f" · {_ESCOPO[it['escopo']]}"
        if hoje and it["data"] != hoje:
            a, m, d = it["data"].split("-")
            linha += f" · dia {d}/{m}"
        linhas.append(linha)
    if any(it["escopo"] == "duvida" for it in itens):
        linhas.append("\nOs valores estão certos? Se sim, me diga: foi do negócio ou da casa?")
    else:
        linhas.append("\nEstá certo?")
    return "\n".join(linhas)
