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
| `repositorio.py` | Supabase (ou memória, sem chave) |
| `textos.py` | Tudo o que a usuária lê |
| `config.py` | Lê o `.env` |

O núcleo recebe `Entrada(contato, texto, audio)` e devolve `Resposta(texto, botoes)`.
`contato` é o id da conversa no canal (vai para `usuarias.chat_id`); o núcleo descobre o `usuaria_id` a partir dele.
É o contato, e não o `usuaria_id`, porque antes do aceite a usuária ainda não existe no banco.
Quando ela toca num botão, o canal manda o rótulo do botão como `texto`.
Para ir para o WhatsApp: escrever um `canal_whatsapp.py` que faz o mesmo; o núcleo não muda.

## Consentimento (LGPD)

Na primeira mensagem o bot explica o que guarda e avisa que nunca pede senha ou código.
A linha em `usuarias` só é criada quando ela aceita. Antes disso, nada é gravado (nem áudio).
O texto diz que os áudios e mensagens passam por uma IA do Google.

**Apagar:** ela escreve `apagar meus dados`, o bot pede confirmação (botão "Apagar tudo") e apaga a linha em `usuarias`;
os lançamentos vão junto (`on delete cascade`). Se ela mandar outra coisa em vez de confirmar, nada é apagado.

**Lembrete de golpe:** se a mensagem fala de senha, token ou código do banco/SMS/verificação, o lembrete vai
**junto** com a resposta normal. A mensagem nunca é descartada ("código de barras" do boleto não dispara).
