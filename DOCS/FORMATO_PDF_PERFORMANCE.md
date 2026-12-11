# Formato do PDF de performance

Descreve o relatório de performance que a plataforma do banco produz por cliente e o que a página lê dele.
Observado em dois PDF reais (estrutura apenas; números e identificação nunca copiados) em 2026-12-09.
O PDF fictício `TESTES/FIXTURES/PERFORMANCE_ficticio.pdf` reproduz este formato.

## Estrutura (12 páginas, A4 horizontal)

| Pág. | Conteúdo | Usado? |
|---|---|---|
| 1 | Capa: nome do cliente, número da conta, data de emissão, **DATA DE POSIÇÃO** (dd-mm-aaaa), moeda, **TIPO DE RENTABILIDADE** (ex.: «MWR (XIRR)») | Só data de posição e tipo de rentabilidade. **Nome e conta nunca são lidos.** |
| 2 | Composição do património e alocação por classe (imagem) | Não |
| 3 | «COMPOSIÇÃO DA CARTEIRA POR ATIVO A dd-mm-aaaa»: grupos (ex.: Liquidez, Ações, ETFs, Fundos, Plano Poupança Reforma, Plataformas) com subtotal, ativos e TOTAL; colunas Ativo, Moeda, Valor Inicial (Moeda), Valor Inicial (EUR), Valor Atual (EUR), Valias Potenciais Cambiais e Preço, (B) Juros/Dividendos Recebidos, (C) Juros Corridos, Somatório, Rentabilidade % Total | Sim, até à coluna Juros/Dividendos e o Somatório; Juros corridos se tiver valores (secção O3) |
| 4 | Montantes por período | Não |
| 5 | «EVOLUÇÃO HISTÓRICA DA CARTEIRA»: gráfico (imagem, cerca de 3035×974) | Sim, a imagem |
| 6 | «RENTABILIDADE ACUMULADA NO PERÍODO DE … A …»: gráfico (imagem, cerca de 2917×974) | Sim, a imagem |
| 7 | «RENTABILIDADE DA CARTEIRA POR CLASSE DE ATIVO E PERÍODO (%)»: linhas Liquidez, Obrigações, Ações, Outros, Total; colunas YTD, Último ano, Completo* (anualizado) | Sim, as linhas das classes |
| 8 | «RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (%)»: linha **TOTAL** com YTD, Último ano, Anualizado e Total; rodapé «* Período completo desde dd-mm-aaaa a dd-mm-aaaa» | Sim, a linha TOTAL e o período |
| 9–12 | Montantes por ativo, movimentos (com números de conta), notas | Não |

Nota: a página 2 contém «ALOCAÇÃO POR CLASSE DE ATIVO». As tabelas procuram-se pelo título completo
«RENTABILIDADE DA CARTEIRA POR …», para não confundir as páginas.

## O período muda as colunas

O PDF pode ser tirado para períodos diferentes. Visto em 2026-12-10, num PDF de 01-01-2026 a 08-12-2026
(15 páginas, com «Seguros Unit Linked»): as tabelas de rentabilidade têm «Últimos 6 meses»,
«Desde o início do ano (YTD)» e «Último ano», sem «Completo*» e sem a nota «* Período completo».
A página lê as colunas que existirem: YTD, último ano, anualizado (1.º «Completo*»), acumulado
(2.º «Completo*») e outras com o rótulo do PDF (ex.: «Últimos 6 meses»). As que faltam não aparecem.
O gráfico de rentabilidade acumulada indica o período do título da página (ex.: 01/01/2026 a 08/12/2026).
`PERFORMANCE_ficticio_ytd.pdf` reproduz este caso.

## Ativos que não estão no extrato de posições

Seguros Unit Linked, PPR e plataformas aparecem na composição por ativo do PDF, mas não na tabela
de posições da plataforma (e não têm ISIN). A página compara o PDF com o Excel pelo nome (palavras
em comum: pelo menos duas, ou todas as do nome mais curto) e lista o que está só no PDF, com o valor
e o peso no total do PDF. Esses ativos ficam fora dos cálculos do modelo; o relatório di-lo na nota
da visão geral e marca-os com «†» na composição por ativo. Nos PDF reais disponíveis, todos os
fundos e ações do print foram encontrados e só o Unit Linked ficou de fora.

## Regras de leitura (`APP/src/performance.js`)

- Lê o PDF no browser com o pdf.js 3.11.174 (incluído na página, sem internet, `isEvalSupported:false`).
- As colunas são identificadas pela posição dos títulos («Desde o início», «Último ano», «Completo*»);
  cada número vai para a coluna mais próxima. Células vazias ficam vazias, não zero.
- **Fonte das medidas: a linha TOTAL da tabela por ativo.** Sem essa linha, o PDF não é usado.
- Classes: só entram no gráfico as que têm os três valores.
- Gráficos: a maior imagem das páginas 5 e 6, copiada tal como está no PDF (PNG).
- Composição por ativo (pág. 3, e páginas seguintes com o mesmo título, se a tabela continuar):
  - colunas pela posição dos títulos da linha de cabeçalho; linha com moeda = ativo, sem moeda = grupo,
    «TOTAL» = total; nome em duas linhas é juntado;
  - células em branco ficam vazias (ex.: PPR e plataformas só têm valor atual);
  - verificação: os ativos somam o subtotal de cada grupo e os grupos somam o TOTAL; se não, aviso;
  - sem linha TOTAL, a tabela não é usada.

## Coerência verificada

- Nos dois PDF reais, a coluna «Anualizado» do **Total da tabela por classe** mostra o valor
  **Total (acumulado)** da tabela por ativo. Confirmado pelo responsável em 2026-12-10: é um erro
  comum destes extratos. A página usa a tabela por ativo e, neste caso, não avisa; qualquer outra
  diferença continua a ser avisada. `PERFORMANCE_ficticio_divergente.pdf` reproduz este caso.
- O gráfico de evolução do banco pode ter picos de um dia (vistos num PDF real). Vêm do banco;
  a equipa conhece-os e não afetam a análise.
- Se a data de posição do PDF for diferente da data de referência do Excel, a página avisa.
- Um PDF que não seja relatório de performance é recusado com mensagem clara.

## Verificação feita (2026-12-10)

- `APP/tests/test_performance.py`: PDF fictício normal e divergente, PDF que não é de performance, e o ecrã
  (abrir Excel → juntar PDF → secção Performance escolhida → retirar).
- Dois PDF reais lidos localmente, sem guardar nem mostrar valores: as quatro medidas e as quatro classes
  coincidem com uma leitura independente (pdftotext); os dois gráficos encontrados; o aviso do Total aparece.
- `APP/tests/comparar_pptx.py`: caso «DEMO mista + PDF de performance fictício», com a leitura feita
  na página e usada pelos dois geradores — PowerPoints iguais.

- 2026-12-10, composição por ativo: PDF fictício normal e longo (duas páginas, células vazias),
  e os dois PDF reais lidos localmente sem mostrar valores: todas as linhas iguais a uma leitura
  independente (pdftotext), somas coerentes, sem avisos. Diapositivo O3 igual nos dois geradores.

## Limitações

- Testado em dois PDF reais do mesmo banco e no mesmo formato. Outro formato (outro banco, mudança de layout)
  pode não ser lido: a página recusa ou avisa, não inventa.
- Os gráficos são imagens do banco: não se adaptam às cores da marca do relatório.
- A continuação da tabela por ativo noutra página só foi testada com o PDF fictício (assume o mesmo
  título e cabeçalho). Se o extrato real mudar isto, a soma não confere ou falta o TOTAL, e a página avisa.
