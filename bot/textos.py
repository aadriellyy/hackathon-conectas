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
    "Exemplo: \"vendi 3 bolos, 60 no Pix\"."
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
