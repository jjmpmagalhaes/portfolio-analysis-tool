# Relatório automático

Gera os dados do relatório de reunião a partir de um Excel do modelo.

| Ficheiro | Função |
|---|---|
| `contrato_dados_v1.json` | Definição dos campos e da origem no Excel |
| `extrair.py` | Excel gravado → JSON do contrato |
| `tests/` | Testes com carteiras fictícias |

## Utilização

1. Preencher a carteira no modelo, abrir no Excel, deixar recalcular e gravar.
2. Na pasta do repositório:

```
python -m RELATORIO.extrair caminho/carteira.xlsx -o carteira.json
```

## Testes

```
pip install -r requirements.txt
python -m pytest RELATORIO/tests
```

Os testes usam os ficheiros fictícios de `TESTES/FIXTURES`.
