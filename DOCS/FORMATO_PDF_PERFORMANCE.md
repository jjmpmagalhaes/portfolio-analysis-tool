# Formato do PDF de performance

Descreve o relatório de performance que a plataforma do banco produz por cliente e o que a página lê dele.
Observado em dois PDF reais (estrutura apenas; números e identificação nunca copiados) em 2026-12-09.
O PDF fictício `TESTES/FIXTURES/PERFORMANCE_ficticio.pdf` reproduz este formato.

## Estrutura (12 páginas, A4 horizontal)

| Pág. | Conteúdo | Usado? |
|---|---|---|
| 1 | Capa: nome do cliente, número da conta, data de emissão, **DATA DE POSIÇÃO** (dd-mm-aaaa), moeda, **TIPO DE RENTABILIDADE** (ex.: «MWR (XIRR)») | Só data de posição e tipo de rentabilidade. **Nome e conta nunca são lidos.** |
| 2 | Composição do património e alocação por classe (imagem) | Não |
| 3 | Composição por ativo | Não |
| 4 | Montantes por período | Não |
| 5 | «EVOLUÇÃO HISTÓRICA DA CARTEIRA»: gráfico (imagem, cerca de 3035×974) | Sim, a imagem |
| 6 | «RENTABILIDADE ACUMULADA NO PERÍODO DE … A …»: gráfico (imagem, cerca de 2917×974) | Sim, a imagem |
| 7 | «RENTABILIDADE DA CARTEIRA POR CLASSE DE ATIVO E PERÍODO (%)»: linhas Liquidez, Obrigações, Ações, Outros, Total; colunas YTD, Último ano, Completo* (anualizado) | Sim, as linhas das classes |
| 8 | «RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (%)»: linha **TOTAL** com YTD, Último ano, Anualizado e Total; rodapé «* Período completo desde dd-mm-aaaa a dd-mm-aaaa» | Sim, a linha TOTAL e o período |
| 9–12 | Montantes por ativo, movimentos (com números de conta), notas | Não |

Nota: a página 2 contém «ALOCAÇÃO POR CLASSE DE ATIVO». As tabelas procuram-se pelo título completo
«RENTABILIDADE DA CARTEIRA POR …», para não confundir as páginas.

## Regras de leitura (`APP/src/performance.js`)

- Lê o PDF no browser com o pdf.js 3.11.174 (incluído na página, sem internet, `isEvalSupported:false`).
- As colunas são identificadas pela posição dos títulos («Desde o início», «Último ano», «Completo*»);
  cada número vai para a coluna mais próxima. Células vazias ficam vazias, não zero.
- **Fonte das quatro medidas: a linha TOTAL da tabela por ativo** (pág. 8).
- Classes: só entram no gráfico as que têm os três valores.
- Gráficos: a maior imagem das páginas 5 e 6, copiada tal como está no PDF (PNG).

## Coerência verificada

- Nos dois PDF reais, a coluna «Anualizado» do **Total da tabela por classe** mostra o valor
  **Total (acumulado)** da tabela por ativo. A página usa a tabela por ativo e mostra um aviso.
  Pergunta em aberto ao utilizador: qual das duas tabelas está certa no extrato.
  `PERFORMANCE_ficticio_divergente.pdf` reproduz este caso.
- Se a data de posição do PDF for diferente da data de referência do Excel, a página avisa.
- Um PDF que não seja relatório de performance é recusado com mensagem clara.

## Verificação feita (2026-12-10)

- `APP/tests/test_performance.py`: PDF fictício normal e divergente, PDF que não é de performance, e o ecrã
  (abrir Excel → juntar PDF → secção Performance escolhida → retirar).
- Dois PDF reais lidos localmente, sem guardar nem mostrar valores: as quatro medidas e as quatro classes
  coincidem com uma leitura independente (pdftotext); os dois gráficos encontrados; o aviso do Total aparece.
- `APP/tests/comparar_pptx.py`: caso «DEMO mista + PDF de performance fictício», com a leitura feita
  na página e usada pelos dois geradores — PowerPoints iguais.

## Limitações

- Testado em dois PDF reais do mesmo banco e no mesmo formato. Outro formato (outro banco, mudança de layout)
  pode não ser lido: a página recusa ou avisa, não inventa.
- Os gráficos são imagens do banco: não se adaptam às cores da marca do relatório.
