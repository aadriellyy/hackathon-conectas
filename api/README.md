# api/

Dados e regras. Responsável: Dri. Issues: #6, #7, #8, #9.

- Python, FastAPI.
- Open Finance simulado: JSON fictício de 12 meses no formato de transações do Pluggy, importado para `lancamentos` com `origem = open_finance`.
- Cálculos do resumo, Nota de Constância, DAS em dia, limite do MEI, Mapa do Crédito (`programas.json`) e parcela que cabe.
- Endpoint `GET /painel/{usuaria_id}` no formato do [CONTRATO.md](../CONTRATO.md). Gerar também `painel/painel_exemplo.json`.

## Como rodar

```bash
cd api
pip install -r requirements.txt
```

Os comandos abaixo rodam de dentro de `api/`. As chaves do Supabase ficam no `.env` da raiz.

## Open Finance simulado (issue #6)

O extrato da Joana é **fictício**, mas está no mesmo formato das respostas da API do [Pluggy](https://docs.pluggy.ai) (item, contas e transações). Para usar o Pluggy de verdade, basta trocar o `PluggyMock` por um cliente que chame a API com os mesmos métodos. O importador fica igual.

| Arquivo | O que faz |
| --- | --- |
| `open_finance/dados/joana_pluggy.json` | Extrato fictício: dez/2025 a nov/2026, conta corrente + cartão |
| `open_finance/gerar_mock.py` | Gera o JSON acima (semente fixa: sai sempre igual) |
| `open_finance/pluggy_mock.py` | Cliente Pluggy simulado (`criar_item`, `listar_contas`, `listar_transacoes` com paginação) |
| `open_finance/classificar.py` | Regras: transação do Pluggy → lançamento do contrato |
| `open_finance/importador.py` | Autoriza, baixa, classifica e grava em `lancamentos` |
| `open_finance/autorizacao.py` e `rotas.py` | Tela simulada de "autorizar no app do banco" |

### Importar a Joana

```bash
python -m open_finance.importador          # mostra a tela de consentimento e pergunta
python -m open_finance.importador --sim    # autoriza sem perguntar
python -m open_finance.importador --sem-banco --sim   # testa sem Supabase
```

Cria a usuária com `chat_id = demo-joana` se ela não existir (ou use `--usuaria-id`). Pode rodar de novo: ele apaga os lançamentos `open_finance` dela e grava de novo. **Atenção:** isso desfaz as respostas que ela já deu às dúvidas.

Resultado esperado: 12 meses, 498 lançamentos, R$ 17.245 em vendas no Pix de 48 clientes (33 compraram mais de uma vez), 12 dúvidas para o bot perguntar.

### Autorizar pelo celular (demo)

```bash
uvicorn main:app --reload
```

O bot manda o link `{API_URL}/open-finance/autorizar/{usuaria_id}`. Ela vê o que vai ser compartilhado, toca em **Autorizar** e o extrato é importado. Quem chama pelo código usa `conectar_open_finance(usuaria_id, db)`.

### Como cada transação é classificada

| Regra | Vira |
| --- | --- |
| Movimento entre contas dela (pagamento da fatura do cartão) | ignorado |
| Guia "DAS - Simples Nacional" | `negocio` / `das` |
| Juros e encargos (rotativo, cheque especial) | `duvida` / `juros` |
| Compra em atacadista (CNAE 46xx) | `negocio` / `insumos`, `fornecedor_N` |
| Luz, água, internet, celular, aluguel, farmácia, roupa | `casa` |
| Mercadinho (pode ser ingrediente ou compra da casa) | `duvida` / `mercado` |
| Pix com alguém do mesmo sobrenome dela | `casa` / `familia`, `familia_N` |
| Pix recebido | `negocio` / `vendas`, `cliente_N` |
| Pix recebido de quem também recebe Pix dela | `duvida`, `cliente_N` |
| Pix enviado para pessoa | `duvida`, `pessoa_N` |

- `escopo = duvida` grava com `status = pendente`; o resto, `confirmado`.
- Nenhum nome, CPF ou CNPJ é gravado. A contraparte vira apelido e a descrição é escrita por nós (ex.: "Venda no Pix"), nunca copiada do banco.
- Limite conhecido: a regra do sobrenome confunde cliente com família se tiverem o mesmo sobrenome (num Silva, por exemplo). Na demo isso não acontece.
