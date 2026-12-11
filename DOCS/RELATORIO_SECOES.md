# Catálogo de secções do relatório de reunião

Proposta de 2026-12-04, com as primeiras decisões no mesmo dia.
Estado: **proposta em revisão**.
Nada deste documento está implementado ou validado como relatório.

## 1. Objetivo

Definir as secções que o relatório de reunião pode ter, quando cada uma
aparece, que campos mostra e de onde vêm os dados. O formato de saída
principal é o PowerPoint (decisão de 2026-12-04).

A carteira sugere as secções. O colega escolhe quais usa, a ordem e o
nível de detalhe, e conduz a reunião à sua maneira.

## 2. Origem da proposta

A proposta parte de duas apresentações reais de reunião de acompanhamento,
analisadas em 2026-12-04. Os ficheiros não estão no repositório e este
documento não contém nomes, valores ou posições de clientes.

As duas apresentações têm a mesma estrutura de base e mudam as secções
de análise conforme a carteira: uma carteira defensiva teve uma secção de
obrigações e liquidez; uma carteira com maioria em ações teve secções de
componente acionista, de produto agrupado e de performance.

Limitação: são apenas dois exemplos. Nenhum inclui uma carteira com
peso relevante de obrigações diretas. A secção C3 foi acrescentada
a partir do que o Excel já calcula.

## 3. Princípios de apresentação observados

- O título de cada diapositivo é uma conclusão com números,
  não um título genérico.
- Três ou quatro números-chave em destaque por secção.
- Até três observações numeradas ao lado de cada gráfico ou tabela.
- Fonte e data dos dados em rodapé.
- Uma frase de perfil que descreve a carteira sem a classificar
  como adequada ou inadequada.

Regras acrescentadas pela ferramenta:

- **Uma base por indicador, sempre identificada.** Numa das apresentações,
  o mesmo fundo aparece com variações diferentes em dois diapositivos,
  provavelmente porque a base mudou (custo médio vs. montante investido),
  sem que isso seja explicado.
- Informação em falta é apresentada como pendente, nunca como zero.
- Valores mínimos aparecem com «≥», como no ranking sem ISIN.

## 4. Catálogo

Tipos: **Fixa** aparece sempre; **Condicional** é sugerida pela composição
da carteira; **Opcional** depende de dados externos ou da escolha do colega.

Os limiares abaixo foram aceites em 2026-12-04. O limiar só decide se a
secção é **sugerida**: o colega pode sempre acrescentá-la ou retirá-la.

| Código | Secção | Tipo | Quando é sugerida | Campos principais | Fonte | Estado no Excel |
|---|---|---|---|---|---|---|
| F1 | Capa | Fixa | Sempre | Cliente, data, tipo de reunião | Instruções (célula a confirmar) | Existe |
| F2 | Enquadramento de mercado | Fixa | Sempre | Visão da equipa e data dessa visão | Texto da equipa, fora do Excel | Fora do Excel |
| F3 | Visão geral | Fixa | Sempre | Tabela de posições (nome, classe, moeda, valor EUR, peso, variação); valor total, número de posições, liquidez, maior posição | Posições da carteira A:P; Indicadores G6, G7, G9, G10, O7 | Existe e validado (TC01–TC12) |
| F4 | Exposição por classe | Fixa | Sempre | Classes em look-through, detalhe por posição ou fundo, frase de perfil | Relatorio (composição por classe); Exposição Fundos e ETF | Existe; frase de perfil por definir |
| C1 | Componente acionista | Condicional | Ações ≥ 20% da carteira | Peso por posição ou fundo, região, moeda, setor, variação | Indicadores E30:P38; Posições da carteira | Existe em parte; faltam dimensão (small/large caps) e temas |
| C2 | Obrigações e liquidez via fundos | Condicional | Monetário e obrigações via fundos ≥ 40% (≥ 15% numa simulação); YTM e duration médias só dos fundos de obrigações, monetário à parte | Peso por prazo (monetário, curto, médio, longo), variação | Exposição Fundos e ETF; Liquidez | Falta classificar fundos obrigacionistas por prazo |
| C3 | Obrigações diretas | Condicional | Existem obrigações diretas | Cupão, maturidade, YTM, duration, rating; próximos cupões e reembolsos | Base Obrigações; Fluxos Obrigações; Relatorio A32:H35 | Existe; validação parcial (ver ROADMAP) |
| C4 | Concentração | Condicional | Maior posição ≥ 20% ou Top 3 ≥ 50% | Maior posição, Top 3, Top 5, maior emitente, principal gestora | Indicadores J6:O14 | Existe e validado, incluindo «≥» |
| C5 | Produto agrupado (ex.: Fund Mix) | Condicional | Posições marcadas como parte de um produto | Montante investido vs. valor atual, por produto e por fundo | Listagem de operações | Falta campo de agrupamento e montante investido |
| O1 | Performance | Opcional | Extrato de rentabilidade disponível | Rentabilidade no ano, último ano, acumulada e anualizada; método (ex.: MWR); período; evolução; por classe e por ativo | Extrato de rentabilidade em PDF, fornecido por um colega com acesso | Fora do Excel; PDF lido na página (DOCS/FORMATO_PDF_PERFORMANCE.md); falta teste no banco |
| O3 | Composição por ativo | Opcional | Tabela por ativo do PDF de performance disponível | Por ativo e por grupo: moeda, valor inicial e atual, valias potenciais cambiais e de preço, juros e dividendos recebidos; total | PDF de performance (pág. 3), lido na página | Feito em 2026-12-10, Python e página iguais |
| O2 | Stress | Opcional | Escolha do colega, nível Detalhado | Impacto por grupo e total, choques usados | Indicadores A16:G27 | Existe; cenário hipotético com choques editáveis (também na app) |
| D1 | Diagnóstico e ajustes | Fixa | Sempre | Diagnóstico com números da carteira; mercado (F2); perfil a definir na reunião; ajustes a considerar | Diagnóstico a partir do Excel; ajustes escritos pelo colega | Diagnóstico por definir; ajustes manuais |
| F5 | Próximos passos | Fixa | Sempre | Texto editável | Modelo da equipa | Fora do Excel |
| F6 | Disclaimer | Fixa | Sempre | Texto legal da casa | Modelo da equipa | Fora do Excel |
| I1 | Pendências e limitações | Interna | Sempre que existam | Pendências críticas e revisões recomendadas | Pendências | Existe; não se destina ao cliente |

## 5. Regras de cada secção

- **Variação das posições (F3, F4, C1):** sempre face ao **custo médio**,
  em EUR, como no extrato de posição. A nota de rodapé indica a base.
  Se a variação for medida noutra moeda, a nota indica-o.
- **Produto agrupado (C5):** **montante investido vs. valor atual**,
  porque é a pergunta natural do cliente sobre um produto que subscreveu.
  A nota indica que não inclui rendimentos distribuídos, se for o caso.
- **Performance (O1):** os números do extrato, com o método indicado
  (ex.: MWR). Nunca se mistura com a variação face ao custo médio.
- **C3:** só usa datas contratuais e dados de obrigações com fonte e data.
  Sem dados suficientes, a secção mostra o que está pendente.
- **O1:** obrigatório indicar o método de cálculo, o período e a fonte.
  Os números vêm do extrato e não são recalculados pela ferramenta.
  Sem extrato, a secção não aparece.
  Com o PDF do banco, o diapositivo usa os dois gráficos do próprio relatório (evolução
  histórica e rentabilidade acumulada, com o período) e a nota indica a origem e a data de posição.
  Só aparecem as medidas que o PDF tem (depende do período escolhido ao tirá-lo).
- **Ativos fora da análise:** o que está no PDF de performance e não no extrato de posições
  (ex.: Unit Linked) é indicado no sumário («Âmbito desta análise»), na nota da visão geral,
  com «†» na O3, como tema para a reunião e na nota da performance.
- **Performance com gráficos do banco:** dois diapositivos (indicadores, acumulada e classes;
  depois a evolução histórica em largura total).
- **Exposição cambial no sumário e nos temas:** só a partir de 10% da carteira.
- **O3:** reproduz a tabela do banco até à coluna Juros/Dividendos (pedido do responsável,
  2026-12-10) e, desde 2026-12-11, também o **Somatório (A)+(B)+(C)** do extrato (lido, não
  recalculado; a página avisa se não for igual a (A)+(B)+(C)). A coluna Juros corridos (C) só aparece
  se tiver valores. Com 7 ou 8 colunas de valores, as colunas estreitam (1,15 / 1,05 pol.). Vazio aparece como «—», nunca como 0. GBX aparece como GBP. A coluna Valor
  inicial (moeda) só aparece se tiver valores. Até 14 linhas por diapositivo; um grupo não
  fica sozinho no fim. A nota diz que as valias potenciais não estão realizadas, não incluem
  juros corridos e não se misturam com a rentabilidade MWR.
- **D1:** a ferramenta apresenta o diagnóstico com base nos números e
  **sugere temas de ajuste** em texto editável. O colega edita, apaga ou
  acrescenta. A ferramenta não propõe transações nem afirma adequação
  ao perfil.
- **Perfil MiFID (F4, D1):** só é mencionado quando o perfil do cliente
  é fornecido. Sem essa informação, o relatório deixa um campo editável
  para o colega preencher. A ferramenta não infere o perfil nem afirma
  adequação ao cliente.
- **I1:** se houver pendências críticas, o relatório indica-o e os
  indicadores afetados aparecem como indisponíveis ou mínimos.
- **Exposição cambial (sumário, F4, C1):** o texto diz de onde vem a
  exposição a cada moeda: títulos cotados nessa moeda, fundos e ETF com
  moeda-base estrangeira sem cobertura, ou contas de liquidez nessa moeda.
  As ações diretas em moeda estrangeira contam na componente acionista.
  Ao cliente, cotações em pence (GBX) aparecem como libra (GBP).
- **Maior emitente direto (C4):** só aparece quando é diferente da maior
  posição. Só se chama «exposição de crédito» quando esse emitente tem
  obrigações na carteira. Em C3 mostra-se o maior emitente de obrigações.
- **YTM e duration dos fundos (C2, 2026-12-11):** vêm da factsheet de cada fundo (Base Fundos ETF O, P,
  com fonte e data em L e W), preenchida pela IA a partir do prompt. O ponto «Risco e prazo» mostra as
  médias ponderadas pelo valor, só com os fundos que têm ficha (diz «n de m fundos» quando faltam); a
  nota indica a ficha mais antiga. Sem fichas, mantém «por confirmar». Nunca 0 por falta.
- **Simulação (2026-12-11, regras prudentes; compliance ainda não consultado):** quando
  `derivados.simulacao.ativa`, a capa diz «Simulação de carteira · Simulação ilustrativa · Perfil …»,
  cada diapositivo de conteúdo tem a etiqueta «Simulação ilustrativa», e saem a variação face ao
  custo médio, os ganhos latentes, a performance (O1), a composição por ativo (O3) e os produtos
  agrupados (C5). O perfil aparece como **indicativo** (sumário, exposição, temas). Na C1 o gráfico
  de valorização dá lugar à distribuição por região. A fonte passa a «simulação na página». Os
  próximos passos e as notas metodológicas têm texto próprio. Teste: `test_relatorio_em_modo_simulacao`
  e `comparar_pptx.py` (SIMULACAO_ficticia_libreoffice.xlsx).
- **Liquidez a zero (F3):** contas com saldo zero confirmado não aparecem
  na tabela nem na contagem; a nota de rodapé indica que foram omitidas.

## 6. Níveis de detalhe

- **Essencial:** F1–F4, as condicionais sugeridas, D1, F5 e F6.
- **Detalhado:** acrescenta tabelas completas, O2 e as notas metodológicas.

O colega pode retirar ou acrescentar secções em qualquer nível.

## 7. Decisões

| # | Tema | Decisão | Data |
|---|---|---|---|
| 1 | Formato de saída | PowerPoint | 2026-12-04 |
| 2 | Limiares das secções condicionais | Os da secção 4; o colega pode sempre selecionar outras secções | 2026-12-04 |
| 3 | Extrato de performance | Exportado em PDF por um colega com acesso | 2026-12-04 |
| 4 | Base da variação | Custo médio nas posições; investido vs. atual nos produtos; método do extrato na performance | 2026-12-04 |
| 5 | Perfil do cliente | Perfil MiFID, só quando fornecido; caso contrário, campo editável | 2026-12-04 |
| 6 | Ajustes | A ferramenta sugere, o colega edita | 2026-12-04 |

Pendentes:

- Obter a definição oficial dos perfis MiFID do BiG, para referência
  quando o perfil do cliente for fornecido.
- Extrato de performance: formato confirmado em 2026-12-09 e reproduzido num PDF fictício
  (TESTES/FIXTURES/PERFORMANCE_ficticio.pdf).

## 8. Protótipo em PowerPoint

Em 2026-12-04 foi feito um protótipo de 16 diapositivos com uma carteira
fictícia calculada no modelo RevRankingISIN, no formato visual do BiG.
Inclui sumário executivo, um só índice, notas metodológicas e notas do
orador com as pendências internas. O ficheiro e as imagens da marca não
estão no repositório.

Em 2026-12-07 o protótipo passou a ser gerado automaticamente pelo
[gerador](../RELATORIO/gerar_pptx.py), incluindo os modelos C2 (obrigações
e liquidez via fundos) e C5 (produto agrupado), testados com uma carteira
fictícia defensiva. A secção C5 depende de dados externos (`produtos`).

## 9. Lacunas no Excel identificadas

- Performance (fora do Excel; depende do extrato).
- Agrupamento por produto e montante investido.
- Temas e dimensão das empresas nos fundos de ações.
- Prazo dos fundos obrigacionistas.
- Frase de perfil automática.
