"""Gera os PNG das imagens do bot a partir dos HTML, com o Edge (ou Chrome) sem janela.

- boas_vindas.png (1080x1350): os 3 passos, mandada no fim das perguntas do começo.
- perfil.png (640x640): foto de perfil do bot (trocar no @BotFather com /setuserpic).

Só precisa rodar de novo quando o HTML mudar. O PNG fica no Git: o bot não depende do navegador.
"""

import shutil
import subprocess
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
NAVEGADORES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge", "google-chrome", "chromium",
]


def achar_navegador() -> str:
    for n in NAVEGADORES:
        if Path(n).exists() or shutil.which(n):
            return n
    sys.exit("Não achei Edge nem Chrome.")


IMAGENS = {"boas_vindas": (1080, 1350), "perfil": (640, 640)}


def gerar(nome: str) -> Path:
    largura, altura = IMAGENS[nome]
    html, png = PASTA / f"{nome}.html", PASTA / f"{nome}.png"
    subprocess.run([
        achar_navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-device-scale-factor=1", f"--window-size={largura},{altura}",
        f"--screenshot={png}", html.as_uri(),
    ], check=True, timeout=60)
    return png


if __name__ == "__main__":
    for nome in sys.argv[1:] or IMAGENS:
        print(gerar(nome))
