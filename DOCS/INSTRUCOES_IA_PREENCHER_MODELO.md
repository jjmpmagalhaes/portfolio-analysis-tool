# Preenchimento do modelo por IA

O modelo traz, na folha **Instruções**, célula **A40**, o prompt para uma IA autorizada pelo
banco (por exemplo, o Copilot com a conta do trabalho) preencher uma cópia do modelo a
partir dos prints, extratos ou tabelas copiadas da plataforma. Não é preciso outro prompt.

Estado: prompt revisto em 2026-12-09 (revisão **v11.3 RevPromptIA**), testado no banco; ponto 4
alargado em 2026-12-11 (factsheets dos fundos, fórmulas da Base Fundos ETF, regiões Japão e China).

## Quando a IA salta passos (visto em 2026-12-10)

Num teste, a IA preencheu a Importação e a Liquidez mas não acrescentou os ISIN às bases nem mudou
Instruções!D8. A página avisa destes dois casos. Pedido de correção à mesma IA, com o ficheiro:

> No ficheiro que devolveste falta o passo 4: os ISIN da folha Importação não estão na Base ativos.
> Para cada ISIN da Importação (coluna B), acrescenta uma linha DENTRO da tabela tblbaseativos
> (alarga a tabela e prolonga as fórmulas das colunas N, O e Q a T) e preenche A ISIN, B código
> original, C nome, D tipo, E classe, F setor, G tema, H região, I país, J moeda, K emitente, L fonte,
> M data da fonte e P subtipo, usando em D, E, H e P só valores das listas de validação. Para os
> fundos e ETF, faz o mesmo na tabela tblBaseFundosETF e prolonga as fórmulas das colunas K, M, N, X
> e Y (não escrevas valores nelas). Se a
> classificação vier do teu conhecimento, escreve em L «Classificação por IA, a confirmar» e a data
> de hoje. Em Instruções, muda D8 para «Saldos fornecidos». Não alteres mais nada e devolve o ficheiro.

## Teste do prompt de 2026-12-11 (factsheets)

No banco, com o modelo 11.31 (prompt com factsheets): a IA prolongou bem as fórmulas da Base Fundos
ETF (correção que funcionou), mas **não preencheu nenhum dado das factsheets** (G, H, I, O, P, Q, W) e
deixou Instruções!D5 vazia. No teste anterior, em conversa, o mesmo Copilot encontrou a factsheet com
link. Hipótese: a IA que edita o Excel não pesquisa na internet; e o pedido está no meio de um ponto 4
muito longo. Correção manual feita pelo Claude no ficheiro (fontes públicas, só o que tinha data).
Próximo passo proposto: um segundo prompt curto, para a conversa com pesquisa, que devolve uma tabela
(ISIN, YTM, duration, tipo, moeda-base, cobertura, acumulação, data, URL) para colar na Base Fundos ETF.

## Prompt das factsheets (conversa com pesquisa na internet)

A IA que edita o Excel pode não pesquisar na internet (visto em 2026-12-11). As métricas dos fundos
pedem-se à parte, numa conversa do Copilot com pesquisa, colando a lista de ISIN e nomes dos fundos:

```text
Para cada fundo da lista abaixo, abre a factsheet mensal mais recente no site da gestora (usa a classe do ISIN indicado) e devolve só uma tabela, uma linha por ISIN, com estas colunas por esta ordem: ISIN | Moeda-base do fundo | Cobertura cambial da classe (Coberta para EUR, Não coberta ou Não aplicável) | Acumulação ou Distribuição | YTM média em % (ou yield to worst, dizendo qual) | Duration em anos | Tipo de duration (Efetiva ou Modificada) | Rating médio | Data da factsheet (dd/mm/aaaa) | Link da factsheet. Nos fundos de ações deixa YTM, duration e rating vazios. Se não encontrares a factsheet ou um valor, deixa a célula vazia e escreve «não encontrado» no link: nunca uses valores de memória nem de outra classe para moeda e cobertura. No fim, diz em que fundos tiveste dúvidas.

Fundos:
<ISIN — nome, um por linha>
```

Feito na página (2026-12-11): depois de largar o Excel, o bloco «Dados das factsheets dos fundos»
gera este pedido com a lista dos fundos em falta, lê a tabela colada e escreve-a na Base Fundos ETF
(G, H, I, O em fração, P, Q, R, W e L com link e data), atualizando logo o relatório. Ver APP/src/fichas.js.

## Como usar

1. Fazer uma cópia do modelo limpo `Modelo_Diagnostico_Carteira_v11.3_RevPromptIA.xlsx`.
2. Na IA autorizada, anexar a cópia e os prints ou extratos. Uma tabela copiada da
   plataforma cola-se **só como texto (Ctrl+Shift+V)**: a cópia normal traz, escondidas,
   ligações com o número do cliente.
3. Copiar o conteúdo da célula A40 da folha Instruções e colar na IA, juntando o código de
   cliente e, se houver, a liquidez. Nunca o nome do cliente.
4. Abrir o Excel devolvido, esperar pelo cálculo, gravar e largar na página. A página
   confirma fórmulas, folhas e gráficos, avisa sobre instrumentos fora das tabelas das bases
   e lista as classificações feitas pela IA para rever.

## O que mudou face ao prompt original (RevRankingISIN)

O texto original mantém-se. Foram acrescentados, nos pontos a que dizem respeito:

- Ponto 1: a linha «Total» de uma tabela copiada da plataforma não é uma posição; ligações
  ou endereços colados com a tabela não são transcritos.
- Ponto 2: nunca escrever o nome do cliente; nome do ficheiro devolvido.
- Ponto 3: o que vai em cada coluna de Importação, a variação em decimal, o GBX em pence e
  as colunas com fórmulas.
- Ponto 4: instrumentos em falta nas bases dentro das tabelas do Excel, com os valores das
  listas de validação, o país da empresa (não o prefixo do ISIN) e a fonte «Classificação
  por IA, a confirmar» quando não houver documento consultado.
- Ponto 10: no resumo, os instrumentos acrescentados às bases e as classificações menos certas.
- Ponto 4 (2026-12-11): (a) na Base Fundos ETF, prolongar as fórmulas de K, M, N, X e Y nas linhas
  novas (num teste a IA deixou-as vazias); (b) região Japão → «Outros» e China → «Emergentes»
  (a distribuição por região do v11.3 não conhece Japão nem China, ver IDEAS.md); (c) factsheet
  de cada fundo e ETF: YTM média, duration, tipo, rating e percentagens IG/HY nos de obrigações e
  monetários; moeda-base, cobertura e acumulação em todos; fonte com URL e data da ficha.
  Motivo: no relatório, YTM e duration dos fundos apareciam «Por confirmar». Teste no banco com o
  Copilot (2026-12-11): encontrou a factsheet com link e data; foi à classe errada do fundo, por
  isso o prompt diz que moeda, cobertura e acumulação são da classe do ISIN da carteira.

Também a célula D19 («Entregar ao Copilot») passa a lembrar o Ctrl+Shift+V.

## Texto da célula A40

Fonte única do texto: `MODELOS/criar_rev_prompt_ia.py` lê este bloco e escreve-o na A40.

```text
Preenche uma cópia deste modelo Excel com os prints e extratos anexos e devolve o ficheiro para revisão.

1. Lê o Excel e todos os anexos antes de preencher. Identifica a data da carteira, contas, posições, saldos e totais. Distingue posições, subtotais e informação auxiliar. Confirma sobreposições antes de excluir linhas. Conserva lotes e contas distintos mesmo com o mesmo ISIN. Preserva códigos originais, sem converter um código interno em ISIN por suposição. Distingue zero explícito de informação ausente e mantém números, percentagens e datas em formatos Excel. Numa tabela copiada da plataforma, a linha «Total» não é uma posição: o seu valor é o subtotal dos títulos. Não transcrevas ligações nem endereços que venham colados com a tabela.

2. Começa pela folha Instruções. Preenche a referência em D5, a data da carteira em J5, o responsável em J6, a data de atualização em D7 e o estado dos saldos em D8. A referência é o código de cliente: nunca escrevas o nome do cliente em nenhuma célula, nome de ficheiro ou resposta. A moeda-base deste modelo é EUR. Preenche J8 e D9 apenas com totais consolidados explícitos de carteira e liquidez. Ao iniciar outra carteira, segue o procedimento de limpeza em D18 e limpa os quatro campos editáveis de cada linha na área de preços manuais de Instruções (A, D, F e H, linhas 123 a 372). Conserva dados reutilizáveis dos instrumentos, verificando a sua aplicabilidade à data. Devolve o ficheiro com o nome <código de cliente>_Modelo_<DDMMAAAA>.xlsx.

3. Transcreve títulos em Importação A:J e N:P, uma linha por posição a partir da linha 2: A nome, B ISIN (só quando tem 12 caracteres e dígito de controlo válido; caso contrário deixa B vazio e regista o código apresentado em H), C moeda, D quantidade, E custo médio na moeda e convenção do extrato (GBX em pence), F valor atual em EUR, G variação em decimal (89,77% passa a 0,8977), H código original ou ticker, J dúvidas. K, L, M, U e V têm fórmulas. Introduz em R6 apenas o subtotal explícito dos títulos. Usa J para dúvidas e ações e W para notas de origem, data da cotação e sobreposições resolvidas. Regista saldos em Liquidez A:F e I. Usa o contravalor EUR do extrato quando exista. Documenta câmbios com data e fonte. Regista como número um zero explícito no extrato e indica a moeda. Um saldo a zero não exige taxa de câmbio. Mantém campos em falta em branco e assinala qualquer contradição entre o saldo e o contravalor. Confirma pelo contexto se saldo disponível e saldo para transferência representam o mesmo dinheiro. Não somes vistas repetidas do saldo. Não inventes câmbios, custos, quantidades ou nominais e não substituas a valorização do extrato por um preço externo.

4. Separa instrumento e posição do cliente. Confirma ISIN, moeda, nominal unitário e nominal total. Usa documentação oficial para termos contratuais e fontes de mercado identificadas para preços. Nas bases, conserva os valores originais e regista fonte, URL, data do documento quando conhecida, data da observação e data de consulta. Corrige erros de transcrição ou parametrização apenas com evidência documental, registando a correção e o impacto. A data do prospeto é distinta da data do preço, da YTM e da duration. Para cada ISIN da carteira que ainda não esteja na Base ativos, acrescenta uma linha dentro da tabela tblbaseativos: alarga a tabela e prolonga as fórmulas das colunas N, O e Q a T; uma linha escrita abaixo do fim da tabela não é lida pelo modelo. Preenche A ISIN, B código original, C nome, D tipo, E classe, F setor, G tema, H região, I país, J moeda, K emitente, L fonte, M data da fonte e P subtipo. Em D, E, H e P usa apenas os valores das listas de validação dessas colunas; um fundo monetário tem subtipo «Outro». O país é o da empresa ou do emitente, não o prefixo do ISIN (um ISIN «US» pode ser de uma empresa europeia). Em H, para o Japão usa «Outros» e para a China usa «Emergentes». Para fundos e ETF, faz o mesmo na tabela tblBaseFundosETF: alarga a tabela e prolonga as fórmulas das colunas K, M, N, X e Y, sem escrever valores nelas. Abre a factsheet mais recente de cada fundo e ETF no site da gestora. Em todos, preenche G moeda-base, H cobertura cambial e I acumulação/distribuição. Nos de obrigações e monetários, copia também O YTM média e P duration, em anos, com Q tipo de duration (Efetiva ou Modificada), e, quando a ficha os tiver, R rating médio, S percentagem investment grade, T percentagem high yield e U maturidade média. Escreve percentagens como fração (5,90% passa a 0,059). YTM, duration e rating são do fundo; moeda, cobertura e acumulação são da classe: usa sempre a classe do ISIN da carteira, não outra classe do mesmo fundo. Em L escreve a gestora, o URL da factsheet e a data da ficha; em W a data da ficha. Se não encontrares a factsheet, deixa estas colunas em branco: nunca escrevas uma YTM, duration ou rating de memória. Quando uma classificação vier do teu conhecimento e não de um documento consultado, escreve em fonte «Classificação por IA, a confirmar» e a data de hoje; nunca a apresentes como documentada.

5. Para obrigações, reutiliza Base Obrigações. O, Q e R conservam preço, YTM e duration originais. A base está oculta para consulta técnica. Para preços manuais autorizados, usa apenas a área Instruções, linhas 123 a 372: A para ISIN, D para preço, F para data e H para fonte. K apresenta a validação. AR:AT na base são fórmulas. Um preço manual é limpo, por 100 de nominal, positivo, com data até à data da carteira e fonte identificada. AU:BG registam datas, origem, tipo e dados publicados ou externos. BH regista a consulta. As colunas seguintes calculam a seleção, atualidade e métricas. Respeita os cabeçalhos e as fórmulas. Um override incompleto gera aviso e o modelo usa um dado original elegível. Ao limpar os quatro campos na linha de Instruções, o modelo volta automaticamente aos dados elegíveis. Não preenchas uma data ausente por aproximação.

6. Valida cupão, frequência, convenção de dias, calendário, amortização e opções antes de calcular. Mantém a agenda em Fluxos Obrigações coerente com os termos. Obrigações ACT/360 usam os dias de cada período. Pagamentos condicionais só entram como confirmados quando existir evidência. A YTM calculada é efetiva anual, bruta, baseada nos fluxos datados e no preço com juros corridos, com data de cálculo igual à referência da carteira. Quando o preço é antigo, a métrica é indicativa à data da carteira com preço histórico. Distingue-a de uma métrica histórica publicada. YTM e duration publicadas só são reutilizadas com fonte, data e convenção compatível. Informação insuficiente fica pendente. Não forces cobertura de 100%.

7. Mantém as regras de composição dos fundos e ETF em Exposição Fundos e ETF, usando Região como chave técnica. Regista composição detalhada apenas com pesos e fonte verificáveis. Moeda de cotação difere de exposição cambial. Identifica instrumentos fora do âmbito e evita classificações forçadas. A falta de rating é informação complementar, salvo regra específica. Distribuição por dimensão permite Setor, Região de investimento, Moeda e Maturidade.

8. Preserva fórmulas, tabelas, validações, proteções, gráficos, formatação e impressão. Prolonga fórmulas calculadas ao expandir tabelas. Não substituas fórmulas por valores para esconder erros. Conserva exatamente os choques em Indicadores F18:F24 e F27, incluindo fórmulas e campos em branco, salvo pedido expresso de outro cenário. O modelo suporta até 250 linhas ativas, 1000 retratos de composição e 3000 fluxos de agenda. Assinala excedentes e entrega a transcrição completa em separado.

9. Reconcilia posições, saldos e totais sem ajustamentos artificiais. Revê Pendências, a atualidade e cobertura separadas de cada métrica em Indicadores e a atualização de Relatorio. Compara contagem, pesos, valor da carteira e choques antes e depois. As notas manuais de discussão ficam em Instruções D29:D31. Revê o relatório A4 antes de exportar. Se houver um aviso de capacidade, posições ou saldos negativos, divergências ou pendências críticas, indica a causa e os indicadores suspensos. No ranking, os lotes são agregados por ISIN e as linhas sem ISIN mantêm-se separadas. Confere a cobertura do detalhe em fundos e ETF.

10. Entrega o .xlsx e um resumo das diferenças, fontes, correções e pendências, incluindo os instrumentos acrescentados às bases e as classificações de que tens menos certeza. Se a aplicação o permitir, efetua um recálculo completo após a última alteração. Confere se o preço efetivamente utilizado e as métricas refletem a fonte escolhida. Indica se houve recálculo efetivo, qual a aplicação usada e os testes realizados. Se apenas alteraste dados, declara esse alcance. Se não conseguires editar ou devolver o Excel, declara a limitação e fornece dados organizados pelos cabeçalhos e folha de destino.
```

## Texto da célula D19

```text
No Copilot do banco, anexe a cópia e todos os prints ou extratos. Cole tabelas da plataforma só como texto (Ctrl+Shift+V). Copie o prompt abaixo. Se receber tabelas em resposta, cole só valores nas colunas correspondentes.
```

## O que verificar no ficheiro devolvido

1. O Excel abre **sem** a mensagem «Encontrámos um problema com algum conteúdo».
2. Depois de calcular e gravar, largar na página. A página confirma sozinha:
   - fórmulas, folhas e gráficos iguais aos do modelo (se não, mostra um erro e não usa
     os números);
   - instrumentos escritos fora das tabelas das bases (aviso: o modelo não os vê);
   - classificações feitas pela IA, numa lista para rever, com os valores fora das listas
     do modelo assinalados.
3. O total bate com a plataforma.
4. As classificações novas estão certas (país, setor, região).
5. Nos fundos de obrigações e monetários, a Base Fundos ETF tem YTM média, duration, fonte (com o URL
   da factsheet) e data da ficha. Abrir um ou dois links e confirmar os números e a classe.
