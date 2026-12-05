"""Teste rápido da IA, sem Telegram nem banco.

    python bot/testar_audio.py caminho/do/audio.ogg
    python bot/testar_audio.py "vendi 3 bolos, 60 no Pix"

Mostra o JSON cru que a IA devolveu e os itens depois da validação.
Para conseguir um .ogg: no Telegram Desktop, clique com o botão direito
num áudio > "Salvar como". Use só frases fictícias.
"""

import json
import sys
import time
from datetime import date
from pathlib import Path

import config
from ia import ExtratorGemini, mime_do_audio, validar_itens


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # terminal do Windows não mostra emoji sem isso
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if not config.GEMINI_API_KEY:
        sys.exit("Falta GEMINI_API_KEY no .env (https://aistudio.google.com/apikey).")

    arg = sys.argv[1]
    texto, audio, mime = arg, None, "audio/ogg"
    if Path(arg).is_file():
        texto, audio, mime = None, Path(arg).read_bytes(), mime_do_audio(arg)
        print(f"Áudio: {arg} ({len(audio) // 1024} KB, {mime})")

    extrator = ExtratorGemini(config.GEMINI_API_KEY, [config.GEMINI_MODEL, config.GEMINI_MODEL_RESERVA])
    inicio = time.time()
    bruto = extrator.extrair_bruto(texto, audio, date.today(), mime)
    print(f"Modelo {extrator.ultimo_modelo},{time.time() - inicio:.1f}s\n")
    print("JSON cru:")
    print(json.dumps(bruto, ensure_ascii=False, indent=2))
    print("\nDepois da validação:")
    print(json.dumps(validar_itens(bruto.get("itens"), date.today()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
