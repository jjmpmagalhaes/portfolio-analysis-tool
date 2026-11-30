# Resultados da validação do núcleo do Excel

Execução em 30 de novembro de 2026. José João Magalhães abriu, recalculou e guardou as cópias no Microsoft Excel de ambiente de trabalho. Os valores observados foram conferidos nos ficheiros guardados, nas folhas de validação e nas folhas de origem relevantes. As carteiras, valores e referências de reconciliação são fictícios.

Foram testadas duas versões: v11.3 original e v11.3 com a revisão da apresentação da liquidez (RevLiquidez). Os resultados de cada execução ficam associados à versão utilizada.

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

## Observações a fechar

- Em Indicadores, a nota de «ranking por linha de investimento» precisa de refletir a agregação por ISIN confirmada pelos TC01 e TC02.
- No TC11, o cálculo interno manteve a posição sem ISIN como uma linha separada. A pendência crítica suspendeu o ranking apresentado, incluindo Top 5, e o stress global. Este foi o comportamento observado com uma posição sem correspondência na base. A regra de publicação do ranking para outros casos sem ISIN continua por definir.
- No TC05, os pesos individuais das posições valorizadas foram calculados sobre o valor parcial de 92 000 €. A soma desses pesos apareceu como 100%. Convém identificar explicitamente esse denominador na vista de posições.
- Os avisos de revisão por ISIN repetido surgiram nos testes com dois lotes do mesmo instrumento. A duplicação de ISIN era intencional e os valores reconciliaram.

## Evidência

Os resultados estão nas folhas «Validação TCxx» dos ficheiros Excel guardados após recálculo. Os ficheiros do TC08–TC11 terminam em `_v11.3_RevLiquidez.xlsx`. O lote anterior de liquidez e reconciliação contém as execuções do TC04, TC06 e TC07 A–C na revisão.

Esta validação cobre os cenários do núcleo indicados na tabela. A validação integrada de obrigações, fundos, ETF, exposições e relatório executivo segue numa carteira mista fictícia.
