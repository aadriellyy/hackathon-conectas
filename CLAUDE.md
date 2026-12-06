# Dona do Caixa

Assistente no Telegram (no pitch: WhatsApp) que transforma o extrato da empreendedora (Pix, contas pagas e cartão) e o que ela conta por áudio em prova de renda, e indica o crédito barato a que ela tem direito, com uma parcela que cabe no caixa dela.

Desafio do hackathon: ajudar a mulher que empreende a organizar o caixa, provar que é boa pagadora e chegar ao crédito certo, sem cair em dívida cara.

Visão geral, como testar e como rodar: [README.md](README.md).

## O produto em 4 peças

1. **Raio-X do extrato**: ela autoriza o Open Finance e vê faturamento de 12 meses, clientes diferentes e quanto foi da casa. Na demo, o Open Finance é **simulado** com um JSON no formato do agregador Pluggy (página de autorização na API).
2. **Duas gavetas por exceção**: o bot só pergunta o que é ambíguo ("Pix de R$ 45 do cliente_12: venda ou casa?"). Dinheiro vivo entra por áudio ou texto. Ela pode corrigir a gaveta de um lançamento pelo bot (`t.me/<bot>?start=corrigir_<id>`).
3. **Dossiê verificável**: cada número marcado como verificado (`origem = open_finance`) ou declarado (`origem = audio`).
4. **Mapa do Crédito Delas + parcela que cabe**: cruza o perfil dela com programas de crédito para mulheres e testa a parcela nos 12 meses dela.

Em volta das 4 peças:

- **Letramento:** o bot responde "o que é DAS?" com o mesmo texto do botão "? Ajuda" do painel (`painel/src/ajuda/conteudo.json`) e tem o atalho "💡 Por que isso me ajuda?".
- **Acessibilidade:** o painel tem letra maior, alto contraste, letra simples, sem animação, ouvir o resumo e Libras. No bot, ela pode mandar áudio em vez de escrever.

## Estrutura

| Pasta | O que é | Responsável |
| --- | --- | --- |
| `bot/` | Bot do Telegram (Python, `python-telegram-bot`, Gemini) | Giovanna |
| `api/` | Dados, regras, Open Finance simulado e endpoint `GET /painel/{usuaria_id}` (Python, FastAPI) | Dri |
| `painel/` | Painel web para celular, dossiê para imprimir, ajuda e acessibilidade (Vite, React) | Tarsila |
| `supabase/` | SQL das tabelas | todas |
| `docs/` | Imagens do README | todas |

Gabi: pesquisa e tabela oficial de programas de crédito (`api/programas.json`, ainda não entregue; a API usa `api/programas_exemplo.json`).

O formato dos dados compartilhados está em [CONTRATO.md](CONTRATO.md). **Leia antes de escrever código.**

## Regras

- Trabalhe só na pasta da sua parte. Não altere arquivos de outra pasta.
- Mudança no `CONTRATO.md` só com aviso no grupo, num PR separado.
- O bot é dividido em **canal** (Telegram) e **núcleo**. O núcleo recebe `Entrada(contato, texto, audio, ref)` e devolve `Resposta(texto, botoes, ref, imagem)`, sem depender do Telegram.
- Chaves só no `.env` (nunca no Git). Use o `.env.example` como modelo.
- Use **apenas dados fictícios**. Nunca coloque extrato, nome ou CPF real no código, no banco ou nos prompts.
- Nome de cliente nunca é guardado: use `contraparte` pseudonimizada (`cliente_12`).
- Programas de crédito: só regras tiradas de fonte oficial, com link e data de conferência. **Nunca invente taxas**; se a fonte não diz, mostre "taxa definida pelo banco, peça o CET".
- O bot não recomenda investimentos (atividade regulada pela CVM). Pode falar de reserva de emergência de forma genérica.
- Textos para a usuária: português simples, frases curtas, sem jargão contábil. Tom de amigo, nunca de cobrança: as regras estão no topo de `bot/textos.py`, e `bot/tests/test_tom.py` confere.
- O bot diz que é um assistente automático. Sem rosto nem nome de pessoa.

## Demo

- **Bot:** roda por *polling* num computador da equipe (não precisa de endereço público). Só uma cópia por vez: duas cópias com o mesmo token derrubam uma à outra.
- **API e painel:** no Render, plano gratuito (#36). A API dorme depois de 15 minutos sem uso; abra o painel uns minutos antes de apresentar.
- **Usuária de exemplo:** Joana (fictícia). CNPJ de teste: `12.345.678/0001-00` (MEI ativa simulada, sem consultar a Receita).
- Não faça merge na `main` entre o envio do slide e a apresentação: o Render publica de novo a cada push.

## Pendências conhecidas

- `CONTRATO.md` não tem os campos que a API já devolve na parcela e no mapa (`mapa[].taxa_texto`, `parcela.prazo_meses`, `parcela.juros_pagos_12m`, `parcela.explicacao`, `parcela.comparacao`). Precisa de PR no contrato.
- Regra da parcela: decidir no grupo se a sobra do mês desconta os gastos da casa.
- Painel: link "Está errado?" em cada lançamento (o bot já corrige).
- Bot: o ramo, a conta e o "tem CNPJ?" do começo ficam só na memória do bot (guardar no banco pede coluna nova no contrato).

## Fluxo de trabalho

- Uma issue por vez, numa branch `issue-<número>-<nome-curto>`.
- PR para `main` com `Closes #<número>` na descrição.
- Travou por mais de 1 hora: corta e vira slide.
