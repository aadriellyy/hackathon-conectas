import { useMemo, useState } from 'react'
import { reais, diaMes, nomeMesCompleto } from './dados.js'
import { Oculto, SeloOrigem, Secao } from './pecas.jsx'

const POR_PAGINA = 15

// Link da conversa com o bot (ex.: https://t.me/NomeDoBot). Sem ele, o aviso não mostra o botão.
const URL_BOT = import.meta.env.VITE_BOT_URL

const GAVETAS = [
  { valor: 'todas', rotulo: 'Todos' },
  { valor: 'negocio', rotulo: 'Negócio' },
  { valor: 'casa', rotulo: 'Casa' },
  { valor: 'duvida', rotulo: 'A confirmar' },
]

const FILTROS_INICIAIS = { gaveta: 'todas', mes: 'todos', origem: 'todas', tipo: 'todos' }

const maiuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1)

function filtrar(lancamentos, f) {
  return lancamentos.filter(
    (l) =>
      (f.gaveta === 'todas' || l.escopo === f.gaveta) &&
      (f.mes === 'todos' || l.data.startsWith(f.mes)) &&
      (f.origem === 'todas' || l.origem === f.origem) &&
      (f.tipo === 'todos' || l.tipo === f.tipo),
  )
}

export function Lancamentos({ lancamentos }) {
  const [filtros, setFiltros] = useState(FILTROS_INICIAIS)
  const [limite, setLimite] = useState(POR_PAGINA)

  // mais recentes primeiro
  const ordenados = useMemo(
    () => [...lancamentos].sort((a, b) => b.data.localeCompare(a.data)),
    [lancamentos],
  )
  const meses = useMemo(() => [...new Set(ordenados.map((l) => l.data.slice(0, 7)))], [ordenados])
  const resultado = useMemo(() => filtrar(ordenados, filtros), [ordenados, filtros])

  // quantos tem em cada gaveta, respeitando os outros filtros
  const contagem = useMemo(() => {
    const base = filtrar(ordenados, { ...filtros, gaveta: 'todas' })
    const c = { todas: base.length, negocio: 0, casa: 0, duvida: 0 }
    for (const l of base) c[l.escopo] = (c[l.escopo] || 0) + 1
    return c
  }, [ordenados, filtros])

  const entrou = resultado.filter((l) => l.tipo === 'entrada').reduce((s, l) => s + l.valor, 0)
  const saiu = resultado.filter((l) => l.tipo === 'saida').reduce((s, l) => s + l.valor, 0)
  const duvidas = ordenados.filter((l) => l.escopo === 'duvida').length
  const visiveis = resultado.slice(0, limite)
  const faltam = resultado.length - visiveis.length
  const filtrando = Object.keys(filtros).some((k) => filtros[k] !== FILTROS_INICIAIS[k])

  const mudar = (campo, valor) => {
    setFiltros((f) => ({ ...f, [campo]: valor }))
    setLimite(POR_PAGINA)
  }
  const limpar = () => {
    setFiltros(FILTROS_INICIAIS)
    setLimite(POR_PAGINA)
  }

  return (
    <Secao className="cartao lancamentos-secao" aria-labelledby="titulo-lancamentos">
      <div className="cartao__cabeca">
        <h2 id="titulo-lancamentos">Seus lançamentos</h2>
        <p className="legenda">
          <span>
            <span aria-hidden="true">✅ </span>verificado: veio do banco
          </span>
          <span>
            <span aria-hidden="true">🗣️ </span>declarado: você contou
          </span>
        </p>
      </div>

      {duvidas > 0 && filtros.gaveta !== 'duvida' && (
        <div className="aviso-duvidas" role="note">
          <span className="aviso-duvidas__numero" aria-hidden="true">
            {duvidas}
          </span>
          <p className="aviso-duvidas__texto">
            <Oculto>{duvidas} </Oculto>
            {duvidas === 1 ? 'lançamento esperando' : 'lançamentos esperando'} sua resposta no Zap: é do negócio ou
            da casa?
          </p>
          <div className="aviso-duvidas__acoes">
            <button type="button" className="aviso-duvidas__ver" onClick={() => mudar('gaveta', 'duvida')}>
              Ver quais
            </button>
            {URL_BOT && (
              <a className="aviso-duvidas__bot" href={URL_BOT} target="_blank" rel="noreferrer">
                Responder no Telegram <Oculto>(abre em outra aba)</Oculto>
              </a>
            )}
          </div>
        </div>
      )}

      <div className="filtros">
        <div className="chips" role="group" aria-label="Gaveta">
          {GAVETAS.map((g) => (
            <button
              key={g.valor}
              type="button"
              className={g.valor === 'duvida' ? 'chip chip--duvida' : 'chip'}
              aria-pressed={filtros.gaveta === g.valor}
              onClick={() => mudar('gaveta', g.valor)}
            >
              {g.rotulo}
              <span className="chip__conta">
                <Oculto>, </Oculto>
                {contagem[g.valor] || 0}
              </span>
            </button>
          ))}
        </div>

        <div className="seletores">
          <label className="seletor">
            <span className="seletor__rotulo">Mês</span>
            <select value={filtros.mes} onChange={(e) => mudar('mes', e.target.value)}>
              <option value="todos">Todos os meses</option>
              {meses.map((m) => (
                <option key={m} value={m}>
                  {maiuscula(nomeMesCompleto(m))}
                </option>
              ))}
            </select>
          </label>
          <label className="seletor">
            <span className="seletor__rotulo">Entrou ou saiu</span>
            <select value={filtros.tipo} onChange={(e) => mudar('tipo', e.target.value)}>
              <option value="todos">Entradas e saídas</option>
              <option value="entrada">Só o que entrou</option>
              <option value="saida">Só o que saiu</option>
            </select>
          </label>
          <label className="seletor">
            <span className="seletor__rotulo">Origem</span>
            <select value={filtros.origem} onChange={(e) => mudar('origem', e.target.value)}>
              <option value="todas">Verificados e declarados</option>
              <option value="open_finance">Só verificados (banco)</option>
              <option value="audio">Só declarados (você contou)</option>
            </select>
          </label>
        </div>
      </div>

      <div className="resumo-filtro" role="status">
        <span>
          <strong>{resultado.length}</strong> {resultado.length === 1 ? 'lançamento' : 'lançamentos'}
        </span>
        {resultado.length > 0 && (
          <>
            <span className="resumo-filtro__entrou">entrou {reais(entrou)}</span>
            <span>saiu {reais(saiu)}</span>
          </>
        )}
        {filtrando && (
          <button type="button" className="limpar" onClick={limpar}>
            Limpar filtros
          </button>
        )}
      </div>

      {resultado.length === 0 ? (
        <p className="vazio">Nenhum lançamento com esses filtros.</p>
      ) : (
        <>
          <div className="lanc lanc--cabecalho" aria-hidden="true">
            <span>Data</span>
            <span>Descrição</span>
            <span>Gaveta</span>
            <span>Origem</span>
            <span className="lanc__valor">Valor</span>
          </div>
          <ul className="lancamentos">
            {visiveis.map((l) => (
              <li key={l.id} className={l.escopo === 'duvida' ? 'lanc lanc--duvida' : 'lanc'}>
                <span className="lanc__data">{diaMes(l.data)}</span>
                <span className="lanc__desc">{l.descricao || l.contraparte}</span>
                <span className="lanc__info">
                  <span className="lanc__escopo">
                    <Escopo escopo={l.escopo} />
                  </span>
                  <span className="lanc__origem">
                    <SeloOrigem origem={l.origem} />
                  </span>
                </span>
                <span className={l.tipo === 'entrada' ? 'lanc__valor lanc__valor--entrada' : 'lanc__valor'}>
                  <span aria-hidden="true">
                    {l.tipo === 'entrada' ? '+' : '−'} {reais(l.valor)}
                  </span>
                  <Oculto>
                    {l.tipo === 'entrada' ? 'entrou' : 'saiu'} {reais(l.valor)}
                  </Oculto>
                </span>
              </li>
            ))}
          </ul>
          {faltam > 0 && (
            <button type="button" className="ver-mais" onClick={() => setLimite((n) => n + POR_PAGINA)}>
              Ver mais {Math.min(faltam, POR_PAGINA)} <span className="ver-mais__resto">(faltam {faltam})</span>
            </button>
          )}
        </>
      )}
    </Secao>
  )
}

function Escopo({ escopo }) {
  if (escopo === 'duvida') return <span className="tag tag--duvida">a confirmar</span>
  if (escopo === 'casa') return <span className="tag tag--casa">casa</span>
  return <span className="tag tag--negocio">negócio</span>
}
