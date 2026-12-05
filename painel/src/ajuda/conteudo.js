/* ================================================================
   Conteúdo da Ajuda (#25). O texto fica em conteudo.json: edite lá, sem mexer no layout.
   O bot (bot/termos.py) lê o mesmo arquivo para responder "o que é DAS?".

   Cada pergunta tem:
   - id: usado pelos "?" ao lado dos termos no painel (ex.: <TermoAjuda id="cet" />)
   - pergunta: o título que abre e fecha
   - outros_nomes: como ela pode chamar o termo no Zap ("imposto do MEI" → das)
   - resposta: lista de blocos. Texto = parágrafo. Lista de textos = lista com marcadores.
   - fontes (opcional): lista de { nome, url, conferido } — obrigatória para regra ou valor
     de MEI, DAS, Fampe, Bolsa Família, CET e Open Finance. Sem fonte oficial conferida,
     não coloque número. Valores mudam (salário mínimo, limite do MEI): confira de novo
     e troque a data de "conferido".

   Regras: frases curtas, sem jargão, termo técnico explicado logo em seguida.
   Não recomendar investimento (só reserva de emergência, de forma genérica).
   Escreva "R$ 81" com espaço normal: o painel não deixa o "R$" separar do número.
   ================================================================ */

import AJUDA from './conteudo.json'

export { AJUDA }
export const PERGUNTAS = AJUDA.flatMap((g) => g.perguntas)
