# Portfolio Analysis Tool

A portfolio analysis project supporting wealth management workflows
and practical learning in financial analysis and software development.

## Current Priority

Consolidate and validate the existing Excel tool before developing
the extended executive report.

Excel v11.3 is the documented functional reference.
Existing functionality must be distinguished from verified functionality.

Core scenarios TC01–TC11 were executed in desktop Microsoft Excel on
2026-11-30. Results cover portfolio value, cash, weights, concentration
and selected data-quality controls. Each execution records its workbook revision.

The cash display correction was checked in repeated TC04 and TC06 tests
and in the three TC07 reconciliation cases. Mixed portfolio tests TM01–TM04
passed 134 checks. Presentation changes were verified in the TC01, TC05
and TC06 repetitions.

On 2026-12-03, the RevRankingISIN revision applied the rule for positions
without ISIN: they stay outside the ranking, and the published values become
minimums. TC12A and TC12B passed 30 checks each in Excel, and the TC01
repetition passed 34 checks with unchanged results.

## Existing Excel Functionality

- Portfolio import, treatment and reconciliation.
- Financial instrument and asset class classification.
- Position weights and concentration analysis.
- Fund and ETF exposure analysis.
- Editable stress scenarios.
- Bond metrics and payment schedules.
- Validation alerts and an A4 summary report.

## Next Milestone

Define the executive report fields, their Excel sources and what to display
when data is incomplete. Check the exported A4 layout with fictional
portfolios before relying on it in the executive report workflow.

## Development Direction

1. Consolidate and validate the Excel tool.
2. Configure the extended executive report from verified results.
3. Evaluate further automation, Python and a user interface.

## Working Principles

- Make small, reviewable changes.
- Keep calculations explicit and reproducible.
- Distinguish missing information from confirmed zero.
- Record sources, dates, assumptions and limitations.
- Mark tests as passed only after execution and review.
- Use fictional data in repository examples and tests.
- Keep client information and credentials out of the repository.

## Project Documentation

- [Roadmap](ROADMAP.md)
- [Ideas](IDEAS.md)
- [Changelog](CHANGELOG.md)
- [Claude instructions](CLAUDE.md)

## Product and Validation

- [Product definition](DOCS/PRODUTO.md)
- [Data dictionary](DOCS/DICIONARIO_DADOS.md)
- [Validation plan](DOCS/PLANO_VALIDACAO.md)
- [Excel validation results](DOCS/RESULTADOS_VALIDACAO.md)
- [Cash display revision](DOCS/REVISAO_LIQUIDEZ.md)
- [Recorded test inputs and results](TESTES/EVIDENCIA_NUCLEO_2026-11-30.json)
- [Mixed portfolio and presentation test evidence](TESTES/EVIDENCIA_CARTEIRA_MISTA_2026-11-30.json)
- [Meeting report section catalogue (proposal)](DOCS/RELATORIO_SECOES.md)
- [Report data contract](DOCS/CONTRATO_DADOS.md)
- [Automatic report: extractor and PowerPoint generator](RELATORIO/README.md)
- [Aplicação no browser](APP/README.md)
- [Ranking without ISIN revision](DOCS/REVISAO_RANKING_ISIN.md)
- [Ranking without ISIN test evidence](TESTES/EVIDENCIA_RANKING_ISIN_2026-12-03.json)
- [Current reference workbook](MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx)

## Technical Documentation

Documentation is based on Excel v11.3, with the cash and presentation
revisions identified in the test evidence.

- [Methodology](DOCS/METODOLOGIA.md)
- [Metrics](DOCS/METRICAS.md)
- [Asset Classification](DOCS/CLASSIFICACAO_ATIVOS.md)
- [Stress Testing](DOCS/STRESS_TEST.md)
- [Alerts and Controls](DOCS/ALERTAS.md)
