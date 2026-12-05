# bot/

Bot do Telegram. Responsável: Giovanna. Issues: #2, #3, #4, #5.

- Python, `python-telegram-bot`, rodando por polling (não precisa de URL pública).
- Duas camadas: `canal` (Telegram) e `nucleo` (transcrição, extração de JSON, regras). O núcleo recebe `{usuaria_id, texto, audio}` e devolve o texto da resposta.
- Grava em `lancamentos` com `origem = audio` (vale para áudio e texto) e lê `GET /painel/{usuaria_id}` da API.
