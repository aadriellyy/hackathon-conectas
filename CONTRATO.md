# Contrato de dados

Bot, API e painel conversam só por estes formatos. Cada parte pode trabalhar sozinha usando dados de exemplo neste formato. Mudanças aqui só com aviso no grupo.

## 1. Tabela `usuarias`

| Campo | Tipo | Exemplo | Observação |
| --- | --- | --- | --- |
| `id` | uuid | | |
| `chat_id` | text | `"123456789"` | id do chat no Telegram |
| `nome` | text | `"Joana"` | só o primeiro nome |
| `cnpj` | text | `"12345678000190"` | só dígitos; vazio se informal |
| `mei_ativo` | boolean | `true` | preenchido pela consulta na BrasilAPI |
| `cadunico` | boolean | `false` | declarado por ela |
| `valor_desejado` | numeric | `5000` | quanto ela quer de crédito |
| `criado_em` | timestamptz | | |

## 2. Tabela `lancamentos`

Todas as fontes (Open Finance e áudio/texto) gravam aqui.

| Campo | Tipo | Valores |
| --- | --- | --- |
| `id` | uuid | |
| `usuaria_id` | uuid | referência a `usuarias.id` |
| `data` | date | `2026-11-28` |
| `tipo` | text | `entrada` \| `saida` |
| `valor` | numeric | sempre positivo, em reais |
| `escopo` | text | `negocio` \| `casa` \| `duvida` (`duvida` = o bot precisa perguntar) |
| `categoria` | text | `vendas`, `insumos`, `das`, `juros`, `familia`, `outros`... |
| `pagamento` | text | `pix` \| `dinheiro` \| `cartao` \| `boleto` |
| `contraparte` | text | pseudonimizada: `cliente_12`, `fornecedor_3`; nunca o nome real |
| `descricao` | text | curta, ex.: `3 bolos de pote` |
| `origem` | text | `open_finance` (verificado) \| `audio` (declarado; vale para áudio e texto) |
| `status` | text | `pendente` (aguardando 👍) \| `confirmado` |
| `criado_em` | timestamptz | |

```json
{
  "id": "6f1c...",
  "usuaria_id": "a2b9...",
  "data": "2026-11-28",
  "tipo": "entrada",
  "valor": 60.0,
  "escopo": "negocio",
  "categoria": "vendas",
  "pagamento": "pix",
  "contraparte": "cliente_12",
  "descricao": "3 bolos de pote",
  "origem": "audio",
  "status": "confirmado"
}
```

O SQL está em [supabase/schema.sql](supabase/schema.sql).

## 3. Arquivo `api/programas.json`

Lista de programas de crédito. Preenchido a partir da tabela da Gabi, **só com regras de fonte oficial**.

```json
[
  {
    "id": "fampe_mulher",
    "nome": "Fampe Mulher",
    "quem_pode": "texto curto para a usuária",
    "exige_mei": true,
    "exige_cadunico": false,
    "valor_max": null,
    "taxa_texto": "taxa definida pelo banco, peça o CET",
    "garantia": "texto curto",
    "onde_pedir": "texto curto",
    "documentos": ["CNPJ", "RG", "comprovante de residência"],
    "inscricao_ate": null,
    "fonte_url": "https://...",
    "conferido_em": "2026-12-05"
  }
]
```

`null` quando a fonte oficial não informa. Nunca preencher com estimativa.

## 4. Resposta de `GET /painel/{usuaria_id}`

É o que o painel, o dossiê e o bot leem.

```json
{
  "usuaria": { "nome": "Joana", "mei_ativo": true, "cadunico": false },
  "resumo": {
    "faturamento_12m": 14200.0,
    "clientes_distintos": 52,
    "clientes_recorrentes_pct": 60,
    "casa_pct": 18,
    "das_em_dia": true,
    "projecao_ano": 15800.0,
    "alerta_limite_mei": false,
    "nota": 78,
    "nota_detalhe": [
      { "criterio": "Regularidade", "pontos": 25, "max": 30, "explicacao": "Você vendeu em 46 de 53 semanas." }
    ]
  },
  "meses": [
    { "mes": "2026-01", "negocio_entrada": 1100.0, "negocio_saida": 420.0, "casa": 240.0, "sobra": 440.0 }
  ],
  "parcela": {
    "programa_id": "fampe_mulher",
    "valor_parcela": 280.0,
    "meses_que_cabe": 10,
    "meses_total": 12,
    "por_mes": [ { "mes": "2026-01", "sobra": 440.0, "cabe": true } ]
  },
  "mapa": [
    { "programa_id": "fampe_mulher", "nome": "Fampe Mulher", "elegivel": true, "falta": [], "fonte_url": "https://..." },
    { "programa_id": "pronampe_mulher", "nome": "Pronampe Mulher", "elegivel": false, "falta": ["virar MEI"], "fonte_url": "https://..." }
  ],
  "lancamentos": [ "mesmo formato da tabela lancamentos" ]
}
```

- Valores em reais, números com ponto decimal.
- `mes` no formato `AAAA-MM`, do mais antigo para o mais recente.
- `nota_detalhe[].explicacao`: frase curta em português simples, que o painel mostra e lê em voz alta.
- `sobra` = `negocio_entrada - negocio_saida`. Uma parcela "cabe" no mês se `valor_parcela <= sobra`.
- A API gera um `painel/painel_exemplo.json` neste formato para o painel trabalhar sem depender dela.
