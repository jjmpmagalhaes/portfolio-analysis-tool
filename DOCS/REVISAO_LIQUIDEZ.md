# Revisão da apresentação da liquidez

Revisão de 2026-11-30 sobre o modelo v11.3.

## Problema e resultado

No TC06 original, o saldo estava por confirmar e Indicadores e Pendências
apresentavam 0 €. A revisão apresenta «Por confirmar» nesses campos
quando a informação de liquidez está incompleta. O zero confirmado
continua a ser apresentado como 0 €.

## Referência do ficheiro

- Ficheiro em [MODELOS](../MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevLiquidez.xlsx).
- Versão interna do Excel mantida em 11.3.
- Revisão identificada pelo sufixo RevLiquidez.
- SHA-256 `77d890dd5c1736d850f7398543e4cf67854b650797da42231fe2a5fa5f2bf37e`.

O ficheiro em MODELOS é o modelo limpo preparado para recálculo ao abrir.
As verificações funcionais foram executadas nas cópias preenchidas
e guardadas no Excel. Os resultados estão em RESULTADOS_VALIDACAO.md.

## Alterações às fórmulas

| Folha e célula | Função na revisão |
|---|---|
| Distribuições técnicas!JS20 | Soma dos saldos conhecidos em EUR |
| Distribuições técnicas!JS21 | Controlo de liquidez por confirmar, incompleta, fora da capacidade ou registada na folha errada |
| Indicadores!G9 | Apresentação de «Por confirmar» ou da soma conhecida |
| Indicadores!G10 | Percentagem utiliza a soma técnica quando os controlos permitem |
| Pendências!C8 | Apresentação de «Por confirmar» quando os saldos estão incompletos |
| Pendências!E8 | Diferença indisponível enquanto a liquidez está por confirmar |
| Distribuições técnicas!AM2 | Reconciliação dos títulos utiliza a soma técnica da liquidez |
| Distribuições técnicas!AM3 | Reconciliação da liquidez utiliza a soma técnica |
| Relatorio!I6 | Apresentação utiliza a soma técnica após os controlos existentes |

Os rótulos dos novos controlos estão em Distribuições técnicas!JR20:JR21.
O ficheiro força recálculo ao abrir. A integridade do pacote foi conferida
e as alterações às fórmulas foram comparadas com a origem.

## Verificação

- TC04 repetido e aprovado com zero explícito sem dados cambiais.
- TC06 repetido e aprovado com saldo desconhecido.
- TC07 A–C aprovados nos limites de 0,04 €, 0,05 € e 0,06 €.
- TC08–TC11 executados a partir da revisão, com os resultados registados.

## Questões em acompanhamento

- A revisão posterior RevApresentacao corrigiu a nota de ranking e
  identificou a base parcial dos pesos. As repetições estão em
  [RESULTADOS_VALIDACAO.md](RESULTADOS_VALIDACAO.md).
- A apresentação do ranking sem ISIN foi resolvida em
  [REVISAO_RANKING_ISIN.md](REVISAO_RANKING_ISIN.md).
