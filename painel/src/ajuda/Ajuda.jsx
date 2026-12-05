import { createContext, useCallback, useContext, useRef } from 'react'
import { AJUDA, PERGUNTAS } from './conteudo.js'
import './ajuda.css'

/* Ajuda (#25): botão "?" fixo em todas as telas e uma janela com perguntas
   que abrem e fecham. Os "?" pequenos ao lado dos termos (TermoAjuda) abrem
   a janela já na pergunta daquele termo. */

const AjudaContexto = createContext(() => {})

// "R$ 81" nunca quebra entre o "R$" e o número
const semQuebra = (t) => t.replace(/R\$ (?=\d)/g, 'R$\u00a0')

export function AjudaProvider({ children }) {
  const dialogo = useRef(null)

  const abrir = useCallback((id) => {
    const d = dialogo.current
    if (!d) return
    if (!d.open) d.showModal()
    const item = id && d.querySelector(`#ajuda-${id}`)
    const lista = d.querySelector('.painel-ajuda__lista')
    if (item) {
      item.open = true
      // rola só a lista (scrollIntoView rolaria a janela inteira e esconderia o título)
      lista.scrollTop = item.offsetTop - 12
      item.querySelector('summary').focus({ preventScroll: true })
    } else {
      lista.scrollTop = 0
    }
  }, [])

  const fechar = () => dialogo.current.close()

  return (
    <AjudaContexto.Provider value={abrir}>
      {children}

      <button
        type="button"
        className="botao-ajuda"
        aria-haspopup="dialog"
        aria-label="Ajuda"
        title="Ajuda"
        onClick={() => abrir()}
      >
        <span className="botao-ajuda__icone" aria-hidden="true">
          ?
        </span>
        <span className="botao-ajuda__texto" aria-hidden="true">
          Ajuda
        </span>
      </button>

      <dialog
        ref={dialogo}
        className="painel-acesso painel-ajuda"
        aria-labelledby="titulo-ajuda"
        onClick={(e) => e.target === dialogo.current && fechar()}
      >
        <div className="painel-acesso__dentro painel-ajuda__dentro">
          <div className="painel-acesso__topo">
            <h2 id="titulo-ajuda">
              <span className="painel-ajuda__icone" aria-hidden="true">
                ?
              </span>
              Ajuda
            </h2>
            <button type="button" className="painel-acesso__fechar" onClick={fechar} aria-label="Fechar">
              <span aria-hidden="true">✕</span>
            </button>
          </div>
          <p className="painel-ajuda__intro">
            Perguntas rápidas para quem está começando. Toque numa pergunta para ver a resposta.
          </p>

          <div className="painel-ajuda__lista">
            {AJUDA.map((g, i) => (
              <section key={g.grupo} className="ajuda-grupo" aria-labelledby={`ajuda-grupo-${i}`}>
                <h3 id={`ajuda-grupo-${i}`}>{g.grupo}</h3>
                {g.perguntas.map((p) => (
                  <Pergunta key={p.id} p={p} />
                ))}
              </section>
            ))}
          </div>
        </div>
      </dialog>
    </AjudaContexto.Provider>
  )
}

function Pergunta({ p }) {
  return (
    <details className="ajuda-item" id={`ajuda-${p.id}`}>
      <summary>
        <span>{p.pergunta}</span>
        <span className="ajuda-item__seta" aria-hidden="true" />
      </summary>
      <div className="ajuda-item__resposta">
        {p.resposta.map((bloco, i) =>
          Array.isArray(bloco) ? (
            <ul key={i}>
              {bloco.map((t) => (
                <li key={t}>{semQuebra(t)}</li>
              ))}
            </ul>
          ) : (
            <p key={i}>{semQuebra(bloco)}</p>
          ),
        )}
        {p.fontes?.length > 0 && (
          <div className="ajuda-item__fonte">
            <p>{p.fontes.length === 1 ? 'Fonte oficial:' : 'Fontes oficiais:'}</p>
            <ul>
              {p.fontes.map((f) => (
                <li key={f.url}>
                  <a href={f.url} target="_blank" rel="noreferrer">
                    {f.nome}
                    <span className="visualmente-oculto"> (abre em outra aba)</span>
                  </a>
                  {f.conferido && <>, conferido em {f.conferido}</>}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </details>
  )
}

/* "?" pequeno ao lado de um termo difícil. claro = para fundo escuro/colorido. */
export function TermoAjuda({ id, claro = false }) {
  const abrir = useContext(AjudaContexto)
  const p = PERGUNTAS.find((q) => q.id === id)
  if (!p) return null
  return (
    <button
      type="button"
      className={claro ? 'termo-ajuda termo-ajuda--claro' : 'termo-ajuda'}
      aria-haspopup="dialog"
      aria-label={`Ajuda: ${p.pergunta}`}
      title={p.pergunta}
      onClick={() => abrir(id)}
    >
      <span aria-hidden="true">?</span>
    </button>
  )
}
