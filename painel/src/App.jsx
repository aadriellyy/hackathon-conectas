import { useEffect, useState } from 'react'
import { carregarPainel, reais, reaisInteiro, nomeMes, diaMes } from './dados.js'
import { useAparecer, useContagem } from './animacao.js'

export default function App() {
  const [painel, setPainel] = useState(null)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    carregarPainel().then(setPainel).catch((e) => setErro(e.message))
  }, [])

  if (erro) return <Aviso texto={`Não deu para abrir o painel agora. (${erro})`} />
  if (!painel) return <Aviso texto="Abrindo o seu painel..." />

  const { usuaria, resumo, meses, parcela, mapa, lancamentos } = painel
  const programaParcela = mapa.find((p) => p.programa_id === parcela?.programa_id)

  return (
    <>
      <Navegacao usuaria={usuaria} />
      <main className="pagina">
        <Abertura usuaria={usuaria} resumo={resumo} />
        <Numeros resumo={resumo} />
        <div className="grade grade--grafico">
          <GraficoMeses meses={meses} />
          <Nota resumo={resumo} />
        </div>
        {parcela && <Parcela parcela={parcela} nomePrograma={programaParcela?.nome} />}
        <Mapa mapa={mapa} />
        <Lancamentos lancamentos={lancamentos} />
        <footer className="rodape">
          <span className="rodape__marca">caixa no zap</span>
          <span>dados de exemplo, pessoa fictícia</span>
        </footer>
      </main>
    </>
  )
}

function Aviso({ texto }) {
  return (
    <main className="pagina">
      <p className="aviso">{texto}</p>
    </main>
  )
}

/* ---------- peças decorativas ---------- */

function Brilho({ className }) {
  // asterisco de 8 pontas, como os do material de referência
  const pontas = Array.from({ length: 8 }, (_, i) => (
    <rect key={i} x="46" y="6" width="8" height="44" rx="4" transform={`rotate(${i * 45} 50 50)`} />
  ))
  return (
    <svg className={className} viewBox="0 0 100 100" fill="currentColor" aria-hidden="true">
      {pontas}
    </svg>
  )
}

function SeloGiratorio({ texto }) {
  return (
    <div className="selo-giro" aria-hidden="true">
      <svg viewBox="0 0 120 120" className="selo-giro__texto">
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

/* Bloco que entra na tela com animação. */
function Secao({ as: Tag = 'section', className = '', children, ...resto }) {
  const [ref, visivel] = useAparecer()
  return (
    <Tag ref={ref} className={`${className} aparece ${visivel ? 'visivel' : ''}`} {...resto}>
      {typeof children === 'function' ? children(visivel) : children}
    </Tag>
  )
}

function Numero({ valor, ativo, formato = (v) => Math.round(v) }) {
  const atual = useContagem(valor, ativo)
  return <>{formato(atual)}</>
}

/* ---------- topo ---------- */

function Navegacao({ usuaria }) {
  return (
    <nav className="nav">
      <div className="nav__dentro">
        <span className="logo">
          caixa
          <br />
          no zap
        </span>
        {usuaria.mei_ativo && (
          <span className="botao-pilula">
            MEI ativo <Brilho className="botao-pilula__brilho" />
          </span>
        )}
      </div>
    </nav>
  )
}

function Abertura({ usuaria, resumo }) {
  return (
    <Secao as="header" className="abertura">
      {(visivel) => (
        <>
          <Brilho className="flutua flutua--a" />
          <Brilho className="flutua flutua--b" />
          <div className="abertura__texto">
            <h1 className="titulo-grande">
              Olá,
              <br />
              {usuaria.nome}!
            </h1>
            <p className="manuscrito">olha só o seu ano</p>
            <p className="abertura__sub">
              Juntamos os Pix dos últimos 12 meses para mostrar o tamanho do seu negócio e o crédito que
              cabe no seu bolso.
            </p>
          </div>

          <div className="arco">
            <div className="arco__forma">
              <p className="arco__rotulo">Você vendeu em 12 meses</p>
              <p className="arco__numero">
                <Numero valor={resumo.faturamento_12m} ativo={visivel} formato={reaisInteiro} />
              </p>
              <span className="selo selo--branco">✅ verificado</span>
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
      rotulo: 'do que entrou foi para a casa',
    },
  ]

  return (
    <Secao className="numeros">
      {(visivel) => (
        <>
          <h2 className="titulo-secao">
            Seus <span className="manuscrito manuscrito--inline">números</span>
          </h2>
          <div className="numeros__grade">
            {blocos.map((b, i) => (
              <div key={b.rotulo} className={`ladrilho ladrilho--${b.cor}`} style={{ '--i': i }}>
                <span className="ladrilho__numero">
                  <Numero valor={b.valor} ativo={visivel} />
                  {b.sufixo}
                </span>
                <span className="ladrilho__rotulo">{b.rotulo}</span>
              </div>
            ))}
            <div
              className={`ladrilho ${resumo.das_em_dia ? 'ladrilho--verde' : 'ladrilho--alerta'}`}
              style={{ '--i': 3 }}
            >
              <span className="ladrilho__numero ladrilho__numero--texto">
                {resumo.das_em_dia ? 'Em dia' : 'Atrasado'}
              </span>
              <span className="ladrilho__rotulo">DAS, o imposto do MEI</span>
            </div>
          </div>
        </>
      )}
    </Secao>
  )
}

/* ---------- gráfico ---------- */

function GraficoMeses({ meses }) {
  const maximo = Math.max(...meses.flatMap((m) => [m.negocio_entrada, m.casa]))
  const pct = (v) => `${(v / maximo) * 100}%`

  return (
    <Secao className="cartao">
      <div className="cartao__cabeca">
        <div>
          <h2>Mês a mês</h2>
          <p className="cartao__sub">Quanto entrou no negócio e quanto foi para a casa.</p>
        </div>
        <div className="legenda">
          <span><i className="bolinha bolinha--negocio" /> Negócio</span>
          <span><i className="bolinha bolinha--casa" /> Casa</span>
        </div>
      </div>
      <div className="grafico" role="img" aria-label="Entradas do negócio e gastos da casa por mês">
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
    </Secao>
  )
}

/* ---------- nota ---------- */

function Nota({ resumo }) {
  const raio = 42
  const volta = 2 * Math.PI * raio

  return (
    <Secao className="cartao cartao--rosa nota">
      {(visivel) => (
        <>
          <h2>Nota de Constância</h2>
          <div className="nota__corpo">
            <div className="nota__anel">
              <svg viewBox="0 0 100 100" aria-hidden="true">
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
                <Numero valor={resumo.nota} ativo={visivel} />
              </span>
            </div>
            <ul className="nota__lista">
              {resumo.nota_detalhe.map((c) => (
                <li key={c.criterio}>
                  <span>{c.criterio}</span>
                  <span className="nota__barra" aria-hidden="true">
                    <span style={{ width: visivel ? `${(c.pontos / c.max) * 100}%` : 0 }} />
                  </span>
                  <span className="nota__pontos">
                    {c.pontos}/{c.max}
                  </span>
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
    <Secao className="faixa">
      <Brilho className="faixa__brilho" />
      <div className="faixa__cabeca">
        <div>
          <h2 className="titulo-secao titulo-secao--claro">A parcela cabe?</h2>
          <p className="faixa__sub">
            Parcela de <strong>{reais(parcela.valor_parcela)}</strong>
            {nomePrograma && <> no {nomePrograma}</>}, testada com o que sobrou em cada mês.
          </p>
        </div>
        <div className="placar">
          <span className="placar__numero">{parcela.meses_que_cabe}</span>
          <span className="placar__de">de {parcela.meses_total} meses</span>
        </div>
      </div>
      <ul className="parcela__meses">
        {parcela.por_mes.map((m, i) => (
          <li key={m.mes} className={m.cabe ? 'mes mes--cabe' : 'mes mes--nao'} style={{ '--i': i }}>
            <span className="mes__icone" aria-hidden="true">{m.cabe ? '✓' : '✗'}</span>
            <span className="mes__nome">{nomeMes(m.mes)}</span>
            <span className="mes__sobra">{reaisInteiro(m.sobra)}</span>
            <span className="visualmente-oculto">{m.cabe ? 'cabe' : 'não cabe'}</span>
          </li>
        ))}
      </ul>
      <p className="faixa__miudo">Valor de cada mês = o que sobrou no negócio (entrou menos saiu).</p>
    </Secao>
  )
}

/* ---------- mapa do crédito ---------- */

function Mapa({ mapa }) {
  return (
    <Secao className="mapa-secao">
      <h2 className="titulo-secao">
        Mapa do Crédito <span className="manuscrito manuscrito--inline">Delas</span>
      </h2>
      <p className="cartao__sub">Programas de crédito para mulheres e o que falta para cada um.</p>
      <div className="mapa">
        {mapa.map((p, i) => (
          <article
            key={p.programa_id}
            className={p.elegivel ? 'programa programa--sim' : 'programa'}
            style={{ '--i': i }}
          >
            <span className="programa__icone" aria-hidden="true">
              <Brilho className="programa__brilho" />
            </span>
            <div className="programa__corpo">
              <div className="programa__topo">
                <h3>{p.nome}</h3>
                <span className={p.elegivel ? 'pilula pilula--verde' : 'pilula pilula--pessego'}>
                  {p.elegivel ? 'Você pode pedir' : 'Ainda falta'}
                </span>
              </div>
              {p.falta.length > 0 && (
                <ul className="programa__falta">
                  {p.falta.map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              )}
              {p.elegivel && <p className="programa__taxa">Taxa definida pelo banco, peça o CET.</p>}
              {p.fonte_url ? (
                <a className="programa__fonte" href={p.fonte_url} target="_blank" rel="noreferrer">
                  Ver regra oficial →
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

/* ---------- lançamentos ---------- */

function Lancamentos({ lancamentos }) {
  return (
    <Secao className="cartao">
      <div className="cartao__cabeca">
        <h2>Seus lançamentos</h2>
        <div className="legenda">
          <span>✅ verificado: veio do banco</span>
          <span>🗣️ declarado: você contou</span>
        </div>
      </div>
      <div className="lanc lanc--cabecalho" aria-hidden="true">
        <span>Data</span>
        <span>Descrição</span>
        <span>Gaveta</span>
        <span>Origem</span>
        <span className="lanc__valor">Valor</span>
      </div>
      <ul className="lancamentos">
        {lancamentos.map((l) => (
          <li key={l.id} className="lanc">
            <span className="lanc__data">{diaMes(l.data)}</span>
            <span className="lanc__desc">{l.descricao || l.contraparte}</span>
            <span className="lanc__info">
              <span className="lanc__escopo">
                <Escopo escopo={l.escopo} />
              </span>
              <span className="lanc__origem">
                <span className={l.origem === 'open_finance' ? 'selo selo--verificado' : 'selo selo--declarado'}>
                  {l.origem === 'open_finance' ? '✅ verificado' : '🗣️ declarado'}
                </span>
              </span>
            </span>
            <span className={l.tipo === 'entrada' ? 'lanc__valor lanc__valor--entrada' : 'lanc__valor'}>
              {l.tipo === 'entrada' ? '+' : '−'} {reais(l.valor)}
            </span>
          </li>
        ))}
      </ul>
    </Secao>
  )
}

function Escopo({ escopo }) {
  if (escopo === 'duvida') return <span className="tag tag--duvida">a confirmar</span>
  if (escopo === 'casa') return <span className="tag tag--casa">casa</span>
  return <span className="tag tag--negocio">negócio</span>
}
