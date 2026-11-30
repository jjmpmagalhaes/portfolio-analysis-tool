# Roadmap

## Prioridade atual

Consolidar e validar o Excel existente.
Desenvolver depois o relatório executivo a partir dessa base.

Uma funcionalidade existente não equivale
a uma funcionalidade integralmente validada.

## Base existente — Excel v11.3

- [x] Importação e tratamento de posições e liquidez.
- [x] Separação entre instrumento financeiro e classe de ativos.
- [x] Cálculo de pesos e concentração Top 3 / Top 5.
- [x] Análise de exposições e composição de fundos e ETF.
- [x] Alertas, pendências e reconciliação.
- [x] Cenários de stress editáveis.
- [x] Métricas e agenda de fluxos de obrigações.
- [x] Relatório A4 preparado para exportação em PDF.
- [x] Instruções de utilização e prompt para Copilot.

## Preparação documental

As marcações seguintes referem-se à preparação dos documentos.

- [x] Organizar README, IDEAS, CHANGELOG e instruções do Claude.
- [x] Preparar documentação técnica inicial.
- [x] Definir o produto e a prioridade de consolidação do Excel.
- [x] Preparar o dicionário inicial de dados.
- [x] Preparar o plano de validação do núcleo.

TC01–TC11 executados em 2026-11-30, nas versões indicadas em
[RESULTADOS_VALIDACAO.md](DOCS/RESULTADOS_VALIDACAO.md).

## Consolidação do núcleo — resultados de 2026-11-30

- [x] Disponibilizar e identificar o modelo limpo de referência.
- [x] Verificar agregação por ISIN, denominador dos pesos e liquidez nos cenários testados.
- [ ] Definir a publicação do ranking para outros casos sem ISIN.
- [x] Mapear as células e fórmulas dos indicadores do TC01.
- [x] Preparar a carteira fictícia de teste.
- [x] Executar TC01 e registar resultados e evidência.
- [x] Investigar divergências e repetir os testes afetados.
- [x] Executar progressivamente os restantes testes do núcleo.
- [x] Consolidar problemas conhecidos e prioridades de correção.
- [x] Atualizar a documentação com o comportamento verificado.

## Próxima fase — carteira mista e integração

- [ ] Preparar carteira fictícia com ações, obrigações, fundos, ETF e liquidez.
- [ ] Corrigir a nota de ranking na folha Indicadores.
- [ ] Identificar o denominador parcial na vista de posições quando faltam valores.
- [ ] Repetir os testes relevantes após alterações aos módulos.

## Validação dos restantes blocos

- [ ] Classificação e composição de fundos e ETF.
- [ ] Stress e tratamento de pressupostos em falta.
- [ ] Métricas e fluxos de obrigações.
- [ ] Atualidade e seleção das fontes.
- [ ] Alertas, limites de capacidade e casos extremos.
- [ ] Coerência do relatório A4 após recálculo.

## Fase seguinte — Relatório executivo

- [ ] Definir conteúdo e critérios de utilização.
- [ ] Ligar o relatório aos resultados e estados do Excel.
- [ ] Desenvolver a apresentação e a exportação.
- [ ] Validar coerência, atualização e limitações apresentadas.

## Evolução tecnológica futura

- [ ] Preparar o ambiente no novo computador.
- [ ] Avaliar oportunidades de automatização.
- [ ] Decidir que módulos beneficiam de Python.
- [ ] Avaliar uma interface de utilização.
