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
- [x] Definir a regra de publicação do ranking sem ISIN (decidida em 2026-12-03, ver METRICAS.md).
- [x] Implementar a regra no Excel (RevRankingISIN).
- [x] Validar a regra com o TC12A e o TC12B.
- [x] Repetir o TC01 no Excel em RevRankingISIN.
- [x] Criar um caso para uma posição com ISIN sem correspondência na base (TC13, 20/20).
- [x] Mapear as células e fórmulas dos indicadores do TC01.
- [x] Preparar a carteira fictícia de teste.
- [x] Executar TC01 e registar resultados e evidência.
- [x] Investigar divergências e repetir os testes afetados.
- [x] Executar progressivamente os restantes testes do núcleo.
- [x] Consolidar problemas conhecidos e prioridades de correção.
- [x] Atualizar a documentação com o comportamento verificado.

## Carteira mista e revisão da apresentação

- [x] Validar TM01–TM04 em Excel, incluindo composição parcial, choque ausente e obrigação sem maturidade.
- [x] Alinhar a nota de ranking na folha Indicadores com a agregação por ISIN.
- [x] Identificar o valor parcial usado para calcular pesos na vista de posições.
- [x] Repetir TC01, TC05 e TC06 na revisão da apresentação.

## Validação complementar

- [ ] Alargar a cobertura a outras composições de fundos e ETF e a outros cenários de stress.
- [ ] Validar mais estruturas e convenções obrigacionistas e a cobertura das métricas.
- [ ] Verificar a atualidade e seleção das fontes, limites de capacidade e outros casos extremos.
- [ ] Rever a paginação e a apresentação do A4 exportado para PDF.

## Próximo marco — Relatório executivo

- [ ] Definir conteúdo e critérios de utilização.
  - [x] Proposta de catálogo de secções em [RELATORIO_SECOES.md](DOCS/RELATORIO_SECOES.md).
  - [x] Primeiras decisões registadas (formato, performance, variação, perfil, ajustes).
  - [x] Limiares aceites e regra do perfil MiFID definida.
  - [ ] Obter os perfis MiFID oficiais e um extrato de performance de teste.
  - [x] Protótipo em PowerPoint com carteira fictícia (fora do repositório).
  - [ ] Recolher o feedback da equipa sobre o protótipo.
  - [x] Criar os modelos de diapositivo C2 (obrigações via fundos) e C5 (produto agrupado).
- [ ] Gerar o relatório automaticamente a partir do Excel:
  - [x] Contrato de dados v1 ([CONTRATO_DADOS.md](DOCS/CONTRATO_DADOS.md)).
  - [x] Extrator: Excel gravado → JSON do contrato (Python, 7 testes).
  - [x] Gerador: JSON → PowerPoint, com pacote de marca externo (11 testes no total).
- [ ] Ligar o relatório aos resultados e estados do Excel.
- [ ] Desenvolver a apresentação e a exportação.
- [ ] Validar coerência, atualização e limitações apresentadas.

## Evolução tecnológica futura

- [ ] Preparar o ambiente no novo computador.
- [ ] Avaliar oportunidades de automatização.
- [ ] Decidir que módulos beneficiam de Python.
- [ ] Avaliar uma interface de utilização.

## Fases da aplicação (decisão de 2026-12-04)

| Fase | Âmbito | Estado |
|---|---|---|
| v1 | Diagnóstico e relatório de reunião a partir da carteira | Em curso |
| v1.5 | Simulação: o colega altera posições à mão e compara antes e depois (pesos, concentração, moeda, stress) | Planeada |
| v2 | Proposta de realocação: alocação-alvo por perfil MiFID e seleção de produtos | Futura |

- A v1 é desenhada para aceitar uma carteira simulada sem refazer o motor.
- A v1.5 não constitui recomendação: é o colega a testar uma hipótese.
- A v2 depende de validação do compliance, das alocações-alvo por perfil
  e da lista de produtos da casa.

Marca (decisão de 2026-12-07): a aplicação e o código são neutros, sem
logótipos nem referências a uma instituição. A identidade visual
(logótipo, cores, imagens, disclaimer) entra só nos documentos gerados,
através de um pacote de marca guardado fora do repositório.

## Aplicação no browser (decisão de 2026-12-09)

A aplicação é um ficheiro HTML que corre só no browser, sem instalação e sem
internet. O teste de viabilidade num PC do banco leu um Excel fictício e gerou
um PowerPoint sem pedidos à rede.

- [x] Teste de viabilidade no PC do banco.
- [ ] Fase 1: ler o Excel do modelo gravado, escolher secções, preencher código,
      perfil e temas, e gerar o PowerPoint (resultado igual ao do Python).
  - [x] Passo 1: leitura do Excel na página, igual ao extrator Python
        (5 carteiras de teste, 0 diferenças).
  - [x] Passo 2: ecrã neutro com resumo, pendências, secções, código, perfil e temas;
        testado sem internet (APP/tests/test_pagina.py).
  - [x] Passo 3: gerar o PowerPoint na página, com as regras de gerar_pptx.py.
        Igual ao Python nas 5 carteiras de teste (APP/tests/comparar_pptx.py), com a
        marca neutra e com um pacote de marca real. Composição n.d. corrigida nos
        diapositivos (Python e página).
  - [ ] Experimentar a página no PC do banco com uma carteira fictícia.
- [x] Posições: colar a tabela da plataforma (o extrato não sai em PDF nem Excel), com
      verificações, e preencher uma cópia do modelo. Testado com dados fictícios e
      LibreOffice. Falta confirmar no Excel do banco.
- [ ] Base de instrumentos: os ISIN de carteiras reais quase nunca estão na base do modelo
      (1.º teste no banco: 0 de 8). Em teste: uma IA autorizada preenche o modelo e as bases
      (DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md). Alternativa: a IA só classifica os ISIN em
      falta e a página escreve no modelo, sem dados do cliente nem risco para as fórmulas.
- [x] Modelo v11.3 RevPromptIA: prompt da IA (Instruções!A40) revisto, sem folha a mais;
      cálculos iguais ao RevRankingISIN (falta abrir no Excel do banco).
- [x] Página: controlo de integridade do Excel largado (fórmulas, folhas, gráficos, linhas
      fora das tabelas das bases, classificações por IA a rever).
- [x] Testar no banco o preenchimento por IA com o modelo RevPromptIA (carteira hipotética,
      2026-12-09): 0 pendências críticas, 8 classificações por IA a rever, PowerPoint válido.
- [x] Correções ao relatório vistas nesse teste (Python e página, com comparar_pptx.py):
  - [x] Texto da exposição cambial conforme a origem (ações diretas em moeda estrangeira
        ou fundos/ETF), em vez de «sobretudo através de fundos e ETF».
  - [x] «Maior emitente direto» só com obrigações, sem «exposição de crédito» para ações
        nem repetir a maior posição.
  - [x] Gráfico da valorização: barras negativas por cima dos nomes.
  - [x] Visão geral: não mostrar contas de liquidez a zero nem contá-las.
  - [x] Mostrar GBX como GBP ao cliente.
- [ ] Liquidez: hoje é indicada à mão na página; ver se a plataforma permite copiar os saldos.
- [x] PDF de performance de qualquer período (2026-12-10): a página lê as colunas que existirem
      (ex.: «Últimos 6 meses», YTD, último ano); anualizado e acumulado só se o PDF os tiver.
- [x] Comparação PDF ↔ Excel (2026-12-10): a página lista os ativos do PDF que não estão no Excel
      (ex.: seguro Unit Linked) e o relatório diz que ficam fora da análise (visão geral e O3).
  - [ ] Testar no banco com a carteira do Nuno (Unit Linked «BiG Alocação»).
  - [ ] Upgrade: incluir Unit Linked/PPR na análise com a ficha do produto (IDEAS.md).
- [x] Performance: ler o PDF de performance na página e usar os gráficos do banco no
      PowerPoint (Python e página iguais), com um PDF fictício do mesmo formato (2026-12-10).
  - [x] Testar no PC do banco com um PDF real (2026-12-10): leu e gerou o diapositivo.
  - [x] Esclarecido (2026-12-10): o anualizado do Total da tabela por classe com o acumulado
        é um erro comum destes extratos. A página usa a tabela por ativo, sem aviso.
  - [x] Secção O3 «Composição por ativo», da tabela do PDF até Juros/Dividendos (pedido do
        responsável), Python e página iguais (2026-12-10).
  - [x] Testar a O3 no PC do banco com um PDF real (2026-12-10): diapositivo igual à tabela do PDF.
- [ ] v1.5 Simulação para clientes novos (pedido do responsável, 2026-12-10). Decisões e
      dados em falta em [DOCS/SIMULACAO.md](DOCS/SIMULACAO.md): cálculos pelo Excel validado,
      carteiras-modelo por perfil de risco (DMIF II) editáveis, montante total + percentagens.
  - [x] Perfis de risco do BiG recebidos (2026-12-10): 5 perfis, sem limites por classe; fora do repositório.
  - [x] Prova de conceito: o Excel validado calcula uma carteira simulada só com valores (test_simulacao.py).
  - [x] Módulo `simulacao.js` (verificação e preparação das linhas) e configuração fictícia.
  - [x] Carteiras-modelo do Fund Advisor (outubro 2026) na configuração fora do repositório;
        Moderado e Dinâmico como misturas 50/50 reguláveis.
  - [ ] Confirmar na plataforma os ISIN candidatos dos 12 fundos (classe que o banco usa).
  - [x] Ecrã «Simular carteira» na página (2026-12-10): perfil, montante, mistura regulável,
        produtos e percentagens editáveis, verificação e Excel da simulação (test_simular_ecra.py).
  - [x] Testar o ecrã no PC do banco (2026-12-10): Excel criado; faltava classificar os fundos
        (passo da IA) e a liquidez ficava «Por confirmar» sem linha de liquidez (corrigido).
  - [x] Bases dos 12 fundos das carteiras-modelo na configuração do banco, escritas pela página
        (sem passo da IA para as carteiras-modelo), 2026-12-10. Teste fictício em test_simulacao.py.
  - [ ] Testar no PC do banco: simulação Moderado → abrir no Excel → gravar → página → PowerPoint.
- [ ] Verificação de integridade: avisar quando linhas das bases não têm as fórmulas das colunas
      calculadas (a IA deixou-as vazias na Base Fundos ETF no ficheiro FUNDOS_MODELO, 2026-12-10).
  - [x] Relatório em modo simulação (2026-12-11): Python e página iguais (comparar_pptx.py),
        test_relatorio_em_modo_simulacao. Falta testar no banco.
  - [ ] Moeda-base dos 12 fundos (ficha de cada fundo): sem ela a exposição cambial da simulação é um mínimo.
        Caminho: correr o prompt novo (factsheets) no ficheiro FUNDOS_MODELO e atualizar `bases` na configuração.
- [x] Prompt da IA com factsheets dos fundos (YTM, duration, moeda-base, cobertura), 2026-12-11.
  - [x] Testado no banco (2026-12-11): a IA que edita o Excel não preencheu as factsheets.
  - [x] Página: pedido gerado com os fundos em falta + tabela colada escrita no modelo e no relatório
        (fichas.js, test_fichas.py), 2026-12-11.
  - [ ] Testar no banco com a carteira DG706262 (Copilot em conversa com pesquisa).
  - [ ] Guardar na configuração do banco as fichas dos 12 fundos das carteiras-modelo (moeda-base).
  - [ ] Confirmar com compliance o que o relatório da simulação pode mostrar.
  - [ ] Realocação (pedido do utilizador, 2026-12-10): botão «Importar carteira atual» no ecrã de
        simulação (posições coladas ou Excel do cliente); o colega muda %, acrescenta e retira ações,
        ETF, obrigações e fundos; dashboards e relatório como hoje. Desenho: reutilizar a mesma tabela
        do ecrã e o mesmo caminho (modelo → Excel → página); depois comparar antes/depois.
- [ ] Base de instrumentos (obrigações, fundos e ETF) num ficheiro de dados
      separado do código, mantido pela equipa; ISIN fora da base fica pendente.
- [ ] Fase 2: cálculos dentro da página, por partes, comparados com o Excel.
- [ ] Acabamento visual, no fim (página e PowerPoint, de uma só vez; cada mudança no
      PowerPoint entra nos dois geradores e é confirmada com comparar_pptx.py):
  - [x] Performance: gráficos do banco maiores (2026-12-10): evolução em largura total num
        diapositivo próprio.
  - [ ] Página: infografias e animações modernas (pedido de 2026-12-10).

Objetivo final (pedido em 2026-12-09): largar os PDFs na página e receber o
relatório, sem abrir o Excel. O Excel fica como referência de verificação.
- [x] Decidido em 2026-12-09: RELATORIO/gerar_pptx.py fica como verificador do gerador
      da página (comparar_pptx.py). Uma regra nova do relatório entra nos dois.

