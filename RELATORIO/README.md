# Relatório automático

Excel do modelo → JSON do contrato de dados → PowerPoint do relatório de reunião.

| Ficheiro | Função |
|---|---|
| `contrato_dados_v1.json` | Definição dos campos e da origem no Excel |
| `extrair.py` | Excel gravado → JSON do contrato |
| `gerar_pptx.py` | JSON do contrato → PowerPoint |
| `marcas/neutra/` | Pacote de marca neutro (sem logótipos) |
| `exemplos/` | Exemplos de dados externos (mercado, performance, produtos) |
| `tests/` | Testes com carteiras fictícias |

## Utilização

1. Preencher a carteira no modelo, abrir no Excel, deixar recalcular e gravar.
2. Extrair os dados:

```
python -m RELATORIO.extrair carteira.xlsx -o carteira.json
```

3. Gerar o PowerPoint:

```
python -m RELATORIO.gerar_pptx carteira.json --codigo JP705123 \
    --marca caminho/para/marca --externos externos.json -o pasta_de_saida
```

- `--codigo`: código de cliente. Nunca o nome. Sem código, o ficheiro fica com `CÓDIGO_CLIENTE`.
- `--marca`: pasta com `marca.json` e imagens. Sem esta opção usa a marca neutra.
  O pacote de uma instituição fica fora do repositório (por exemplo em `marcas_privadas/`, que o Git ignora).
- `--externos`: perfil MiFID, visão de mercado, performance do extrato, temas, produtos e próximos passos.
  Tudo opcional; ver `exemplos/`.
- `--incluir` e `--excluir`: forçar ou retirar secções (C1–C5, O1, O2).

O nome do ficheiro segue `<CÓDIGO>_AnaliseCarteira_<DDmmAAAA>.pptx`.

## Secções

Fixas: capa, índice, sumário, mercado, visão geral, exposição, temas, próximos passos,
notas metodológicas, disclaimer e fecho (se a marca tiver imagem).
Condicionais segundo [RELATORIO_SECOES.md](../DOCS/RELATORIO_SECOES.md):
C1 acionista, C2 obrigações via fundos, C3 obrigações diretas, C4 concentração,
C5 produto agrupado (com `produtos` nos externos), O1 performance (com `performance`),
O2 stress (quando calculado).

## Testes

```
pip install -r requirements.txt
python -m pytest RELATORIO/tests
```
