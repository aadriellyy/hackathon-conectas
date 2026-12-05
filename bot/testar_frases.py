"""Roda as frases de frases_teste.py na IA de verdade e mostra o placar.

    python bot/testar_frases.py            # só as 5 básicas
    python bot/testar_frases.py --todas    # as 20

Espera alguns segundos entre as frases: o plano gratuito do Gemini
limita os pedidos por minuto.
"""

import sys
import time
from datetime import date

import config
from frases_teste import FRASES
from ia import ExtratorGemini, IAOcupada

PAUSA_SEGUNDOS = 6


def conferir(itens: list[dict], esperado: list[tuple]) -> list[str]:
    erros = []
    if len(itens) != len(esperado):
        return [f"esperava {len(esperado)} item(ns), veio {len(itens)}"]
    # A IA pode mudar a ordem dos itens: compara ordenando por (tipo, valor).
    itens = sorted(itens, key=lambda i: (i["tipo"], i["valor"]))
    esperado = sorted(esperado, key=lambda e: (e[0], e[1]))
    for it, (tipo, valor, pagamento, escopo) in zip(itens, esperado):
        if it["tipo"] != tipo:
            erros.append(f"tipo {it['tipo']} (esperava {tipo})")
        if abs(it["valor"] - valor) > 0.01:
            erros.append(f"valor {it['valor']} (esperava {valor})")
        if pagamento and it["pagamento"] != pagamento:
            erros.append(f"pagamento {it['pagamento']} (esperava {pagamento})")
        if escopo and it["escopo"] != escopo:
            erros.append(f"escopo {it['escopo']} (esperava {escopo})")
    return erros


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # terminal do Windows não mostra emoji sem isso
    if not config.GEMINI_API_KEY:
        sys.exit("Falta GEMINI_API_KEY no .env.")
    frases = FRASES if "--todas" in sys.argv else FRASES[:5]
    extrator = ExtratorGemini(config.GEMINI_API_KEY, [config.GEMINI_MODEL, config.GEMINI_MODEL_RESERVA])

    acertos = 0
    for n, (frase, esperado) in enumerate(frases):
        if n:
            time.sleep(PAUSA_SEGUNDOS)
        extrator.ultimo_modelo = None
        inicio = time.time()
        try:
            itens = extrator(frase, None, date.today()).itens
            erros = conferir(itens, esperado)
        except IAOcupada:
            itens, erros = [], ["IA sem cota ou ocupada (não é erro de entendimento)"]
        except Exception as e:  # um erro da API não para o teste inteiro
            itens, erros = [], [f"erro: {e}"]
        acertos += not erros
        print(("✅ " if not erros else "❌ ") + frase + f"  [{extrator.ultimo_modelo or '-'}, {time.time() - inicio:.0f}s]")
        for e in erros:
            print("     " + e)
        if erros and itens:
            print("     veio:", [(i["tipo"], i["valor"], i["pagamento"], i["escopo"]) for i in itens])

    print(f"\n{acertos}/{len(frases)} certas")


if __name__ == "__main__":
    main()
