# Instruções para uma IA preencher o modelo

Como pedir a uma IA autorizada pelo banco (por exemplo, o Copilot com a conta do trabalho)
que preencha o **modelo v11.3 limpo** com a **tabela de posições** copiada da plataforma. Estado: **em teste** (2026-12-09). Não está validado.

Antes de usar:

- Usar apenas a IA autorizada pelo banco.
- Colar a tabela só como texto (Ctrl+Shift+V): a cópia da plataforma traz, escondidas,
  ligações com o número do cliente.
- Nunca enviar o nome do cliente. Usar só o código de cliente.
- Depois, largar o Excel devolvido na página: a página confirma se está calculado e mostra
  as pendências. Rever sempre as classificações feitas pela IA.

---

## Texto a colar na IA

Com o modelo **v11.3 RevIA** (as regras estão dentro do ficheiro, na folha «Instruções IA»):

```text
Segue as instruções da folha «Instruções IA» do Excel em anexo e devolve o ficheiro
preenchido.
Código de cliente: <CÓDIGO>
Liquidez em conta (EUR): <valor, ou «não indicado»>
Tabela de posições:
<colar aqui a tabela copiada da plataforma, com Ctrl+Shift+V (só texto)>
```

Com um modelo sem essa folha, colar também o conteúdo da secção seguinte.

## Conteúdo da folha «Instruções IA»

Fonte única do texto da folha: `MODELOS/criar_rev_ia.py` lê este bloco.

```text
INSTRUÇÕES PARA UMA IA PREENCHER ESTE MODELO
Preenche uma cópia deste ficheiro com a tabela de posições indicada na conversa.
Devolve o ficheiro .xlsx preenchido.

REGRAS OBRIGATÓRIAS
1. Escreve só nas células indicadas abaixo. Não alteres fórmulas, folhas, nomes, tabelas,
   formatos, validações nem gráficos. Não acrescentes nem apagues folhas, linhas ou colunas.
2. Não inventes dados. Se não souberes um valor com segurança, deixa a célula vazia e
   explica na nota indicada.
3. Números como números, não como texto. Percentagens em decimal (89,77% -> 0,8977).
4. Nunca escrevas o nome do cliente em lado nenhum.
5. O nome do ficheiro devolvido é <CÓDIGO>_Modelo_<DDMMAAAA>.xlsx.

1) FOLHA «Importação» — uma linha por posição, a partir da linha 2
   A Nome | B ISIN (só se tiver 12 caracteres e for válido; senão vazio) | C Moeda
   D Quantidade | E Custo médio (na moeda da tabela; GBX = pence) | F Valor atual EUR
   G Variação % (decimal) | H Código original (ticker) | I vazio | J Nota de revisão
   W Observações de origem: praça, tipo de ativo, cotação e data/hora da tabela.
   R6: total dos títulos (a linha «Total» da tabela).
   A linha «Total» NÃO é uma posição.
   Não escrevas nas colunas K, L, M, U e V (têm fórmulas).

2) FOLHA «Liquidez» — só se eu indicar saldos, a partir da linha 7
   A Descrição | B Moeda | C Valor | E Data | F Fonte | I Contravalor EUR (se indicado).
   Não escrevas em D, G, H e J.

3) FOLHA «Instruções»
   D5 código de cliente | J5 e D7 data de referência (data da tabela)
   D8 «Saldos fornecidos» se eu indicar a liquidez; senão deixa «Por confirmar»
   D9 total da liquidez (se indicado) | J8 total da carteira = títulos + liquidez (se indicado).

4) FOLHA «Base ativos» — só para os ISIN da carteira que AINDA NÃO estão na coluna A
   Acrescenta uma linha por ISIN a partir da primeira linha vazia:
   A ISIN | B Código original (ticker) | C Nome normalizado
   D Tipo de instrumento: Ação, Obrigação, Fundo, ETF, Liquidez, Produto estruturado,
     Depósito ou Outro (na tabela: A = Ação, ETF = ETF, UP = Fundo)
   E Classe económica: Ações, Obrigações, Liquidez, Alternativos, Imobiliário, Misto,
     Outros ou Não classificado
   F Setor: usa um dos já existentes na coluna F (por exemplo Tecnologia, Financeiro,
     Indústria, Saúde, Diversificado)
   G Tema (opcional) | H Região: EUA, Europa, Japão, China, Global, Emergentes, Outros,
     Não classificado ou Não aplicável
   I País (da empresa, não do ISIN: um ISIN «US…» pode ser de uma empresa europeia)
   J Moeda | K Emitente
   L Fonte: escreve sempre «Classificação por IA (<nome da IA>), a confirmar»
   M Data da fonte: data de hoje
   P Subtipo: Ação ordinária, ADR, Equity REIT, Mortgage REIT, ETF acionista,
     ETF obrigacionista, Fundo acionista, Fundo obrigacionista, Fundo misto,
     Obrigação corporate, Obrigação soberana, Produto estruturado, Outro, Note ou
     Nota estruturada
   Não escrevas em N, O, Q, R, S e T (têm fórmulas).
   IMPORTANTE: a Base ativos é uma tabela do Excel (tblbaseativos) que termina na última
   linha preenchida. As linhas novas têm de ficar DENTRO da tabela, senão o modelo não as
   vê: alarga a tabela para as incluir e copia para cada linha nova as fórmulas das
   colunas N, O, Q, R, S e T da linha de cima, ajustando o número da linha.
   Se não conseguires alargar a tabela, diz isso claramente no fim.

5) FOLHA «Base Fundos ETF» — só para fundos e ETF que ainda não estão na coluna A
   A ISIN | B Categoria | C Gestora | D Ativa, Passiva ou PENDENTE | E Benchmark
   F Moeda da unidade | G Moeda-base | H Cobertura cambial («Não» ou «Sim, para EUR»)
   I Acumulação, Distribuição ou PENDENTE | J TER | L Fonte (como na Base ativos)
   W Data da fonte. Não escrevas em K, M, N, X e Y (têm fórmulas).
   Tal como na Base ativos, as linhas novas têm de ficar DENTRO da tabela tblBaseFundosETF:
   alarga-a e copia as fórmulas das colunas K, M, N, X e Y da linha de cima.

NO FIM, além do ficheiro, escreve uma lista curta:
- posições escritas e total;
- instrumentos acrescentados às bases, com as classificações que tens menos certeza;
- tudo o que deixaste vazio e porquê.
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

Se algum destes pontos falhar, usar a opção «Colar posições» da página, que preenche as
posições sem mexer nas fórmulas.
