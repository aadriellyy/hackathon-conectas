# bot/

Bot do Telegram. Responsável: Giovanna. Issues: #2, #3, #4, #5.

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
| `textos.py` | Tudo o que a usuária lê |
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

- **Quando:** ela escreve "dúvidas"; ou toca em "Responder", que aparece depois do "Anotado!" e no `/start` quando há dúvidas.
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

## Consentimento (LGPD)

Na primeira mensagem o bot explica o que guarda e avisa que nunca pede senha ou código.
A linha em `usuarias` só é criada quando ela aceita. Antes disso, nada é gravado (nem áudio).
O texto diz que os áudios e mensagens passam por uma IA do Google.

**Apagar:** ela escreve `apagar meus dados`, o bot pede confirmação (botão "Apagar tudo") e apaga a linha em `usuarias`;
os lançamentos vão junto (`on delete cascade`). Se ela mandar outra coisa em vez de confirmar, nada é apagado.

**Lembrete de golpe:** se a mensagem fala de senha, token ou código do banco/SMS/verificação, o lembrete vai
**junto** com a resposta normal. A mensagem nunca é descartada ("código de barras" do boleto não dispara).
