import { useEffect, useRef, useState } from 'react'
import { TAMANHOS, usePreferencias } from './preferencias.jsx'
import { falar, pararDeFalar, podeOuvir, textoDoPainel } from './ouvir.js'
import { abrirLibras } from './libras.js'
import './acessibilidade.css'

/* Símbolo internacional de acesso: pessoa de braços abertos num círculo. */
function IconeAcesso() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" className="icone-acesso">
      <circle cx="12" cy="12" r="11" fill="none" stroke="currentColor" strokeWidth="2" />
      <circle cx="12" cy="6.3" r="1.7" fill="currentColor" />
      <path
        d="M6.5 9.2 12 10.3l5.5-1.1M12 10.3v3.6m0 0-2.6 5m2.6-5 2.6 5"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function Chave({ id, rotulo, descricao, ligado, aoMudar }) {
  return (
    <div className="ajuste ajuste--linha">
      <div>
        <span className="ajuste__rotulo" id={`${id}-rotulo`}>
          {rotulo}
        </span>
        {descricao && (
          <span className="ajuste__desc" id={`${id}-desc`}>
            {descricao}
          </span>
        )}
      </div>
      <button
        type="button"
        role="switch"
        className="chave"
        aria-checked={ligado}
        aria-labelledby={`${id}-rotulo`}
        aria-describedby={descricao ? `${id}-desc` : undefined}
        onClick={() => aoMudar(!ligado)}
      >
        <span className="chave__bolinha" aria-hidden="true" />
      </button>
    </div>
  )
}

export function Acessibilidade({ painel }) {
  const { prefs, mudar, restaurar } = usePreferencias()
  const dialogo = useRef(null)
  const [falando, setFalando] = useState(false)
  const [libras, setLibras] = useState('') // '', 'carregando' ou mensagem de erro

  useEffect(() => () => pararDeFalar(), [])

  const abrir = () => dialogo.current.showModal()
  const fechar = () => dialogo.current.close()

  const ouvir = () => {
    if (falando) {
      pararDeFalar()
      setFalando(false)
      return
    }
    setFalando(true)
    falar(textoDoPainel(painel), { aoTerminar: () => setFalando(false) })
  }

  const abrirTradutor = async () => {
    setLibras('carregando')
    try {
      await abrirLibras()
      setLibras('')
      fechar()
    } catch (e) {
      setLibras(e.message)
    }
  }

  return (
    <>
      <button
        type="button"
        className="botao-acesso"
        aria-haspopup="dialog"
        aria-label="Acessibilidade"
        title="Acessibilidade"
        onClick={abrir}
      >
        <IconeAcesso />
      </button>

      <dialog
        ref={dialogo}
        className="painel-acesso"
        aria-labelledby="titulo-acesso"
        onClick={(e) => e.target === dialogo.current && fechar()}
      >
        <div className="painel-acesso__dentro">
          <div className="painel-acesso__topo">
            <h2 id="titulo-acesso">
              <IconeAcesso /> Acessibilidade
            </h2>
            <button type="button" className="painel-acesso__fechar" onClick={fechar} aria-label="Fechar">
              <span aria-hidden="true">✕</span>
            </button>
          </div>

          <section className="ajuste" aria-labelledby="tamanho-rotulo">
            <span className="ajuste__rotulo" id="tamanho-rotulo">
              Tamanho da letra
            </span>
            <div className="segmentos" role="group" aria-labelledby="tamanho-rotulo">
              {TAMANHOS.map((t) => (
                <button
                  key={t.valor}
                  type="button"
                  className="segmento"
                  aria-pressed={prefs.tamanho === t.valor}
                  aria-label={t.nome}
                  onClick={() => mudar('tamanho', t.valor)}
                >
                  <span aria-hidden="true" style={{ fontSize: `${0.85 + (t.valor - 100) / 120}rem` }}>
                    {t.rotulo}
                  </span>
                </button>
              ))}
            </div>
          </section>

          <Chave
            id="contraste"
            rotulo="Alto contraste"
            descricao="Fundo branco, letra preta e bordas fortes."
            ligado={prefs.altoContraste}
            aoMudar={(v) => mudar('altoContraste', v)}
          />
          <Chave
            id="letra"
            rotulo="Letra mais simples"
            descricao="Tira a letra de mão e as palavras em maiúsculas."
            ligado={prefs.letraSimples}
            aoMudar={(v) => mudar('letraSimples', v)}
          />
          <Chave
            id="animacao"
            rotulo="Parar animações"
            descricao="Nada se mexe na tela."
            ligado={prefs.semAnimacao}
            aoMudar={(v) => mudar('semAnimacao', v)}
          />

          {podeOuvir() && (
            <section className="ajuste" aria-labelledby="ouvir-rotulo">
              <span className="ajuste__rotulo" id="ouvir-rotulo">
                Ouvir o resumo
              </span>
              <span className="ajuste__desc">A voz do seu celular lê os números principais.</span>
              <button type="button" className="botao-acao" onClick={ouvir} aria-pressed={falando}>
                <span aria-hidden="true">{falando ? '■' : '🔊'}</span> {falando ? 'Parar de ouvir' : 'Ouvir agora'}
              </button>
            </section>
          )}

          <section className="ajuste" aria-labelledby="libras-rotulo">
            <span className="ajuste__rotulo" id="libras-rotulo">
              Libras
            </span>
            <span className="ajuste__desc">
              Abre o VLibras, o tradutor do governo federal. Toque num texto da página para ver a tradução. Precisa
              de internet.
            </span>
            <button
              type="button"
              className="botao-acao"
              onClick={abrirTradutor}
              disabled={libras === 'carregando'}
              aria-describedby="libras-status"
            >
              <span aria-hidden="true">🤟</span> {libras === 'carregando' ? 'Abrindo...' : 'Abrir tradutor de Libras'}
            </button>
            <span id="libras-status" className="ajuste__erro" role="status">
              {libras && libras !== 'carregando' ? libras : ''}
            </span>
          </section>

          <button type="button" className="botao-restaurar" onClick={restaurar}>
            Voltar ao padrão
          </button>
        </div>
      </dialog>
    </>
  )
}
