import { createContext, useContext, useEffect, useState } from 'react'

const CHAVE = 'dona-do-caixa:acessibilidade'
// Nome antigo do projeto: quem já tinha ajustes salvos não perde (letra maior, alto contraste...).
const CHAVE_ANTIGA = 'caixa-no-zap:acessibilidade'

export const TAMANHOS = [
  { valor: 100, rotulo: 'A', nome: 'Normal' },
  { valor: 115, rotulo: 'A+', nome: 'Grande' },
  { valor: 130, rotulo: 'A++', nome: 'Maior' },
  { valor: 150, rotulo: 'A+++', nome: 'Muito grande' },
]

function padrao() {
  return {
    tamanho: 100,
    altoContraste: window.matchMedia('(prefers-contrast: more)').matches,
    letraSimples: false,
    semAnimacao: window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  }
}

function carregar() {
  try {
    return { ...padrao(), ...JSON.parse(localStorage.getItem(CHAVE) || localStorage.getItem(CHAVE_ANTIGA) || '{}') }
  } catch {
    return padrao()
  }
}

// Aplica no <html>: classes para o CSS e tamanho da letra base (tudo usa rem).
function aplicar(p) {
  const html = document.documentElement
  html.style.fontSize = `${p.tamanho}%`
  html.classList.toggle('alto-contraste', p.altoContraste)
  html.classList.toggle('letra-simples', p.letraSimples)
  html.classList.toggle('sem-animacao', p.semAnimacao)
}

// Roda antes de desenhar a página, para não piscar o visual errado.
export function aplicarPreferenciasSalvas() {
  aplicar(carregar())
}

const Contexto = createContext(null)

export function PreferenciasProvider({ children }) {
  const [prefs, setPrefs] = useState(carregar)

  useEffect(() => {
    aplicar(prefs)
    localStorage.setItem(CHAVE, JSON.stringify(prefs))
  }, [prefs])

  const mudar = (campo, valor) => setPrefs((atual) => ({ ...atual, [campo]: valor }))
  const restaurar = () => setPrefs(padrao())

  return <Contexto.Provider value={{ prefs, mudar, restaurar }}>{children}</Contexto.Provider>
}

export const usePreferencias = () => useContext(Contexto)
