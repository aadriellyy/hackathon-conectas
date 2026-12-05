import { useEffect, useState } from 'react'
import { carregarPainel, reais, reaisInteiro, nomeMes, diaMes } from './dados.js'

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
      <BarraTopo />
      <main className="pagina">
        <Saudacao usuaria={usuaria} />
        <Resumo resumo={resumo} />
        <div className="grade grade--grafico">
          <GraficoMeses meses={meses} />
          <Nota resumo={resumo} />
        </div>
        <div className="grade grade--credito">
          {parcela && <Parcela parcela={parcela} nomePrograma={programaParcela?.nome} />}
          <Mapa mapa={mapa} />
        </div>
        <Lancamentos lancamentos={lancamentos} />
        <footer className="rodape">Caixa no Zap · dados de exemplo, pessoa fictícia</footer>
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

function BarraTopo() {
  return (
    <div className="barra">
      <div className="barra__dentro">
        <span className="marca">
          <span className="marca__ponto" aria-hidden="true" />
          Caixa no Zap
        </span>
      </div>
    </div>
  )
}

function Saudacao({ usuaria }) {
  return (
    <header className="saudacao">
      <div>
        <h1>Olá, {usuaria.nome}</h1>
        <p className="saudacao__sub">O raio-x do seu negócio nos últimos 12 meses.</p>
      </div>
      <div className="saudacao__selos">
        {usuaria.mei_ativo && <span className="pilula pilula--vinho">MEI ativo</span>}
        {usuaria.cadunico && <span className="pilula pilula--vinho">CadÚnico</span>}
      </div>
    </header>
  )
}

function Resumo({ resumo }) {
  return (
    <section className="kpis">
      <div className="kpi kpi--destaque">
        <p className="kpi__rotulo">Vendas em 12 meses</p>
        <p className="kpi__numero">{reaisInteiro(resumo.faturamento_12m)}</p>
        <span className="selo selo--claro">✅ verificado</span>
      </div>
      <div className="kpi">
        <p className="kpi__rotulo">Clientes diferentes</p>
        <p className="kpi__numero">{resumo.clientes_distintos}</p>
        <p className="kpi__nota">{resumo.clientes_recorrentes_pct}% voltaram a comprar</p>
      </div>
      <div className="kpi">
        <p className="kpi__rotulo">Foi para a casa</p>
        <p className="kpi__numero">{resumo.casa_pct}%</p>
        <p className="kpi__nota">do que entrou no negócio</p>
      </div>
      <div className="kpi">
        <p className="kpi__rotulo">DAS do MEI</p>
        <p className={resumo.das_em_dia ? 'kpi__numero kpi__numero--ok' : 'kpi__numero kpi__numero--alerta'}>
          {resumo.das_em_dia ? 'Em dia' : 'Atrasado'}
        </p>
        <p className="kpi__nota">imposto mensal do MEI</p>
      </div>
    </section>
  )
}

function Nota({ resumo }) {
  const raio = 42
  const volta = 2 * Math.PI * raio
  const preenchido = (resumo.nota / 100) * volta

  return (
    <section className="cartao nota">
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
              strokeDasharray={`${preenchido} ${volta}`}
              transform="rotate(-90 50 50)"
            />
          </svg>
          <span className="nota__valor">
            {resumo.nota}
            <small>/100</small>
          </span>
        </div>
        <ul className="nota__lista">
          {resumo.nota_detalhe.map((c) => (
            <li key={c.criterio}>
              <span>{c.criterio}</span>
              <span className="nota__pontos">
                {c.pontos}/{c.max}
              </span>
            </li>
          ))}
        </ul>
      </div>
      <p className="miudo">Índice de organização, não substitui score oficial.</p>
    </section>
  )
}

function GraficoMeses({ meses }) {
  const maximo = Math.max(...meses.flatMap((m) => [m.negocio_entrada, m.casa]))
  const pct = (v) => `${(v / maximo) * 100}%`

  return (
    <section className="cartao">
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
        {meses.map((m) => (
          <div
            key={m.mes}
            className="grafico__mes"
            title={`${nomeMes(m.mes)}: negócio ${reais(m.negocio_entrada)}, casa ${reais(m.casa)}`}
          >
            <div className="grafico__barras">
              <span className="barra-g barra-g--negocio" style={{ height: pct(m.negocio_entrada) }} />
              <span className="barra-g barra-g--casa" style={{ height: pct(m.casa) }} />
            </div>
            <span className="grafico__rotulo">{nomeMes(m.mes)}</span>
          </div>
        ))}
      </div>
    </section>
  )
}

function Parcela({ parcela, nomePrograma }) {
  return (
    <section className="cartao">
      <div className="cartao__cabeca">
        <div>
          <h2>A parcela cabe no seu caixa?</h2>
          <p className="cartao__sub">
            Parcela de <strong>{reais(parcela.valor_parcela)}</strong>
            {nomePrograma && <> no {nomePrograma}</>}, testada com o que sobrou em cada mês.
          </p>
        </div>
        <span className="pilula pilula--verde">
          cabe em {parcela.meses_que_cabe} de {parcela.meses_total}
        </span>
      </div>
      <ul className="parcela__meses">
        {parcela.por_mes.map((m) => (
          <li key={m.mes} className={m.cabe ? 'mes mes--cabe' : 'mes mes--nao'}>
            <span className="mes__nome">
              {nomeMes(m.mes)} <span aria-hidden="true">{m.cabe ? '✓' : '✗'}</span>
            </span>
            <span className="mes__sobra">{reaisInteiro(m.sobra)}</span>
            <span className="visualmente-oculto">{m.cabe ? 'cabe' : 'não cabe'}</span>
          </li>
        ))}
      </ul>
      <p className="miudo">Valor de cada mês = o que sobrou no negócio (entrou menos saiu).</p>
    </section>
  )
}

function Mapa({ mapa }) {
  return (
    <section className="cartao">
      <h2>Mapa do Crédito Delas</h2>
      <p className="cartao__sub">Programas de crédito para mulheres e o que falta para cada um.</p>
      <div className="mapa">
        {mapa.map((p) => (
          <article key={p.programa_id} className={p.elegivel ? 'programa programa--sim' : 'programa'}>
            <div className="programa__topo">
              <h3>{p.nome}</h3>
              <span className={p.elegivel ? 'pilula pilula--verde' : 'pilula pilula--laranja'}>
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
          </article>
        ))}
      </div>
    </section>
  )
}

function Lancamentos({ lancamentos }) {
  return (
    <section className="cartao">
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
    </section>
  )
}

function Escopo({ escopo }) {
  if (escopo === 'duvida') return <span className="tag tag--duvida">a confirmar</span>
  if (escopo === 'casa') return <span className="tag tag--casa">casa</span>
  return <span className="tag tag--negocio">negócio</span>
}
