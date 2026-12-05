# painel/

Painel web para celular e computador (e, na #11, o dossiê para imprimir). Responsável: Tarsila. Issues: #10, #11.

- Vite + React. Sem biblioteca de gráfico nem de componentes: tudo em CSS, para ter a identidade visual e controlar a acessibilidade.
- Lê só da API (`GET /painel/{usuaria_id}`), nunca do Supabase direto.
- Sem API configurada, lê o `painel_exemplo.json` (formato da seção 4 do [CONTRATO.md](../CONTRATO.md)).

## Como rodar

```bash
cd painel
npm install
npm run dev
```

Abra o endereço que aparece (ex.: `http://localhost:5173`). Para ver como no celular: F12 e Ctrl+Shift+M. O `--host` também mostra um endereço de rede para abrir no celular na mesma Wi-Fi.

## Configuração (`.env`)

Copie `.env.example` para `.env`. As duas variáveis são opcionais.

| Variável | Para quê | Vazia |
| --- | --- | --- |
| `VITE_API_URL` | Endereço da API, sem barra no fim. Abra o painel com `?id=<usuaria_id>` no fim do endereço. | Usa o `painel_exemplo.json` |
| `VITE_BOT_URL` | Link da conversa com o bot (ex.: `https://t.me/NomeDoBot`). Mostra o botão "Responder no Telegram" no aviso das dúvidas. | O aviso mostra só "Ver quais" |

A API precisa liberar a origem do painel no CORS (combinado para a #9).

## O que tem na tela

1. **Abertura:** faturamento de 12 meses, separado em verificado (banco) e declarado (áudio).
2. **Seus números:** clientes diferentes, recorrentes, % casa e DAS em dia.
3. **Mês a mês:** negócio x casa, e ao lado a **Nota de Constância** com a explicação de cada critério.
4. **A parcela cabe?** Os 12 meses em verde (cabe) e vermelho (não cabe).
5. **Mapa do Crédito Delas:** cada programa, se ela pode pedir e o que falta. Sem taxa inventada: "taxa definida pelo banco, peça o CET".
6. **Lançamentos:** filtros por gaveta, mês, entrada/saída e origem; 15 por vez; aviso das dúvidas que ela responde no bot.

## Acessibilidade

O botão com o símbolo de acesso, no topo, abre os ajustes (ficam salvos no aparelho):

- tamanho da letra até 150% (a página se reorganiza sem rolar para o lado);
- alto contraste (todo texto com contraste de pelo menos 4,5:1);
- letra mais simples (sem letra de mão e sem maiúsculas);
- parar animações (também liga sozinho se o celular pede menos movimento);
- ouvir o resumo, com a voz do próprio aparelho;
- Libras pelo [VLibras](https://vlibras.gov.br), o tradutor do gov.br. Só carrega quando ela pede e precisa de internet; o texto tocado vai para o servidor do VLibras.

Para leitor de tela: o gráfico tem uma tabela escondida com os mesmos números, os valores são lidos por extenso e há um link para pular para o conteúdo.

## Arquivos

| Arquivo | O que é |
| --- | --- |
| `src/App.jsx` | Página e seções (abertura, números, gráfico, nota, parcela, mapa) |
| `src/Lancamentos.jsx` | Lista de lançamentos com filtros |
| `src/pecas.jsx` | Peças usadas em várias seções (selos, texto para leitor de tela, entrada animada) |
| `src/dados.js` | Carrega da API ou do exemplo; formata reais e meses |
| `src/animacao.js` | Entrada das seções e números que contam |
| `src/estilo.css` | Visual do painel |
| `src/acessibilidade/` | Painel de ajustes, preferências, voz (`ouvir.js`) e Libras (`libras.js`) |

## Sobre o `painel_exemplo.json`

Gerado com o cálculo da própria API (`regras.resumo`, do PR #21) sobre o extrato fictício da Joana (#19), com data de hoje 05/12/2026, mais o áudio da feira como declarado. A parcela e o mapa seguem a regra do contrato até a #8 existir. Quando a #9 gerar o exemplo oficial, ele substitui este.
