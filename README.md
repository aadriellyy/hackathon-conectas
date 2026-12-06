<div align="center">

<img src="docs/imagens/banner.png" alt="Dona do Caixa: do extrato ao crédito certo" width="100%" />

**Assistente no chat que transforma o extrato da empreendedora em prova de renda<br />e mostra o crédito barato que cabe no caixa dela.**

<a href="https://t.me/donadocaixa_hackathon_bot"><img src="https://img.shields.io/badge/Testar_o_bot-Telegram-f2552c?style=for-the-badge&logo=telegram&logoColor=white" alt="Testar o bot no Telegram" /></a>
<a href="https://dona-do-caixa-front.onrender.com"><img src="https://img.shields.io/badge/Ver_o_painel-exemplo-f47aa6?style=for-the-badge" alt="Ver o painel de exemplo" /></a>
<a href="https://dona-do-caixa.onrender.com/docs"><img src="https://img.shields.io/badge/API-docs-3a1a22?style=for-the-badge&logo=fastapi&logoColor=white" alt="Documentação da API" /></a>
<a href="https://claude.ai/artifact/WEpd9uNPqhF5WuESpQkRCB#slide-07dc424b27e7"><img src="https://img.shields.io/badge/Ver_o_pitch-slides-ffe7d6?style=for-the-badge" alt="Ver a apresentação do pitch" /></a>

<sub>Hackathon Conectadas 2026 · Desafio 1: Crédito · Equipe Hackathonas</sub>

</div>

<!-- Endereços do Render: conferir depois do deploy (#36) e trocar aqui se o Render der outro nome. -->

---

## 🧡 O problema

Quem trabalha por conta própria não tem holerite. O dinheiro do negócio e o da casa caem na mesma conta, e o banco não consegue ver quanto ela ganha. Resultado: crédito caro (cartão, cheque especial) ou nenhum crédito, mesmo para quem paga tudo em dia.

## ✺ A solução

A **Dona do Caixa** conversa com ela no chat (Telegram na demo, WhatsApp no produto) e faz 4 coisas:

| | | |
| --- | --- | --- |
| 🏦 | **Lê o extrato** | Com a autorização dela, pelo Open Finance: Pix, contas pagas e cartão. Calcula quanto ela vendeu em 12 meses. |
| 🗂️ | **Separa negócio e casa** | Só pergunta o que é ambíguo: "Pix de R$ 45 do cliente_47: foi venda ou coisa da casa?". |
| 📝 | **Anota o dinheiro vivo** | Por áudio ou texto: "vendi 3 bolos, 60 no Pix". O que o banco não vê entra como declarado. |
| 💳 | **Mostra o crédito certo** | Cruza o perfil dela com programas de crédito para mulheres e testa a parcela nos 12 meses dela. |

Tudo vira um **painel** no celular e um **Dossiê de Boa Pagadora**: uma folha em que cada número diz de onde veio, ✅ verificado (banco) ou 🗣️ declarado (ela contou).

<table>
  <tr>
    <td align="center" width="33%"><img src="bot/imagens/boas_vindas.png" alt="Boas-vindas do bot: seu caixa em 3 passos" width="100%" /><br /><sub><b>Bot</b>: o caminho em 3 passos</sub></td>
    <td align="center" width="33%"><img src="docs/imagens/painel.png" alt="Painel da Joana no celular: vendeu R$ 14.030 em 12 meses, 52 clientes" width="100%" /><br /><sub><b>Painel</b>: o ano dela, mês a mês</sub></td>
    <td align="center" width="33%"><img src="docs/imagens/dossie.png" alt="Dossiê de Boa Pagadora da Joana, com nota 82 e crédito indicado" width="100%" /><br /><sub><b>Dossiê</b>: a renda dela numa folha</sub></td>
  </tr>
</table>

<sub>Joana é uma pessoa fictícia. Todos os dados do projeto são de exemplo.</sub>

## 📱 Como testar

1. Abra o bot: **[t.me/donadocaixa_hackathon_bot](https://t.me/donadocaixa_hackathon_bot)** (ou leia o QR code do slide) e toque em **Começar**.
2. Leia o aviso de privacidade e toque em **Aceito**. Responda (ou pule) as 4 perguntas rápidas: nome, o que vende, conta e CNPJ.
3. Toque em **🏦 Conectar meu banco**, abra o link e toque em **Autorizar**. O banco é simulado e traz 12 meses de extrato fictício. Volte ao chat e toque em **✅ Já autorizei**.
4. Toque em **🗂️ Separar negócio e casa** e responda uma ou duas perguntas.
5. Mande um **áudio** contando uma venda, por exemplo "vendi três bolos, sessenta reais no Pix", e toque em **👍 Certo**.
6. Toque em **💳 Ver créditos para mim** e mande o CNPJ de teste **`12.345.678/0001-00`**. O bot confirma "MEI ativa" (simulado), mostra o programa liberado e pergunta quanto você quer pedir. Responda **5000** para ver se a parcela cabe.
7. Toque em **📊 Ver meu painel**. No painel, experimente **Gerar meu dossiê**, o botão **? Ajuda** e o botão de **Acessibilidade** (letra maior, alto contraste, ouvir o resumo, Libras).
8. Para recomeçar do zero: escreva **`apagar meus dados`**.

Outras coisas para perguntar ao bot: **"o que é DAS?"**, **"por que isso me ajuda?"**, **"ajuda"**.

> [!NOTE]
> A API fica num plano gratuito que "dorme" depois de 15 minutos sem uso. Se o painel ou o banco demorarem na primeira vez, espere cerca de 1 minuto.

## 🧩 Como funciona

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#ffe7d6", "primaryBorderColor": "#f2552c", "primaryTextColor": "#3a1a22", "lineColor": "#f47aa6", "fontFamily": "sans-serif"}}}%%
flowchart LR
    ela(["👩🏽 Empreendedora"])
    subgraph chat["Chat"]
      bot["🤖 Bot<br/>Python"]
    end
    ia["✨ Gemini<br/>áudio → JSON"]
    receita["🏛️ BrasilAPI<br/>CNPJ / MEI"]
    api["⚙️ API<br/>FastAPI"]
    banco["🏦 Open Finance<br/>simulado (Pluggy)"]
    db[("🗄️ Supabase<br/>Postgres")]
    painel["📊 Painel<br/>React"]

    ela <--> bot
    bot --> ia
    bot --> receita
    bot -- grava --> db
    bot -- lê GET /painel --> api
    banco -- importa --> api
    api <--> db
    painel -- GET /painel --> api
    ela --> painel
```

| Peça | O que faz | Tecnologia | Detalhes |
| --- | --- | --- | --- |
| **Bot** | Conversa, consentimento, anotação por áudio, perguntas das duas gavetas, CNPJ, créditos | Python, `python-telegram-bot`, Gemini | [bot/README.md](bot/README.md) |
| **API** | Importa o Open Finance, calcula resumo, Nota de Constância, Mapa do Crédito e parcela, serve `GET /painel/{id}` | Python, FastAPI | [api/README.md](api/README.md) |
| **Painel** | Painel para celular, dossiê para imprimir, ajuda e acessibilidade | Vite, React, CSS puro | [painel/README.md](painel/README.md) |
| **Banco de dados** | Tabelas `usuarias` e `lancamentos` | Supabase (Postgres) | [supabase/schema.sql](supabase/schema.sql) |

O formato dos dados que as peças trocam está no [CONTRATO.md](CONTRATO.md).

**Detalhes de cada peça:**
- **Bot:** dividido em **canal** (Telegram) e **núcleo** (as regras da conversa). Para ir ao WhatsApp, basta escrever outro canal. O núcleo não muda.
- **Open Finance:** simulado com um extrato fictício no formato do agregador [Pluggy](https://docs.pluggy.ai). Para usar o Pluggy de verdade, troca-se só o cliente; o importador fica igual.
- **Programas de crédito:** só regras tiradas de fonte oficial, com link e data de conferência. O projeto **nunca inventa taxa**. Quando a fonte não diz, o bot e o painel mostram "taxa definida pelo banco, peça o CET".

### ✨ Uso de IA

O **Gemini** (Google) transcreve os áudios e transforma a frase em dados ("vendi 3 bolos, 60 no Pix" vira entrada de R$ 60, negócio, Pix). Também decide, quando ela responde por áudio, se um Pix foi do negócio ou da casa.

A IA não decide crédito nem calcula nada: todas as contas (faturamento, nota, parcela) são regras fixas na API, que dá para conferir à mão. Nenhum nome de cliente é enviado ou guardado.

## 🔒 Privacidade e cuidado

- **Consentimento antes de tudo:** nada é guardado antes do "Aceito". O aviso diz o que é guardado e para quê, e que o bot não é banco nem cobrança.
- **Apagar é fácil:** `apagar meus dados` apaga a usuária e todos os lançamentos.
- **Sem nome de cliente:** quem paga vira `cliente_12`, `fornecedor_3`.
- **Golpe:** o bot nunca pede senha nem código, e avisa sempre que alguém fala nisso.
- **Tom de amigo, nunca de cobrança.** Gasto com a família não é erro, e não pegar crédito também é uma opção. As regras de tom ficam em [bot/textos.py](bot/textos.py) e um teste barra palavras de culpa e pressão.
- **Banco de dados fechado:** Row Level Security ligado. Só o bot e a API acessam o Supabase. O painel lê pela API.
- **Dados de teste:** a demo usa o plano gratuito do Gemini. Use só dados de exemplo.

## 💻 Como rodar localmente

Pré-requisitos: Python 3.12+, Node 20+ e um projeto no [Supabase](https://supabase.com).

```bash
# 1. Chaves: copie e preencha (Supabase, Telegram, Gemini, endereços)
cp .env.example .env

# 2. Banco: rode supabase/schema.sql no SQL Editor do Supabase

# 3. API (http://localhost:8000/docs)
cd api && pip install -r requirements.txt && uvicorn main:app --reload

# 4. Painel (http://localhost:5173), em outro terminal
cd painel && npm install && npm run dev

# 5. Bot, em outro terminal, da raiz do repositório
python -m venv bot/.venv
bot/.venv/Scripts/pip install -r bot/requirements.txt   # Linux/Mac: bot/.venv/bin/pip
bot/.venv/Scripts/python bot/main.py
```

**Testes:**
- Bot: `bot/.venv/Scripts/python -m pytest bot/tests`
- API: `cd api && python -m unittest -v`

**Na demo,** o painel e a API ficam no Render (plano gratuito), e o bot roda por *polling*. Ele não precisa de endereço público: basta o computador ligado com o `.env`. O passo a passo do Render está na [issue #36](https://github.com/aadriellyy/hackathon-conectas/issues/36).

## 🚀 Próximos passos

- **WhatsApp:** escrever o canal do WhatsApp. O núcleo do bot já não depende do Telegram.
- **Open Finance de verdade:** conectar ao Pluggy, com o mesmo importador.
- **Tabela oficial de programas** (`api/programas.json`), com mais linhas de crédito para mulheres e as regras de cada uma.
- **IA em plano pago,** em que o Google não usa as mensagens para treinar.
- **Corrigir pelo painel:** o link "Está errado?" em cada lançamento. O bot já sabe corrigir.
- **Bot sempre no ar,** com *webhook* ou um serviço dedicado.

## 👩🏽‍💻 Equipe Hackathonas

Estudantes da Universidade de Brasília (UnB).

| | Parte |
| --- | --- |
| **Giovanna Felipe** | Bot e conversa ([bot/](bot/)) |
| **Adrielly Lima** | Dados, regras e API ([api/](api/)) |
| **Tarsila Marques** | Painel, dossiê e acessibilidade ([painel/](painel/)) |
| **Gabriella Caetano** | Pesquisa e programas de crédito |

<div align="center">
<sub>dona do caixa ✺ do extrato ao crédito certo</sub>
</div>
