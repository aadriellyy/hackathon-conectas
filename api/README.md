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

Cria a usuária com `chat_id = demo-joana` e `mei_ativo = false` se ela não existir (ou use `--usuaria-id`). O MEI fica para o bot confirmar na BrasilAPI, como no roteiro da demo. Pode rodar de novo: ele apaga os lançamentos `open_finance` dela e grava de novo. **Atenção:** isso desfaz as respostas que ela já deu às dúvidas.

Resultado esperado, calibrado para o roteiro da demo:

- 12 meses, 496 lançamentos.
- R$ 14.255 em vendas no Pix, de 52 clientes; 31 (60%) compraram mais de uma vez.
- 4 dúvidas para o bot perguntar: 3 Pix ambíguos (R$ 120 para a ajudante em dez, R$ 30 para a amiga em ago, R$ 45 recebido da amiga em nov) e os juros do cartão.
- Sobra do negócio: janeiro R$ 219 e fevereiro R$ 188 (férias); nos outros meses, de R$ 703 a R$ 1.386. Uma parcela de R$ 280 cabe em 10 de 12 meses.
- Uma cobrança de juros do rotativo do cartão (jul, R$ 47,38), para comparar com o crédito barato. Ela vira dúvida porque o cartão é usado para o negócio e para a casa.

### Autorizar pelo celular (demo)

```bash
uvicorn main:app --reload
```

O bot manda o link `{API_URL}/open-finance/autorizar/{usuaria_id}` quando ela toca em "🏦 Conectar meu banco". Ela vê o que vai ser compartilhado, toca em **Autorizar** e o extrato é importado para a usuária que o bot criou. A página manda ela voltar ao chat e tocar em "✅ Já autorizei"; o bot então lê o resumo em `GET /painel`. Quem chama pelo código usa `conectar_open_finance(usuaria_id, db)`.

- Tocar em Autorizar de novo **não** importa outra vez, para não apagar as respostas dela às dúvidas. Para recomeçar o ensaio, use o importador pela linha de comando (`--usuaria-id`).
- Para abrir no celular, a API precisa estar num endereço público (Render ou ngrok): é o `API_URL` do `.env` do bot.

### Como os dados do bot chegam na API

O bot grava direto no Supabase, e a API lê de lá a cada `GET /painel`. Não há fila nem cópia:

| O bot grava | Onde | Na API |
| --- | --- | --- |
| Venda ou gasto por áudio/texto (👍) | `lancamentos`, `origem = audio` | soma no faturamento e aparece como declarado |
| Resposta às dúvidas | `lancamentos.escopo` e `status` | entra no resumo e na nota |
| CNPJ confirmado | `usuarias.cnpj`, `mei_ativo` | libera programas no mapa |
| Quanto ela quer pedir | `usuarias.valor_desejado` | sem ele, `parcela` vem `null` |

O teste `bot/tests/test_integracao.py` roda o roteiro da demo com o núcleo do bot e o `montar_painel` desta pasta.

### Como cada transação é classificada

| Regra | Vira |
| --- | --- |
| Movimento entre contas dela (pagamento da fatura do cartão) | ignorado |
| Guia "DAS - Simples Nacional" | `negocio` / `das` |
| Juros e encargos (rotativo do cartão, cheque especial) | `duvida` / `juros` |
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

## Resumo e Nota de Constância (issue #7)

`regras/resumo.py` → `calcular_resumo(lancamentos, hoje)` devolve os blocos `resumo` e `meses` de `GET /painel/{usuaria_id}`. São funções puras: recebem a lista de lançamentos (do Supabase ou do JSON) e não acessam o banco.

- **Janela móvel** para `faturamento_12m`, clientes e `casa_pct`: os últimos 12 meses até hoje (em 05/12/2026: de 06/12/2025 a 05/12/2026). Uma venda declarada hoje sobe o faturamento assim que ela confirma com 👍.
- **Meses fechados** para a tabela `meses`, o DAS e a nota: os 12 meses antes do mês de hoje (dez/2025 a nov/2026). Por isso `faturamento_12m` não é igual à soma de `meses[].negocio_entrada`.
- Com a janela móvel, os números mudam um pouco a cada dia. Joana: R$ 13.950 e 52 clientes de 05/12 a 07/12/2026; até 10/12 continuam perto de R$ 14 mil e 52 clientes.
- **Só conta o que está confirmado.** Dúvida e áudio sem 👍 ficam de fora.
- `faturamento_12m`: soma das entradas do negócio.
- `clientes_distintos`: quem fez Pix de venda. `clientes_recorrentes_pct`: quem comprou em 2 meses diferentes ou mais.
- `casa_pct`: de tudo que saiu da conta (negócio + casa), quanto foi da casa.
- `meses[].casa`: gastos da casa no mês. `sobra` = entrada do negócio − saída do negócio.
- `das_em_dia`: todo mês da janela tem um DAS pago até o dia 20, vindo do Open Finance (verificado). DAS declarado em áudio não vale.
- `projecao_ano`: o que já entrou no ano + os meses que faltam (o mesmo mês do ano passado ou, se não houver, a média). No mês de hoje vale o maior entre o que já entrou e a estimativa.
- `alerta_limite_mei`: a projeção passa do limite do ano. Limite conferido em 05/12/2026: R$ 81 mil em 2026, R$ 110 mil em 2027 e R$ 140 mil a partir de 2028 (LC 238/2026). Fontes: [Teto do MEI (gov.br)](https://www.gov.br/memp/pt-br/prospera-mei/teto-do-mei), [Planalto, 21/10/2026](https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/noticias/2026/10/lula-sanciona-lei-que-amplia-beneficios-para-meis-e-envia-ao-congresso-pec-sobre-tarifa-zero-no-transporte-coletivo). O limite proporcional de quem abriu o MEI no meio do ano não é tratado.

### Nota de Constância (0 a 100)

| Critério | Máx. | Como calcula |
| --- | --- | --- |
| Regularidade | 30 | semanas com venda ÷ semanas da janela |
| Faturamento estável | 25 | meses com venda ≥ metade da média ÷ 12 |
| Separação casa e negócio | 15 | movimentos com gaveta ÷ total (dúvidas tiram ponto) |
| Reserva | 15 | meses em que as vendas pagaram o negócio e a casa e ainda sobrou ÷ 12 (Pix da família não conta) |
| Contas em dia | 15 | meses com DAS no prazo ÷ 12; −5 se teve cobrança de juros (respondida ou não) |

Cada item de `nota_detalhe` traz uma `explicacao` em português simples, por exemplo "Você vendeu em 50 de 53 semanas.". Os valores aparecem como "R$ 1.188" e "R$ 47,38". Os pontos arredondam meio ponto para cima (22,5 vira 23). Joana: nota 82 (28 + 21 + 15 + 8 + 10).

### Conferir à mão

```bash
python -m regras.conferir 2026-01   # lista o mês, transação por transação, e os totais
python -m unittest -v               # inclui janeiro e fevereiro conferidos à mão
```

## Mapa do Crédito e parcela que cabe (issue #8)

`regras/mapa.py` → `calcular_mapa_e_parcela(perfil, resumo_e_meses, lancamentos, hoje)` devolve os blocos `mapa` e `parcela` de `GET /painel/{usuaria_id}`. O `perfil` são os campos de `usuarias` (`mei_ativo`, `cadunico`, `cnpj`, `valor_desejado`). `resumo_e_meses` é a saída de `calcular_resumo`.

- **Programas:** lê `api/programas.json` (a tabela oficial da Gabi). Enquanto ele não existir, usa `api/programas_exemplo.json`, com 2 programas tirados de fonte oficial (Fampe Mulher, no Sebrae, e Acredita no Primeiro Passo, no MDS), conferidos em 05/12/2026. O que a fonte não diz fica `null`.
- **O que falta** (`mapa[].falta`): "virar MEI", "deixar o MEI ativo", "faturar dentro do limite do MEI", "estar no CadÚnico", "pedir até R$ X" (quando há `valor_max`) e "esperar abrir nova inscrição" (quando `inscricao_ate` já passou). Lista vazia significa que ela pode pedir. Os programas que ela pode pedir aparecem primeiro.
- **Parcela que cabe:** é a do primeiro programa que ela pode pedir. O valor desejado é dividido em 18 vezes **sem juros**, porque não temos a taxa (cada banco define a sua), e a `explicacao` diz isso para ela. A parcela cabe no mês se `valor_parcela <= sobra`.
- **Comparação com o cartão:** soma os juros de cartão e cheque especial dos 12 meses (vêm do extrato) e mostra ao lado da taxa do programa. **Nunca inventa taxa:** usa o `taxa_texto` do `programas.json` ou "taxa definida pelo banco, peça o CET".
- Sem programa disponível ou sem `valor_desejado`, `parcela` é `null`.

Joana (MEI, sem CadÚnico, quer R$ 5.000): o mapa indica o **Fampe Mulher**, e o Acredita mostra "estar no CadÚnico". Parcela de **R$ 277,78**, que **cabe em 10 de 12 meses** (não cabe em janeiro e fevereiro). Ela pagou R$ 47,38 de juros do cartão. Antes de o bot confirmar o MEI, o Fampe mostra "virar MEI" e não há parcela.

Campos que não estão no CONTRATO.md (precisam de PR no contrato): `mapa[].taxa_texto`, `parcela.prazo_meses`, `parcela.juros_pagos_12m`, `parcela.explicacao` e `parcela.comparacao`.

## Endpoint `GET /painel/{usuaria_id}` (issue #9)

```bash
uvicorn main:app --reload        # de dentro de api/; abre em http://localhost:8000
```

- `GET /painel/{usuaria_id}` devolve `usuaria`, `resumo`, `meses`, `parcela`, `mapa` e `lancamentos`, no formato da seção 4 do [CONTRATO.md](../CONTRATO.md). A conta é feita em `painel.py` (`montar_painel`), que junta `regras/resumo.py` e `regras/mapa.py`.
- `lancamentos`: do começo da janela de 12 meses até hoje, do mais recente para o mais antigo.
- "Hoje" é a data de Brasília, mesmo que o servidor esteja em UTC. Para testar ou ensaiar a demo com números fixos, use `?hoje=2026-12-05`.
- Respostas: `404` se a usuária não existe e `422` se o id não é um uuid.
- **CORS** liberado para o painel chamar a API pelo navegador. Para restringir, coloque `CORS_ORIGINS=https://endereco-do-painel` no `.env`.
- Documentação automática em `http://localhost:8000/docs`.
- `parcela` vem `null` enquanto a usuária não pode pedir nenhum programa. A Joana do Supabase só passa a ter parcela depois de o bot confirmar o MEI (passo 4 do roteiro). O painel já trata isso.

### `painel/painel_exemplo.json`

Gerado pelo mesmo cálculo da API, sobre o extrato fictício da Joana mais o áudio da feira (declarado), com hoje = 05/12/2026 e o MEI já confirmado:

```bash
python -m painel                  # regrava painel/painel_exemplo.json
```

Um teste (`tests/test_painel.py`) falha se o arquivo commitado ficar diferente do que a API gera. Se ele falhar, rode o comando acima e commite o arquivo.

### Colocar no ar para a integração

**Opção 1, Render (fica no ar):** New > Web Service > este repositório, com:

| Campo | Valor |
| --- | --- |
| Root Directory | `api` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Environment | `SUPABASE_URL` e `SUPABASE_SERVICE_KEY` (os mesmos do `.env`) |

No plano grátis, o Render "dorme" depois de 15 minutos sem uso, e o primeiro pedido demora cerca de 1 minuto. Abra a URL uns minutos antes da demo.

**Opção 2, ngrok (rápido, só enquanto o seu computador estiver ligado):**

```bash
uvicorn main:app --port 8000
ngrok http 8000                   # em outro terminal; copie o endereço https://....ngrok-free.app
```

Depois, no painel, coloque `VITE_API_URL=<endereço da API>` no `.env` dele e abra com `?id=<usuaria_id>`. O bot usa o mesmo endereço em `API_URL`.
