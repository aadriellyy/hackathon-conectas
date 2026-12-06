/* Planilha dos lançamentos em CSV, no jeito que o Excel e o Google Planilhas
   em português abrem direto: separador ";", vírgula nos centavos e BOM para os acentos.
   Não leva id nem usuaria_id; o cliente sai pseudonimizado (cliente_12), como no banco. */

const ESCOPO = { negocio: 'Negócio', casa: 'Casa', duvida: 'Dúvida' }
const ORIGEM = { open_finance: 'Verificado (banco)', audio: 'Declarado (áudio/texto)' }

const COLUNAS = [
  ['Data', (l) => `${l.data.slice(8, 10)}/${l.data.slice(5, 7)}/${l.data.slice(0, 4)}`],
  ['Entrou ou saiu', (l) => (l.tipo === 'entrada' ? 'Entrou' : 'Saiu')],
  ['Valor (R$)', (l) => (l.tipo === 'entrada' ? l.valor : -l.valor).toFixed(2).replace('.', ',')],
  ['Gaveta', (l) => ESCOPO[l.escopo] || l.escopo],
  ['Categoria', (l) => l.categoria],
  ['Pagamento', (l) => l.pagamento],
  ['Cliente ou destino', (l) => l.contraparte],
  ['Descrição', (l) => l.descricao],
  ['Origem', (l) => ORIGEM[l.origem] || l.origem],
  ['Situação', (l) => (l.status === 'confirmado' ? 'Confirmado' : 'Esperando resposta')],
]

function celula(v) {
  if (v === null || v === undefined) return ''
  let t = String(v)
  // evita que a planilha trate o texto como fórmula
  if (/^[=+\-@\t\r]/.test(t) && !/^-\d/.test(t)) t = `'${t}`
  return /[";\n\r]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t
}

export function lancamentosEmCsv(lancamentos) {
  const linhas = [COLUNAS.map(([nome]) => nome)]
  for (const l of [...lancamentos].sort((a, b) => a.data.localeCompare(b.data))) {
    linhas.push(COLUNAS.map(([, valor]) => valor(l)))
  }
  return '﻿' + linhas.map((linha) => linha.map(celula).join(';')).join('\r\n') + '\r\n'
}

export function baixarCsv(lancamentos, nomeArquivo) {
  const blob = new Blob([lancamentosEmCsv(lancamentos)], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = nomeArquivo
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

// "dona-do-caixa-joana-lancamentos.csv"; sem nome (usuária do bot): "dona-do-caixa-lancamentos.csv"
export const nomeDoArquivo = (nome, parte) => {
  const limpo = (nome || '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
  return `dona-do-caixa-${limpo ? `${limpo}-` : ''}${parte}.csv`
}
