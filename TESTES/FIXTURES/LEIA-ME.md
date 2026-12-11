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

## POSICOES_colagem_ficticia.txt

Tabela de posições no formato copiado da plataforma, com dados fictícios: quantidades,
preços e câmbios inventados (USD 0,92 e GBX 0,0115 por pence). Os ISIN são de
instrumentos públicos; a última linha tem um ISIN com o dígito de controlo errado, de
propósito. As ligações usam `exemplo.invalid` e `clientId=000000`, para testar que a
página as retira. Usada por `APP/tests/test_posicoes.py` e `APP/tests/test_colar_ecra.py`.

## PERFORMANCE_ficticio.pdf, PERFORMANCE_ficticio_divergente.pdf e PERFORMANCE_ficticio_longo.pdf

Relatórios de performance fictícios no formato do banco (12 páginas, A4 horizontal), criados por
`criar_performance_ficticio.py` (reportlab e matplotlib). Cliente, conta e números inventados.
Os valores esperados estão em `PERFORMANCE_ficticio_esperado.json`. A versão «divergente» repete o
que se viu nos PDF reais: o «Anualizado» do Total da tabela por classe mostra o total acumulado.
Todos têm a tabela «Composição da carteira por ativo» (pág. 3), com grupos, nomes em duas linhas, GBX e
células vazias; na versão «longo» a tabela ocupa duas páginas e tem PPR e plataformas só com valor atual.
Usados por `APP/tests/test_performance.py`, `APP/tests/comparar_pptx.py` e pelo teste Python.
Formato em [DOCS/FORMATO_PDF_PERFORMANCE.md](../../DOCS/FORMATO_PDF_PERFORMANCE.md).

## SIMULACAO_ficticia_libreoffice.xlsx

Simulação FICTÍCIA do perfil «Intermédio (fictício)» de `SIMULACAO_config_ficticia.json`, 250.000 €,
criada por `criar_simulacao_ficticia.py` pelo mesmo caminho da página (preencherModelo com origem
simulação, perfil e bases) e recalculada no LibreOffice. D5 = «SIM001 · simulação ilustrativa ·
perfil Intermédio (fictício)». Usada por `APP/tests/comparar_pptx.py` e `test_relatorio_em_modo_simulacao`.

