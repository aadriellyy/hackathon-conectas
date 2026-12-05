# Caixa no Zap

Repositório do projeto desenvolvido no Hackathon feminino Conectadas (Desafio 1: Crédito sem barreiras).

Assistente no Telegram que transforma o histórico de Pix da empreendedora em prova de renda e indica o crédito barato a que ela tem direito, com uma parcela que cabe no caixa dela.

- Visão do projeto e regras do time: [CLAUDE.md](CLAUDE.md)
- Formatos de dados compartilhados: [CONTRATO.md](CONTRATO.md)

## Como rodar

1. Copie `.env.example` para `.env` e preencha as chaves.
2. No Supabase, rode [supabase/schema.sql](supabase/schema.sql) no SQL Editor.
3. Cada parte tem as instruções no próprio README: [bot/](bot/README.md), [api/](api/README.md), [painel/](painel/README.md).
