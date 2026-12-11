# Contrato de dados do relatório

Versão 1.1, de 2026-12-07 (1.1 acrescenta YTM média e duration dos fundos, produtos e próximos passos). Compatível com o Excel v11.3, revisão RevRankingISIN.

## 1. Para que serve

O contrato define, com nomes fixos, todos os dados que o relatório de
reunião pode usar. Separa três peças:

1. **Cálculo:** o modelo Excel hoje; Python mais tarde.
2. **Dados:** um ficheiro JSON por carteira, com os campos deste contrato.
3. **Apresentação:** o gerador do PowerPoint ou PDF, que só lê o JSON.

Mudar o aspeto do relatório só mexe na peça 3. Trocar o Excel por Python
só mexe na peça 1. O contrato muda apenas quando faltar um dado.

A definição completa, lida pelos programas, está em
[RELATORIO/contrato_dados_v1.json](../RELATORIO/contrato_dados_v1.json).
Este documento explica-a.

## 2. Tipos e estados

| Tipo | Significado |
|---|---|
| eur | Número em EUR |
| fracao | Número entre 0 e 1 (0,29 = 29%) |
| inteiro | Número inteiro |
| texto | Texto |
| data | Data AAAA-MM-DD |
| booleano | Verdadeiro ou falso |

Cada valor sai acompanhado de um estado:

| Estado | Quando | Apresentação |
|---|---|---|
| ok | O modelo devolveu um valor | Normal |
| minimo | Ranking com posições sem ISIN | «≥» antes do valor |
| indisponivel | O modelo mostra «n.d.» ou suspendeu o cálculo | «n.d.» com nota |
| pendente | Célula vazia onde se esperava valor | «Por confirmar», **nunca zero** |

## 3. Blocos de dados

| Bloco | Conteúdo | Origem no Excel |
|---|---|---|
| meta | Referência (código de cliente), data, moeda, versão | Instruções D5, J5, D6, J7 |
| resumo | Valor total, n.º de posições, P/L estimado, liquidez, ativos por validar | Indicadores G6:G12 |
| concentracao | Maior posição, Top 3, Top 5, maior emitente, principal gestora, controlos do ranking sem ISIN | Indicadores J6:O14; Distribuições técnicas JS23:JS25 |
| risco | Suspensão das métricas de risco | Distribuições técnicas JS7 |
| composicao | Por instrumento, classe, setor, região e moeda de cotação | Relatorio A11:K18; Indicadores E31:P37 |
| stress | Grupos, choques editáveis, impacto e ano do cenário | Indicadores A18:G27; Instruções E90 |
| reconciliacao | Diferenças e estado de títulos, liquidez e carteira | Pendências C7:F9 |
| posicoes | Uma linha por posição tratada | Posições da carteira, linha 8 em diante |
| obrigacoes | Cupão, maturidade, preço, YTM, duration, rating, fonte e nominal | Base Obrigações (só ISIN da carteira) |
| fundos | Categoria, gestora, moeda-base, cobertura, TER, look-through, YTM média, duration e tipo, data da fonte | Base Fundos ETF (só ISIN da carteira) |
| pendencias | Resumo e lista. **Uso interno** | Pendências A3 e linha 11 em diante |

## 4. Derivados

Valores calculados pelo extrator a partir de dados do contrato, com a
regra escrita e testável:

- **Exposição cambial não coberta:** posições cotadas em moeda diferente
  de EUR, mais fundos e ETF com moeda-base diferente de EUR e sem cobertura.
  Cobertura parcial: depende dos fundos documentados.
- **Prazo residual das obrigações:** (maturidade − data de referência) / 365,25.
- **Custo estimado:** valor dos títulos − P/L estimado.
- **Secções sugeridas:** limiares de [RELATORIO_SECOES.md](RELATORIO_SECOES.md).
- **Simulação:** `{ativa, perfil}` a partir de `meta.referencia` (Instruções!D5). Ativa quando D5 tem a
  parte «simulação ilustrativa» (separada por «·»); `perfil` vem da parte «perfil <Nome>», se existir.
  A página escreve D5 assim ao criar a simulação. Ver [SIMULACAO.md](SIMULACAO.md).

## 5. Entradas externas

Não vêm do Excel. Ficam vazias até serem fornecidas:

- Perfil MiFID do cliente (campo editável se não for fornecido).
- Performance do extrato em PDF (método MWR).
- Enquadramento de mercado da equipa.
- Temas para a reunião, sugeridos e editados pelo gestor.
- Produtos agrupados (nome, montante investido e ISIN), que ativam a secção C5.
- Próximos passos, se diferentes do texto-padrão.

## 6. Regras

- A referência é sempre o código de cliente, nunca o nome.
- Os nomes das chaves não mudam numa versão. Acrescentar um campo
  mantém a versão 1.x; mudar ou retirar um campo cria a versão 2.
- Uma alteração ao modelo Excel que mude células obriga a rever as origens.

## 7. Verificação

Em 2026-12-07 todas as origens foram lidas numa carteira fictícia mista
calculada no modelo: os 38 campos tinham valor e as tabelas e listas
tinham o conteúdo esperado.

O extrator ([RELATORIO/extrair.py](../RELATORIO/extrair.py)) foi testado em
2026-12-07 com 7 testes: TC01 e TC12A gravados no Excel e a carteira mista.
Os testes confirmam o ranking exato e mínimo, o stress indisponível, a
composição indisponível sem conversão em zero, os derivados e a recusa de
um ficheiro não recalculado.
