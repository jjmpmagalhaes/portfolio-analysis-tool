# Revisão do ranking sem ISIN

Revisão de 2026-12-03 sobre RevApresentacao.

## Problema e resultado

Até RevApresentacao, uma posição sem ISIN gerava uma pendência crítica
e o controlo `Distribuições técnicas!JS7` suspendia o ranking, o Top 3
e o Top 5, juntamente com o stress e as restantes métricas de risco.

A revisão aplica a regra decidida em [METRICAS.md](METRICAS.md):
as posições sem ISIN ficam fora do ranking, os valores publicados
passam a ser mínimos e a percentagem por identificar é indicada.
A pendência crítica e a suspensão do stress mantêm-se.

## Referência do ficheiro

- Ficheiro em [MODELOS](../MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx).
- Versão interna do Excel mantida em 11.3.
- Revisão identificada pelo sufixo RevRankingISIN.
- SHA-256 `0f226f99b774377446bbc2cfddb0a5cd15978c7dc8f2795e8d30ff1353effe05`.

O ficheiro em MODELOS é o modelo limpo preparado para recálculo ao abrir.
Foi alterado diretamente no pacote do Excel, sem regravar as restantes
partes. Os gráficos, as tabelas e a proteção das folhas mantêm-se.

## Alterações às fórmulas

| Folha e célula | Função na revisão |
|---|---|
| Distribuições técnicas!JQ36:JQ285 | Linhas sem ISIN deixam de ter chave e ficam fora do ranking |
| Distribuições técnicas!JS23 | Suspensão própria do ranking: denominador comprometido ou divergência de reconciliação |
| Distribuições técnicas!JS24 | Valor com valorização positiva e sem ISIN, fora do ranking |
| Distribuições técnicas!JS25 | Indica que o ranking é apresentado como mínimo |
| Indicadores!M7:M9 | O ranking passa a usar JS23 em vez de JS7 |
| Indicadores!J15 | A nota indica a percentagem sem ISIN quando existe |
| Indicadores!O7:O9 | Formatação condicional «≥» quando o valor é mínimo |
| Relatorio!K21, E23, K23 | Formatação condicional «≥» quando o valor é mínimo |
| Relatorio!D42 | O ponto de concentração indica «pelo menos» e a percentagem sem ISIN |

Os rótulos dos novos controlos estão em Distribuições técnicas!JR23:JR25.
O nome definido `RankingMinimo` aponta para Distribuições técnicas!JS25.

JS7 não foi alterado. O stress global, o maior emitente direto e a
principal gestora continuam suspensos quando há pendências críticas.

## Verificação

- TC12A e TC12B executados no Excel em 2026-12-03, com 30/30
  verificações cada. Ver [RESULTADOS_VALIDACAO.md](RESULTADOS_VALIDACAO.md).
- TC01 repetido no Excel, com 34/34 verificações e resultados iguais
  aos de 2026-11-30 (30%, 70% e 90%, sem «≥»).
- Pré-teste no LibreOffice antes das execuções: zero erros de fórmula.

## Questões em acompanhamento

- Resolvido: uma posição com ISIN mas sem correspondência na base entra
  no ranking como valor exato. Confirmado pelo TC13 em 2026-12-07.
