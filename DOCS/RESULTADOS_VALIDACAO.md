# Resultados da validação do Excel

Execução em 30 de novembro de 2026. José João Magalhães abriu, recalculou e guardou as cópias no Microsoft Excel de ambiente de trabalho. Os valores observados foram conferidos nos ficheiros guardados, nas folhas de validação e nas folhas de origem relevantes. As carteiras, valores e referências de reconciliação são fictícios.

As execuções do núcleo usaram a v11.3 original e a revisão RevLiquidez. A carteira mista usou RevLiquidez e as repetições de apresentação usaram RevApresentacao. Cada registo identifica o ficheiro usado.

| Teste | Versão | Resultado observado | Verificações |
|---|---|---|---:|
| TC01 | v11.3 | Carteira de 100 000 €, liquidez de 10% e diferença de reconciliação de 0 €. Os lotes do mesmo ISIN foram preservados na importação e agregados no ranking. | 37/37 |
| TC02 | v11.3 | Transferir o lote de 6 000 € alterou a maior posição para 31 000 € (31%). O total e o Top 3 e Top 5 mantiveram-se. | 40/40 |
| TC03 | v11.3 | Reordenar as linhas preservou os totais, os pesos, as correspondências e a vista de posições ordenada por peso. | 45/45 |
| TC04 | RevLiquidez | Saldo confirmado de 0 € aceite sem câmbio. Carteira reconciliada por 90 000 €. Top 3 de 77,78% e Top 5 de 100%. | 40/40 |
| TC05 | v11.3 | Uma valorização em falta deixou 92 000 € apurados como valor parcial. Ranking, peso da liquidez e stress global indisponíveis. | 25/25 |
| TC06 | RevLiquidez | Indicadores e Pendências apresentam «Por confirmar» para liquidez desconhecida. O relatório mostra 90 000 € como total parcial e omite o saldo. | 25/25 |
| TC07 A–C | RevLiquidez | Diferenças de 0,04 € e 0,05 € reconciliadas dentro da tolerância. Aos 0,06 €, o aviso de divergência suspende o ranking e o stress global. | 60/60 |
| TC08 | RevLiquidez | Carteira de 0 € reconciliada e pesos indisponíveis, sem erros de divisão. | 19/19 |
| TC09 | RevLiquidez | Variação de −20% num título de 8 000 € gerou perda estimada de 2 000 €. O peso manteve-se em 8% e o controlo de posições negativas ficou inativo. | 18/18 |
| TC10 | RevLiquidez | A posição de −8 000 € foi detetada. O relatório apresentou 84 000 € como valor líquido e avisou que a carteira estava fora do âmbito. Ranking, peso da liquidez e stress global indisponíveis. | 19/19 |
| TC11 | RevLiquidez | O ativo por identificar conservou 8 000 € e peso de 8%. Ficou sem ISIN e sem emitente atribuídos, com classe económica «Não classificado». | 15/15 |

## Entradas da carteira-base

Os valores, quantidades e custos utilizados são fictícios. Os instrumentos
reutilizam identificadores já presentes na base do modelo.
A variação percentual inicial de cada lote é 0%.

| Lote | Instrumento | ISIN | Moeda | Quantidade | Custo médio fictício | Valor EUR |
|---|---|---|---|---:|---:|---:|
| A1 | EDP | PTEDP0AM0009 | EUR | 240 | 100 | 24 000 |
| A2 | EDP | PTEDP0AM0009 | EUR | 60 | 100 | 6 000 |
| B | Sonae | PTSON0AM0001 | EUR | 250 | 100 | 25 000 |
| C | Mota-Engil | PTMEN0AE0005 | EUR | 150 | 100 | 15 000 |
| D | Microsoft | US5949181045 | USD | 120 | 125 | 12 000 |
| E | Alphabet | US02079K3059 | USD | 80 | 125 | 8 000 |

O saldo inicial é 10 000 EUR e a data de referência é 2026-11-30.
O TC10 usa referências ajustadas de 74 000 EUR em títulos e
84 000 EUR de carteira para isolar a deteção de valor negativo.

## Evidência estruturada

As entradas exatas, os resultados esperados e observados e os hashes
dos ficheiros estão em
[EVIDENCIA_NUCLEO_2026-11-30.json](../TESTES/EVIDENCIA_NUCLEO_2026-11-30.json).
A folha de validação de cada ficheiro permite refazer as comparações.

As execuções TC01–TC03 e TC05 utilizaram a v11.3 original.
As execuções seguintes utilizaram a revisão indicada na tabela.
O modelo limpo com a revisão está em
[MODELOS](../MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevLiquidez.xlsx).

## Divergência corrigida

Na primeira execução do TC06, a v11.3 mostrava 0 € em Indicadores e Pendências apesar de o saldo estar por confirmar. A revisão separa a soma conhecida, usada pelos cálculos, do estado apresentado ao utilizador. O TC06 foi repetido com êxito. O TC04 confirmou que o zero explícito continuava a ser aceite. Os três cenários do TC07 confirmaram a tolerância de reconciliação após a alteração.

## Observações do núcleo

- No TC11, o cálculo interno manteve a posição sem ISIN como uma linha separada. A pendência crítica suspendeu o ranking apresentado, incluindo Top 5, e o stress global. Este foi o comportamento observado com uma posição sem correspondência na base. A regra de publicação do ranking para outros casos sem ISIN continua por definir.
- No TC05, os pesos individuais das posições valorizadas foram calculados sobre o valor parcial de 92 000 €. A soma desses pesos apareceu como 100%. A revisão RevApresentacao passou a identificar esse valor na vista de posições.
- Os avisos de revisão por ISIN repetido surgiram nos testes com dois lotes do mesmo instrumento. A duplicação de ISIN era intencional e os valores reconciliaram.

## Evidência

Os resultados estão nas folhas «Validação TCxx» dos ficheiros Excel guardados após recálculo. Os ficheiros do TC08–TC11 terminam em `_v11.3_RevLiquidez.xlsx`. O lote anterior de liquidez e reconciliação contém as execuções do TC04, TC06 e TC07 A–C na revisão.

## Carteira mista e dados incompletos

A carteira fictícia de referência tem 100 000 € em EUR. Inclui 30 000 € em
ações diretas, 25 000 € numa obrigação de taxa fixa, 20 000 € num fundo
misto, 15 000 € num ETF de ações e 10 000 € de liquidez em conta.
TM02–TM04 alteram um dado de origem de cada vez.

| Teste | Alteração e resultado verificado em RevLiquidez | Verificações |
|---|---|---:|
| TM01 | Carteira completa. Exposição económica de 57% a ações, 31% a obrigações e 12% a liquidez. Três pagamentos obrigacionistas de 26 000 € no total e stress de −13 690,30 € (−13,6903%). | 52/52 |
| TM02 | Removida da composição do fundo a parcela de 10% em liquidez. Os 2 000 € (2% da carteira) ficaram como «Não classificado». O stress global ficou indisponível devido à falta de choque aplicável à parcela. | 32/32 |
| TM03 | Retirado o choque do ETF de ações. Os impactos calculáveis mantiveram-se e o relatório assinalou a indisponibilidade do impacto global. | 25/25 |
| TM04 | Retirada a maturidade da obrigação. Mantiveram-se o valor de 25 000 € e o Current Yield de 2%. Os pagamentos, a YTM e a duration ficaram indisponíveis. | 25/25 |

Os quatro casos reconciliaram com diferença de 0 €. A seleção do
retrato de composição no TM01 excluiu os registos anteriores ao
retrato escolhido e posteriores à data da carteira.

## Revisão da apresentação

A revisão corrige a nota em **Indicadores!J15** para refletir o
ranking por ISIN, a exclusão da liquidez em conta do ranking e o uso
do total da carteira como base dos pesos. A nota em **Posições da
carteira!C2** identifica o valor parcial usado quando há valores em
falta e ainda existem pesos calculáveis.

| Repetição em RevApresentacao | Resultado guardado no Excel | Verificações da folha |
|---|---|---:|
| TC01 | Ranking agregado por ISIN, Top 1 de 30%, Top 3 de 70% e Top 5 de 90%. A vista de posições conservou a nota normal. | 37/37 |
| TC05 | A nota da vista de posições identificou 92 000 € como base dos pesos. O ranking e o stress global ficaram suspensos. | 25/25 |
| TC06 | A nota identificou 90 000 € como base dos pesos e a liquidez continuou «Por confirmar». O ranking e o stress global ficaram suspensos. | 25/25 |

Os valores dos pesos e as demais verificações das folhas mantiveram-se
iguais às execuções anteriores. Os pesos visíveis foram também
conferidos com a divisão do valor de cada posição pelo total apurado.

Modelo de referência limpo: [RevApresentacao](../MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevApresentacao.xlsx).
SHA-256: `d5c4273088fa57cf220455c47426844d2ab70bdc27d91a5cef981eeb28d143e8`.
O ficheiro limpo está preparado para recalcular ao abrir. A execução
funcional foi verificada nas três cópias de teste preenchidas.
Resultados e hashes: [evidência dos casos mistos e das repetições](../TESTES/EVIDENCIA_CARTEIRA_MISTA_2026-11-30.json).

A coerência da folha Relatorio foi verificada nos cenários acima.
A paginação do PDF e o relatório executivo alargado serão avaliados
na fase seguinte. As restantes combinações de termos obrigacionistas,
fontes, capacidade e publicação sem ISIN continuam em acompanhamento.

## Ranking com posição sem ISIN

Execução em 3 de dezembro de 2026 na revisão RevRankingISIN.
José João Magalhães abriu, recalculou e guardou as cópias preenchidas
no Microsoft Excel. Os valores foram conferidos nos ficheiros guardados.
As carteiras são fictícias e reconciliaram com diferença de 0 €.

| Teste | Alteração e resultado verificado | Verificações |
|---|---|---:|
| TC12A | Entradas do TC11, com 8 000 € sem ISIN. Maior posição ≥ 30%, Top 3 ≥ 70% e Top 5 ≥ 82%. A nota indica 8% fora do ranking. Pendência crítica ativa e stress global indisponível. | 30/30 |
| TC12B | Posição de 15 000 € sem ISIN, maior do que duas posições identificadas. Maior posição ≥ 30%, Top 3 ≥ 67% e Top 5 ≥ 75%. A nota indica 15% fora do ranking. Pendência crítica ativa e stress global indisponível. | 30/30 |

Nos dois casos, a posição sem ISIN ficou sem chave de ranking e o
relatório apresentou «pelo menos» no ponto de concentração. A formatação
«≥» está presente nos ficheiros guardados e foi confirmada visualmente
no Relatorio do TC12A.

Modelo de referência limpo: [RevRankingISIN](../MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx).
Alterações: [REVISAO_RANKING_ISIN.md](REVISAO_RANKING_ISIN.md).
Resultados e hashes: [evidência do ranking sem ISIN](../TESTES/EVIDENCIA_RANKING_ISIN_2026-12-03.json).

O TC01 foi repetido no Excel nesta revisão, com 34/34 verificações.
Os resultados coincidem com o TC01 de 2026-11-30: 30%, 70% e 90%,
stress de −11 502 € e reconciliação a 0 €. O ranking não é apresentado
como mínimo quando todas as posições têm ISIN.

## ISIN válido sem correspondência na base

Execução em 7 de dezembro de 2026 na revisão RevRankingISIN, com a cópia
aberta, recalculada e guardada no Microsoft Excel.

| Teste | Resultado verificado | Verificações |
|---|---|---:|
| TC13 | Entradas do TC11 com o ISIN fictício ZZ000TC13005. ISIN preservado, 1 pendência crítica, ranking exato (30%, 70% e 90%, sem «≥»), stress indisponível e reconciliação a 0 €. | 20/20 |

Confirma o efeito secundário da regra do ranking: uma posição com ISIN, mesmo
sem correspondência, entra no ranking como valor exato. A pendência crítica
mantém-se como aviso. Na primeira conferência, uma verificação esperava que o
ponto de concentração do relatório ficasse suspenso; a expectativa estava errada,
porque esse texto usa JS23, como documentado em REVISAO_RANKING_ISIN.md.
Resultados e hash na [evidência do ranking](../TESTES/EVIDENCIA_RANKING_ISIN_2026-12-03.json).
