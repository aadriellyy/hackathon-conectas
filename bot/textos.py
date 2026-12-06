"""Textos que a usuária lê. Português simples, frases curtas.

Regras de tom (issue #26, a partir da síntese de evidência do grupo):
- Falar da ação, não da pessoa: "essa saída passou do normal", nunca "você gastou demais".
  Vergonha faz a pessoa evitar as contas (Gladstone et al. 2021).
- Gasto com filhos e família não é desvio: nada de "supérfluo" ou "impulso".
- Jeito de amigo, nunca de cobrança: convida ("quando puder", "se quiser"), não manda
  ("você precisa", "regularize", "pague"). Quando algo dá errado, a culpa nunca é dela.
- Amigo no jeito, não na identidade: é um assistente automático e diz isso. Sem nome de pessoa e
  sem fingir experiência própria. Bot que finge ser gente recebe menos dados bancários (Ng et al. 2020).
- Sóbrio e direto no consentimento e quando pede dados.
- Crédito: mostrar sem empurrar. Calor faz aceitar recomendação ruim (Hildebrand e Bergner 2021).
  Se a parcela não cabe, dizer que não cabe. Não pegar crédito agora é sempre uma opção.
- Elogio só com o que ela fez de verdade, com números.
"""

from datetime import date

BOTAO_ACEITO = "Aceito"
COMANDO_APAGAR = "apagar meus dados"
BOTAO_APAGAR = "Apagar tudo"
BOTAO_CANCELAR = "Cancelar"

CONSENTIMENTO = (
    "Oi! Que bom ter você aqui. 👋\n"
    "Eu sou a Dona do Caixa, um assistente automático (um robô, não uma pessoa). "
    "Estou aqui para te ajudar a organizar o caixa do seu negócio "
    "e a mostrar para o banco que você é boa pagadora.\n\n"
    "Não sou do banco e não sou cobrança: não vou te cobrar conta nem te vender empréstimo. "
    "Eu trabalho para você, no seu tempo.\n\n"
    "Antes de começar, é importante você saber:\n"
    "• Eu guardo o que você me contar sobre vendas e gastos.\n"
    "• Se você me disser como quer ser chamada, guardo só esse nome (pode ser um apelido).\n"
    "• Não guardo o nome dos seus clientes.\n"
    "• Se você me mandar seu CNPJ, eu guardo o número e confiro na Receita "
    "por um serviço público na internet (BrasilAPI).\n"
    "• Para entender seus áudios e mensagens, uso uma IA do Google, no plano em que o Google "
    "não usa o que você manda para treinar a IA dele.\n"
    "  (Atenção: esta é uma versão de teste, que ainda usa o plano gratuito. Nele, o Google pode usar "
    "o que você manda para melhorar a IA dele. Por isso, use só dados de exemplo.)\n"
    "• Seus dados não são vendidos.\n"
    f"• Para apagar tudo, é só escrever: {COMANDO_APAGAR}\n\n"
    "⚠️ Eu nunca peço senha, código do banco ou código que chega por SMS. "
    "Se alguém pedir em meu nome, é golpe.\n\n"
    f"Se estiver tudo bem para você, toque em \"{BOTAO_ACEITO}\" ou escreva aceito."
)

# Botões do menu. O canal devolve o rótulo como texto, como nos outros botões.
# Cada rótulo diz o que ela ganha, não o que o sistema faz.
BOTAO_BANCO = "🏦 Conectar meu banco"
BOTAO_DUVIDAS = "🗂️ Separar negócio e casa"
BOTAO_CREDITO = "💳 Ver créditos para mim"
BOTAO_ANOTAR = "📝 Anotar venda ou gasto"
BOTAO_PAINEL = "📊 Ver meu painel"
BOTAO_SEM_CNPJ = "Não tenho CNPJ"
MENU = [BOTAO_BANCO, BOTAO_DUVIDAS, BOTAO_CREDITO, BOTAO_ANOTAR, BOTAO_PAINEL]
# Rótulos antigos: botões que já estão na conversa dela continuam funcionando.
ROTULOS_ANTIGOS = {"🗂️ responder dúvidas": BOTAO_DUVIDAS, "🏢 mandar meu cnpj": BOTAO_CREDITO}
# Mensagens que só abrem o menu (sem valor para anotar). Comparadas sem "?" e "!" no fim.
PALAVRAS_MENU = {"oi", "oii", "oiii", "oie", "olá", "ola", "eai", "e aí", "e ai", "eae", "opa", "hey",
                 "tudo bem", "oi tudo bem", "oi, tudo bem", "tudo bom", "menu", "início", "inicio",
                 "começar", "comecar", "voltar", "bom dia", "boa tarde", "boa noite",
                 "obrigada", "obrigado", "valeu", "ok obrigada"}


def trilha(tem_extrato: bool, n_duvidas: int, tem_cnpj: bool) -> str:
    """Os 3 passos, com ✅ no que ela já fez. É o que dá o caminho da conversa."""
    feito = lambda f: "✅" if f else "▫️"
    separar = "Separar o que foi do negócio e o que foi da casa"
    if n_duvidas:
        separar += f" ({n_duvidas} Pix esperando você)"
    return (
        f"{feito(tem_extrato)} 1. Ver quanto você vendeu no ano, pelo extrato do banco\n"
        f"{feito(tem_extrato and not n_duvidas)} 2. {separar}\n"
        f"{feito(tem_cnpj)} 3. Ver os créditos para mulheres que cabem no seu bolso"
    )


def proximo_passo(tem_extrato: bool, n_duvidas: int, tem_cnpj: bool) -> str:
    if not tem_extrato:
        return "Próximo passo: conectar seu banco, para eu ver quanto você vendeu."
    if n_duvidas:
        um = n_duvidas == 1
        return (f"Próximo passo: separar {n_duvidas} Pix que eu não sei se "
                f"{'foi' if um else 'foram'} do negócio ou da casa.")
    if not tem_cnpj:
        return "Próximo passo: ver os créditos para mulheres que você pode pedir."
    return "Você fez os 3 passos! ✅ Seu painel e sua prova de renda estão prontos."


ANOTAR_A_QUALQUER_HORA = "E a qualquer hora você pode me contar uma venda ou um gasto, por escrito ou por áudio."


BOTAO_AJUDA = "❓ Tudo o que eu faço"
# Pedidos de "o que você faz?": mostram o objetivo e todas as funções (não só o menu).
PALAVRAS_AJUDA = {"ajuda", "socorro", "help", "o que você faz", "o que voce faz", "o que vc faz",
                  "o que você sabe fazer", "o que voce sabe fazer", "como funciona", "como você funciona",
                  "pra que serve", "para que serve", "tudo o que eu faço"}


def o_que_eu_faco(link_painel: str | None) -> str:
    """O objetivo e todas as funções do bot, de uma vez. Aparece no começo e quando ela pede ajuda."""
    painel = "📊 Monto seu painel, com seus números e uma folha para levar ao banco (o dossiê)."
    if link_painel:
        painel += f"\n   Abra aqui: {link_painel}"
    return (
        "Meu objetivo: transformar o seu extrato do banco e o que você me conta em prova de renda, "
        "e te mostrar o crédito barato que cabe no seu bolso, sem cair em dívida cara.\n\n"
        "O que eu faço:\n"
        "🏦 Leio o extrato do seu banco, com a sua autorização: Pix, contas pagas e cartão de crédito. "
        "Com isso, calculo quanto você vendeu no ano.\n"
        "📝 Anoto as vendas e os gastos que você me contar, por escrito ou por áudio.\n"
        "🗂️ Separo o que é do negócio e o que é da casa. Quando fico em dúvida, te pergunto.\n"
        "💳 Mostro créditos para mulheres que empreendem e testo se a parcela cabe no seu caixa.\n"
        f"{painel}\n"
        "❓ Explico palavras de dinheiro. É só perguntar, por exemplo: \"o que é DAS?\" ou \"o que é CET?\". "
        "No painel também tem o botão \"? Ajuda\".\n\n"
        "Para ver esta lista de novo, escreva \"ajuda\". "
        f"Para entender por que isso te ajuda, toque em \"{BOTAO_POR_QUE}\"."
    )


# "Por que isso me ajuda?": letramento em pedaços pequenos. Uma resposta curta e um assunto por vez.
BOTAO_POR_QUE = "💡 Por que isso me ajuda?"
BOTAO_TEMA_PAINEL = "📊 O que o painel mostra"
BOTAO_TEMA_ANOTAR = "📝 Por que anotar"
BOTAO_TEMA_SEPARAR = "🗂️ Por que separar casa"
BOTAO_TEMA_CREDITO = "💳 Crédito barato x caro"
TEMAS_POR_QUE = [BOTAO_TEMA_PAINEL, BOTAO_TEMA_ANOTAR, BOTAO_TEMA_SEPARAR, BOTAO_TEMA_CREDITO]
PALAVRAS_POR_QUE = {"por que", "porque", "por quê", "pq", "pra que", "pra quê", "por que isso me ajuda",
                    "por que isso é importante", "por que é importante", "isso me ajuda", "isso ajuda",
                    "por que eu usaria", "por que usar", "pra que isso"}

POR_QUE = (
    "💡 Por que isso te ajuda?\n\n"
    "Quem trabalha por conta própria não tem holerite. Aí o banco não sabe quanto você ganha "
    "e oferece crédito caro, ou nem oferece.\n\n"
    "Eu junto o seu extrato e o que você me conta e transformo em prova de renda. "
    "Com ela, fica mais fácil chegar ao crédito barato e fugir dos juros do cartão e do cheque especial.\n\n"
    "E no caminho você enxerga o seu caixa: quanto entra, quanto sai e quanto sobra.\n\n"
    "Quer entender melhor? Escolha um assunto:"
)

TEMA_PAINEL = (
    "📊 No seu painel você vê:\n"
    "• quanto vendeu nos últimos 12 meses, mês a mês;\n"
    "• quantos clientes diferentes você teve e quantos voltaram a comprar;\n"
    "• quanto do dinheiro foi para a casa;\n"
    "• a Nota de Constância: o quanto o seu caixa é regular;\n"
    "• os créditos para mulheres que você pode pedir e se a parcela cabe;\n"
    "• o dossiê: uma folha com a sua renda, para mostrar quando for pedir crédito.\n\n"
    "Cada número diz de onde veio: ✅ verificado (veio do banco) ou 🗣️ declarado (você me contou).\n\n"
    "Achou uma palavra difícil, como DAS, CET ou capital de giro? No painel, toque no \"?\" ao lado dela "
    "ou no botão \"? Ajuda\". Aqui no chat, é só perguntar: \"o que é CET?\".\n\n"
    "Prefere ouvir, ou letra maior? No botão de Acessibilidade do painel dá para ouvir o resumo, "
    "aumentar a letra, usar alto contraste e abrir o tradutor de Libras.\n\n"
    "O painel se enche quando você conecta o banco ou me conta suas vendas."
)

TEMA_ANOTAR = (
    "📝 Por que me contar as vendas?\n\n"
    "O banco só vê o que passa pela conta. Venda em dinheiro vivo fica de fora, "
    "e a sua renda parece menor do que é.\n\n"
    "Quando você me conta, eu somo na sua prova de renda, marcado como declarado.\n\n"
    "E ajuda no dia a dia: você vê quanto vendeu na semana, quanto foi de material e quanto sobrou.\n\n"
    "Não precisa ser perfeito. Um áudio rápido no fim do dia já ajuda."
)

TEMA_SEPARAR = (
    "🗂️ Por que separar o negócio da casa?\n\n"
    "Quando tudo cai na mesma conta, fica difícil saber se o negócio está dando lucro.\n\n"
    "Separando, você vê quanto o negócio rende de verdade e quanto vai para a casa. "
    "O banco também entende melhor a sua renda.\n\n"
    "E eu consigo testar se uma parcela cabe sem apertar a casa.\n\n"
    "Gasto com a família não é erro. Separar é só para saber de onde saiu cada real."
)

TEMA_CREDITO = (
    "💳 Crédito barato x crédito caro\n\n"
    "Os juros do cartão de crédito (quando a fatura não é paga inteira) e do cheque especial "
    "estão entre os mais altos do país.\n\n"
    "Existem programas de crédito para mulheres que empreendem, com juros menores. "
    "Eu te mostro quais você pode pedir, com o link da regra oficial de cada um.\n\n"
    "Antes de pegar qualquer crédito, peça o CET: é o custo total, com juros e taxas. "
    "Compare o CET, não só o valor da parcela.\n\n"
    "E não pegar crédito agora também é uma opção. Antes, eu testo se a parcela cabe no seu caixa."
)

TEXTO_TEMA = {BOTAO_TEMA_PAINEL: TEMA_PAINEL, BOTAO_TEMA_ANOTAR: TEMA_ANOTAR,
              BOTAO_TEMA_SEPARAR: TEMA_SEPARAR, BOTAO_TEMA_CREDITO: TEMA_CREDITO}


def boas_vindas(passos: str, funcoes: str, nome: str | None = None) -> str:
    oi = f"Prontinho, {nome}! 😊" if nome else "Prontinho! 😊"
    return f"{oi}\n\n{funcoes}\n\nPara começar, são 3 passos:\n\n{passos}\n\nVamos pelo primeiro?"


def boas_vindas_curta(nome: str | None = None) -> str:
    """Legenda da imagem de boas-vindas (imagens/boas_vindas.png).

    Diz em texto o mesmo que a imagem: o Telegram não tem texto alternativo para foto,
    e quem usa leitor de tela só ouve a legenda.
    """
    oi = f"Prontinho, {nome}! 😊" if nome else "Prontinho! 😊"
    return (
        f"{oi} Seu caixa em 3 passos:\n"
        "1. Conectar seu banco: eu somo suas vendas do ano.\n"
        "2. Separar negócio e casa: só pergunto o que eu não souber.\n"
        "3. Ver os créditos para mulheres e se a parcela cabe no seu caixa.\n\n"
        "E a qualquer hora: me conte vendas e gastos por escrito ou áudio, veja seu painel "
        "e pergunte palavras de dinheiro, como \"o que é DAS?\".\n\n"
        f"Vamos pelo primeiro? Toque em \"{BOTAO_BANCO}\"."
    )


# Perguntas logo depois do aceite. Só perguntas que mudam o que o bot faz; dá para pular todas.
BOTAO_PULAR_PERGUNTA = "Pular"

PERGUNTA_NOME = (
    "Que bom que você topou! 😊 Antes, umas perguntas rápidas para eu te ajudar melhor. "
    "Dá para pular qualquer uma.\n\n"
    "Como você quer que eu te chame? Pode ser seu nome ou um apelido."
)

# O que ela vende: muda os exemplos que o bot dá ("fiz 2 escovas" em vez de "vendi 3 bolos").
BOTAO_RAMO_COMIDA = "🍰 Comida"
BOTAO_RAMO_BELEZA = "💅 Beleza"
BOTAO_RAMO_ROUPAS = "👗 Roupas e artesanato"
BOTAO_RAMO_SERVICOS = "🧹 Serviços"
BOTAO_RAMO_OUTRO = "Outra coisa"


def pergunta_ramo(nome: str | None) -> str:
    oi = f"Prazer, {nome}! 😊\n\n" if nome else ""
    return f"{oi}O que você vende ou faz no seu negócio?"


RESPOSTA_RAMO = "Boa! Vou usar exemplos do seu dia a dia."

# Exemplos de venda e de gasto por ramo. Sem ramo, vale o de comida.
EXEMPLOS = {
    "comida": ("vendi 3 bolos, 60 no Pix", "comprei 40 de farinha"),
    "beleza": ("fiz 2 escovas, 80 no Pix", "comprei 35 de esmalte"),
    "roupas": ("vendi 2 blusas, 90 no Pix", "comprei 50 de tecido"),
    "servicos": ("fiz uma faxina, 150 no Pix", "gastei 30 com produto de limpeza"),
}


def exemplos(ramo: str | None) -> tuple[str, str]:
    return EXEMPLOS.get(ramo or "", EXEMPLOS["comida"])


BOTAO_CONTA_MESMA = "Sim, uso a mesma"
BOTAO_CONTA_SEPARADA = "Não, são separadas"
BOTAO_CONTA_AS_VEZES = "Às vezes misturo"
PERGUNTA_CONTA = "Você usa a mesma conta para o negócio e para a casa?"
RESPOSTA_CONTA = {
    "mesma": "A maioria das empreendedoras faz assim. Eu te ajudo a separar, sem você mudar nada na sua conta.",
    "as_vezes": "Acontece com quase todo mundo. Eu te ajudo a separar o que misturou.",
    "separadas": "Ótimo! Isso já ajuda muito na sua prova de renda.",
}

BOTAO_CNPJ_SIM = "Sim, tenho"
BOTAO_CNPJ_NAO = "Não tenho"
BOTAO_CNPJ_NAO_SEI = "Não sei"
PERGUNTA_TEM_CNPJ = "E você tem CNPJ? (MEI é o tipo mais comum para quem trabalha por conta própria.)"
RESPOSTA_CNPJ = {
    "sim": "Combinado! Quando chegar no passo 3, é só me mandar o número.",
    "nao": "Tudo bem! Dá para seguir sem CNPJ. No passo 3, eu te mostro o que dá para fazer.",
    "nao_sei": ("Sem problema, é uma dúvida comum. 😊 MEI é o CNPJ mais simples, para quem trabalha "
                "por conta própria. Quem é MEI paga todo mês um boleto chamado DAS. "
                "Se você paga esse boleto, provavelmente é MEI. No passo 3 a gente confere juntas."),
}


def ola(passos: str, proximo: str, nome: str | None = None) -> str:
    oi = f"Oi, {nome}, que bom te ver! 😊" if nome else "Oi, que bom te ver! 😊"
    return f"{oi} Seus passos:\n\n{passos}\n\n{proximo}\n{ANOTAR_A_QUALQUER_HORA}"


def como_anotar(ramo: str | None = None) -> str:
    venda, gasto = exemplos(ramo)
    return (
        "Me conta como foi, do seu jeito: pode escrever ou mandar áudio.\n"
        f"Por exemplo: \"{venda}\" ou \"{gasto}\"."
    )


COMO_ANOTAR = como_anotar()

PEDIR_CNPJ = (
    "Existem programas de crédito só para mulheres que empreendem, com juros menores que os do cartão "
    "e do cheque especial. Vários pedem que você seja MEI.\n\n"
    "Se você tem CNPJ, me manda o número. Eu confiro na Receita se você é MEI "
    "e te mostro quais programas você pode pedir.\n\n"
    "Não tem CNPJ? Toque abaixo que eu te mostro o que dá para fazer."
)

# Termos ("o que é DAS?"): a explicação vem do mesmo arquivo de ajuda do painel (ver termos.py).
TERMO_DESCONHECIDO = (
    "Essa palavra eu ainda não sei explicar. 😅\n"
    "Ela pode estar no botão \"? Ajuda\" do seu painel."
)

AINDA_SEM_ACEITE = (
    "Para eu começar a te ajudar, só falta o seu aceite. Antes dele, não guardo nada.\n"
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

DADOS_APAGADOS = "Pronto, apaguei tudo. Se quiser voltar, é só mandar um oi."

APAGAR_CANCELADO = "Tudo bem, não apaguei nada."

ERRO_GERAL = "Ops, deu um problema aqui do meu lado. Não foi nada que você fez. Tenta de novo daqui a pouquinho?"

# Registro por áudio e texto (issue #3)

BOTAO_CERTO = "👍 Certo"
BOTAO_CORRIGIR = "✏️ Corrigir"
BOTAO_NEGOCIO = "💼 Negócio"
BOTAO_CASA = "🏠 Casa"

RESUMO_ANTIGO = (
    "Esse resumo é de antes, então não gravei nada dele. "
    "Dá uma olhada no último que eu mandei?"
)

ANOTADO_COM_DUVIDA = (
    "Anotado! ✅\n"
    "Depois eu pergunto se o que ficou em dúvida foi do negócio ou da casa."
)

IA_OCUPADA = (
    "Estou um pouco lento agora e não consegui ler sua mensagem.\n"
    "Me manda de novo daqui a 1 minutinho?"
)

REGISTRO_DESLIGADO = "Ainda não consigo anotar valores. Tenta de novo mais tarde?"

# Quando a mensagem não é venda, gasto nem nada que o bot conhece. Os botões vêm junto (nucleo._proximos).
def nao_entendi(ramo: str | None = None) -> str:
    return (
        "Não entendi essa. 😅\n"
        f"Se for uma venda ou um gasto, me conta assim: \"{exemplos(ramo)[0]}\".\n"
        "Ou escolha uma opção:"
    )


NAO_ENTENDI_VALOR = nao_entendi()

ANOTADO = "Anotado! ✅ Quando tiver outra, é só me mandar."
JA_NO_PAINEL = "📊 Já aparece no seu painel."

PEDIR_CORRECAO = (
    "Sem problema! Me conta de novo como foi.\n"
    "Pode ser por escrito ou por áudio."
)

NADA_PENDENTE = "Não tem nada esperando confirmação. Quer me contar uma venda ou um gasto?"

# Duas gavetas: perguntas sobre o que ficou em dúvida (issue #4)

BOTAO_RESPONDER = "Responder"
BOTAO_PULAR = "Pular"
PALAVRAS_DUVIDAS = {"dúvidas", "duvidas", "dúvida", "duvida", "perguntas", "pergunta"}


def perguntas_rapidas(n: int) -> str:
    if n == 1:
        return "Tem 1 Pix que eu não sei se foi do negócio ou da casa."
    return f"Tem {n} Pix que eu não sei se foram do negócio ou da casa."


def oferta_duvidas(n: int) -> str:
    return f"{perguntas_rapidas(n)} Quando puder, toque em \"{BOTAO_DUVIDAS}\"."


SEM_DUVIDAS = (
    "Está tudo separado entre negócio e casa. ✅\n"
    "Quando eu não souber se um Pix foi do negócio ou da casa, eu te pergunto por aqui."
)

def duvidas_fim(nome: str | None = None) -> str:
    valeu = f"Valeu, {nome}!" if nome else "Valeu!"
    return f"Pronto, separou tudo! ✅ {valeu} Seu painel já está atualizado."


DUVIDAS_FIM = duvidas_fim()

DUVIDAS_PULADAS = (
    "Por agora é só. As que você pulou ficam guardadas: "
    f"quando quiser, toque em \"{BOTAO_DUVIDAS}\"."
)

PERGUNTA_ANTIGA ="Essa pergunta já foi respondida ou pulada."

# Corrigir a gaveta de um lançamento a partir do painel ("Está errado?" abre o bot com este link).
# Só a gaveta muda: valor e data vieram do banco e continuam verificados.
PREFIXO_CORRIGIR = "corrigir_"
BOTAO_DEIXAR = "Deixar como está"
_GAVETA_HOJE = {"negocio": "negócio", "casa": "casa", "duvida": "a confirmar"}


def pergunta_correcao(descricao: str, escopo_atual: str) -> str:
    return (f"{descricao}\nHoje está como {_GAVETA_HOJE.get(escopo_atual, escopo_atual)}. "
            "Foi do negócio ou da casa?")


def corrigido(escopo: str, origem: str) -> str:
    texto = f"Pronto, mudei para {_GAVETA_HOJE[escopo]}. ✅ Seu painel já está atualizado."
    if origem == "open_finance":
        texto += "\nO valor e a data continuam como vieram do banco, verificados."
    return texto


CORRECAO_MANTIDA = "Tudo bem, deixei como estava."
CORRECAO_NAO_ACHEI = "Não achei esse lançamento na sua conta. Ele pode ter sido apagado."

NAO_ENTENDI_GAVETA = "Não entendi direitinho. Foi do negócio ou da casa? Se preferir, toque num botão."

_GAVETA = {"negocio": "negócio", "casa": "casa"}


def anotado_gaveta(escopo: str) -> str:
    return f"Anotado como {_GAVETA[escopo]}. ✅"


# CNPJ e programa liberado (issue #5)

CNPJ_DIGITO_ERRADO = "Acho que algum número desse CNPJ ficou trocado. Confere e me manda de novo?"
CNPJ_NAO_ACHEI = "Não achei esse CNPJ na Receita. Confere os números e me manda de novo?"
CNPJ_FALHOU = "Não consegui falar com a Receita agora. Tenta de novo daqui a pouco?"
CNPJ_NAO_ATIVO = (
    "Seu CNPJ aparece como {situacao} na Receita.\n"
    "Os programas de crédito pedem CNPJ ativo. "
    "Se quiser resolver, o caminho é o Portal do Empreendedor (gov.br/mei)."
)
CNPJ_NAO_MEI = (
    "Seu CNPJ está ativo, mas não aparece como MEI.\n"
    "Alguns programas de crédito são só para MEI. Os outros eu mostro no seu painel."
)
MEI_ATIVA = "Confirmei na Receita: você é MEI ativa. ✅"
MEI_ATIVA_SEM_MAPA = (
    MEI_ATIVA + "\nSer MEI pode abrir programas de crédito para você. "
    "Assim que eu conseguir consultar, te mostro quais."
)


# Regra do projeto: se a fonte oficial não diz a taxa, é isto que aparece.
TAXA_SEM_FONTE = "taxa definida pelo banco, peça o CET"


def programa_liberado(prog: dict, detalhes: dict | None) -> str:
    """prog vem do mapa da API; detalhes, do api/programas.json. Nada aqui é inventado."""
    # Informa, sem festa: poder pedir não é motivo para pedir (ver CREDITO_SEM_PRESSA).
    linhas = [f"Você é MEI ativa, então pode pedir o {prog['nome']}."]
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


# Quanto ela quer pedir (usuarias.valor_desejado). Sem ele, a API não testa a parcela.
BOTAO_AGORA_NAO = "Agora não"
PERGUNTA_VALOR = (
    "Quer ver se uma parcela cabe no seu caixa?\n"
    "Me manda quanto você pensa em pedir, só o valor. Por exemplo: 5000."
)
VALOR_DEPOIS = f"Tudo bem! Quando quiser testar uma parcela, toque em \"{BOTAO_CREDITO}\"."


def mapa_credito(mapa: list[dict]) -> str:
    """Os programas do Mapa do Crédito (da API): quais ela pode pedir e o que falta nos outros."""
    linhas = ["Programas de crédito para mulheres que empreendem:"]
    for p in mapa:
        if p.get("elegivel"):
            linhas.append(f"✅ {p['nome']}: você pode pedir.")
        else:
            falta = ", ".join(p.get("falta") or []) or "conferir as regras"
            linhas.append(f"▫️ {p['nome']}: falta {falta}.")
    return "\n".join(linhas)


SEM_CNPJ = (
    "Sem problema! Dá para seguir sem CNPJ: eu continuo organizando seu caixa e sua prova de renda.\n"
    "Se um dia quiser virar MEI, abrir é de graça no Portal do Empreendedor (gov.br/mei). "
    "Aí vários programas de crédito para mulheres ficam abertos para você."
)
CREDITOS_SEM_API = "Não consegui consultar os programas de crédito agora. Não foi nada que você fez. Tenta de novo daqui a pouco?"
VALOR_SEM_API = "Anotei o valor. ✅ Assim que eu conseguir consultar, te mostro se a parcela cabe no seu caixa."


CREDITO_SEM_PRESSA = (
    "Pedir crédito é escolha sua, no seu tempo. "
    "Não pegar crédito agora também é uma opção."
)


def parcela_no_caixa(parcela: dict, nome: str) -> str | None:
    """A 'parcela' da API testada nos meses dela. Se não cabe, diz que não cabe."""
    total, cabe = parcela.get("meses_total") or 0, parcela.get("meses_que_cabe") or 0
    if not total or not parcela.get("valor_parcela"):
        return None
    inicio = f"Testei uma parcela de {reais(parcela['valor_parcela'])} do {nome} nos seus últimos {total} meses."
    if cabe == total:
        return f"{inicio}\nEla coube em todos: o que sobrou do negócio deu para pagar."
    if cabe == 0:
        return f"{inicio}\nEla não coube em nenhum. Por enquanto, essa parcela não cabe no seu caixa, e tudo bem esperar."
    return (f"{inicio}\nEla coube em {cabe} e não coube em {total - cabe}: "
            "nesses meses, o que sobrou do negócio foi menor que a parcela.")


# Open Finance (simulado na demo): o bot manda o link da API e lê o resultado em GET /painel.
BOTAO_JA_AUTORIZEI = "✅ Já autorizei"
PALAVRAS_JA_AUTORIZEI = {"já autorizei", "ja autorizei", "autorizei", "pronto, autorizei"}


def conectar_banco(link: str) -> str:
    return (
        "Com o seu extrato do banco, eu monto sua prova de renda com números que o banco confirma.\n"
        "Isso é feito pelo Open Finance, o sistema do Banco Central para você compartilhar seus dados.\n"
        "• Eu só vejo o extrato. Não consigo fazer Pix nem pagamento.\n"
        "• Você não me passa senha: a autorização é na tela do banco.\n"
        "• Se não quiser, tudo bem: dá para anotar tudo por aqui.\n\n"
        f"Para autorizar, toque no link:\n{link}\n\n"
        f"Depois, volte aqui e toque em \"{BOTAO_JA_AUTORIZEI}\"."
    )


BANCO_SEM_API = "Não consegui abrir a conexão com o banco agora. Não foi nada que você fez. Tenta de novo daqui a pouco?"
BANCO_AINDA_NAO = (
    "Ainda não chegou nada do banco. 🤔\n"
    "Você tocou em \"Autorizar\" na tela do link? Se sim, espera um pouquinho e toque de novo aqui."
)


def extrato_lido(resumo: dict) -> str:
    """Devolve para ela, com números, o que o extrato mostrou."""
    clientes = resumo.get("clientes_distintos") or 0
    texto = (f"Pronto, li seu extrato! 🏦\n"
             f"Nos últimos 12 meses, entraram {reais(resumo['faturamento_12m'])} de vendas")
    if clientes:
        texto += f", de {clientes} clientes diferentes"
    texto += "."
    if resumo.get("clientes_recorrentes_pct"):
        texto += f" {resumo['clientes_recorrentes_pct']}% voltaram a comprar de você."
    return texto + "\nIsso entra na sua prova de renda como verificado pelo banco."


def link_painel(url: str) -> str:
    return f"📊 Seu painel e sua prova de renda: {url}"


PAINEL_INDISPONIVEL = "Seu painel ainda não está no ar. Assim que estiver, eu te mando o link."


def progresso_semana(n: int, total: float) -> str:
    """Elogio com número, do que ela anotou de verdade. Nada de elogio vazio."""
    vendas = "1 venda" if n == 1 else f"{n} vendas"
    return f"Boa! Essa semana você anotou {vendas}, {reais(total)}. Isso entra na sua prova de renda."


# Aviso do DAS (opcional, só para quem pedir). Na demo, dispara pelo comando /das.
# O lembrete nunca diz só "pague": lembrete de conta pode empurrar para o cheque especial (Medina 2021).
COMANDO_AVISO_DAS = "aviso do das"
COMANDO_PARAR_AVISO_DAS = "parar aviso do das"
BOTAO_AVISO_SIM = "🔔 Sim, quero"
BOTAO_AVISO_NAO = "Não, obrigada"
BOTAO_DAS_CURTO = "💬 Tá curto esse mês"
PALAVRAS_DAS_CURTO = {"tá curto", "ta curto", "tá curto esse mês", "ta curto esse mes", "está curto"}

# Vencimento: dia 20 do mês seguinte (LC 123/2006, art. 21, III; mesma regra de api/regras/resumo.py).
# Fonte: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm
DIA_VENCIMENTO_DAS = 20
# Parcelamento: até 60 parcelas, mínimo de R$ 50, no Portal do Simples Nacional ou no e-CAC.
# Fonte: Receita Federal, "Perguntas e Respostas – MEI", perguntas 4.2 e 4.4. Conferido em 2026-12-05.
FONTE_DAS = "https://www8.receita.fazenda.gov.br/SimplesNacional/Arquivos/manual/PerguntaoMEI.pdf"

PERGUNTA_AVISO_DAS = (
    "Quer uma ajudinha para lembrar do DAS? Eu te aviso quando estiver perto de vencer.\n"
    "O DAS é o imposto mensal do MEI. Se mudar de ideia depois, tudo bem."
)
AVISO_DAS_LIGADO = (
    f"Combinado! 😊 Eu te lembro antes do dia {DIA_VENCIMENTO_DAS}.\n"
    f"Se quiser parar, é só escrever: {COMANDO_PARAR_AVISO_DAS}"
)
AVISO_DAS_RECUSADO = f"Tudo bem, sem aviso. Se mudar de ideia, é só escrever: {COMANDO_AVISO_DAS}"
AVISO_DAS_PARADO = f"Pronto, parei o aviso do DAS. Se quiser de volta, é só escrever: {COMANDO_AVISO_DAS}"


def vencimento_das(hoje: date) -> date:
    """O próximo dia 20 a partir de hoje."""
    if hoje.day <= DIA_VENCIMENTO_DAS:
        return hoje.replace(day=DIA_VENCIMENTO_DAS)
    if hoje.month == 12:
        return date(hoje.year + 1, 1, DIA_VENCIMENTO_DAS)
    return date(hoje.year, hoje.month + 1, DIA_VENCIMENTO_DAS)


def aviso_das(hoje: date) -> str:
    v = vencimento_das(hoje)
    return (
        f"Oi! Passando para lembrar: o DAS vence dia {v.day:02d}/{v.month:02d}. 📅\n"
        "Dá para pagar pelo App MEI ou pelo Portal do Empreendedor (gov.br/mei).\n"
        "Se o dinheiro estiver curto esse mês, me conta que eu te mostro as opções."
    )


DAS_CURTO = (
    "Acontece, e tem saída. Olha algumas opções:\n"
    "• Pagar depois do vencimento: a guia sai com multa e juros. "
    "Você gera a guia nova no App MEI.\n"
    "• Se já tem DAS atrasado, dá para parcelar em até 60 vezes, "
    "com parcela de pelo menos R$ 50, no Portal do Simples Nacional.\n"
    "• Antes de usar cheque especial ou cartão para pagar, compare quanto vai custar. "
    "Peça o CET ao banco.\n\n"
    f"Fonte: Receita Federal (conferido em 05/12/2026): {FONTE_DAS}"
)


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
        linhas.append("\nOs valores estão certos? Se sim, me conta: foi do negócio ou da casa?")
    else:
        linhas.append("\nEstá certo?")
    return "\n".join(linhas)
