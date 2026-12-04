# Catálogo de secções do relatório de reunião

Proposta de 2026-12-04. Estado: **por rever com a equipa**.
Nada deste documento está implementado ou validado como relatório.

## 1. Objetivo

Definir as secções que o relatório de reunião pode ter, quando cada uma
aparece, que campos mostra e de onde vêm os dados. O catálogo serve para
qualquer formato de saída (PowerPoint, PDF ou outro), que ainda está
por decidir com a equipa.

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

Os limiares das secções condicionais ficam **a definir com a equipa**.

| Código | Secção | Tipo | Quando é sugerida | Campos principais | Fonte | Estado no Excel |
|---|---|---|---|---|---|---|
| F1 | Capa | Fixa | Sempre | Cliente, data, tipo de reunião | Instruções (célula a confirmar) | Existe |
| F2 | Enquadramento de mercado | Fixa | Sempre | Visão da equipa e data dessa visão | Texto da equipa, fora do Excel | Fora do Excel |
| F3 | Visão geral | Fixa | Sempre | Tabela de posições (nome, classe, moeda, valor EUR, peso, variação); valor total, número de posições, liquidez, maior posição | Posições da carteira A:P; Indicadores G6, G7, G9, G10, O7 | Existe e validado (TC01–TC12) |
| F4 | Exposição por classe | Fixa | Sempre | Classes em look-through, detalhe por posição ou fundo, frase de perfil | Relatorio (composição por classe); Exposição Fundos e ETF | Existe; frase de perfil por definir |
| C1 | Componente acionista | Condicional | Ações acima de X% | Peso por posição ou fundo, região, moeda, setor, variação | Indicadores E30:P38; Posições da carteira | Existe em parte; faltam dimensão (small/large caps) e temas |
| C2 | Obrigações e liquidez via fundos | Condicional | Monetário e obrigações acima de X% | Peso por prazo (monetário, curto, médio, longo), variação | Exposição Fundos e ETF; Liquidez | Falta classificar fundos obrigacionistas por prazo |
| C3 | Obrigações diretas | Condicional | Existem obrigações diretas | Cupão, maturidade, YTM, duration, rating; próximos cupões e reembolsos | Base Obrigações; Fluxos Obrigações; Relatorio A32:H35 | Existe; validação parcial (ver ROADMAP) |
| C4 | Concentração | Condicional | Maior posição acima de X% ou Top 3 acima de Y% | Maior posição, Top 3, Top 5, maior emitente, principal gestora | Indicadores J6:O14 | Existe e validado, incluindo «≥» |
| C5 | Produto agrupado (ex.: Fund Mix) | Condicional | Posições marcadas como parte de um produto | Montante investido vs. valor atual, por produto e por fundo | Listagem de operações | Falta campo de agrupamento e montante investido |
| O1 | Performance | Opcional | Extrato de rentabilidade disponível | Rentabilidade no ano, último ano, acumulada e anualizada; método (ex.: MWR); período; evolução; por classe e por ativo | Extrato de rentabilidade fornecido por um colega com acesso | Fora do Excel |
| O2 | Stress | Opcional | Escolha do colega, nível Detalhado | Impacto por grupo e total, choques usados | Indicadores A16:G27 | Existe; cenário hipotético |
| D1 | Diagnóstico e ajustes | Fixa | Sempre | Diagnóstico com números da carteira; mercado (F2); perfil a definir na reunião; ajustes a considerar | Diagnóstico a partir do Excel; ajustes escritos pelo colega | Diagnóstico por definir; ajustes manuais |
| F5 | Próximos passos | Fixa | Sempre | Texto editável | Modelo da equipa | Fora do Excel |
| F6 | Disclaimer | Fixa | Sempre | Texto legal da casa | Modelo da equipa | Fora do Excel |
| I1 | Pendências e limitações | Interna | Sempre que existam | Pendências críticas e revisões recomendadas | Pendências | Existe; não se destina ao cliente |

## 5. Regras de cada secção

- **F3 e F4:** a variação indica sempre a base (custo médio, salvo
  indicação em contrário) e a moeda em que é medida.
- **C3:** só usa datas contratuais e dados de obrigações com fonte e data.
  Sem dados suficientes, a secção mostra o que está pendente.
- **O1:** obrigatório indicar o método de cálculo, o período e a fonte.
  Os números vêm do extrato e não são recalculados pela ferramenta.
  Sem extrato, a secção não aparece.
- **D1:** a ferramenta apresenta o diagnóstico com base nos números.
  Os ajustes são escritos pelo colega. A ferramenta não propõe
  transações nem afirma adequação ao perfil.
- **I1:** se houver pendências críticas, o relatório indica-o e os
  indicadores afetados aparecem como indisponíveis ou mínimos.

## 6. Níveis de detalhe

- **Essencial:** F1–F4, as condicionais sugeridas, D1, F5 e F6.
- **Detalhado:** acrescenta tabelas completas, O2 e as notas metodológicas.

O colega pode retirar ou acrescentar secções em qualquer nível.

## 7. Decisões em aberto com a equipa

1. Formato de saída: PowerPoint, PDF ou outro.
2. Limiares das secções condicionais (X% e Y%).
3. Performance: em que formato o extrato pode ser exportado e por quem.
4. Base da variação por indicador (custo médio ou montante investido).
5. Regras da frase de perfil.
6. Se a secção de ajustes fica sempre em branco para o colega
   ou se a ferramenta sugere temas de discussão.

## 8. Lacunas no Excel identificadas

- Performance (fora do Excel; depende do extrato).
- Agrupamento por produto e montante investido.
- Temas e dimensão das empresas nos fundos de ações.
- Prazo dos fundos obrigacionistas.
- Frase de perfil automática.
