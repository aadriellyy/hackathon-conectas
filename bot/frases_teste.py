"""Frases fictícias para testar a extração da IA.

Cada frase tem os itens esperados: (tipo, valor, pagamento, escopo).
pagamento ou escopo = None quer dizer "não confere esse campo".
As 5 primeiras são o básico; rode elas antes das outras.
"""

FRASES = [
    # --- 5 básicas ---
    ("vendi 3 bolos, 60 no Pix", [("entrada", 60, "pix", "negocio")]),
    ("vendi 80 em dinheiro na feira", [("entrada", 80, "dinheiro", "negocio")]),
    ("paguei 80 de juros do cartão", [("saida", 80, None, None)]),
    ("comprei 45 reais de farinha e açúcar no pix", [("saida", 45, "pix", "negocio")]),
    ("paguei o DAS, 75 e 90 no boleto", [("saida", 75.90, "boleto", "negocio")]),
    # --- mais 15 ---
    ("hoje vendi 5 brigadeiros a 3 reais cada, em dinheiro", [("entrada", 15, "dinheiro", "negocio")]),
    ("fiz uma unha de 40 no pix e uma escova de 50 em dinheiro",
     [("entrada", 40, "pix", "negocio"), ("entrada", 50, "dinheiro", "negocio")]),
    ("gastei 120 no mercado pra casa", [("saida", 120, None, "casa")]),
    ("recebi 200 de uma encomenda de salgados pelo pix", [("entrada", 200, "pix", "negocio")]),
    ("paguei 600 de aluguel da casa", [("saida", 600, None, "casa")]),
    ("vendi 2 marmitas de 18 no pix e comprei 30 de embalagem",
     [("entrada", 36, "pix", "negocio"), ("saida", 30, None, "negocio")]),
    ("ontem vendi 150 de roupa no cartão", [("entrada", 150, "cartao", "negocio")]),
    ("botei 50 de gasolina na moto pra fazer entrega", [("saida", 50, None, "negocio")]),
    ("paguei a conta de luz, 98 reais", [("saida", 98, None, None)]),
    ("vendi um bolo de aniversário por 1 mil e 200", [("entrada", 1200, None, "negocio")]),
    ("dei 100 pro meu filho comprar material da escola", [("saida", 100, None, "casa")]),
    ("entrou 35 no pix de uma cliente que pegou 1 pote de doce", [("entrada", 35, "pix", "negocio")]),
    ("comprei 15 e 50 de ovo pra fazer os bolos, paguei em dinheiro",
     [("saida", 15.50, "dinheiro", "negocio")]),
    ("vendi 10 cocadas a 4 reais no pix e 3 a 4 reais em dinheiro",
     [("entrada", 40, "pix", "negocio"), ("entrada", 12, "dinheiro", "negocio")]),
    ("paguei 250 da parcela do empréstimo e 30 de juros",
     [("saida", 250, None, None), ("saida", 30, None, None)]),
]
