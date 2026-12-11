# Changelog

Histórico resumido das alterações ao projeto.

## 2026-12-11 (noite) — ajustes do teste da carteira DG706262 e da simulação

- Relatório (Python e página): a frase cambial passa a «X% da carteira exposta ao USD sem cobertura cambial, em fundos e ETF com moeda-base USD». Deixa claro que a moeda-base é uma aproximação; antes dizia «depende do USD».
- Relatório, secção C2: a YTM e a duration médias contam só os fundos de obrigações. O monetário aparece à parte, com a sua YTM. Antes, um monetário com 50% da carteira e duration 0,01 puxava a duration média para 0,6 anos. Durations abaixo de 0,1 mostram 2 casas decimais (0,01 e não 0,0).
- Temas: quando a maior posição é um fundo monetário, o tema passa a «Confirmar a liquidez necessária face aos X% em …», em vez de falar em diversificação.
- Simulação: a secção C2 é sugerida a partir de 15% em obrigações e monetário via fundos (limiar `C2_simulacao_min` no contrato de dados). A regra geral continua nos 40%.
- Página, simulação: a verificação do ficheiro diz que os instrumentos vêm da configuração das carteiras-modelo e não da IA.
- Testes: dois testes novos no gerador e um caso sintético «fundo monetário como maior posição» na comparação página ↔ Python.

## 2026-12-11 (fim do dia) — correções do teste da simulação no banco

- Relatório (Python e página): sem obrigações diretas, a secção C3 fica desligada mesmo que escolhida. Evita «0 emissões, prazos entre Infinity e −Infinity» no sumário e a frase sobre obrigações diretas no stress. Teste novo em RELATORIO/tests/test_gerar_pptx.py.
- Relatório: «X gere a maior parte dos fundos» passa a «X é a gestora com mais peso nos fundos e ETF».
- Relatório: região «Outros» só se chama «Liquidez e outros» quando há liquidez.
- Relatório: no sumário, «Moeda sem cobertura» quando há mais de uma moeda (antes «USD sem cobertura» com o total de todas).

## 2026-12-11 (tarde)

- Página, dados das factsheets: linhas com valores mas sem data nem link da factsheet ficam assinaladas na pré-visualização («confirmar antes de usar com o cliente»). Testado com uma resposta real do Copilot.
- Página: o botão «Copiar o pedido para a IA» mostra o texto selecionado ao fim de 1,5 s se o browser não responder à cópia.
- Página, dados das factsheets: links em Markdown (formato do ChatGPT) passam a ficar na Fonte; o tipo de yield (YTM ou yield to worst) é lido de cada célula e não do cabeçalho; yield sem tipo fica assinalada. O pedido para a IA pede «YTM»/«YTW» junto ao número e o link completo.

## 2026-12-11 — Página: dados das factsheets dos fundos (pedido gerado e tabela colada)

### Adicionado

- Bloco «Dados das factsheets dos fundos» (APP/src/fichas.js), depois de largar o Excel:
  - lista os fundos e ETF sem moeda-base, cobertura, YTM ou duration;
  - gera o pedido para a IA (conversa com pesquisa) já com os ISIN e nomes; botão «Copiar»;
  - lê a tabela colada (Markdown com «|» ou tabulações; aceita a resposta inteira), normaliza
    (5,90% → 0,059; «Hedged EUR» → «Coberta para EUR»; datas dd/mm/aaaa) e mostra o que vai escrever;
  - rejeita ISIN inválidos, fundos fora da carteira e valores fora de intervalos plausíveis; sem
    data da factsheet não escreve YTM, duration nem rating; célula vazia nunca apaga o que existe;
  - escreve na Base Fundos ETF (só colunas de dados; Fonte com link e data; fórmulas intactas),
    descarrega o Excel e atualiza logo o relatório, sem reabrir o ficheiro.

### Verificado

- `APP/tests/test_fichas.py` (valores fictícios): pré-visualização e avisos, Excel com valores nas
  colunas certas e fórmulas intactas, recálculo sem erros, extrator Python lê os valores, diapositivo
  de obrigações igual na página (memória) e no Python (Excel recalculado). Restantes testes sem alterações.

## 2026-12-11 — Correções do teste do prompt com factsheets

### Corrigido

- C2 «Tipo de risco de crédito»: categorias em português («crédito corporativo», «governo») passam
  a ser reconhecidas (antes «Flexível / outro»). Regra única `tipo_risco` / `tipoRisco`.
- C2 «Risco e prazo»: quando a YTM e a duration vêm de números diferentes de fundos, cada medida diz
  em quantos fundos foi calculada.
- Página: o código de cliente é preenchido a partir de Instruções!D5 quando o campo está vazio (o
  PowerPoint deixa de sair como CÓDIGO_CLIENTE se o modelo tiver o código).
- Prompt (A40): um fundo monetário tem subtipo «Outro» (a IA escreveu «Fundo monetário», fora da lista).
- Prompt das factsheets à parte, para a conversa com pesquisa (DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md).

### Verificado

- `pytest RELATORIO/tests` (24), `comparar_pptx.py` com o caso «YTM sem duration num fundo e categorias
  em português», testes da página; código preenchido a partir de D5 (SIM001) e não inventado (TC01).

## 2026-12-11 — YTM e duration dos fundos pelas factsheets

### Adicionado

- Prompt da IA (ponto 4, modelo RevPromptIA regenerado, só texto): factsheet de cada fundo e ETF
  com URL e data; YTM média, duration e tipo, rating, % IG/HY e maturidade nos de obrigações e
  monetários; moeda-base, cobertura e acumulação da classe do ISIN da carteira; nunca de memória.
  Também: prolongar as fórmulas K, M, N, X e Y da Base Fundos ETF; Japão → Outros, China → Emergentes.
- Contrato: `fundos.tipo_duration` (Q) e `fundos.data_fonte` (W).
- Relatório C2 (Python e página): YTM e duration médias ponderadas, só com fundos com ficha, e data
  da ficha mais antiga na nota.

### Verificado

- Teste no banco do Copilot (2026-12-11): encontra a factsheet com link e data; foi a outra classe do
  fundo, por isso o prompt fixa a classe do ISIN da carteira.
- `pytest RELATORIO/tests` (22), `comparar_pptx.py` com o caso sintético «fundos de obrigações com
  factsheet», `comparar_extrator.js`, testes da página.
- Falta: correr o prompt novo no banco numa carteira com fundos de obrigações.

## 2026-12-11 — O3: coluna Somatório (A)+(B)+(C)

### Adicionado

- Pedido do responsável: a tabela «Composição por ativo» mostra também o Somatório do extrato
  (valias + juros e dividendos + juros corridos). Juros corridos aparecem só se o PDF os tiver.
- A página lê as colunas Juros corridos e Somatório e avisa se o Somatório não for (A)+(B)+(C).

### Verificado

- `test_performance.py` (somatório lido = (A)+(B)+(C) nos 4 PDF fictícios), `pytest RELATORIO/tests`
  (21), `comparar_pptx.py` (PowerPoints iguais).

## 2026-12-11 — Relatório em modo simulação

### Adicionado

- Extrator (Python e página): `derivados.simulacao` `{ativa, perfil}` a partir de Instruções!D5.
- A página escreve D5 «<código> · simulação ilustrativa · perfil <Nome>».
- Relatório (Python e página): capa «Simulação de carteira», etiqueta «Simulação ilustrativa» em
  cada diapositivo, perfil indicativo no sumário, exposição e temas; sem variação face ao custo,
  ganhos latentes, performance, composição por ativo nem produtos agrupados; C1 com distribuição
  por região; fonte «simulação na página»; próximos passos e notas próprios.
- `TESTES/FIXTURES/SIMULACAO_ficticia_libreoffice.xlsx` (criada por `criar_simulacao_ficticia.py`).

### Verificado

- `comparar_pptx.py`: PowerPoints iguais, incluindo a simulação (13 diapositivos, 0 diferenças).
- `comparar_extrator.js`: 6 carteiras iguais. `pytest RELATORIO/tests`: 21 testes.
- Página BiG: Moderado 300.000 € → Excel → recálculo → PowerPoint; validação do pptx sem erros.

### Limitação

- Exposição cambial da simulação é um mínimo enquanto a moeda-base dos fundos não estiver preenchida.

## 2026-12-10 — Simulação: bases dos fundos das carteiras-modelo

### Adicionado

- `Posicoes.preencherModelo` com `extras.bases`: acrescenta linhas à Base ativos e à Base Fundos ETF,
  alarga as tabelas e escreve as fórmulas das colunas calculadas. ISIN já na base não são tocados.
- Configuração do banco (fora do repositório) com as linhas revistas dos 12 fundos: a simulação das
  carteiras-modelo já não precisa do passo da IA. O ecrã só pede a IA para fundos sem linha.
- Configuração fictícia com um fundo XX0000000010 (ISIN fictício) para testes.

### Verificado

- `test_simulacao.py`: tabelas alargadas, fórmulas na linha nova, recálculo sem erros, Estado
  VALIDADO, ligação Base Fundos ETF → Base ativos, fundo classificado, 0 pendências críticas.
- Página BiG: Moderado e Dinâmico de 300.000 € → recálculo → extrator → PowerPoint sem erros.

## 2026-12-10 — Simulação: correções do primeiro teste no banco

### Corrigido

- Simulação sem linha de liquidez: a liquidez é um zero confirmado (Instruções!D8 «Saldos
  fornecidos», D9 = 0). Antes ficava «Por confirmar» e a liquidez, a maior posição e o top 3
  apareciam n.d.
- Passo final do ecrã explícito: correr o prompt da IA para classificar os fundos antes de largar
  o Excel na página (sem isso os fundos ficam «Não classificado»).

### Verificado

- `test_simulacao.py`: novo caso sem liquidez (recálculo sem erros, liquidez 0% confirmada,
  maior posição 55%, 0 pendências críticas). `test_simular_ecra.py` sem alterações.

## 2026-12-10 — Simulação: ecrã «Simular carteira» (v1.5)

### Adicionado

- Página: secção «Cliente novo? Simule uma carteira». Perfil → carteira-modelo; montante total →
  valores em €; mistura de carteiras-modelo regulável (a outra parte acompanha); produtos, ISIN,
  moeda, classe e percentagens editáveis; linhas acrescentadas ou retiradas; resumo por classe;
  erros (soma ≠ 100%, ISIN inválido, etc.) bloqueiam a criação do Excel.
- O botão escolhe o modelo limpo e descarrega `<código>_Simulacao_<data>.xlsx`, marcado
  «simulação ilustrativa». Depois segue o caminho normal (abrir, gravar, largar na página).
- `build.js --simulacao <config.json>`: embute perfis e carteiras-modelo (fora do repositório).
  Aviso quando as carteiras-modelo têm mais de 120 dias e quando os ISIN são candidatos.

### Verificado

- `APP/tests/test_simular_ecra.py` (configuração fictícia): valores, soma, bloqueio, mistura,
  Excel criado (D5 e Importação) e página neutra sem perfis. Restantes testes da página sem alterações.

## 2026-12-10 — Simulação: base (v1.5)

### Adicionado

- `APP/src/simulacao.js`: verifica uma carteira simulada (soma 100%, ISIN, classe, moeda, limites do
  perfil) e prepara as linhas para o modelo (valor = total × percentagem).
- `Posicoes.preencherModelo` aceita `origem: "simulacao"` (referência «simulação ilustrativa»).
- Configuração fictícia de perfis e carteiras-modelo para testes; formato em DOCS/SIMULACAO.md.
- Carteiras-modelo por mistura de outras (ex.: Moderado = 50% Conservador + 50% Equilibrado).

### Verificado

- `APP/tests/test_simulacao.py`: carteira-modelo fictícia → modelo limpo → recálculo (0 erros) →
  extrator: composição, total e concentração certos; mais/menos-valia n.d.

## 2026-12-10 — Revisão do protótipo para o responsável

### Alterado (Python e página)

- Performance com os gráficos do banco: indicadores em linha, rentabilidade acumulada e classes num
  diapositivo; evolução histórica em largura total no diapositivo seguinte («Performance | Evolução»).
- Ativos fora da análise (ex.: Unit Linked): «Âmbito desta análise» no sumário, tema próprio nos temas
  para a reunião e nota na performance (as rentabilidades do banco incluem esses ativos).
- Obrigações e liquidez: nomes dos fundos no gráfico (em vez de categorias repetidas), «Monetário»
  separado no tipo de risco, «Por confirmar» em vez de «— · —», tabela sem sobrepor a nota.
- Exposição cambial sem cobertura só entra no sumário e nos temas a partir de 10% da carteira
  (continua sempre no diapositivo de exposição e no acionista).
- Componente acionista indica quando o gráfico mostra só as 6 maiores posições.

### Verificado

- Testes Python, da página e `comparar_pptx.py`: iguais. Protótipo DG706262 gerado pela página BiG.

## 2026-12-10 — Controlos do preenchimento (teste com a carteira do Nuno)

### Corrigido

- Campo numérico com texto (ex.: liquidez «Por confirmar») passa a pendente: a página mostrava «€NaN»
  e o extrator Python parava com erro.

### Adicionado

- A página avisa quando títulos da Importação não estão na Base ativos (a IA não fez o passo 4) e
  quando há saldos na folha Liquidez com Instruções!D8 «Por confirmar», com o passo a corrigir.

### Verificado

- Teste de integridade com duas variantes novas; teste Python do extrator; restantes testes iguais.

## 2026-12-10 — PDF de outros períodos e ativos fora do Excel (Unit Linked)

### Adicionado

- A página lê PDF de performance de qualquer período (colunas variáveis); o diapositivo mostra só as
  medidas existentes e o período do gráfico acumulado.
- Comparação PDF ↔ Excel: lista os ativos só no PDF (ex.: seguro Unit Linked) com valor e peso; o
  relatório indica-os na visão geral e marca-os na composição por ativo.
- PDF fictício `PERFORMANCE_ficticio_ytd.pdf` (período YTD, carteira DEMO mista + Unit Linked).

### Corrigido

- Nomes da composição por ativo em três linhas; o Total já não fica sozinho num diapositivo.

### Verificado

- Testes da página, Python e `comparar_pptx.py` (caso novo): iguais. Os três PDF reais lidos sem erros;
  no PDF com Unit Linked, todos os ativos do print foram encontrados e só o Unit Linked ficou de fora.

## 2026-12-10 — Composição por ativo do PDF de performance (secção O3)

### Adicionado

- A página lê a tabela «Composição da carteira por ativo» do PDF de performance (até à coluna
  Juros/Dividendos), também quando continua noutra página, e confirma as somas por grupo e o TOTAL.
- Secção opcional O3 «Composição por ativo» no PowerPoint (Python e página), sugerida quando o PDF
  tem a tabela. Pedido do responsável.
- PDF fictício com a tabela (`PERFORMANCE_ficticio.pdf`) e versão longa (`PERFORMANCE_ficticio_longo.pdf`).

### Alterado

- O «Anualizado» do Total da tabela por classe igual ao acumulado é um erro conhecido destes extratos
  (confirmado pelo responsável): a página usa a tabela por ativo sem aviso.

### Verificado

- `test_performance.py`, teste Python novo e `comparar_pptx.py` (1 e 3 diapositivos de composição): iguais.
- Os dois PDF reais lidos localmente: linhas iguais a uma leitura independente, somas certas, sem avisos.

## 2026-12-10 — PDF de performance na página

### Adicionado

- [APP/src/performance.js](APP/src/performance.js): a página lê o PDF de performance do banco
  (pdf.js, sem internet): YTD, último ano, anualizado e acumulado (linha TOTAL da tabela por
  ativo), período, método, rentabilidade por classe e os dois gráficos do banco. O nome e a
  conta da capa não são lidos.
- Página: bloco «Performance» para juntar o PDF depois do Excel (arrastar ou escolher). Mostra
  o que foi lido, os gráficos e avisos; a secção Performance fica escolhida. Botão para retirar.
- Avisos: Total da tabela por classe diferente da tabela por ativo; data do PDF diferente da
  data do Excel; PDF que não é de performance é recusado.
- Diapositivo de Performance (Python e página): com os gráficos do banco, substituem a série
  ilustrativa; a nota indica a origem e a data de posição.
- PDF fictício com o mesmo formato (`TESTES/FIXTURES/criar_performance_ficticio.py`) e
  [DOCS/FORMATO_PDF_PERFORMANCE.md](DOCS/FORMATO_PDF_PERFORMANCE.md).

### Verificado

- `APP/tests/test_performance.py` (leitura e ecrã); teste novo no Python.
- `comparar_pptx.py`: caso novo com a leitura do PDF fictício feita na página — iguais.
- Dois PDF reais lidos localmente sem mostrar valores: coincidem com uma leitura independente.

## 2026-12-10 — Correções ao relatório (teste no banco)

### Corrigido (gerador Python e página)

- Exposição cambial: o texto diz de onde vem (títulos cotados na moeda, fundos e ETF,
  contas de liquidez), em vez de afirmar sempre «sobretudo através de fundos e ETF».
- Componente acionista: «Moeda sem cobertura» conta também as ações diretas em moeda
  estrangeira (antes só os fundos e ETF).
- GBX aparece como GBP ao cliente.
- Concentração: o maior emitente direto só aparece se for diferente da maior posição e só
  é «exposição de crédito» quando tem obrigações na carteira. Obrigações diretas: mostra o
  maior emitente de obrigações e o peso.
- Gráfico da valorização: os nomes passam para a margem, sem barras por cima.
- Visão geral: contas de liquidez com saldo zero não aparecem nem contam; a nota indica-o.

### Verificado

- Casos construídos a partir da carteira DEMO (`RELATORIO/tests/casos_sinteticos.py`):
  ações diretas em USD e GBX, contas a zero e maior emitente; teste novo no Python.
- Página e Python iguais nas 5 carteiras de teste e nos 2 casos construídos.

## 2026-12-09 — Controlo de integridade do Excel

### Adicionado

- [APP/src/integridade.js](APP/src/integridade.js): ao largar um Excel, a página confirma que
  tem as folhas, as fórmulas (contagem por folha igual ou superior à do modelo limpo) e os
  5 gráficos do modelo; se não, mostra um erro e não usa os números. Avisa quando há
  instrumentos escritos abaixo do fim das tabelas das bases (o modelo não os vê) e lista as
  classificações com fonte «IA» para rever, assinalando valores fora das listas do modelo.
- `APP/tests/test_integridade.py`: quatro ficheiros estragados de propósito são apanhados;
  o íntegro passa.
- Instruções da IA: as linhas novas das bases têm de ficar dentro das
  tabelas do Excel, com as fórmulas copiadas.

## 2026-12-09 — Modelo v11.3 RevPromptIA (prompt da IA revisto)

### Alterado

- O prompt para a IA, que já existia em Instruções!A40, passa a incluir: a linha «Total» da
  plataforma não é uma posição, nunca o nome do cliente, o que vai em cada coluna de
  Importação, os instrumentos em falta nas bases dentro das tabelas do Excel (com as listas
  de validação e a fonte «Classificação por IA, a confirmar»), o país da empresa e não o do
  prefixo do ISIN, e a lista das classificações menos certas no resumo. D19 lembra o
  Ctrl+Shift+V. Texto em `DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md`; modelo gerado por
  `MODELOS/criar_rev_prompt_ia.py`.
- Retirada a revisão RevIA (folha «Instruções IA» a mais), que duplicava o prompt da A40.

### Verificado

- Só mudam as células A40 e D19 e a altura da linha 19 da folha Instruções; o resto do
  ficheiro é igual byte a byte. Pré-teste LibreOffice com a carteira DEMO mista: 321 803
  fórmulas, 0 erros, extração igual à referência. «Colar posições» funciona com este modelo.
- Falta: abrir no Excel do banco.

## 2026-12-09 — Colar posições da plataforma

### Adicionado

- [APP/src/posicoes.js](APP/src/posicoes.js): a página lê a tabela de posições copiada da
  plataforma, retira as ligações (que trazem identificadores internos), verifica ISIN,
  quantidade × cotação, variação e soma = Total, e cria uma cópia preenchida do modelo
  (Importação A:J, W e R6; data, referência e liquidez). Recusa um modelo já preenchido.
- [TESTES/FIXTURES/POSICOES_colagem_ficticia.txt](TESTES/FIXTURES/POSICOES_colagem_ficticia.txt):
  colagem fictícia com uma linha em GBX e um ISIN errado de propósito.
- Testes: `APP/tests/test_posicoes.py` e `APP/tests/test_colar_ecra.py` (de ponta a ponta,
  com recálculo LibreOffice: 321 803 fórmulas, 0 erros).

### Corrigido

- A linha «Total» da plataforma (palavra fora da 1.ª coluna, com células fundidas) era lida
  como uma posição e o total dos títulos (R6) ficava vazio. Detetado no primeiro teste no
  PC do banco; os testes passam a cobrir este formato.

## 2026-12-09 — PowerPoint gerado na página

### Adicionado

- [APP/src/gerar_pptx.js](APP/src/gerar_pptx.js): a página gera o PowerPoint, sem internet,
  com as mesmas secções, textos, tabelas e gráficos do gerador Python.
- [APP/tests/comparar_pptx.py](APP/tests/comparar_pptx.py): compara os dois PowerPoints
  diapositivo a diapositivo. Resultado: iguais nas 5 carteiras de teste, com a marca neutra
  e com um pacote de marca real; ficheiros válidos.
- `APP/build.js --marca --saida`: página com marca, gravada fora do repositório.

### Corrigido

- Diapositivos com composição n.d.: o Sumário, a Visão Geral, a Exposição e as Obrigações
  diretas mostram «n.d.» ou «por confirmar» em vez de 0%.
- A maior posição nos diapositivos vem do ranking por ISIN, com «≥» quando é um mínimo.
- O ficheiro gerado não leva entradas de pasta no ZIP, que podem impedir a abertura
  através do OneDrive ou do SharePoint.
- Arrastar algo que não é um ficheiro (por exemplo, um anexo diretamente do Outlook)
  mostra agora uma mensagem com o que fazer, em vez de não acontecer nada.
- Leitura do Excel cerca de 4 vezes mais rápida: a página só lê as 8 folhas que o
  relatório usa e mostra «A ler o ficheiro…» enquanto lê.

## 2026-12-09 — Aplicação no browser

### Adicionado

- [APP/](APP/README.md): página única, neutra e sem internet. Lê o Excel gravado
  (arrastar para qualquer ponto ou escolher ficheiro), mostra o resumo, os estados
  dos valores (≥ mínimo, n.d., por confirmar) e as pendências, e prepara secções,
  código de cliente, perfil MiFID e temas. Grava os dados em JSON.
- Testes: extrator da página igual ao Python nas 5 carteiras de teste; teste num
  browser real sem internet, com secções e temas iguais ao gerador Python.

### Corrigido

- Arredondamento: empates arredondam para longe do zero, como o Excel
  (22,5% passa a 23%; antes o Python dava 22%).
- Composição por classe n.d. já não é tratada como 0%: o perfil da carteira fica
  «por confirmar» e o tema sobre o peso das ações não é sugerido.
- O tema de concentração usa a maior posição do ranking por ISIN, com «≥» quando
  é um mínimo (antes usava a maior linha da carteira).

### Decidido

- A aplicação passa a ser um ficheiro HTML que corre só no browser, sem
  instalação e sem internet. Teste de viabilidade aprovado num PC do banco.
- O extrator Python e os testes ficam como verificador; o gerador Python
  fica como referência até o da página o igualar.

## 2026-12-07 — TC13 validado

### Validado

- TC13 no Excel, com 20/20 verificações: ISIN válido sem correspondência
  na base entra no ranking como valor exato, com pendência crítica.

## 2026-12-07 — Gerador do PowerPoint

### Adicionado

- [RELATORIO/gerar_pptx.py](RELATORIO/gerar_pptx.py): JSON do contrato → PowerPoint,
  com secções fixas e condicionais, mensagens geradas a partir dos dados,
  estados («≥», «n.d.», «Por confirmar») e nome de ficheiro com o código de cliente.
- Modelos de diapositivo C2 (obrigações via fundos) e C5 (produto agrupado).
- Pacote de marca neutro em `RELATORIO/marcas/neutra`; pacotes de instituições
  ficam fora do repositório.
- Carteira fictícia defensiva e exemplos de dados externos.
- 4 testes do gerador (11 no total).

### Alterado

- Contrato de dados v1.1: YTM média e duration dos fundos, produtos e próximos passos.

## 2026-12-07 — Extrator de dados

### Adicionado

- [RELATORIO/extrair.py](RELATORIO/extrair.py): lê um Excel do modelo
  gravado e produz o JSON do contrato, com estados e derivados.
- 7 testes com carteiras fictícias e ficheiros em TESTES/FIXTURES.
- requirements.txt com openpyxl e pytest.

## 2026-12-07 — Contrato de dados do relatório

### Adicionado

- Contrato de dados v1: campos, tipos, estados e origem no Excel, em
  [CONTRATO_DADOS.md](DOCS/CONTRATO_DADOS.md) e
  [contrato_dados_v1.json](RELATORIO/contrato_dados_v1.json).
  Origens lidas com sucesso numa carteira fictícia.

## 2026-12-07 — Aplicação neutra e pacote de marca

### Decidido

- Aplicação e código sem marca. Logótipo, cores, imagens e disclaimer
  entram só no PowerPoint ou PDF gerado, a partir de um pacote de marca
  fora do repositório.

## 2026-12-04 — Fases da aplicação

### Decidido

- v1: diagnóstico e relatório. v1.5: simulação antes e depois.
  v2: proposta de realocação, dependente do compliance e dos dados da casa.

## 2026-12-04 — Protótipo do relatório em PowerPoint

### Adicionado

- Protótipo de 16 diapositivos com carteira fictícia calculada no modelo,
  no formato visual do BiG. Fica fora do repositório (marca do banco).

### Em acompanhamento

- Feedback da equipa sobre o protótipo.
- Modelos de diapositivo C2 (obrigações via fundos) e C5 (produto agrupado).

## 2026-12-04 — Catálogo de secções do relatório

### Adicionado

- Proposta de catálogo de secções do relatório de reunião em
  [RELATORIO_SECOES.md](DOCS/RELATORIO_SECOES.md), com secções fixas,
  condicionais e opcionais, campos, fontes no Excel e lacunas.
  Baseada em duas apresentações de reunião, sem dados de clientes.

### Decidido

- Formato principal em PowerPoint; extrato de performance em PDF;
  variação face ao custo médio nas posições; frase de perfil com base
  nos perfis do BiG; ajustes sugeridos pela ferramenta e editáveis.

### Em acompanhamento

- Limiares das secções condicionais aceites, sempre com seleção manual.
- Perfil MiFID mencionado só quando fornecido; caso contrário, campo editável.
- Obter a definição oficial dos perfis MiFID do BiG.
- Obter um extrato de performance em PDF sem dados de clientes.

## 2026-12-03 — Ranking sem ISIN implementado e validado

### Adicionado

- Modelo limpo RevRankingISIN, que passa a ser a referência.
- Nota da revisão com as alterações às fórmulas em
  [REVISAO_RANKING_ISIN.md](DOCS/REVISAO_RANKING_ISIN.md).
- Evidência em [JSON](TESTES/EVIDENCIA_RANKING_ISIN_2026-12-03.json).

### Validado

- TC12A e TC12B no Excel, com 30/30 verificações cada.
- TC01 repetido no Excel nesta revisão, com 34/34 verificações.

### Em acompanhamento

- Criar um caso para uma posição com ISIN sem correspondência na base.

## 2026-12-03 — Regra do ranking sem ISIN

### Atualizado

- METRICAS.md com a regra decidida para o ranking quando há posições
  sem ISIN: o Top 3 e o Top 5 passam a ser apresentados como mínimo,
  com a percentagem por identificar. O stress global continua suspenso.
- ROADMAP.md separa a decisão, a implementação e a validação da regra.
- METRICAS.md com a regra do Top 5 quando há menos de cinco posições identificadas.
- PLANO_VALIDACAO.md com o TC12 (variantes A e B) e a indicação de repetir o TC11.

### Em acompanhamento

- Implementar a regra no Excel. Concluído em RevRankingISIN.
- Validar a regra com o TC12. Concluído com TC12A e TC12B.
- Repetir o TC11 na nova revisão. Coberto pelo TC12A.

## 2026-11-30 — Carteira mista e apresentação de pesos

### Corrigido

- Nota de ranking por ISIN em Indicadores e identificação da base parcial
  dos pesos na vista de posições.

### Adicionado

- Modelo limpo RevApresentacao disponibilizado como referência.

### Validado

- TM01–TM04 com 134 verificações no Excel, abrangendo carteira mista,
  composição incompleta, choque em falta e ausência de maturidade.
- TC01, TC05 e TC06 repetidos na nova revisão com 87 verificações
  das folhas aprovadas. Registo em [evidência](TESTES/EVIDENCIA_CARTEIRA_MISTA_2026-11-30.json).

## 2026-11-30 — Validação do núcleo e revisão da liquidez

### Adicionado

- Registo dos resultados TC01–TC11 e das versões efetivamente utilizadas.
- Evidência em JSON com entradas fictícias, resultados esperados e observados,
  aplicação, data de gravação e SHA-256 dos ficheiros conferidos.
- Modelo limpo com a revisão da liquidez na pasta MODELOS.
- Nota da revisão com as nove alterações às fórmulas e os testes repetidos.

### Corrigido

- A revisão apresenta «Por confirmar» em Indicadores e Pendências
  quando a liquidez é desconhecida.
- O zero explicitamente confirmado conserva a apresentação numérica.
- A evolução tecnológica em PRODUTO.md passou a referir exercícios futuros
  de aprendizagem em Python.

### Validado

- Totais, pesos, concentração por ISIN, reordenação e reconciliação do núcleo.
- Tratamento dos casos de dados em falta, carteira de valor zero,
  perda numa posição comprada, posição negativa e instrumento por identificar.
- Repetição do TC06 após a correção, do TC04 para zero explícito
  e dos três cenários de tolerância do TC07.

### Em acompanhamento

- Regra de publicação do ranking para outros casos sem ISIN.

## 2026-11-27 — Organização e definição do produto

### Adicionado

- ROADMAP.md com funcionalidades existentes e próximos passos.
- IDEAS.md com propostas de evolução para avaliar.
- CHANGELOG.md para acompanhar as alterações.
- CLAUDE.md com instruções de aprendizagem, desenvolvimento
  e validação.
- Documentação técnica inicial em DOCS/: metodologia, métricas,
  classificação de ativos, stress test e alertas.
- PRODUTO.md com o âmbito e os critérios de entrega.
- DICIONARIO_DADOS.md com as folhas e os campos principais.
- PLANO_VALIDACAO.md com carteira fictícia, resultados esperados
  e casos de teste do núcleo.

### Atualizado

- Definida a consolidação do Excel como prioridade atual.
- Relatório executivo previsto para uma fase seguinte.
- Python e uma interface mantidos como possibilidades futuras.
- README e roadmap alinhados com esta sequência.
- Instruções do Claude ligadas à documentação do produto,
  dos dados e dos testes.

### Corrigido

- Links do README para respeitarem o nome da pasta DOCS.

### Clarificado

- Distinção entre funcionalidades existentes e validadas.
- Documentação técnica preparada como versão inicial.
- Auditoria das fórmulas e testes funcionais ainda pendentes.
- Resultados esperados não representam testes executados no Excel.

## 2026-11-24 — Revisão do README

### Atualizado

- README com o objetivo, âmbito e estado do repositório.
- Definido inicialmente um exercício de programação em Python
  e um exemplo para verificar os cálculos.
