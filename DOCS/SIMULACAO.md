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

## Em falta (pedido ao utilizador)

1. Perfis de risco DMIF II do banco: nomes e regras (por exemplo, limites por classe de ativos).
2. Carteiras-modelo por perfil: produto, ISIN e peso. Origem: Fund Advisor, ETF Advisor, etc.
3. Confirmação de compliance sobre o que o relatório da simulação pode mostrar.

Sem estes dados nada é inventado: os exemplos do repositório são fictícios.
