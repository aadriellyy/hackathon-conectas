"""Liga o bot do Telegram. Rode da raiz do repositório: python bot/main.py"""

import logging
import sys

import config
from api_cliente import ClienteAPI
from canal_telegram import CanalTelegram
from cnpj import ConsultaBrasilAPI
from ia import criar_extrator
from nucleo import Nucleo
from repositorio import criar_repositorio


def main() -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # não loga a URL com o token

    if not config.TELEGRAM_BOT_TOKEN:
        sys.exit("Falta TELEGRAM_BOT_TOKEN no .env (crie o bot no @BotFather).")

    extrator = criar_extrator()
    classificador = extrator.gaveta if extrator else None
    nucleo = Nucleo(
        criar_repositorio(), extrator, classificador=classificador,
        consultar_cnpj=ConsultaBrasilAPI(config.CNPJ_DEMO),
        api=ClienteAPI(config.API_URL), painel_url=config.PAINEL_URL, hoje=config.hoje_brasilia,
    )
    CanalTelegram(nucleo, config.TELEGRAM_BOT_TOKEN).rodar()


if __name__ == "__main__":
    main()
