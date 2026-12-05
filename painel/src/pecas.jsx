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
