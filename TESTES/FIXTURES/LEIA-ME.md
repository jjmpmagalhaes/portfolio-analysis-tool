# Ficheiros de teste do extrator

Todos os ficheiros usam carteiras fictícias.

| Ficheiro | Origem do cálculo | Conteúdo |
|---|---|---|
| TC01_RevRankingISIN_excel.xlsx | Gravado no Microsoft Excel em 2026-12-03 | Carteira-base do TC01 |
| TC12A_RevRankingISIN_excel.xlsx | Gravado no Microsoft Excel em 2026-12-03 | TC12A: posição sem ISIN, ranking mínimo |
| TC13_RevRankingISIN_excel.xlsx | Gravado no Microsoft Excel em 2026-12-07 | TC13: ISIN válido sem correspondência, ranking exato |
| DEMO_mista_RevRankingISIN_libreoffice.xlsx | Recalculado no LibreOffice em 2026-12-04 | Carteira mista: ETF, fundos, obrigações diretas e liquidez |
| DEMO_mista_entradas.json | — | Entradas da carteira mista |
| DEMO_mista_contrato.json | Extrator | Exemplo de saída do contrato de dados |
| DEMO_defensiva_RevRankingISIN_libreoffice.xlsx | Recalculado no LibreOffice em 2026-12-07 | Carteira defensiva: fundos de obrigações, misto, ações e liquidez |
| DEMO_defensiva_entradas.json | — | Entradas da carteira defensiva |
| DEMO_defensiva_contrato.json | Extrator | Saída do contrato da carteira defensiva |

As carteiras DEMO não foram executadas no Excel. Serve para testar o extrator,
não como validação do modelo.
