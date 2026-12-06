import { useCallback, useEffect, useRef, useState } from 'react'
import { usandoExemplo, carregarPainel, reais, reaisInteiro, nomeMes, nomeMesCompleto, vendasDeclaradas } from './dados.js'
import { useContagem } from './animacao.js'
import { Oculto, SeloOrigem, Secao } from './pecas.jsx'
import { Lancamentos } from './Lancamentos.jsx'
import { Acessibilidade } from './acessibilidade/Acessibilidade.jsx'
import { Dossie } from './dossie/Dossie.jsx'
import { TermoAjuda } from './ajuda/Ajuda.jsx'

// Link da conversa com o bot (ex.: https://t.me/NomeDoBot), para o botão "Voltar para o Zap".
const URL_BOT = import.meta.env.VITE_BOT_URL
// Depois de abrir, só busca de novo se passou esse tempo (evita buscar a cada troca rápida de aba).
const INTERVALO_MINIMO_MS = 5000
// Com a aba aberta e visível (ex.: painel ao lado do Zap), busca de novo sozinho a cada 20 s.
const PERIODO_MS = 20000

export default function App() {
  const [painel, setPainel] = useState(null)
  const [erro, setErro] = useState(null)
  const [demorando, setDemorando] = useState(false)
  const [atualizado, setAtualizado] = useState(false)
  const painelAtual = useRef(null)
  painelAtual.current = painel
  const [tela, setTela] = useState(() => (window.location.hash === '#dossie' ? 'dossie' : 'painel'))

  // #dossie no endereço abre o dossiê; o "voltar" do navegador volta ao painel
  useEffect(() => {
    const aoMudar = () => setTela(window.location.hash === '#dossie' ? 'dossie' : 'painel')
    window.addEventListener('hashchange', aoMudar)
    return () => window.removeEventListener('hashchange', aoMudar)
  }, [])

  const carregar = useCallback(() => {
    setErro(null)
    setDemorando(false)
    const lento = setTimeout(() => setDemorando(true), 6000)
    carregarPainel()
      .then(setPainel)
      .catch(setErro)
      .finally(() => clearTimeout(lento))
  }, [])

  useEffect(carregar, [carregar])

  // Quando ela volta para a aba (por exemplo, depois de responder as dúvidas no Zap)
  // e a cada 20 s com a aba visível, busca de novo em silêncio. Se mudou algo, troca os dados e avisa. Se falhar, fica o que já estava.
  const temPainel = painel !== null
  useEffect(() => {
    if (!temPainel || usandoExemplo()) return
    let ultima = Date.now()
    let buscando = false
    let apagarAviso
    const atualizar = () => {
      if (document.visibilityState !== 'visible' || buscando || Date.now() - ultima < INTERVALO_MINIMO_MS) return
      buscando = true
      carregarPainel()
        .then((novo) => {
          ultima = Date.now()
          if (JSON.stringify(novo) === JSON.stringify(painelAtual.current)) return
          setPainel(novo)
          setAtualizado(true)
          clearTimeout(apagarAviso)
          apagarAviso = setTimeout(() => setAtualizado(false), 4000)
        })
        .catch(() => {})
        .finally(() => {
          buscando = false
        })
    }
    document.addEventListener('visibilitychange', atualizar)
    window.addEventListener('focus', atualizar)
    const periodico = setInterval(atualizar, PERIODO_MS)
    return () => {
      clearInterval(periodico)
      document.removeEventListener('visibilitychange', atualizar)
      window.removeEventListener('focus', atualizar)
      clearTimeout(apagarAviso)
    }
  }, [temPainel])

  if (erro) return <ErroAoAbrir erro={erro} tentarDeNovo={carregar} />
  if (!painel)
    return (
      <Aviso
        texto="Abrindo o seu painel..."
        extra={demorando && 'Está demorando um pouco mais que o normal. Pode esperar, já vai abrir.'}
      />
    )

  const { usuaria, resumo, meses, parcela, mapa, lancamentos } = painel
  const programaParcela = mapa.find((p) => p.programa_id === parcela?.programa_id)

  const avisoAtualizado = (
    <p className={atualizado ? 'atualizado atualizado--visivel' : 'atualizado'} role="status">
      {atualizado && (
        <>
          <span aria-hidden="true">✨ </span>Painel atualizado com o que você contou no Zap
        </>
      )}
    </p>
  )

  if (tela === 'dossie')
    return (
      <>
        <Dossie painel={painel} />
        {avisoAtualizado}
      </>
    )

  return (
    <>
      {avisoAtualizado}
      <a className="pular" href="#conteudo">
        Pular para o conteúdo
      </a>
      <Navegacao painel={painel} />
      <main id="conteudo" className="pagina" tabIndex={-1}>
        <Abertura usuaria={usuaria} resumo={resumo} lancamentos={lancamentos} />
        <Numeros resumo={resumo} />
        <div className="grade grade--grafico">
          <GraficoMeses meses={meses} />
          <Nota resumo={resumo} />
        </div>
        {parcela && <Parcela parcela={parcela} nomePrograma={programaParcela?.nome} />}
        <Mapa mapa={mapa} />
        <ChamadaDossie />
        <Lancamentos lancamentos={lancamentos} nome={usuaria.nome} />
      </main>
      <footer className="rodape">
        <span className="rodape__marca">dona do caixa</span>
        {usandoExemplo() && <span>Dados de exemplo, pessoa fictícia.</span>}
      </footer>
    </>
  )
}

function Aviso({ texto, extra }) {
  return (
    <main className="pagina">
      <div className="aviso" role="status">
        <p>{texto}</p>
        {extra && <p className="aviso__extra">{extra}</p>}
      </div>
    </main>
  )
}

/* Erro ao abrir: mensagem para ela, sem termo técnico, e um jeito de tentar de novo. */
const MENSAGENS_DE_ERRO = {
  link: {
    titulo: 'Não achamos o seu painel',
    texto: 'O link pode ter vindo incompleto. Abra de novo pelo link que o Zap mandou.',
  },
  rede: {
    titulo: 'Não deu para abrir agora',
    texto: 'Pode ser a internet ou o nosso sistema, que está fora do ar. Tenta de novo daqui a pouco?',
  },
  servidor: {
    titulo: 'Não deu para abrir agora',
    texto: 'Nosso sistema teve um problema. Não foi nada que você fez. Tenta de novo daqui a pouco?',
  },
}

function ErroAoAbrir({ erro, tentarDeNovo }) {
  const m = MENSAGENS_DE_ERRO[erro.tipo] || MENSAGENS_DE_ERRO.servidor
  return (
    <main className="pagina">
      <div className="erro-abrir" role="alert">
        <h1 className="erro-abrir__titulo">{m.titulo}</h1>
        <p>{m.texto}</p>
        <div className="erro-abrir__acoes">
          <button type="button" className="botao-dossie" onClick={tentarDeNovo}>
            Tentar de novo
          </button>
          {URL_BOT && (
            <a className="erro-abrir__zap" href={URL_BOT} target="_blank" rel="noreferrer">
              Voltar para o Zap
            </a>
          )}
        </div>
        <details className="erro-abrir__detalhe">
          <summary>Detalhe técnico</summary>
          <p>{erro.message || String(erro)}</p>
        </details>
      </div>
    </main>
  )
}

/* ---------- peças pequenas ---------- */

function Brilho({ className }) {
  // asterisco de 8 pontas, como os do material de referência
  const pontas = Array.from({ length: 8 }, (_, i) => (
    <rect key={i} x="46" y="6" width="8" height="44" rx="4" transform={`rotate(${i * 45} 50 50)`} />
  ))
  return (
    <svg className={className} viewBox="0 0 100 100" fill="currentColor" aria-hidden="true" focusable="false">
      {pontas}
    </svg>
  )
}

function SeloGiratorio({ texto }) {
  return (
    <div className="selo-giro" aria-hidden="true">
      <svg viewBox="0 0 120 120" className="selo-giro__texto" focusable="false">
        <defs>
          <path id="circulo" d="M60,60 m-44,0 a44,44 0 1,1 88,0 a44,44 0 1,1 -88,0" />
        </defs>
        <text>
          <textPath href="#circulo" textLength="272" lengthAdjust="spacing">
            {texto}
          </textPath>
        </text>
      </svg>
      <Brilho className="selo-giro__centro" />
    </div>
  )
}

/* Número que conta do zero. O leitor de tela lê só o valor final. */
function Numero({ valor, ativo, formato = (v) => Math.round(v) }) {
  const atual = useContagem(valor, ativo)
  return (
    <>
      <span aria-hidden="true">{formato(atual)}</span>
      <Oculto>{formato(valor)}</Oculto>
    </>
  )
}

/* ---------- topo ---------- */

function Navegacao({ painel }) {
  return (
    <nav className="nav" aria-label="Topo">
      <div className="nav__dentro">
        <span className="logo">
          <Oculto>Dona do Caixa</Oculto>
          <span aria-hidden="true">
            dona
            <br />
            do caixa
          </span>
        </span>
        <div className="nav__acoes">
          <Acessibilidade painel={painel} />
          {painel.usuaria.mei_ativo && (
            <span className="botao-pilula">
              MEI ativo <Brilho className="botao-pilula__brilho" />
              <TermoAjuda id="mei" claro />
            </span>
          )}
        </div>
      </div>
    </nav>
  )
}

function Abertura({ usuaria, resumo, lancamentos }) {
  const declarado = vendasDeclaradas(lancamentos)
  const verificado = resumo.faturamento_12m - declarado

  return (
    <Secao as="header" className="abertura">
      {(visivel) => (
        <>
          <Brilho className="flutua flutua--a" />
          <Brilho className="flutua flutua--b" />
          <div className="abertura__texto">
            <h1 className="titulo-grande">
              {/* Quem entrou pelo bot ainda não tem nome no banco: aí fica só "Olá!" */}
              {usuaria.nome ? (
                <>
                  Olá,
                  <br />
                  {usuaria.nome}!
                </>
              ) : (
                'Olá!'
              )}
            </h1>
            <p className="manuscrito">olha só o seu ano</p>
            <p className="abertura__sub">
              Juntamos os Pix dos últimos 12 meses para mostrar o tamanho do seu negócio e o crédito que cabe
              no seu bolso.
            </p>
            <a className="botao-dossie" href="#dossie">
              Gerar meu dossiê
              <span aria-hidden="true"> →</span>
            </a>
          </div>

          <div className="arco">
            <div className="arco__forma">
              <p className="arco__rotulo">
                Você vendeu em 12 meses
                <TermoAjuda id="faturamento" claro />
              </p>
              <p className="arco__numero">
                <Numero valor={resumo.faturamento_12m} ativo={visivel} formato={reaisInteiro} />
              </p>
              {declarado > 0 ? (
                <p className="arco__partes">
                  <span className="selo selo--branco">
                    <span aria-hidden="true">✅ </span>
                    {reaisInteiro(verificado)} verificado
                  </span>
                  <span className="selo selo--branco selo--branco-declarado">
                    <span aria-hidden="true">🗣️ </span>
                    {reaisInteiro(declarado)} declarado
                  </span>
                </p>
              ) : (
                <SeloOrigem origem="open_finance" claro />
              )}
            </div>
            <SeloGiratorio texto="veio do banco ✺ open finance ✺ " />
          </div>
        </>
      )}
    </Secao>
  )
}

/* ---------- números ---------- */

function Numeros({ resumo }) {
  const blocos = [
    {
      cor: 'pessego',
      valor: resumo.clientes_distintos,
      sufixo: '',
      rotulo: 'clientes diferentes',
    },
    {
      cor: 'rosa',
      valor: resumo.clientes_recorrentes_pct,
      sufixo: '%',
      rotulo: 'voltaram a comprar',
    },
    {
      cor: 'rosa-claro',
      valor: resumo.casa_pct,
      sufixo: '%',
      rotulo: 'do que saiu da conta foi para a casa',
    },
  ]

  return (
    <Secao className="numeros" aria-labelledby="titulo-numeros">
      {(visivel) => (
        <>
          <h2 id="titulo-numeros" className="titulo-secao">
            Seus <span className="manuscrito manuscrito--inline">números</span>
          </h2>
          <ul className="numeros__grade">
            {blocos.map((b, i) => (
              <li key={b.rotulo} className={`ladrilho ladrilho--${b.cor}`} style={{ '--i': i }}>
                <span className="ladrilho__numero">
                  <Numero valor={b.valor} ativo={visivel} />
                  {b.sufixo}
                </span>
                <span className="ladrilho__rotulo">{b.rotulo}</span>
              </li>
            ))}
            {/* Sem tom de bronca: "em aberto", cor neutra e onde pagar. */}
            <li
              className={`ladrilho ${resumo.das_em_dia ? 'ladrilho--verde' : 'ladrilho--pessego'}`}
              style={{ '--i': 3 }}
            >
              <span className="ladrilho__numero ladrilho__numero--texto">
                {resumo.das_em_dia ? 'Em dia' : 'Em aberto'}
              </span>
              <span className="ladrilho__rotulo">
                DAS, o imposto do MEI
                <TermoAjuda id="das" />
                {!resumo.das_em_dia && <span className="ladrilho__dica">Dá para pagar em gov.br/mei</span>}
              </span>
            </li>
          </ul>
        </>
      )}
    </Secao>
  )
}

/* ---------- gráfico ---------- */

function GraficoMeses({ meses }) {
  // Pelo menos 1: usuária nova (sem meses ou tudo zero) não pode dividir por zero.
  const maximo = Math.max(1, ...meses.flatMap((m) => [m.negocio_entrada, m.casa]))
  const pct = (v) => `${(v / maximo) * 100}%`

  return (
    <Secao className="cartao" aria-labelledby="titulo-meses">
      <div className="cartao__cabeca">
        <div>
          <h2 id="titulo-meses">Mês a mês</h2>
          <p className="cartao__sub">Quanto entrou no negócio e quanto foi para a casa.</p>
        </div>
        <div className="legenda" aria-hidden="true">
          <span>
            <i className="bolinha bolinha--negocio" /> Negócio
          </span>
          <span>
            <i className="bolinha bolinha--casa" /> Casa
          </span>
        </div>
      </div>

      {/* desenho para quem vê */}
      <div className="grafico" aria-hidden="true">
        {meses.map((m, i) => (
          <div
            key={m.mes}
            className="grafico__mes"
            style={{ '--i': i }}
            title={`${nomeMes(m.mes)}: negócio ${reais(m.negocio_entrada)}, casa ${reais(m.casa)}`}
          >
            <div className="grafico__barras">
              <span className="barra-g barra-g--negocio" style={{ '--h': pct(m.negocio_entrada) }} />
              <span className="barra-g barra-g--casa" style={{ '--h': pct(m.casa) }} />
            </div>
            <span className="grafico__rotulo">{nomeMes(m.mes)}</span>
          </div>
        ))}
      </div>

      {/* os mesmos números em tabela, para leitor de tela */}
      <div className="visualmente-oculto">
        <table>
          <caption>Entradas do negócio e gastos da casa por mês</caption>
          <thead>
            <tr>
              <th scope="col">Mês</th>
              <th scope="col">Entrou no negócio</th>
              <th scope="col">Foi para a casa</th>
            </tr>
          </thead>
          <tbody>
            {meses.map((m) => (
              <tr key={m.mes}>
                <th scope="row">{nomeMesCompleto(m.mes)}</th>
                <td>{reais(m.negocio_entrada)}</td>
                <td>{reais(m.casa)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Secao>
  )
}

/* ---------- nota ---------- */

function Nota({ resumo }) {
  const raio = 42
  const volta = 2 * Math.PI * raio

  return (
    <Secao className="cartao cartao--rosa nota" aria-labelledby="titulo-nota">
      {(visivel) => (
        <>
          <div className="titulo-com-ajuda">
            <h2 id="titulo-nota">Nota de Constância</h2>
            <TermoAjuda id="nota" />
          </div>
          <div className="nota__corpo">
            <div className="nota__anel">
              <svg viewBox="0 0 100 100" aria-hidden="true" focusable="false">
                <circle cx="50" cy="50" r={raio} className="nota__fundo" />
                <circle
                  cx="50"
                  cy="50"
                  r={raio}
                  className="nota__frente"
                  strokeDasharray={volta}
                  strokeDashoffset={visivel ? volta * (1 - resumo.nota / 100) : volta}
                  transform="rotate(-90 50 50)"
                />
              </svg>
              <span className="nota__valor">
                <span aria-hidden="true">
                  <Numero valor={resumo.nota} ativo={visivel} />
                </span>
                <Oculto>Sua nota: {resumo.nota} de 100.</Oculto>
              </span>
            </div>
            <ul className="nota__lista">
              {resumo.nota_detalhe.map((c) => (
                <li key={c.criterio}>
                  <span>{c.criterio}</span>
                  <span className="nota__barra" aria-hidden="true">
                    <span
                      style={{
                        width: visivel ? `${(c.pontos / c.max) * 100}%` : 0,
                      }}
                    />
                  </span>
                  <span className="nota__pontos">
                    <span aria-hidden="true">
                      {c.pontos}/{c.max}
                    </span>
                    <Oculto>
                      {c.pontos} de {c.max} pontos
                    </Oculto>
                  </span>
                  {c.explicacao && <span className="nota__explicacao">{c.explicacao}</span>}
                </li>
              ))}
            </ul>
          </div>
          <p className="miudo">Índice de organização, não substitui score oficial.</p>
        </>
      )}
    </Secao>
  )
}

/* ---------- parcela ---------- */

function Parcela({ parcela, nomePrograma }) {
  return (
    <Secao className="faixa" aria-labelledby="titulo-parcela">
      <Brilho className="faixa__brilho" />
      <div className="faixa__cabeca">
        <div>
          <div className="titulo-com-ajuda">
            <h2 id="titulo-parcela" className="titulo-secao titulo-secao--claro">
              A parcela cabe?
            </h2>
            <TermoAjuda id="parcela" claro />
          </div>
          <p className="faixa__sub">
            Parcela de <strong>{reais(parcela.valor_parcela)}</strong>
            {nomePrograma && <> no {nomePrograma}</>}, testada com o que sobrou em cada mês.
          </p>
        </div>
        <p className="placar">
          <span className="placar__numero">{parcela.meses_que_cabe}</span>
          <span className="placar__de">
            de {parcela.meses_total} meses <Oculto>a parcela cabe</Oculto>
          </span>
        </p>
      </div>
      <ul className="parcela__meses">
        {parcela.por_mes.map((m, i) => (
          <li key={m.mes} className={m.cabe ? 'mes mes--cabe' : 'mes mes--nao'} style={{ '--i': i }}>
            <span className="mes__icone" aria-hidden="true">
              {m.cabe ? '✓' : '✗'}
            </span>
            <span className="mes__nome" aria-hidden="true">
              {nomeMes(m.mes)}
            </span>
            <span className="mes__sobra" aria-hidden="true">
              {reaisInteiro(m.sobra)}
            </span>
            <Oculto>
              {nomeMesCompleto(m.mes)}: sobrou {reais(m.sobra)},{' '}
              {m.cabe ? 'a parcela cabe' : 'a parcela não cabe'}.
            </Oculto>
          </li>
        ))}
      </ul>
      <p className="faixa__miudo">Valor de cada mês = o que sobrou no negócio (entrou menos saiu).</p>
    </Secao>
  )
}

/* ---------- mapa do crédito ---------- */

/* ---------- chamada para o dossiê ---------- */

function ChamadaDossie() {
  return (
    <Secao className="chamada-dossie" aria-labelledby="titulo-dossie">
      <div>
        <h2 id="titulo-dossie" className="titulo-secao">
          Leve sua prova <span className="manuscrito manuscrito--inline">ao banco</span>
        </h2>
        <p className="cartao__sub">
          Uma folha com seus números, cada um marcado como verificado ou declarado. Salve em PDF ou imprima.
        </p>
      </div>
      <a className="botao-dossie" href="#dossie">
        Gerar meu dossiê
        <span aria-hidden="true"> →</span>
      </a>
    </Secao>
  )
}

function Mapa({ mapa }) {
  return (
    <Secao className="mapa-secao" aria-labelledby="titulo-mapa">
      <h2 id="titulo-mapa" className="titulo-secao">
        Mapa do Crédito <span className="manuscrito manuscrito--inline">Delas</span>
      </h2>
      <p className="cartao__sub">Programas de crédito para mulheres e o que falta para cada um.</p>
      <div className="mapa">
        {mapa.map((p, i) => (
          <article
            key={p.programa_id}
            className={p.elegivel ? 'programa programa--sim' : 'programa'}
            style={{ '--i': i }}
            aria-labelledby={`programa-${p.programa_id}`}
          >
            <span className="programa__icone" aria-hidden="true">
              <Brilho className="programa__brilho" />
            </span>
            <div className="programa__corpo">
              <div className="programa__topo">
                <div className="titulo-com-ajuda">
                  <h3 id={`programa-${p.programa_id}`}>{p.nome}</h3>
                  {/fampe/i.test(p.nome) && <TermoAjuda id="fampe" />}
                </div>
                <span className={p.elegivel ? 'pilula pilula--verde' : 'pilula pilula--pessego'}>
                  {p.elegivel ? 'Você pode pedir' : 'Ainda falta'}
                </span>
              </div>
              {p.falta.length > 0 && (
                <ul className="programa__falta" aria-label="O que falta">
                  {p.falta.map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              )}
              {p.elegivel && (
                <p className="programa__taxa">
                  Taxa definida pelo banco, peça o CET.
                  <TermoAjuda id="cet" />
                </p>
              )}

              {p.fonte_url ? (
                <a className="programa__fonte" href={p.fonte_url} target="_blank" rel="noreferrer">
                  Ver regra oficial <Oculto>do {p.nome} (abre em outra aba)</Oculto>
                  <span aria-hidden="true"> →</span>
                </a>
              ) : (
                <p className="programa__fonte programa__fonte--sem">Fonte oficial em conferência</p>
              )}
            </div>
          </article>
        ))}
      </div>
    </Secao>
  )
}
