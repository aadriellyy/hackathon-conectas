"""Gera as imagens do README com o Edge (ou Chrome) sem janela.

- banner.png: de banner.html.
- painel.png e dossie.png: prints do painel com os dados de exemplo (pessoa fictícia).
  Precisam do painel rodando em http://localhost:5173 (`cd painel && npm run dev`).

Uso, da raiz: python docs/imagens/gerar.py [banner] [painel] [dossie]
"""

import subprocess
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
sys.path.insert(0, str(PASTA.parents[1] / "bot" / "imagens"))
from gerar import achar_navegador  # noqa: E402  (mesmo jeito de achar o navegador do bot)

PAINEL = "http://127.0.0.1:5173/"
IMAGENS = {
    # nome: (endereço, largura, altura, escala)
    "banner": ((PASTA / "banner.html").as_uri(), 1280, 440, 1),
    "painel": (PAINEL, 500, 1440, 2),
    "dossie": (PAINEL + "#dossie", 820, 1160, 1),
}


def gerar(nome: str) -> Path:
    endereco, largura, altura, escala = IMAGENS[nome]
    png = PASTA / f"{nome}.png"
    subprocess.run([
        achar_navegador(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--force-device-scale-factor={escala}", f"--window-size={largura},{altura}",
        "--force-prefers-reduced-motion",  # o painel mostra tudo pronto, sem animação
        "--virtual-time-budget=6000",
        f"--screenshot={png}", endereco,
    ], check=True, timeout=90)
    return png


if __name__ == "__main__":
    for nome in sys.argv[1:] or IMAGENS:
        print(gerar(nome))
