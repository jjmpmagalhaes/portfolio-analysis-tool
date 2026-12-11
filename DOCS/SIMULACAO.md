# Simulação de carteira para clientes novos (v1.5)

Pedido do responsável (2026-12-10): montar uma carteira para um cliente novo, escolhendo
produtos, e obter os mesmos dashboards e o mesmo relatório que numa carteira existente.

## Decisões (2026-12-10)

| # | Tema | Decisão |
|---|---|---|
| 1 | Cálculos | **Excel validado** (v11.3 RevPromptIA). A página monta o modelo com a carteira simulada; o colega abre no Excel, grava e larga na página. Os cálculos passam para a página mais tarde (Fase 2). |
| 2 | Escolha dos produtos | **Carteiras-modelo por perfil de risco** (perfis do banco segundo a DMIF II), sempre editáveis pelo colega. As carteiras-modelo são criadas com as ferramentas do banco (Fund Advisor, ETF Advisor, etc.). |
| 3 | Montantes | **Montante total + percentagem por produto.** |
| 4 | Compliance | **Ainda não foi falado.** Regras prudentes até haver resposta: relatório marcado «Simulação ilustrativa»; sem performance, ganhos, valias nem rentabilidades passadas; nota de que não é recomendação personalizada nem garantia. |

## Fluxo previsto

1. Na página: escolher o perfil de risco → aparece a carteira-modelo desse perfil.
2. Indicar o montante total; ajustar produtos e percentagens (somam 100%).
3. A página verifica os limites do perfil e preenche o modelo limpo (como em «Colar posições»).
4. Abrir no Excel, gravar, largar na página → dashboards e PowerPoint, marcado «Simulação ilustrativa».

## Onde ficam os dados do banco

Perfis de risco e carteiras-modelo são informação interna do banco: ficam **fora do repositório**,
num ficheiro de configuração (como o pacote de marca), embutido na página BiG ao montar.
O repositório só tem um exemplo fictício, para os testes.

## Prova de conceito (2026-12-10): o Excel validado calcula uma simulação

Carteira fictícia de 250 000 € (5 instrumentos da base do modelo + 10% de liquidez) escrita no modelo
limpo RevPromptIA só com nome, ISIN, moeda e valor (sem quantidade, custo nem variação). Recalculado no
LibreOffice: 321 803 fórmulas, 0 erros. Composição, concentração e pesos certos; mais/menos-valia n.d.
(não zero); 0 pendências críticas e 5 revisões recomendadas (quantidade e custo em falta, normais numa
simulação). O stress total fica n.d. quando há fundos mistos sem composição: é a regra do modelo.
Teste automático: `APP/tests/test_simulacao.py`.

## Configuração (perfis e carteiras-modelo)

Ficheiro JSON fora do repositório (exemplo fictício em `TESTES/FIXTURES/SIMULACAO_config_ficticia.json`):

- `fonte`, `data`: origem da informação e data.
- `perfis`: `id`, `nome`, `subtitulo`, `pontuacao` [mín, máx] do questionário, `descricao`, `nota`,
  `limites` por classe {classe: [mín, máx]} em fração. **Só o que o banco definir**; vazio = sem controlo.
- `carteiras_modelo`: {id do perfil: [{nome, isin, moeda, classe, peso, fonte}]}; liquidez sem ISIN.
- `bases` (opcional): `{nota, data, ativos: [...], fundos: [...]}`. Cada linha é um objeto com os
  **nomes das colunas** da Base ativos (`tblbaseativos`) ou da Base Fundos ETF (`tblBaseFundosETF`).
  Só colunas de dados: uma coluna calculada é recusada. Datas em `AAAA-MM-DD`.

`APP/src/simulacao.js`: `validarConfig`, `verificar` (soma 100%, ISIN, classe, moeda, limites do perfil)
e `paraModelo` (valor = total × percentagem; o arredondamento vai para a maior linha). O preenchimento
usa `Posicoes.preencherModelo` com `origem: "simulacao"` (Instruções!D5 «… · simulação ilustrativa»).

## Perfis do BiG (recebidos em 2026-12-10)

Cinco perfis DMIF II com pontuação do questionário: Conservador 0–24, Moderado 25–41, Equilibrado 42–62,
Dinâmico 63–83, Agressivo 84–117, e a descrição de cada um. Guardados fora do repositório.
**O perfil é indicativo** (confirmado em 2026-12-10): não impede nenhum produto nem classe (ex.: ações
diretas num perfil conservador, se a equipa achar que faz sentido). A página mostra o perfil e a sua
descrição como contexto; não bloqueia nem avisa por limites. O campo `limites` fica vazio.

## Carteiras-modelo (decisão de 2026-12-10)

- Fonte: PDF do Fund Advisor (Conservador, Equilibrado, Agressivo), tabela «Nova Alocação»: fundo, SFDR,
  peso, moeda, estratégia e geografia. **Não trazem ISIN**: o ISIN (classe do fundo que o banco usa) tem de
  ser indicado pelo utilizador. Copiar a tabela do PDF não funciona (texto desformatado).
- Moderado = 50% Conservador + 50% Equilibrado; Dinâmico = 50% Equilibrado + 50% Agressivo
  (`{"mistura": [...]}` na configuração; o mesmo fundo soma os pesos). Indicado pelo utilizador.
- Classe para a verificação na página: «Equity…» = Ações; «Bond…» e «Securitised Credit» = Obrigações.
  A classificação final é a do modelo, pela Base ativos.
- Atualização: quando o Fund Advisor muda, o banco envia um email; o utilizador avisa e a configuração
  (fora do repositório) é atualizada e a página BiG montada de novo. A página mostra a data das
  carteiras-modelo e avisa se tiverem mais de 120 dias.
- Verificação feita: Conservador soma 100% com 80% obrigações e 20% ações, como o gráfico «Classe de
  Ativos Agregada» do PDF; Equilibrado e Agressivo somam 100%.

## ISIN das carteiras-modelo (2026-12-10)

O Fund Advisor não traz ISIN. Foram procurados ISIN **candidatos** em fontes públicas (fichas e
documentos das gestoras, Morningstar, FT), com a regra: classe de retalho em EUR quando existe, de
acumulação, coberta quando o nome no PDF indica cobertura. Cada linha da configuração guarda
`isin_estado: "candidato: confirmar na plataforma do banco"`, `isin_fonte` e `isin_alternativa`.
A página avisa que os ISIN são candidatos. **Têm de ser confirmados na plataforma** (classe
realmente usada pelo banco) antes de uso com clientes.

## Ecrã «Simular carteira» (2026-12-10)

- Página montada com `--simulacao <config.json>`: lista de perfis, descrição e pontuação, fonte e
  data das carteiras-modelo. Sem configuração: sem perfis, linhas à mão.
- Mistura regulável: com duas carteiras, mudar uma percentagem acerta a outra para somar 100%.
- Cada célula editada atualiza só valores e resumo (o cursor não salta).
- Erros (`Simulacao.verificar`) bloqueiam o botão; os limites por perfil só geram avisos e só
  se existirem na configuração (o BiG não tem).
- Excel: `<código>_Simulacao_<DDmmAAAA>.xlsx`, D5 «<código> · simulação ilustrativa».
- Liquidez: a simulação define-a. Sem linha de liquidez, fica 0 confirmado (D8 «Saldos
  fornecidos», D9 = 0), nunca «Por confirmar».
- Os fundos que não estão nas bases do modelo têm de ser classificados pelo prompt da IA antes
  de largar o Excel (o ecrã di-lo no passo final). Primeiro teste no banco (2026-12-10): sem esse
  passo, 10 de 10 fundos ficaram «Não classificado», como esperado pela verificação de integridade.

### Bases dos fundos das carteiras-modelo (feito em 2026-12-10)

Os fundos das carteiras-modelo são sempre os mesmos 12. Foram classificados uma vez com o prompt da
IA (ficheiro FUNDOS_MODELO), revistos, e as linhas ficaram em `bases` na configuração do banco (fora
do repositório). Ao criar a simulação, a página (`Posicoes.preencherModelo`, `extras.bases`):

- acrescenta as linhas no fim da tabela e alarga a tabela (Base ativos e Base Fundos ETF);
- escreve só as colunas de dados; as colunas calculadas recebem a fórmula da própria tabela
  (`calculatedColumnFormula`) com a linha certa; o estilo vem da última linha;
- não mexe em ISIN que já estão na base;
- diz no ecrã quantos fundos acrescentou e quais continuam por classificar (só esses precisam da IA).

Decisões do utilizador na revisão (2026-12-10):

- Região: China → Emergentes; Japão → Outros. Motivo: a Base ativos aceita «Japão» e «China», mas a
  nota de validação e a distribuição por região do Excel v11.3 só conhecem EUA, Europa, Reino Unido,
  Emergentes, Global e Outros; Japão e China ficavam «Por classificar» (divergência registada em IDEAS.md).
- Setor: Threadneedle Global Focus e Schroder Euro Credit Conviction SD → Diversificado.
- Cobertura cambial e acumulação/distribuição pela classe do ISIN candidato (a confirmar na plataforma).
- Subtipo pela classe económica (Fundo acionista / Fundo obrigacionista): a IA escreveu «Fundo de
  investimento», fora da lista do modelo.

Observado no ficheiro da IA: nas 12 linhas novas da Base Fundos ETF não ficaram as fórmulas das
colunas calculadas (Linha da base, Estado e Modo do look-through, Data da composição, Nota). A página
escreve-as; no fluxo das posições coladas com IA isto pode repetir-se (ver ROADMAP).

Verificado (2026-12-10): Moderado e Dinâmico de 300.000 € criados na página BiG → recálculo sem
erros → 0 «Não classificado», regiões sem «Por classificar», 0 pendências críticas, PowerPoint
gerado na página. Teste fictício em `test_simulacao.py` (fundo XX0000000010).
- Teste: `APP/tests/test_simular_ecra.py`.

## Em falta (pedido ao utilizador)

1. Confirmar na plataforma os 12 ISIN candidatos.
3. Confirmação de compliance sobre o que o relatório da simulação pode mostrar.

## Próximos passos

1. Ecrã «Simular carteira» na página: feito (2026-12-10).
2. Relatório em modo simulação: feito (2026-12-11). Regras em RELATORIO_SECOES.md §5.
3. Realocação a partir da carteira atual (ROADMAP).

### Limitação conhecida: exposição cambial dos fundos

A Base Fundos ETF dos 12 fundos não tem a **moeda-base** preenchida (a IA deixou-a vazia e não há
fonte registada). Sem moeda-base, a exposição cambial só conta fundos cuja classe está noutra moeda
(ex.: classes em USD). Fundos globais em classe EUR não coberta (ex.: Threadneedle Global Focus)
têm exposição ao USD que não é contada: a exposição cambial da simulação é um mínimo. Correção:
preencher a moeda-base com a ficha de cada fundo (pendente).

Sem estes dados nada é inventado: os exemplos do repositório são fictícios.
