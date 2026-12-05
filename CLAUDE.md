# Caixa no Zap

Assistente no Telegram (no pitch: WhatsApp) que transforma o histórico de Pix da empreendedora em prova de renda e indica o crédito barato a que ela tem direito, com uma parcela que cabe no caixa dela.

Desafio do hackathon: ajudar a mulher que empreende a organizar o caixa, provar que é boa pagadora e chegar ao crédito certo, sem cair em dívida cara.

## O produto em 4 peças

1. **Raio-X do Pix**: ela autoriza o Open Finance e vê faturamento de 12 meses, clientes diferentes e quanto foi da casa. Na demo, o Open Finance é **simulado** com um JSON no formato do agregador Pluggy.
2. **Duas gavetas por exceção**: o bot só pergunta o que é ambíguo ("Pix de R$ 45 do cliente_12: venda ou casa?"). Dinheiro vivo entra por áudio ou texto.
3. **Dossiê verificável**: cada número marcado como verificado (`origem = open_finance`) ou declarado (`origem = audio`).
4. **Mapa do Crédito Delas + parcela que cabe**: cruza o perfil dela com programas reais de crédito para mulheres e testa a parcela nos 12 meses dela.

## Estrutura

| Pasta | O que é | Responsável |
| --- | --- | --- |
| `bot/` | Bot do Telegram (Python, `python-telegram-bot`) | Giovanna |
| `api/` | Dados, regras e endpoint `GET /painel/{usuaria_id}` (Python, FastAPI) | Dri |
| `painel/` | Painel web para celular e dossiê para imprimir | Tarsila |
| `supabase/` | SQL das tabelas | todas |

O formato dos dados compartilhados está em [CONTRATO.md](CONTRATO.md). **Leia antes de escrever código.**

## Regras

- Trabalhe só na pasta da sua parte. Não altere arquivos de outra pasta.
- Mudança no `CONTRATO.md` só com aviso no grupo, num PR separado.
- O bot é dividido em **canal** (Telegram) e **núcleo**. O núcleo recebe `{usuaria_id, texto, audio}` e devolve o texto da resposta, sem depender do Telegram.
- Chaves só no `.env` (nunca no Git). Use o `.env.example` como modelo.
- Use **apenas dados fictícios**. Nunca coloque extrato, nome ou CPF real no código, no banco ou nos prompts.
- Nome de cliente nunca é guardado: use `contraparte` pseudonimizada (`cliente_12`).
- Programas de crédito: só regras tiradas de fonte oficial, com link e data de conferência. **Nunca invente taxas**; se a fonte não diz, mostre "taxa definida pelo banco, peça o CET".
- O bot não recomenda investimentos (atividade regulada pela CVM). Pode falar de reserva de emergência de forma genérica.
- Textos para a usuária: português simples, frases curtas, sem jargão contábil.

## Fluxo de trabalho

- Uma issue por vez, numa branch `issue-<número>-<nome-curto>`.
- PR para `main` com `Closes #<número>` na descrição.
- Travou por mais de 1 hora: corta e vira slide.
