import React from 'react'
import ReactDOM from 'react-dom/client'
import '@fontsource-variable/bricolage-grotesque'
import '@fontsource/caveat/600.css'
import '@fontsource/plus-jakarta-sans/400.css'
import '@fontsource/plus-jakarta-sans/500.css'
import '@fontsource/plus-jakarta-sans/600.css'
import '@fontsource/plus-jakarta-sans/700.css'
import './estilo.css'
import App from './App.jsx'
import { PreferenciasProvider, aplicarPreferenciasSalvas } from './acessibilidade/preferencias.jsx'
import { AjudaProvider } from './ajuda/Ajuda.jsx'

aplicarPreferenciasSalvas()

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <PreferenciasProvider>
      <AjudaProvider>
        <App />
      </AjudaProvider>
    </PreferenciasProvider>
  </React.StrictMode>,
)
