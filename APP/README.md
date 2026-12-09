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
4. «Guardar dados (.json)» grava os dados e as escolhas. A geração do PowerPoint
   nesta página é o passo seguinte da fase 1.

## Estado

| Parte | Estado |
|---|---|
| Ler o Excel gravado (`src/extrair.js`) | Feito. Resultado igual ao extrator Python nas 5 carteiras de teste |
| Ecrã: resumo, secções, código, perfil, temas | Feito. Secções sugeridas e temas iguais ao gerador Python |
| Gerar o PowerPoint na página | Por fazer (passo 3 da fase 1) |
| Cálculos dentro da página | Fase 2 |

## Estrutura

- `src/index.html`: ecrã (HTML e CSS).
- `src/extrair.js`: leitura do Excel, guiada por `RELATORIO/contrato_dados_v1.json`.
- `src/regras.js`: formatação pt-PT, secções sugeridas, frase da carteira e temas.
- `src/app.js`: comportamento do ecrã.
- `vendor/`: SheetJS 0.18.5 e PptxGenJS 4.0.1, com as licenças.
- `build.js`: junta tudo num único ficheiro em `dist/`.

A página é neutra, sem marca. A marca só entra no PowerPoint gerado, através de um
pacote de marca guardado fora do repositório.

## Montar e testar

```bash
node APP/build.js                      # cria dist/Relatorio_Carteira.html
node APP/tests/comparar_extrator.js    # extrator da página = extrator Python
python APP/tests/test_pagina.py        # browser real, sem internet
```

O teste do browser precisa de `pip install playwright` e `playwright install chromium`.
Verifica: a página abre sem erros, lê as carteiras de teste pelo botão e por arrastar,
os dados gravados coincidem com o Python, o Excel por calcular é recusado e não há
pedidos à rede. A página tem uma política de segurança que bloqueia qualquer ligação.
