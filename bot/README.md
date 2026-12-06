# bot/

Bot do Telegram. Responsável: Giovanna. Issues: #2, #3, #4, #5, #26.

- Python, `python-telegram-bot`, rodando por polling (não precisa de URL pública).
- Grava em `lancamentos` com `origem = audio` (vale para áudio e texto) e lê `GET /painel/{usuaria_id}` da API.

## Como rodar

Na raiz do repositório:

```bash
python -m venv bot/.venv
bot/.venv/Scripts/pip install -r bot/requirements.txt   # Linux/Mac: bot/.venv/bin/pip
bot/.venv/Scripts/python bot/main.py
```

Precisa de `TELEGRAM_BOT_TOKEN` no `.env` da raiz (criar o bot no @BotFather com `/newbot`).
Sem `SUPABASE_URL` e `SUPABASE_SERVICE_KEY`, o bot roda com os dados só em memória (somem ao reiniciar).

Testes: `bot/.venv/Scripts/python -m pytest bot/tests`

## Como está organizado

| Arquivo | O que faz |
| --- | --- |
| `main.py` | Liga tudo e roda o bot |
| `canal_telegram.py` | **Canal**: só Telegram. Monta a `Entrada`, chama o núcleo, mostra a `Resposta` |
| `nucleo.py` | **Núcleo**: regras da conversa. Não importa nada do Telegram |
| `ia.py` | Gemini: transcreve áudio, extrai JSON e valida |
| `repositorio.py` | Supabase (ou memória, sem chave) |
| `textos.py` | Tudo o que a usuária lê (as regras de tom estão no topo do arquivo) |
| `termos.py` | Responde "o que é DAS?" com o texto da ajuda do painel |
| `config.py` | Lê o `.env` |

O núcleo recebe `Entrada(contato, texto, audio)` e devolve `Resposta(texto, botoes)`.
`contato` é o id da conversa no canal (vai para `usuarias.chat_id`); o núcleo descobre o `usuaria_id` a partir dele.
É o contato, e não o `usuaria_id`, porque antes do aceite a usuária ainda não existe no banco.
Quando ela toca num botão, o canal manda o rótulo do botão como `texto`.
Para ir para o WhatsApp: escrever um `canal_whatsapp.py` que faz o mesmo; o núcleo não muda.

## Registro por áudio e texto (#3)

Ela manda "vendi 3 bolos, 60 no Pix" (texto ou áudio). O Gemini transcreve e devolve JSON com os itens.
`ia.validar_itens()` descarta o que não faz sentido. O bot mostra um resumo com 👍 Certo / ✏️ Corrigir.
Só no 👍 grava em `lancamentos` (`origem = audio`, `status = confirmado`, `contraparte = null`).
Se ela mandar outra mensagem em vez de tocar no botão, a nova substitui a pendente: é o jeito de corrigir.
Os pendentes ficam na memória do bot (se o bot reiniciar, ela precisa mandar de novo).

Cada resumo tem um `ref` curto que vai no botão (`callback_data = "ref|rótulo"`). Botão de resumo antigo
não grava nada: o bot avisa que o resumo é antigo.

Item em dúvida (a IA não sabe se é negócio ou casa): os botões viram 💼 Negócio / 🏠 Casa / ✏️ Corrigir,
e a escolha vale para os itens em dúvida daquela mensagem. Se ela confirmar escrevendo ("certo") sem escolher,
o item vai com `escopo = duvida` e `status = pendente`, como no importador do Open Finance, e entra nas perguntas da #4.

Precisa de `GEMINI_API_KEY` no `.env` (https://aistudio.google.com/apikey). O modelo principal é `gemini-3.5-flash-lite` (rápido, mais cota grátis)
e o reserva é `gemini-3.8-flash`: se o principal der cota estourada (429) ou ficar ocupado (503),
o bot tenta o reserva; se os dois falharem, pede para ela mandar de novo em 1 minuto.
Para trocar: `GEMINI_MODEL=...` e `GEMINI_MODEL_RESERVA=...` no `.env`.
O `gemini-2.5-flash` não serve: não está mais disponível para chaves novas.

Testes com a IA de verdade (sem Telegram nem banco):

```bash
bot/.venv/Scripts/python bot/testar_audio.py caminho/audio.ogg      # áudio: JSON cru + validado
bot/.venv/Scripts/python bot/testar_audio.py "vendi 80 em dinheiro"  # texto
bot/.venv/Scripts/python bot/testar_frases.py                        # 5 frases básicas
bot/.venv/Scripts/python bot/testar_frases.py --todas                # as 20 de frases_teste.py
```

Para ter um `.ogg`: no Telegram Desktop, botão direito num áudio > "Salvar como". Só frases fictícias.

## Duas gavetas: perguntas sobre o que ficou em dúvida (#4)

O bot busca os lançamentos dela com `escopo = duvida` e `status = pendente` (do Open Finance ou do áudio)
e pergunta um de cada vez, do mais novo para o mais antigo:
"Pix de R$ 45,00 recebido do cliente_47 em 21/11. Foi venda ou coisa da casa?" (botões Negócio / Casa / Pular).

- **Quando:** ela toca em "🗂️ Separar negócio e casa" (aparece sempre que há Pix para separar) ou escreve "dúvidas".
- **Resposta:** botão, texto curto ("foi venda", "da casa") ou áudio (a IA decide negócio/casa em `ia.ExtratorGemini.gaveta`).
  Mensagem com valor ("vendi 60") no meio das perguntas é lançamento novo, não resposta.
- **No banco:** `escopo` vira `negocio` ou `casa` e `status` vira `confirmado`. O painel lê direto de `lancamentos`.
- Pulada fica para a próxima rodada. Botão de pergunta antiga não sobrescreve a resposta.
- `duvidas.py`: texto da pergunta e leitura da resposta escrita.

## CNPJ e programa liberado (#5)

Ela manda o CNPJ no meio da conversa ("meu cnpj é 12.345.678/0001-00"). O bot (`cnpj.py`):
1. confere os dígitos verificadores; errado nem vai para a BrasilAPI;
2. consulta `https://brasilapi.com.br/api/cnpj/v1/{cnpj}`: MEI ativa = `descricao_situacao_cadastral = ATIVA` e `opcao_pelo_mei = true`;
3. grava `usuarias.cnpj` e `usuarias.mei_ativo` (a razão social, que no MEI é o nome dela, não é guardada);
4. lê o Mapa do Crédito da API (`GET /painel/{id}`, em `api_cliente.py`) antes e depois e avisa os programas que ficaram liberados,
   com onde pedir, taxa, documentos (de `api/programas.json`) e link oficial. Nada é inventado: sem API no ar, ela só recebe
   "Confirmei na Receita: você é MEI ativa".

**CNPJ da demo:** `12.345.678/0001-00` (ou `CNPJ_DEMO=...` no `.env`). É fictício, com dígito verificador errado de propósito,
então não existe na Receita; o bot responde "MEI ativa" simulado sem consultar a BrasilAPI. Qualquer outro CNPJ é consultado de verdade.

## Integração com a API: banco, quanto pedir e painel

- **🏦 Conectar meu banco** (menu): manda o link `{API_URL}/open-finance/autorizar/{usuaria_id}` (Open Finance simulado da API).
  Ela autoriza na página, volta e toca em **✅ Já autorizei**: o bot lê `GET /painel` e responde com faturamento,
  clientes e quantas dúvidas há, mais o link do painel. Se ainda não chegou nada, diz isso; não inventa número.
- **Quanto pedir:** depois do CNPJ, se um programa ficou liberado e a API ainda não tem `parcela`
  (falta `usuarias.valor_desejado`), o bot pergunta "quanto você pensa em pedir?". Aceita "5000", "5.000", "5 mil".
  Grava em `usuarias.valor_desejado`, lê o painel de novo e mostra a `explicacao` e a `comparacao` da parcela.
  "Agora não" ou mudar de assunto não grava nada ("vendi 50" continua sendo venda).
- **📊 Ver meu painel** (menu): manda `{PAINEL_URL}/?id={usuaria_id}`.
- **Data:** o bot usa a data de Brasília (`config.hoje_brasilia`), igual à API. Com o servidor em UTC,
  uma venda anotada depois das 21h ficaria com a data de amanhã e sumiria do painel até meia-noite.

Teste de ponta a ponta (bot + cálculo da API, sem banco): `bot/tests/test_integracao.py`.

## Corrigir a gaveta pelo painel ("Está errado?")

A regra do Open Finance acerta a maioria, mas não tudo. O valor e a data vêm do banco e não mudam (são a prova);
a gaveta (negócio ou casa) é um palpite nosso, e ela pode corrigir.

- O painel põe em cada lançamento o link `{VITE_BOT_URL}?start=corrigir_<id do lançamento>`.
- O Telegram abre a conversa e manda `/start corrigir_<id>`; o canal entrega `corrigir_<id>` ao núcleo.
- O bot busca o lançamento **só se for dela** (`repositorio.lancamento` filtra por `usuaria_id`) e pergunta:
  "Pix de R$ 45,00 recebido do cliente_47 em 21/11. Hoje está como casa. Foi do negócio ou da casa?"
  com 💼 Negócio / 🏠 Casa / Deixar como está. Resposta escrita ("foi do negócio") também vale.
- Grava só `escopo` e `status = confirmado` (`repositorio.corrigir_gaveta`). Se era dúvida, sai das perguntas.
- Editar pelo bot, e não pelo painel: o painel abre só com o id no link, e quem corrige tem que ser a dona da conversa.

## Consentimento (LGPD)

Na primeira mensagem o bot explica o que guarda e avisa que nunca pede senha ou código.
A linha em `usuarias` só é criada quando ela aceita. Antes disso, nada é gravado (nem áudio).
O texto diz que os áudios e mensagens passam por uma IA do Google.

**Apagar:** ela escreve `apagar meus dados`, o bot pede confirmação (botão "Apagar tudo") e apaga a linha em `usuarias`;
os lançamentos vão junto (`on delete cascade`). Se ela mandar outra coisa em vez de confirmar, nada é apagado.

**Lembrete de golpe:** se a mensagem fala de senha, token ou código do banco/SMS/verificação, o lembrete vai
**junto** com a resposta normal. A mensagem nunca é descartada ("código de barras" do boleto não dispara).

## Tom, apresentação e aviso do DAS (#26)

Princípios de design tirados da síntese de evidência do grupo. Quase nenhum estudo foi feito com
brasileiras de baixa renda, então são princípios, não promessa de resultado.

- **Tom** (`textos.py`): jeito de amigo, nunca de cobrança. Convida ("quando puder", "se quiser") em vez de mandar,
  e quando algo dá errado a culpa nunca é dela. Fala da ação, não da pessoa; gasto com a família não é "supérfluo".
  Amigo no jeito, não na identidade: o bot diz que é um assistente automático. Consentimento e pedido de dados em tom sóbrio.
  O teste `test_tom.py` barra palavras de culpa ("supérfluo", "gastou demais"), de cobrança ("você precisa", "pague",
  "regularize") e de pressão para o crédito.
- **Crédito sem empurrar:** o aviso de programa não tem festa ("Você é MEI ativa, então pode pedir o..."),
  mostra a parcela testada nos meses dela (`parcela` da API) e diz quando não cabe. Sempre termina com
  "Não pegar crédito agora também é uma opção."
- **Elogio com número:** depois de anotar uma venda, o bot diz quantas vendas ela anotou na semana (de segunda até hoje) e quanto deu.
  Só conta o que ela anotou (`origem = audio`, confirmado), não o Open Finance.
- **Perguntas depois do aceite**, todas com "Pular":
  1. "Como você quer que eu te chame?" (nome ou apelido). Vai para `usuarias.nome`, só o primeiro nome
     (`ler_nome`: "me chama de Jô" → "Jô"). O bot usa na conversa ("Oi, Joana, que bom te ver!") e o painel mostra "Olá, Joana!".
  2. "O que você vende ou faz?" (🍰 Comida, 💅 Beleza, 👗 Roupas e artesanato, 🧹 Serviços, Outra coisa, ou escrito:
     "faço unha"). Muda os exemplos: para beleza, "fiz 2 escovas, 80 no Pix" em vez de "vendi 3 bolos" (`textos.EXEMPLOS`).
  3. "Você usa a mesma conta para o negócio e para a casa?" e 4. "Você tem CNPJ?". Cada resposta tem um acolhimento
     ("Não sei" explica o que é MEI, sem tratar como erro). Quem diz que não tem CNPJ não é perguntada de novo no passo 3.

  Mandar outra coisa ("oi", um valor, um botão do menu, "o que é DAS?") encerra as perguntas e segue a conversa.
  O ramo, a conta e o CNPJ ficam na memória do bot (`Nucleo.perfil_inicial`); guardar no banco pediria uma coluna nova (CONTRATO.md).
- **Boas-vindas em imagem:** no fim das perguntas, o bot manda `imagens/boas_vindas.png` (os 3 passos e o que ele faz,
  nas cores e letras do painel). A legenda diz em texto o mesmo que a imagem: o Telegram não tem texto alternativo
  para foto, e quem usa leitor de tela só ouve a legenda. Só dois botões: "🏦 Conectar meu banco" e
  "💡 Por que isso me ajuda?", para o foco ser o banco. Os outros continuam no resto da conversa e no menu do "oi". O núcleo só diz qual é a imagem (`Resposta.imagem`); o canal manda como foto.
  Para mudar a imagem: edite `imagens/boas_vindas.html` e rode `.venv/Scripts/python imagens/gerar.py boas_vindas`
  (usa o Edge ou o Chrome sem janela e as fontes do `painel/node_modules`). Sem o PNG, o bot volta ao texto.
- **"💡 Por que isso me ajuda?"** (no menu do "oi", na ajuda, nas boas-vindas, ou escrevendo "por que", "pq"):
  explica em poucas linhas por que a prova de renda abre o crédito barato e oferece 4 assuntos, um de cada vez:
  o que o painel mostra (com o link), por que anotar as vendas, por que separar casa e crédito barato x caro (CET).
  Cada assunto traz o próximo passo e os outros assuntos. Letramento em pedaços pequenos, sem textão.
- **Foto de perfil:** `imagens/perfil.png` (640x640), um balão de conversa com R$ nas cores do painel. Não é rosto
  de pessoa: o bot diz que é um assistente automático. Para trocar: @BotFather → `/setuserpic` → escolher o bot → mandar o PNG.
  Gerada de `imagens/perfil.html` com `.venv/Scripts/python imagens/gerar.py perfil`.
- **Painel à vista:** o link vem nas boas-vindas, no "Tudo o que eu faço" e depois de conectar o banco.
  Depois de anotar uma venda ou gasto, o bot diz "📊 Já aparece no seu painel." e traz o botão "📊 Ver meu painel".
- **Tudo o que eu faço:** depois das perguntas (e quando ela escreve "ajuda", "o que você faz?" ou toca em
  "❓ Tudo o que eu faço", fixo no menu), o bot diz o objetivo e todas as funções: banco, anotar, separar, créditos,
  painel (com o link, desde o primeiro dia) e tirar dúvidas de palavras ("o que é DAS?") no chat ou no "? Ajuda" do painel.
- **Trilha de 3 passos** (`/start`, "oi", "eai", "menu", "tudo bem?"...): 1. conectar o banco e ver quanto vendeu;
  2. separar negócio e casa; 3. ver os créditos. O que ela já fez ganha ✅, e o bot diz qual é o próximo passo.
  O estado vem do banco (`repositorio.situacao`: tem extrato do Open Finance? tem CNPJ?) e das dúvidas pendentes.
- **Nenhuma mensagem sem saída:** toda resposta sem botões ganha os botões do próximo passo (`Nucleo._proximos`,
  até 4, o próximo passo primeiro). Ficam sem botões só as que esperam ela escrever ("Me conta como foi...")
  e as que já têm os seus (resumo, pergunta, quanto pedir). "Não entendi" também mostra o que o bot sabe fazer.
- **Botões dizem o que ela ganha:** 🏦 Conectar meu banco / 🗂️ Separar negócio e casa / 💳 Ver créditos para mim /
  📝 Anotar venda ou gasto / 📊 Ver meu painel. "Ver créditos" explica por que o CNPJ ajuda e oferece "Não tenho CNPJ",
  que mostra o Mapa do Crédito e como virar MEI. Botões com os nomes antigos, já na conversa, continuam funcionando.
- **Termos:** "o que é DAS?" responde com o texto de `painel/src/ajuda/conteudo.json`, o mesmo do botão "? Ajuda"
  do painel (#25), sem escrever o conteúdo duas vezes. O bot acha a pergunta pelo `id` e pelos `outros_nomes`,
  vira as listas em "•" e põe a fonte oficial (`fontes`) no fim. Sem o arquivo, responde que ainda não tem a explicação.
- **Aviso do DAS (opcional):** quando a Receita confirma que ela é MEI ativa, o bot pergunta uma vez se ela quer o aviso.
  Só quem toca em "Sim, quero" recebe. O aviso não diz só "pague": oferece "Tá curto esse mês", que mostra pagar com atraso,
  parcelar DAS atrasado e comparar o custo antes de usar cheque especial (fonte: Receita Federal, com link no texto).
  **Na demo**, o aviso dispara com `/das` (ou escrevendo `aviso do das`), sem depender de horário.
  Quem pediu o aviso fica na memória do bot: some se o bot reiniciar. Para parar: `parar aviso do das`.
