import { useAparecer } from './animacao.js'

/* Peças usadas em mais de uma parte do painel. */

export function Oculto({ children }) {
  return <span className="visualmente-oculto">{children}</span>
}

export function SeloOrigem({ origem, claro = false }) {
  const verificado = origem === 'open_finance'
  const classe = claro ? 'selo selo--branco' : verificado ? 'selo selo--verificado' : 'selo selo--declarado'
  return (
    <span className={classe}>
      <span aria-hidden="true">{verificado ? '✅ ' : '🗣️ '}</span>
      {verificado ? 'verificado' : 'declarado'}
    </span>
  )
}

/* Bloco que entra na tela com animação. */
export function Secao({ as: Tag = 'section', className = '', children, ...resto }) {
  const [ref, visivel] = useAparecer()
  return (
    <Tag ref={ref} className={`${className} aparece ${visivel ? 'visivel' : ''}`} {...resto}>
      {typeof children === 'function' ? children(visivel) : children}
    </Tag>
  )
}

/* seta para baixo, dos botões de baixar PDF e planilha */
export function IconeBaixar() {
  return (
    <svg className="dossie-botao__icone" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

// Seta para a esquerda desenhada no centro do quadro (o caractere "←" fica torto conforme a fonte).
export function IconeVoltar({ className }) {
  return (
    <svg className={className} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M19 12H5m0 0 6-6m-6 6 6 6"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
