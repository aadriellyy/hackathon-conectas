import { useEffect } from 'react'
import {
  reais,
  reaisInteiro,
  nomeMes,
  nomeMesCompleto,
  vendasDeclaradas,
  somaDeclarada,
  origemDaConta,
  dataPorExtenso,
  usandoExemplo,
} from '../dados.js'
import { baixarCsv, nomeDoArquivo } from '../csv.js'
import { IconeBaixar, IconeVoltar } from '../pecas.jsx'
import './dossie.css'

/* Selo de origem de um número do dossiê.
   verificado = veio do extrato do banco (Open Finance)
   declarado  = ela contou no Zap (áudio ou texto)
   misto      = parte de cada um */
function Selo({ origem }) {
  if (origem === 'declarado')
    return (
      <span className="d-selo d-selo--declarado">
        <span aria-hidden="true">🗣️ </span>declarado
      </span>
    )
  if (origem === 'misto')
    return (
      <span className="d-selo d-selo--misto">
        <span aria-hidden="true">✅🗣️ </span>verificado + declarado
      </span>
    )
  return (
    <span className="d-selo d-selo--verificado">
      <span aria-hidden="true">✅ </span>verificado
    </span>
  )
}

function Linha({ rotulo, valor, detalhe, origem }) {
  return (
    <div className="d-linha">
      <dt>{rotulo}</dt>
      <dd>
        <span className="d-linha__valor">{valor}</span>
        {origem && <Selo origem={origem} />}
        {detalhe && <span className="d-linha__detalhe">{detalhe}</span>}
      </dd>
    </div>
  )
}

const criterio = (resumo, nome) => resumo.nota_detalhe.find((c) => c.criterio.toLowerCase().startsWith(nome))

export function Dossie({ painel }) {
  const { usuaria, resumo, meses, parcela, mapa, lancamentos } = painel

  useEffect(() => {
    document.title = `Dossiê${usuaria.nome ? ` de ${usuaria.nome}` : ''} | Dona do Caixa`
    window.scrollTo(0, 0)
    return () => {
      document.title = 'Dona do Caixa | Meu painel'
    }
  }, [usuaria.nome])

  // Usuária nova, sem nenhum mês fechado: não há o que mostrar no dossiê.
  if (!meses.length) {
    return (
      <div className="dossie-tela">
        <main className="folha" aria-label="Dossiê de Boa Pagadora">
          <h1>Dossiê de Boa Pagadora</h1>
          <p>
            Ainda não há meses suficientes para montar o seu dossiê. Autorize o Open Finance ou conte suas vendas
            para o bot.
          </p>
          <p>
            <a href="#">Voltar ao painel</a>
          </p>
        </main>
      </div>
    )
  }

  const periodo = `${nomeMesCompleto(meses[0].mes)} a ${nomeMesCompleto(meses.at(-1).mes)}`
  const noPeriodo = (l) => l.data.slice(0, 7) >= meses[0].mes && l.data.slice(0, 7) <= meses.at(-1).mes

  // faturamento de 12 meses: o que veio do banco e o que ela contou
  const declarado12m = vendasDeclaradas(lancamentos)
  const verificado12m = resumo.faturamento_12m - declarado12m

  // média por mês nos 12 meses fechados
  const media = meses.reduce((s, m) => s + m.negocio_entrada, 0) / meses.length
  const vendaDoNegocio = (l) => l.escopo === 'negocio' && l.tipo === 'entrada' && noPeriodo(l)
  const declaradoMeses = somaDeclarada(lancamentos, vendaDoNegocio)

  const origemCasa = origemDaConta(lancamentos, (l) => l.tipo === 'saida' && noPeriodo(l))
  const origemNota = origemDaConta(lancamentos, noPeriodo)

  const separacao = criterio(resumo, 'separação')
  const reserva = criterio(resumo, 'reserva')
  const indicado = mapa.find((p) => p.programa_id === parcela?.programa_id) || mapa.find((p) => p.elegivel)
  const outros = mapa.filter((p) => p !== indicado)
  const maximo = Math.max(1, ...meses.map((m) => m.negocio_entrada))

  return (
    <div className="dossie-tela">
      <nav className="dossie-barra" aria-label="Ações do dossiê">
        <a className="dossie-voltar" href="#">
          <span className="dossie-voltar__seta" aria-hidden="true">
            <IconeVoltar className="dossie-voltar__icone" />
          </span>
          <span className="dossie-voltar__texto">Voltar ao painel</span>
        </a>
        <div className="dossie-barra__baixar">
          <button type="button" className="dossie-botao dossie-botao--pdf" onClick={() => window.print()}>
            <IconeBaixar />
            Baixar PDF
          </button>
          <button
            type="button"
            className="dossie-botao dossie-botao--planilha"
            onClick={() => baixarCsv(lancamentos, nomeDoArquivo(usuaria.nome, 'lancamentos'))}
          >
            <IconeBaixar />
            Baixar planilha <span className="dossie-botao__extra">(CSV)</span>
          </button>
        </div>
        <p className="dossie-barra__dica">
          No celular, escolha <strong>Salvar como PDF</strong> na tela de impressão.
        </p>
      </nav>

      <main className="folha" aria-label="Dossiê de Boa Pagadora">
        <header className="d-topo">
          <div>
            <p className="d-marca">dona do caixa</p>
            <h1>Dossiê de Boa Pagadora</h1>
            <p className="d-sub">
              {[usuaria.nome, usuaria.mei_ativo && 'MEI ativa, conferido na Receita Federal', periodo]
                .filter(Boolean)
                .join(' · ')}
            </p>
          </div>
          <dl className="d-nota">
            <dt>Nota de Constância</dt>
            <dd>
              <span className="d-nota__valor">{resumo.nota}</span>
              <span className="d-nota__de">/100</span>
            </dd>
          </dl>
        </header>

        <p className="d-legenda">
          <Selo origem="verificado" /> veio do extrato do banco, pelo Open Finance, com autorização dela.{' '}
          <Selo origem="declarado" /> ela informou por áudio ou texto e confirmou.
        </p>

        <section className="d-bloco" aria-labelledby="d-renda">
          <h2 id="d-renda">Renda do negócio</h2>
          <div className="d-colunas">
            <dl>
              <Linha
                rotulo="Vendas nos últimos 12 meses"
                valor={reais(resumo.faturamento_12m)}
                origem={declarado12m > 0 ? 'misto' : 'verificado'}
                detalhe={
                  declarado12m > 0 &&
                  `${reais(verificado12m)} verificados e ${reais(declarado12m)} declarados.`
                }
              />
              <Linha
                rotulo="Faturamento médio por mês"
                valor={reais(media)}
                origem={declaradoMeses > 0 ? 'misto' : 'verificado'}
                detalhe={`Média de ${periodo}.`}
              />
              <Linha
                rotulo="Clientes diferentes"
                valor={resumo.clientes_distintos}
                origem="verificado"
                detalhe={`${resumo.clientes_recorrentes_pct}% compraram mais de uma vez.`}
              />
            </dl>
            <figure className="d-grafico" aria-label="Vendas do negócio por mês">
              <div className="d-grafico__barras" aria-hidden="true">
                {meses.map((m) => (
                  <div key={m.mes} className="d-grafico__mes">
                    <span className="d-grafico__barra" style={{ height: `${(m.negocio_entrada / maximo) * 100}%` }} />
                    <span className="d-grafico__rotulo">{nomeMes(m.mes)}</span>
                  </div>
                ))}
              </div>
              <figcaption>Vendas do negócio por mês</figcaption>
              <table className="visualmente-oculto">
                <tbody>
                  {meses.map((m) => (
                    <tr key={m.mes}>
                      <th scope="row">{nomeMesCompleto(m.mes)}</th>
                      <td>{reais(m.negocio_entrada)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </figure>
          </div>
        </section>

        <section className="d-bloco" aria-labelledby="d-organizacao">
          <h2 id="d-organizacao">Organização das contas</h2>
          <dl className="d-grade">
            <Linha
              rotulo="Separação casa e negócio"
              valor={separacao ? `${separacao.pontos}/${separacao.max}` : '—'}
              origem={origemCasa === 'misto' ? 'misto' : 'verificado'}
              detalhe={[
                separacao?.explicacao,
                `${resumo.casa_pct}% do que saiu da conta foi para a casa.`,
              ]
                .filter(Boolean)
                .join(' ')}
            />
            <Linha
              rotulo="DAS (imposto do MEI)"
              valor={resumo.das_em_dia ? 'Em dia' : 'Em aberto'}
              origem="verificado"
              detalhe={criterio(resumo, 'contas')?.explicacao}
            />
            <Linha
              rotulo="Reserva"
              valor={reserva ? `${reserva.pontos}/${reserva.max}` : '—'}
              origem={origemNota}
              detalhe={reserva?.explicacao}
            />
          </dl>

          <table className="d-tabela">
            <caption>Como a Nota de Constância é formada</caption>
            <thead>
              <tr>
                <th scope="col">Critério</th>
                <th scope="col">Pontos</th>
                <th scope="col">O que mostra</th>
              </tr>
            </thead>
            <tbody>
              {resumo.nota_detalhe.map((c) => (
                <tr key={c.criterio}>
                  <th scope="row">{c.criterio}</th>
                  <td className="d-tabela__pontos">
                    {c.pontos}/{c.max}
                  </td>
                  <td>{c.explicacao || ''}</td>
                </tr>
              ))}
              <tr className="d-tabela__total">
                <th scope="row">Total</th>
                <td className="d-tabela__pontos">{resumo.nota}/100</td>
                <td>
                  <Selo origem={origemNota} />
                </td>
              </tr>
            </tbody>
          </table>
        </section>

        {indicado && (
          <section className="d-bloco d-bloco--credito" aria-labelledby="d-credito">
            <h2 id="d-credito">Crédito indicado</h2>
            <div className="d-credito">
              <div>
                <p className="d-credito__nome">{indicado.nome}</p>
                <p className="d-credito__texto">
                  {indicado.elegivel ? 'Perfil compatível com o programa.' : 'Ainda falta: ' + indicado.falta.join(', ') + '.'}{' '}
                  Taxa definida pelo banco: peça o CET (custo efetivo total).
                </p>
                <p className="d-credito__fonte">
                  {indicado.fonte_url ? <>Regra oficial: {indicado.fonte_url}</> : 'Fonte oficial em conferência.'}
                </p>
                {outros.length > 0 && (
                  <p className="d-credito__outros">
                    Outros programas:{' '}
                    {outros
                      .map((p) => (p.elegivel ? `${p.nome} (compatível)` : `${p.nome} (falta ${p.falta.join(', ')})`))
                      .join('; ')}
                    .
                  </p>
                )}
              </div>
              {parcela && (
                <div className="d-parcela">
                  <p className="d-parcela__titulo">
                    Parcela de <strong>{reais(parcela.valor_parcela)}</strong> cabe em{' '}
                    <strong>
                      {parcela.meses_que_cabe} de {parcela.meses_total} meses
                    </strong>
                  </p>
                  <ol className="d-parcela__meses">
                    {parcela.por_mes.map((m) => (
                      <li key={m.mes} className={m.cabe ? 'd-mes' : 'd-mes d-mes--nao'}>
                        <span className="d-mes__nome">{nomeMes(m.mes)}</span>
                        <span className="d-mes__icone" aria-hidden="true">
                          {m.cabe ? '✓' : '✗'}
                        </span>
                        <span className="d-mes__sobra">{reaisInteiro(m.sobra)}</span>
                        <span className="visualmente-oculto">{m.cabe ? 'cabe' : 'não cabe'}</span>
                      </li>
                    ))}
                  </ol>
                  <p className="d-parcela__nota">Sobra do mês = vendas do negócio menos gastos do negócio.</p>
                </div>
              )}
            </div>
          </section>
        )}

        <footer className="d-rodape">
          <p className="d-aviso">
            <strong>Índice de organização, não substitui score oficial.</strong> A Nota de Constância mostra a
            regularidade e a organização do caixa. Não é análise de crédito: a decisão é do banco.
          </p>
          <p>
            Gerado em {dataPorExtenso()} pela Dona do Caixa. Nomes de clientes não são guardados.
            {usandoExemplo() && ' Dados de exemplo, pessoa fictícia.'}
          </p>
        </footer>
      </main>
    </div>
  )
}
