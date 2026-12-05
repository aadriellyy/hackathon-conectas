import { vendasDeclaradas } from '../dados.js'

// Leitura em voz alta do resumo do painel, com a voz do próprio aparelho
// (Web Speech API). Nada é enviado para fora.

const numero = (v) => Math.round(v).toLocaleString('pt-BR')
const reais = (v) => `${numero(v)} reais`

const MESES = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
]
const mes = (aaaaMm) => MESES[Number(aaaaMm.slice(5, 7)) - 1]

function lista(itens) {
  if (itens.length <= 1) return itens.join('')
  return `${itens.slice(0, -1).join(', ')} e ${itens.at(-1)}`
}

// Texto curto, em frases simples, com o que importa do painel.
export function textoDoPainel({ usuaria, resumo, parcela, mapa, lancamentos }) {
  const declarado = vendasDeclaradas(lancamentos)
  const frases = [
    `${usuaria.nome ? `Olá, ${usuaria.nome}.` : 'Olá!'} Este é o resumo do seu negócio nos últimos 12 meses.`,
    declarado > 0
      ? `Você vendeu ${reais(resumo.faturamento_12m)}. ${reais(resumo.faturamento_12m - declarado)} vieram do banco e estão verificados. ${reais(declarado)} foram você que contou.`
      : `Você vendeu ${reais(resumo.faturamento_12m)}. Esse valor veio do banco e está verificado.`,
    `Foram ${resumo.clientes_distintos} clientes diferentes. ${resumo.clientes_recorrentes_pct} por cento voltaram a comprar.`,
    `${resumo.casa_pct} por cento do que saiu da sua conta foi para a casa.`,
    resumo.das_em_dia
      ? 'O DAS, o imposto do MEI, está em dia.'
      : 'O DAS, o imposto do MEI, está em aberto. Dá para pagar no Portal do Empreendedor, em gov.br barra mei.',
    `Sua Nota de Constância é ${resumo.nota} de 100.`,
    ...resumo.nota_detalhe.filter((c) => c.explicacao).map((c) => `${c.criterio}: ${c.explicacao}`),
  ]

  if (parcela) {
    const programa = mapa.find((p) => p.programa_id === parcela.programa_id)?.nome
    frases.push(
      `A parcela de ${reais(parcela.valor_parcela)}${programa ? ` no ${programa}` : ''} cabe em ${parcela.meses_que_cabe} de ${parcela.meses_total} meses.`,
    )
    const naoCabe = parcela.por_mes.filter((m) => !m.cabe).map((m) => mes(m.mes))
    if (naoCabe.length) frases.push(`Não cabe em ${lista(naoCabe)}.`)
  }

  frases.push('Mapa do Crédito.')
  for (const p of mapa) {
    if (p.elegivel) frases.push(`${p.nome}: você pode pedir. A taxa é definida pelo banco, peça o CET.`)
    else frases.push(`${p.nome}: ainda falta ${lista(p.falta)}.`)
  }

  const duvidas = lancamentos.filter((l) => l.escopo === 'duvida').length
  if (duvidas === 1) frases.push('Você tem 1 lançamento para confirmar no Zap.')
  else if (duvidas) frases.push(`Você tem ${duvidas} lançamentos para confirmar no Zap.`)

  return frases.join(' ')
}

export const podeOuvir = () => 'speechSynthesis' in window

export function falar(texto, { aoTerminar } = {}) {
  const voz = window.speechSynthesis
  voz.cancel()
  const fala = new SpeechSynthesisUtterance(texto)
  fala.lang = 'pt-BR'
  fala.rate = 0.95
  const vozPt = voz.getVoices().find((v) => v.lang?.toLowerCase().startsWith('pt'))
  if (vozPt) fala.voice = vozPt
  fala.onend = aoTerminar
  fala.onerror = aoTerminar
  voz.speak(fala)
}

export function pararDeFalar() {
  if (podeOuvir()) window.speechSynthesis.cancel()
}
