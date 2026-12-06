"""Passo SIMULADO de "autorizar no app do banco".

Na vida real, a usuária abre o Pluggy Connect, escolhe o banco, é levada ao app
do banco e confirma o compartilhamento. Aqui a gente mostra a mesma tela de
consentimento (no terminal ou numa página da API) e, ao confirmar, importa.
"""

from __future__ import annotations

from html import escape

BANCO = "Banco Fictício"
VALIDADE = "12 meses"
DADOS_COMPARTILHADOS = [
    "Seus dados de cadastro (só o nome)",
    "Saldo e extrato da conta corrente dos últimos 12 meses",
    "Fatura do cartão de crédito dos últimos 12 meses",
]
NAO_COMPARTILHA = [
    "Sua senha",
    "Permissão para fazer Pix ou pagamentos",
]


def texto_consentimento() -> str:
    linhas = [
        f"🏦 {BANCO} — Open Finance",
        "",
        "A Dona do Caixa quer ver:",
        *[f"  ✔ {d}" for d in DADOS_COMPARTILHADOS],
        "",
        "A Dona do Caixa NÃO recebe:",
        *[f"  ✘ {d}" for d in NAO_COMPARTILHA],
        "",
        f"Validade: {VALIDADE}. Você pode cancelar quando quiser no app do banco.",
    ]
    return "\n".join(linhas)


def autorizar_no_terminal(perguntar: bool = True) -> bool:
    print(texto_consentimento())
    if not perguntar:
        print("\n[simulação] Autorizado.\n")
        return True
    resposta = input("\nAutorizar? (s/n) ").strip().lower()
    return resposta in ("s", "sim", "y")


def pagina_consentimento(acao: str) -> str:
    itens = "".join(f"<li>✔ {escape(d)}</li>" for d in DADOS_COMPARTILHADOS)
    nao = "".join(f"<li>✘ {escape(d)}</li>" for d in NAO_COMPARTILHA)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{BANCO} — Autorizar</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:420px;margin:0 auto;padding:24px;color:#222}}
 h1{{font-size:1.3rem}} ul{{list-style:none;padding:0;line-height:1.8}}
 button{{width:100%;padding:16px;font-size:1.1rem;border:0;border-radius:12px;background:#1b7f4b;color:#fff}}
 .aviso{{font-size:.85rem;color:#666}}
</style></head><body>
<p class="aviso">Simulação de Open Finance para demonstração</p>
<h1>🏦 {BANCO}</h1>
<p>A <b>Dona do Caixa</b> quer ver:</p><ul>{itens}</ul>
<p>Não recebe:</p><ul>{nao}</ul>
<p>Validade: {VALIDADE}. Você pode cancelar quando quiser.</p>
<form method="post" action="{escape(acao)}"><button type="submit">Autorizar</button></form>
</body></html>"""


BOTAO_DO_BOT = "✅ Já autorizei"  # o mesmo rótulo do bot (bot/textos.py)


def _pagina(titulo: str, corpo: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{titulo}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:420px;margin:0 auto;padding:24px}}</style>
</head><body>{corpo}</body></html>"""


def pagina_pronto(meses: int, total: int, duvidas: int) -> str:
    separar = "" if not duvidas else (
        f"<p>{'1 movimento' if duvidas == 1 else f'{duvidas} movimentos'} a gente não soube separar. "
        "No chat, eu te pergunto.</p>")
    return _pagina("Pronto", f"""
<h1>✅ Pronto!</h1>
<p>Trouxemos {meses} meses do seu extrato ({total} movimentos).</p>{separar}
<p>Agora volte para o chat e toque em <b>{BOTAO_DO_BOT}</b>.</p>""")


def pagina_ja_conectado() -> str:
    return _pagina("Já conectado", f"""
<h1>✅ Seu banco já está conectado</h1>
<p>Não precisa autorizar de novo. Volte para o chat e toque em <b>{BOTAO_DO_BOT}</b>.</p>""")
