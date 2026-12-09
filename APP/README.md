# Aplicação no browser

Um único ficheiro HTML que corre no browser, sem instalação e sem internet.
O ficheiro Excel é lido apenas no computador; nada é enviado nem guardado.

## Usar

1. Abrir [dist/Relatorio_Carteira.html](dist/Relatorio_Carteira.html) no Chrome ou no Edge
   (duplo clique no ficheiro).
2. Arrastar para qualquer ponto da página o Excel do modelo, já gravado no Excel,
   ou carregar em «Escolher ficheiro».
3. Rever o resumo e as pendências, preencher o código de cliente e o perfil MiFID,
   escolher as secções e editar os temas.
4. «Gerar PowerPoint» cria `<CÓDIGO>_AnaliseCarteira_<DDmmAAAA>.pptx` nas transferências
   do browser. Sem código, o ficheiro fica com `CÓDIGO_CLIENTE`.
5. «Guardar dados (.json)» grava os dados e as escolhas, se forem precisos para conferir.

## Começar pelas posições da plataforma

Sem o Excel preenchido, a página prepara-o:

1. Na plataforma, selecionar a tabela das posições (com cabeçalhos e a linha Total), copiar
   e colar na caixa da página. As ligações da plataforma, que trazem identificadores
   internos, são retiradas e o texto colado não fica guardado.
2. A página verifica cada linha: ISIN (dígito de controlo), quantidade × cotação = valor,
   variação = cotação ÷ custo médio − 1, e a soma das linhas = Total. O que não confere fica
   assinalado e passa para a coluna J (nota de revisão) do modelo. Um ISIN inválido não é usado.
3. Com o código de cliente, a data de referência e, se souber, a liquidez em conta, escolher
   o modelo v11.3 **limpo**. A página cria uma cópia preenchida (`<CÓDIGO>_Modelo_<data>.xlsx`)
   e recusa um modelo que já tenha posições.
4. Abrir essa cópia no Excel, esperar pelo cálculo, gravar e largar na página.

A tabela colada não traz classe, região ou setor: vêm da base de instrumentos do modelo.
Um ISIN que não esteja na base fica pendente.

## Estado

| Parte | Estado |
|---|---|
| Ler o Excel gravado (`src/extrair.js`) | Feito. Resultado igual ao extrator Python nas 5 carteiras de teste |
| Ecrã: resumo, secções, código, perfil, temas | Feito. Secções sugeridas e temas iguais ao gerador Python |
| Gerar o PowerPoint na página (`src/gerar_pptx.js`) | Feito. Igual ao gerador Python nas 5 carteiras de teste, com a marca neutra e com um pacote de marca real |
| Colar posições e preencher o modelo (`src/posicoes.js`) | Feito. Testado com uma colagem fictícia: leitura, verificações, preenchimento, recálculo (LibreOffice) e PowerPoint. Falta confirmar no Excel do banco |
| Controlo de integridade do Excel (`src/integridade.js`) | Feito. Apanha fórmula apagada, gráfico em falta, instrumento fora da tabela e classificação por IA fora das listas |
| Cálculos dentro da página | Fase 2 |

## Estrutura

- `src/index.html`: ecrã (HTML e CSS).
- `src/extrair.js`: leitura do Excel, guiada por `RELATORIO/contrato_dados_v1.json`.
- `src/regras.js`: formatação pt-PT, secções sugeridas, frase da carteira e temas.
- `src/gerar_pptx.js`: gerador do PowerPoint, porte de `RELATORIO/gerar_pptx.py`.
- `src/posicoes.js`: leitura da tabela colada, verificações e preenchimento do modelo.
- `src/integridade.js`: controlo do Excel largado (fórmulas, folhas e gráficos do modelo,
  instrumentos fora das tabelas das bases, classificações feitas por IA).
- `src/app.js`: comportamento do ecrã.
- `vendor/`: SheetJS 0.18.5 e PptxGenJS 4.0.1, com as licenças.
- `build.js`: junta tudo num único ficheiro em `dist/`.

A página é neutra, sem marca. A marca só entra no PowerPoint gerado, através de um
pacote de marca (pasta com `marca.json` e imagens PNG ou JPEG) guardado fora do repositório:

```bash
node APP/build.js --marca <pasta_da_marca> --saida <fora_do_repositorio>/Relatorio_Carteira.html
```

O script recusa gravar uma página com marca dentro do repositório.

## Montar e testar

```bash
node APP/build.js                      # cria dist/Relatorio_Carteira.html
node APP/tests/comparar_extrator.js    # extrator da página = extrator Python
python APP/tests/comparar_pptx.py      # PowerPoint da página = PowerPoint do Python
python APP/tests/test_pagina.py        # browser real, sem internet, incluindo o botão
python APP/tests/test_posicoes.py      # colar posições: leitura, verificações e modelo preenchido
python APP/tests/test_colar_ecra.py    # colar -> Excel -> recalcular -> página -> PowerPoint
python APP/tests/test_integridade.py   # ficheiros estragados de propósito são apanhados
```

O teste do browser precisa de `pip install playwright` e `playwright install chromium`.
`comparar_pptx.py` compara, diapositivo a diapositivo, formas, posições, textos (com tamanho,
negrito, itálico e cor), tabelas, dados dos gráficos e notas. Aceita `--marca` e `--pagina`
para testar uma página com marca. `test_pagina.py` verifica que a página abre sem erros, lê
as carteiras de teste pelo botão e por arrastar, que os dados coincidem com o Python, que o
botão gera o PowerPoint, que o Excel por calcular é recusado e que não há pedidos à rede. A página tem uma política de segurança que bloqueia qualquer ligação.
