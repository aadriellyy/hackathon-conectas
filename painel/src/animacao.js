import { useEffect, useRef, useState } from 'react'

// As preferências de acessibilidade ligam a classe "sem-animacao" no <html>.
const semMovimento = () => document.documentElement.classList.contains('sem-animacao')

// Marca o elemento como visível quando ele entra na tela (uma vez só).
export function useAparecer(limiar = 0.15) {
  const ref = useRef(null)
  const [visivel, setVisivel] = useState(false)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (semMovimento() || !('IntersectionObserver' in window)) {
      setVisivel(true)
      return
    }
    const obs = new IntersectionObserver(
      ([entrada]) => {
        if (entrada.isIntersecting) {
          setVisivel(true)
          obs.disconnect()
        }
      },
      { threshold: limiar },
    )
    obs.observe(el)
    return () => obs.disconnect()
  }, [limiar])

  return [ref, visivel]
}

// Conta de 0 até `alvo` quando `ativo` vira true. Se o alvo muda depois (o painel
// atualizou), conta do valor que estava na tela até o novo, sem voltar a zero.
export function useContagem(alvo, ativo, duracao = 1200) {
  const [valor, setValor] = useState(0)
  const atual = useRef(0)

  useEffect(() => {
    if (!ativo) return
    if (semMovimento()) {
      atual.current = alvo
      setValor(alvo)
      return
    }
    let quadro
    const de = atual.current
    const inicio = performance.now()
    const passo = (agora) => {
      const t = Math.min((agora - inicio) / duracao, 1)
      const suave = 1 - Math.pow(1 - t, 3)
      atual.current = de + (alvo - de) * suave
      setValor(atual.current)
      if (t < 1) quadro = requestAnimationFrame(passo)
    }
    quadro = requestAnimationFrame(passo)
    return () => cancelAnimationFrame(quadro)
  }, [alvo, ativo, duracao])

  return valor
}
