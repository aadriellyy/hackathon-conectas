"""Canal Telegram: traduz mensagens do Telegram para o núcleo e de volta.

Toda regra de negócio fica no núcleo. Aqui só tem Telegram.
"""

import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import textos
from nucleo import Entrada, Nucleo, Resposta

log = logging.getLogger(__name__)

SEP = "|"


def _teclado(resposta: Resposta) -> InlineKeyboardMarkup | None:
    if not resposta.botoes:
        return None
    # callback_data tem limite de 64 bytes; os rótulos são curtos e o ref tem 6 letras.
    # O ref diz de qual resumo é o botão, para um botão antigo não confirmar o resumo novo.
    prefixo = f"{resposta.ref}{SEP}" if resposta.ref else ""
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(b, callback_data=prefixo + b) for b in resposta.botoes]]
    )


def _ler_botao(dados: str) -> tuple[str | None, str]:
    """'a1b2c3|👍 Certo' -> ('a1b2c3', '👍 Certo'); 'Aceito' -> (None, 'Aceito')"""
    if SEP in dados:
        ref, rotulo = dados.split(SEP, 1)
        return ref, rotulo
    return None, dados


class CanalTelegram:
    def __init__(self, nucleo: Nucleo, token: str):
        self.nucleo = nucleo
        self.app = Application.builder().token(token).build()
        self.app.add_handler(CommandHandler("start", self._ao_receber))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._ao_receber))
        self.app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, self._ao_receber))
        self.app.add_handler(CallbackQueryHandler(self._ao_tocar_botao))

    def rodar(self) -> None:
        log.info("Bot rodando (polling). Ctrl+C para parar.")
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)

    async def _ao_receber(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        msg = update.effective_message
        audio = None
        arquivo = msg.voice or msg.audio
        if arquivo:
            tg_file = await arquivo.get_file()
            audio = bytes(await tg_file.download_as_bytearray())

        texto = None if msg.text and msg.text.startswith("/") else msg.text
        entrada = Entrada(contato=str(update.effective_chat.id), texto=texto, audio=audio)
        await self._responder(update, context, entrada)

    async def _ao_tocar_botao(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        await query.answer()
        # Tira os botões da mensagem antiga para ela não tocar duas vezes.
        await query.edit_message_reply_markup(reply_markup=None)
        ref, rotulo = _ler_botao(query.data)
        entrada = Entrada(contato=str(update.effective_chat.id), texto=rotulo, ref=ref)
        await self._responder(update, context, entrada)

    async def _responder(self, update: Update, context: ContextTypes.DEFAULT_TYPE, entrada: Entrada) -> None:
        chat_id = update.effective_chat.id
        await context.bot.send_chat_action(chat_id, "typing")
        try:
            # O núcleo é síncrono (Supabase, IA); roda fora do loop para não travar o bot.
            resposta = await asyncio.to_thread(self.nucleo.responder, entrada)
        except Exception:
            log.exception("Erro no núcleo")
            resposta = Resposta(textos.ERRO_GERAL)
        await context.bot.send_message(chat_id, resposta.texto, reply_markup=_teclado(resposta))
