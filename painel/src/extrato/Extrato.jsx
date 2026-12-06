import { reais, diaMes, dataPorExtenso, usandoExemplo } from '../dados.js'
import './extrato.css'

/* Lista de lançamentos para imprimir ou salvar em PDF.
   Só aparece na impressão (o resto da página some), pode ter várias páginas
   e o cabeçalho da tabela se repete em cada uma. */

const GAVETA = { negocio: 'Negócio', casa: 'Casa', duvida: 'A confirmar' }

export function Extrato({ lancamentos, nome, filtros }) {
  const entrou = lancamentos.filter((l) => l.tipo === 'entrada').reduce((s, l) => s + l.valor, 0)
  const saiu = lancamentos.filter((l) => l.tipo === 'saida').reduce((s, l) => s + l.valor, 0)
  const ordem = [...lancamentos].sort((a, b) => a.data.localeCompare(b.data))
  const de = ordem[0]?.data
  const ate = ordem.at(-1)?.data
  const dataCompleta = (d) => `${diaMes(d)}/${d.slice(0, 4)}`

  return (
    <div className="extrato">
      <header className="e-topo">
        <p className="e-marca">dona do caixa</p>
        <h1>{nome ? `Lançamentos de ${nome}` : 'Lançamentos'}</h1>
        <p className="e-sub">
          {de && `${dataCompleta(de)} a ${dataCompleta(ate)} · `}
          {lancamentos.length} {lancamentos.length === 1 ? 'lançamento' : 'lançamentos'}
          {filtros && ` · Filtros: ${filtros}`}
        </p>
        <p className="e-totais">
          <span>
            Entrou <strong className="e-entrada">{reais(entrou)}</strong>
          </span>
          <span>
            Saiu <strong>{reais(saiu)}</strong>
          </span>
        </p>
        <p className="e-legenda">
          ✅ verificado: veio do extrato do banco (Open Finance) · 🗣️ declarado: informado por áudio ou texto
        </p>
      </header>

      <table className="e-tabela">
        <thead>
          <tr>
            <th scope="col">Data</th>
            <th scope="col">Descrição</th>
            <th scope="col">Gaveta</th>
            <th scope="col">Origem</th>
            <th scope="col" className="e-valor">
              Valor
            </th>
          </tr>
        </thead>
        <tbody>
          {ordem.map((l) => (
            <tr key={l.id} className={l.escopo === 'duvida' ? 'e-duvida' : undefined}>
              <td className="e-data">{dataCompleta(l.data)}</td>
              <td>
                {l.descricao || '—'}
                {l.contraparte && <span className="e-contraparte"> · {l.contraparte}</span>}
              </td>
              <td>{GAVETA[l.escopo] || l.escopo}</td>
              <td className="e-origem">{l.origem === 'audio' ? '🗣️ declarado' : '✅ verificado'}</td>
              <td className={l.tipo === 'entrada' ? 'e-valor e-entrada' : 'e-valor'}>
                {l.tipo === 'entrada' ? '+' : '−'} {reais(l.valor)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <p className="e-rodape">
        Gerado em {dataPorExtenso()} pela Dona do Caixa. Nomes de clientes não são guardados.
        {usandoExemplo() && ' Dados de exemplo, pessoa fictícia.'}
      </p>
    </div>
  )
}
