# painel/

Painel web para celular e dossiê para imprimir. Responsável: Tarsila. Issues: #10, #11.

- Sugestão: Next.js com shadcn/ui ou Tremor (ou gerado no v0/Lovable).
- Lê só da API (`GET /painel/{usuaria_id}`), nunca do Supabase direto.
- Enquanto a API não estiver pronta, use `painel_exemplo.json` (formato no [CONTRATO.md](../CONTRATO.md)).
- Dossiê: página formatada para impressão; `window.print()` gera o PDF.
