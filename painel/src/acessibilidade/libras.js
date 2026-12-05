// Tradutor de Libras do governo federal (VLibras), o mesmo do gov.br.
// Só é carregado quando a pessoa pede: sem isso, nenhum texto da página sai daqui.
// Precisa de internet. Documentação: https://vlibras.gov.br/doc/widget/

const URL_VLIBRAS = 'https://vlibras.gov.br/app'

let carregando = null

function carregarVLibras() {
  if (window.VLibrasWidget?.open) return Promise.resolve()
  if (carregando) return carregando

  carregando = new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = `${URL_VLIBRAS}/vlibras-plugin.js`
    script.async = true
    script.onload = () => {
      new window.VLibras.Widget(URL_VLIBRAS)
      // o widget monta o botão dele logo depois de criado
      setTimeout(resolve, 100)
    }
    script.onerror = () => {
      carregando = null
      reject(new Error('Não foi possível carregar o VLibras. Confira a internet.'))
    }
    document.head.appendChild(script)
  })
  return carregando
}

export async function abrirLibras() {
  await carregarVLibras()
  window.VLibrasWidget.open()
}
