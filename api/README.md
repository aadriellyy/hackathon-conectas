# api/

Dados e regras. Responsável: Dri. Issues: #6, #7, #8, #9.

- Python, FastAPI.
- Open Finance simulado: JSON fictício de 12 meses no formato de transações do Pluggy, importado para `lancamentos` com `origem = open_finance`.
- Cálculos do resumo, Nota de Constância, DAS em dia, limite do MEI, Mapa do Crédito (`programas.json`) e parcela que cabe.
- Endpoint `GET /painel/{usuaria_id}` no formato do [CONTRATO.md](../CONTRATO.md). Gerar também `painel/painel_exemplo.json`.
