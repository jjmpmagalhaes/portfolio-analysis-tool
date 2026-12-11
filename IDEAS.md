# Ideias para avaliar

Este ficheiro reúne possibilidades de evolução.
Antes de aprovar uma ideia, confirmar o que já existe no Excel,
a sua utilidade e os dados necessários.

## 1. Recolha assistida de factsheets

Localizar documentos oficiais através do ISIN e organizar
fontes e datas. Os dados extraídos passam por revisão
antes de serem utilizados.

## 2. Sobreposições entre fundos

Identificar emitentes ou posições subjacentes presentes
em vários fundos e estimar a exposição agregada.
Mostrar a cobertura dos dados usados na análise.

## 3. Comparação entre datas

Comparar duas fotografias da carteira para perceber
alterações nos pesos, na alocação e na concentração.
Distinguir movimentos de mercado e fluxos quando existirem
dados suficientes.

Guardar por cliente cada PDF emitido e os dados validados usados para
o gerar, com a data de referência. Isso permite comparar carteiras
mesmo quando o relatório original já não está aberto.

## 4. Automatização do relatório executivo

Gerar um relatório de várias páginas a partir dos dados
validados, aproveitando o relatório A4 já existente.

Experimentar dois modelos de PDF, **Resumo A4** e **Relatório de
reunião**. Permitir escolher secções opcionais, como a agenda de
cupões, a exposição dos fundos ou o stress. Os valores e os avisos
aplicáveis devem acompanhar os dados validados.

### Personalização na web app

No relatório de reunião, avaliar uma base comum de duas páginas:
resumo da carteira e inventário reconciliado. A app sugere secções
de detalhe com base na composição e nos dados disponíveis. Por
exemplo, propõe o calendário de cupões e reembolsos para obrigações
diretas ou a exposição subjacente para fundos e ETF.

O colega escolhe na pré-visualização as secções, a ordem e o nível
de detalhe para cada reunião, tendo em conta a familiaridade do
cliente com os instrumentos e as métricas:

- **Essencial** — gráficos simples, montantes, datas e explicações
  curtas. Nas obrigações, por exemplo, apresenta os recebimentos
  previstos por data e emitente.
- **Detalhado** — usa os mesmos dados e pode incluir métricas como
  yield até à maturidade, duration e rating, quando disponíveis.

A apresentação distingue secções não aplicáveis de dados em falta,
como cupões por apurar por falta de termos da emissão. As limitações
acompanham os valores apresentados em ambos os modos. O PDF serve de
apoio visual e o colega conduz a reunião pela ordem que escolher.

Para avaliar a ideia, gerar os dois níveis de detalhe para a mesma
carteira e experimentar uma carteira dominada por obrigações diretas,
uma de fundos e uma mista.

## 5. Simulação de alterações à carteira

Comparar a carteira atual com uma composição hipotética:
pesos, concentração, alocação e impacto no cenário de stress.

Permitir experimentar uma realocação de capital e comparar, lado a
lado, a liquidez e as exposições antes e depois. Aplicar o mesmo
cenário de stress às duas carteiras para tornar a comparação legível.
Guardar a simulação como cenário hipotético.

## 6. Web app para consultar a carteira e gerar o PDF

Mostrar numa página o valor da carteira, a liquidez, a alocação,
a concentração, os próximos recebimentos e os avisos relevantes.
Permitir abrir o detalhe de cada bloco, pré-visualizar o relatório
e descarregar o PDF. O Excel validado é a fonte dos dados e dos
cálculos na primeira versão.

## 7. Briefing pré-reunião

Ao abrir uma carteira, mostrar até três factos verificáveis para
preparar a reunião. Podem incluir uma alteração de peso desde a
última análise, cupões previstos nos próximos 30 dias ou uma
exposição ainda por classificar. Indicar a data e a origem de cada facto.

## 8. Hipóteses de rentabilização

Medir o tempo poupado na preparação de cada relatório e verificar
se a equipa volta a usar a ferramenta. Se houver uso recorrente,
avaliar uma licença por equipa como hipótese de longo prazo.

## Sequência a avaliar

O feedback da equipa sobre o relatório atual ajuda a escolher os
blocos da primeira versão. A sequência proposta é validar o relatório
gerado a partir do Excel, experimentar a web app com pré-visualização
e PDF, acrescentar histórico e comparação e, por fim, testar o simulador.

## Como escolher uma ideia

Para passar uma ideia para o ROADMAP.md, definir:

- Que problema resolve.
- Que benefício traz ao utilizador.
- Que dados e fontes exige.
- Como vamos verificar se funciona.

## 9. Unit Linked, PPR e plataformas dentro da análise (look-through)

Estes produtos aparecem no PDF de performance mas não no extrato de posições e não têm ISIN,
por isso hoje ficam fora dos cálculos do modelo (a página e o relatório assinalam-nos).
Com a ficha do produto (ex.: «BiG Alocação»: fundos ou classes e pesos), entrariam como
produto agrupado (secção C5, que já existe) ou com a composição repartida pelas classes.
Precisa de: ficha do produto com data e fonte; decidir como o modelo trata uma linha sem ISIN
mas com composição conhecida (hoje dá pendência crítica). Pedido de 2026-12-10.

## 10. Regiões «Japão» e «China» no Excel (divergência do v11.3)

A lista de validação da Base ativos (coluna Região) aceita «Japão» e «China», mas a nota de validação
e a distribuição por região (Indicadores I31:I37) só conhecem EUA, Europa, Reino Unido, Emergentes,
Global e Outros. Um instrumento com Japão ou China fica «Região por confirmar» e entra em «Por
classificar». Hoje: usar Emergentes (China) e Outros (Japão). Opção futura (v11.4, com revalidação):
acrescentar Japão e China à distribuição ou retirá-los da lista de validação.


## Para a v11.4 do Excel (visto no teste de 2026-12-11)

- Indicadores, «Peso por tipo de taxa»: numa carteira sem obrigações diretas mostra «Fixa 0» e «Variável PENDENTE»; deveria mostrar «Não aplicável», como os cupões.
- Base Obrigações: as 7 linhas de exemplo do modelo ficam nos ficheiros dos clientes. Não entram nos cálculos (não estão na carteira), mas confundem quem abre a folha.
