# painel/

Painel web para celular e dossiê para imprimir. Responsável: Tarsila. Issues: #10, #11.

- Sugestão: Next.js com shadcn/ui ou Tremor (ou gerado no v0/Lovable).
- Lê só da API (`GET /painel/{usuaria_id}`), nunca do Supabase direto.
- Enquanto a API não estiver pronta, use `painel_exemplo.json` (formato no [CONTRATO.md](../CONTRATO.md)).
- Dossiê: página formatada para impressão; `window.print()` gera o PDF.

## Como rodar

```bash
cd painel
npm install
npm run dev
```

Abra o endereço que aparece (ex.: `http://localhost:5173`). Para ver como no celular: F12 e Ctrl+Shift+M. O `--host` também mostra um endereço de rede para abrir no celular na mesma Wi-Fi.

Sem configuração, o painel lê o `painel_exemplo.json`. Para ler da API, copie `.env.example` para `.env`, preencha `VITE_API_URL` e abra com `?id=<usuaria_id>` no fim do endereço.
