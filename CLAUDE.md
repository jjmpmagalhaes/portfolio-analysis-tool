# Instruções do projeto

## Contexto

- Este projeto evolui uma ferramenta de diagnóstico de carteiras
  já existente em Excel.
- A base documentada é o Excel v11.3. Confirma a versão mais recente
  disponibilizada antes de analisar ou alterar o modelo.
- Distingue funcionalidades existentes no Excel, implementadas
  em Python e efetivamente validadas.
- Consulta README.md e ROADMAP.md antes de começar uma alteração.
- Se precisares de um ficheiro que não está disponível, pede-o.
  Não assumes acesso a ficheiros de outras conversas.

## Aprendizagem e comunicação

- Comunica em português de Portugal, com linguagem simples.
- O utilizador está a aprender Git, VS Code e programação.
- Explica o objetivo de cada passo e os termos novos.
- Ao orientar o utilizador, apresenta uma etapa de cada vez.
- Quando o próximo passo depender de um resultado, aguarda esse resultado.
- Ao executar trabalho autorizado, explica as alterações e como verificá-las.

## Desenvolvimento

- Trabalha numa funcionalidade pequena de cada vez.
- Aproveita as regras existentes no Excel e documenta alterações.
- Confirma as fórmulas e limitações no ficheiro de referência.
- Prefere soluções simples e dependências justificadas.
- Mantém os cálculos explícitos e reproduzíveis.

## Rigor dos dados e cálculos

- Não inventes ISIN, preços, câmbios, composições ou fontes.
- Distingue informação em falta de um zero confirmado.
- Separa instrumento financeiro de classe de ativos.
- Separa moeda de cotação de exposição cambial.
- Regista fontes, datas, pressupostos e cobertura dos dados.
- Assinala informação insuficiente como pendente.
- Verifica cálculos com exemplos de resultado conhecido.
- Usa o Excel para comparação, verificando também as regras
  quando existirem divergências.
- Explica o que foi testado, os resultados e as limitações.
- Só declara uma funcionalidade validada com evidência.

## Documentação

- Atualiza a documentação afetada por alterações relevantes.
- README.md: objetivo, estado e instruções de utilização.
- ROADMAP.md: tarefas, prioridades e progresso.
- IDEAS.md: propostas ainda em avaliação.
- CHANGELOG.md: melhorias e correções entregues.
- Marca tarefas como concluídas apenas no âmbito correspondente:
  Excel, Python ou validação.
- Mantém estas instruções alinhadas com o projeto.

## Dados e histórico

- Usa dados fictícios nos exemplos e testes do repositório.
- Mantém dados de clientes e credenciais fora do repositório.
- Resume os ficheiros alterados e sugere uma mensagem de commit.

## Prioridade atual e documentação de referência

- O Excel v11.3 (RevRankingISIN) é a referência validada dos cálculos.
- O relatório de reunião já é gerado automaticamente:
  Excel gravado → JSON do contrato de dados → PowerPoint (RELATORIO/).
- Decisão de 2026-12-09: a aplicação é um ficheiro HTML que corre só no
  browser (JavaScript), sem instalação e sem internet. Testado com sucesso
  num PC do banco.
- Fase 1: a página lê o Excel do modelo gravado e gera o PowerPoint.
  Fase 2: os cálculos passam para dentro da página, por partes,
  comparados com o Excel.
- O Python fica como verificador: o resultado da página tem de coincidir
  com o do extrator e do gerador Python nas carteiras de teste. Qualquer
  alteração às regras do relatório é feita nos dois e confirmada com
  APP/tests/comparar_pptx.py.
- A aplicação segue as fases do ROADMAP: v1 diagnóstico e relatório,
  v1.5 simulação, v2 proposta de realocação.
- A aplicação e o código são neutros, sem marca de nenhuma instituição.
  Os pacotes de marca ficam fora do repositório.
- A aplicação funciona sem internet, não guarda dados de clientes e
  mantém a configuração separada do código.
- Nunca usar nomes de clientes em ficheiros, títulos ou mensagens:
  usar o código de cliente; sem código, usar CÓDIGO_CLIENTE e pedi-lo.
- Consulta DOCS/CONTRATO_DADOS.md e DOCS/RELATORIO_SECOES.md antes de
  alterar o relatório.
- Consulta DOCS/PRODUTO.md para compreender o âmbito.
- Consulta DOCS/DICIONARIO_DADOS.md antes de alterar a estrutura
  ou o preenchimento dos dados.
- Consulta DOCS/PLANO_VALIDACAO.md para preparar e executar testes.
- Consulta os documentos técnicos relevantes da pasta DOCS
  antes de alterar cálculos, classificação, stress ou alertas.
- Respeita a grafia dos caminhos: a pasta chama-se DOCS.
- Distingue regras documentadas, hipóteses e comportamento verificado.
- Regista os resultados observados e a confirmação do recálculo.
- Um plano escrito ou uma conta de referência conferida
  não equivale a um teste executado no Excel.

## Estado verificado em 2026-12-07

- Consulta DOCS/RESULTADOS_VALIDACAO.md, DOCS/REVISAO_LIQUIDEZ.md
  e DOCS/REVISAO_RANKING_ISIN.md.
- A referência limpa é
  MODELOS/Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx.
- TC01–TC11 passaram nos cenários e versões identificados
  (TESTES/EVIDENCIA_NUCLEO_2026-11-30.json).
- TM01–TM04 e as repetições de TC01, TC05 e TC06 estão em
  TESTES/EVIDENCIA_CARTEIRA_MISTA_2026-11-30.json.
- TC12A, TC12B e a repetição do TC01 passaram em 2026-12-03; TC13 em
  2026-12-07 (TESTES/EVIDENCIA_RANKING_ISIN_2026-12-03.json).
- O extrator e o gerador têm testes automáticos em RELATORIO/tests,
  com ficheiros fictícios em TESTES/FIXTURES.
- Aplicação no browser (APP/): fase 1 feita e testada em 2026-12-09. O extrator e o
  gerador da página coincidem com o Python nas 5 carteiras de teste
  (APP/tests/comparar_extrator.js e APP/tests/comparar_pptx.py).
- Página BiG testada no PC do banco em 2026-12-09 (Excel -> PowerPoint).
- As posições só saem da plataforma por cópia da tabela (não há PDF nem Excel):
  a página lê a colagem e preenche o modelo (APP/src/posicoes.js).
- Nunca pedir nem guardar dados reais de clientes: exemplos sempre fictícios.
  A tabela copiada da plataforma traz ligações com o número do cliente.
- O modelo a usar é o v11.3 RevPromptIA: o RevRankingISIN com o prompt da IA revisto
  em Instruções!A40 e D19 (MODELOS/criar_rev_prompt_ia.py; texto em
  DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md). Os cálculos são os do RevRankingISIN, que
  continua a ser a referência validada. As instruções para a IA ficam só no modelo.
- A página verifica a integridade do Excel largado (APP/src/integridade.js). As bases do
  modelo são tabelas do Excel: linhas escritas abaixo do fim da tabela não são vistas.
- Preenchimento por IA com a RevPromptIA testado no banco em 2026-12-09 (funcionou).
- Correções ao relatório do teste no banco feitas em 2026-12-10 (Python e página iguais,
  incluindo casos construídos em RELATORIO/tests/casos_sinteticos.py).
- PDF de performance lido na página (APP/src/performance.js, pdf.js) em 2026-12-10: números,
  classes e os gráficos do banco no diapositivo, Python e página iguais. Formato em
  DOCS/FORMATO_PDF_PERFORMANCE.md. Fonte das medidas: linha TOTAL da tabela por ativo.
  Testado no banco com um PDF real em 2026-12-10 (funcionou). Ajustes visuais ficam
  para o acabamento final (ROADMAP). O «Anualizado» do Total por classe = acumulado é um
  erro conhecido do extrato (sem aviso).
- Secção O3 «Composição por ativo» (tabela da pág. 3 do PDF até Juros/Dividendos) feita em
  2026-12-10, Python e página iguais. Testada no banco em 2026-12-10 (igual à tabela do PDF).
- PDF de qualquer período e comparação PDF ↔ Excel (2026-12-10): ativos só no PDF (Unit Linked,
  PPR, plataformas) ficam fora dos cálculos e o relatório di-lo. Upgrade com ficha do produto em IDEAS.md.
- Próximo passo: v1.5 simulação para clientes novos. Decisões em DOCS/SIMULACAO.md
  (Excel validado, carteiras-modelo por perfil DMIF II, total + %). Perfis e carteiras-modelo
  do banco ficam fora do repositório. Perfis do BiG recebidos (5, sem limites por classe), em
  ficheiro de configuração fora do repositório (como o pacote de marca); pedir se faltar. Base feita (simulacao.js,
  test_simulacao.py). Ecrã «Simular carteira» feito em 2026-12-10 (test_simular_ecra.py); página BiG
  montada com `--simulacao` (configuração fora do repositório, ISIN candidatos por confirmar).
  As linhas revistas das bases dos 12 fundos estão na configuração (`bases`) e a página escreve-as
  no modelo (sem passo da IA para as carteiras-modelo). Simulação testada no banco em 2026-12-11
  (Excel → página → PowerPoint). Relatório em modo simulação feito em 2026-12-11 (Python e página
  iguais), falta testar no banco. Correções ao Excel ficam juntas para uma v11.4 (IDEAS.md), não já.
  Prompt da IA alargado em 2026-12-11: factsheets dos fundos (YTM, duration, moeda-base, cobertura,
  com URL e data); o relatório C2 mostra as médias ponderadas. No banco a IA do Excel não as
  preencheu: a página passou a gerar o pedido (conversa com pesquisa) e a escrever a tabela colada
  no modelo e no relatório (APP/src/fichas.js, test_fichas.py). Falta testar no banco.
  Próximo: realocação a partir da carteira atual (ROADMAP).
