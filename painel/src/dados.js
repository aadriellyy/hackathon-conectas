import exemplo from '../painel_exemplo.json'

const API_URL = import.meta.env.VITE_API_URL

// Com VITE_API_URL e ?id=<usuaria_id> na URL, lê da API.
// Sem isso, usa o painel_exemplo.json (formato do CONTRATO.md, seção 4).
let ehExemplo = false

// true quando o painel está mostrando o painel_exemplo.json (pessoa fictícia)
export const usandoExemplo = () => ehExemplo

// Erro com um "tipo" para o painel escolher a mensagem certa para ela:
// 'link' (usuária não existe ou id inválido), 'rede' (sem internet, API fora ou demorou demais)
// ou 'servidor' (a API respondeu com erro).
export class ErroPainel extends Error {
  constructor(tipo, detalhe) {
    super(detalhe)
    this.tipo = tipo
  }
}

// A API grátis do Render "dorme" e pode levar quase 1 minuto para acordar.
const ESPERA_MAXIMA_MS = 70_000

export async function carregarPainel() {
  const id = new URLSearchParams(window.location.search).get('id')
  if (!API_URL || !id) {
    ehExemplo = true
    return exemplo
  }

  let resp
  try {
    resp = await fetch(`${API_URL}/painel/${encodeURIComponent(id)}`, {
      signal: AbortSignal.timeout(ESPERA_MAXIMA_MS),
      cache: 'no-store',
    })
  } catch (e) {
    throw new ErroPainel('rede', e.name === 'TimeoutError' ? 'a API demorou demais' : e.message)
  }
  if (resp.status === 404 || resp.status === 422) throw new ErroPainel('link', `API respondeu ${resp.status}`)
  if (!resp.ok) throw new ErroPainel('servidor', `API respondeu ${resp.status}`)
  return resp.json()
}

const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const brlInteiro = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  maximumFractionDigits: 0,
})

export const reais = (v) => brl.format(v)
export const reaisInteiro = (v) => brlInteiro.format(v)

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

// "2026-02" -> "fev"
export const nomeMes = (aaaaMm) => MESES[Number(aaaaMm.slice(5, 7)) - 1]

const MESES_COMPLETOS = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
]

// "2026-02" -> "fevereiro de 2026" (para leitor de tela)
export const nomeMesCompleto = (aaaaMm) =>
  `${MESES_COMPLETOS[Number(aaaaMm.slice(5, 7)) - 1]} de ${aaaaMm.slice(0, 4)}`

// "2026-11-28" -> "28/11"
export const diaMes = (data) => `${data.slice(8, 10)}/${data.slice(5, 7)}`

// Quanto das vendas dos últimos 12 meses foi declarado (áudio ou texto), e não veio do banco.
// O faturamento_12m da API soma os dois; o painel mostra cada parte com o seu selo.
export function vendasDeclaradas(lancamentos, hoje = new Date()) {
  const umAnoAntes = new Date(hoje)
  umAnoAntes.setFullYear(hoje.getFullYear() - 1)
  const desde = umAnoAntes.toISOString().slice(0, 10)
  return lancamentos
    .filter(
      (l) =>
        l.origem === 'audio' &&
        l.escopo === 'negocio' &&
        l.tipo === 'entrada' &&
        l.status === 'confirmado' &&
        l.data > desde,
    )
    .reduce((soma, l) => soma + l.valor, 0)
}

// Lançamentos confirmados que entram nas contas (dúvida ainda não conta).
const confirmado = (l) => l.status === 'confirmado' && l.escopo !== 'duvida'

// Soma o que ela declarou (áudio ou texto) entre os lançamentos que passam no filtro.
export function somaDeclarada(lancamentos, filtro) {
  return lancamentos
    .filter((l) => confirmado(l) && l.origem === 'audio' && filtro(l))
    .reduce((soma, l) => soma + l.valor, 0)
}

// "verificado" se tudo que entra na conta veio do banco; "misto" se tem algo declarado.
export function origemDaConta(lancamentos, filtro) {
  return lancamentos.some((l) => confirmado(l) && l.origem === 'audio' && filtro(l)) ? 'misto' : 'verificado'
}

// "2026-12-05" -> "5 de dezembro de 2026"
export const dataPorExtenso = (d = new Date()) =>
  new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' }).format(d)
