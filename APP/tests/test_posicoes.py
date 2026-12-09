"""Teste de «Colar posições»: leitura da tabela colada e preenchimento do modelo.

Corre dentro do browser real (a página montada), com a colagem fictícia de
TESTES/FIXTURES/POSICOES_colagem_ficticia.txt e o modelo limpo v11.3:

1. Leitura: 6 posições, ligações retiradas, ISIN errado detetado, soma = Total.
2. Preenchimento: Importação A:J e R6, data nas Instruções, fórmulas intactas.
3. Pré-teste com LibreOffice: recalcula a cópia preenchida e o extrator Python lê-a.
   (O teste que conta é o Excel: abrir, gravar e largar na página.)

Uso: python APP/tests/test_posicoes.py   (depois de `node APP/build.js`)
"""
import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook
from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from RELATORIO.extrair import extrair  # noqa: E402

PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
COLAGEM = RAIZ / "TESTES" / "FIXTURES" / "POSICOES_colagem_ficticia.txt"
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx"
RECALC = Path("/root/.claude/skills/synced/8d611721-0abe-4401-abb2-010c2ace5414_316738c7-7c26-4ce1-9e56-a9a1d3f91fae/xlsx/scripts/recalc.py")

falhas = []


def verificar(cond, texto):
    print(("OK      " if cond else "FALHOU  ") + texto)
    if not cond:
        falhas.append(texto)


async def no_browser():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await (await b.new_context(offline=True)).new_page()
        erros = []
        page.on("pageerror", lambda e: erros.append(str(e)))
        await page.goto(PAGINA.as_uri())
        lida = await page.evaluate("(t) => Posicoes.lerColagem(t)", COLAGEM.read_text(encoding="utf-8"))
        b64 = await page.evaluate(
            """async ([t, m]) => {
                const c = Posicoes.lerColagem(t);
                const bytes = Uint8Array.from(atob(m), (x) => x.charCodeAt(0));
                const out = await Posicoes.preencherModelo(bytes, c, { codigo: "TESTE01", liquidez: 5000 }, JSZip);
                let s = ""; for (const x of out) s += String.fromCharCode(x);
                return btoa(s);
            }""",
            [COLAGEM.read_text(encoding="utf-8"), base64.b64encode(MODELO.read_bytes()).decode()],
        )
        # O modelo já preenchido tem de ser recusado (não misturar carteiras).
        recusa = await page.evaluate(
            """async ([t, m]) => {
                const c = Posicoes.lerColagem(t);
                try { await Posicoes.preencherModelo(Uint8Array.from(atob(m), (x) => x.charCodeAt(0)), c, {}, JSZip); return "aceitou"; }
                catch (e) { return e.message; }
            }""",
            [COLAGEM.read_text(encoding="utf-8"), b64],
        )
        # Formatos reais da linha Total: palavra noutra coluna (texto) e célula fundida (HTML).
        linhas_txt = COLAGEM.read_text(encoding="utf-8").strip().split("\n")
        variantes = {}
        variantes["texto"] = await page.evaluate("(t) => Posicoes.lerColagem(t)",
            "\n".join(linhas_txt[:-1] + ["\t" * 11 + "Total\t119.186,50€\t\t"]))
        variantes["texto_curto"] = await page.evaluate("(t) => Posicoes.lerColagem(t)",
            "\n".join(linhas_txt[:-1] + ["\tTotal\t119.186,50€\t"]))
        html = "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l.split("\t")) + "</tr>" for l in linhas_txt[:-1]) \
            + '<tr><td colspan="11"></td><td>Total</td><td>119.186,50€</td><td></td><td></td></tr></table>'
        variantes["html"] = await page.evaluate("([t, h]) => Posicoes.lerColagem(t, h)", ["", html])
        await b.close()
        return lida, base64.b64decode(b64), recusa, erros, variantes


def main():
    lida, preenchido, recusa, erros, variantes = asyncio.run(no_browser())
    linhas = lida["linhas"]

    # 1. Leitura
    verificar(len(linhas) == 6, f"6 posições lidas ({len(linhas)})")
    verificar("clientId" not in json.dumps(lida) and "http" not in json.dumps(lida), "ligações e identificadores retirados")
    verificar(abs(lida["soma"] - 119186.50) < 0.005 and lida["total"] == 119186.5 and not lida["avisos"], "soma das posições = Total (119.186,50 €)")
    verificar(linhas[0]["custo"] == 8.5 and linhas[0]["quantidade"] == 1000 and abs(linhas[0]["variacao"] - 0.6706) < 1e-9,
              "números: custo com ponto, quantidade com milhares, variação em fração")
    verificar(linhas[5]["isin"] == "" and not linhas[5]["ok"] and "inválido" in linhas[5]["notas"][0], "ISIN errado detetado e não usado")
    verificar(all(l["ok"] for l in linhas[:5]), "as outras 5 linhas passam nas verificações")
    verificar(any("pence" in n for n in linhas[4]["notas"]), "linha em GBX assinalada")
    verificar(lida["data_referencia"] == "2026-12-09", "data de referência = cotação mais recente")
    verificar(recusa.startswith("O modelo já tem posições"), "modelo já preenchido é recusado")
    for nome, v in variantes.items():
        verificar(len(v["linhas"]) == 6 and v["total"] == 119186.5 and not v["avisos"],
                  f"linha Total fora da 1.ª coluna ({nome}): 6 posições e Total lido")
    verificar(not erros, f"sem erros na página {erros}")

    # 2. Preenchimento (valores e fórmulas)
    pasta = Path(tempfile.mkdtemp())
    saida = pasta / "TESTE01_Modelo.xlsx"
    saida.write_bytes(preenchido)
    wb = load_workbook(saida)
    imp, ins, liq = wb["Importação"], wb["Instruções"], wb["Liquidez"]
    verificar([imp[f"{c}2"].value for c in "ABCDEFGH"] == ["SoFi Technologies Inc", "US83406F1021", "USD", 1000, 8.5, 13064, 0.6706, "SOFI"],
              "Importação linha 2 (A:H) com os valores certos")
    verificar(imp["B7"].value is None and imp["H7"].value == "EXIE" and "inválido" in imp["J7"].value, "linha com ISIN errado: B vazio, nota em J")
    verificar(imp["R6"].value == 119186.5, "R6 = total dos títulos")
    verificar(str(imp["K2"].value).startswith("=IF(") and str(imp["L8"].value).startswith("=IF("), "fórmulas das colunas K e L intactas")
    verificar(ins["J5"].value is not None and ins["J5"].value.date().isoformat() == "2026-12-09", "data de referência nas Instruções")
    verificar(ins["D8"].value == "Saldos fornecidos" and ins["D9"].value == 5000 and ins["J8"].value == 124186.5, "liquidez e total da carteira nas Instruções")
    verificar(liq["C7"].value == 5000 and liq["B7"].value == "EUR", "saldo na folha Liquidez")
    nomes = [n for n in __import__("zipfile").ZipFile(saida).namelist()]
    verificar(not any(n.endswith("/") for n in nomes) and sum("chart" in n and n.endswith(".xml") for n in nomes) >= 5,
              "ZIP sem pastas e com os gráficos do modelo")

    # 3. Pré-teste: recalcular com LibreOffice e ler com o extrator
    calc = pasta / "TESTE01_recalculado.xlsx"
    shutil.copy(saida, calc)
    r = subprocess.run([sys.executable, str(RECALC), str(calc), "180"], capture_output=True, text=True)
    print("     recálculo:", r.stdout.strip()[:200])
    d = extrair(calc)
    tot = d["resumo"]["valor_total"]["valor"]
    verificar(abs(tot - 124186.5) < 0.01, f"extrator: valor total = 124.186,50 € ({tot})")
    verificar(len([p for p in d["posicoes"] if p.get("instrumento") != "Liquidez"]) == 6, "extrator: 6 títulos")
    print(f"     pendências: {d['pendencias']['resumo']['valor']}")

    print("\nRESULTADO:", "tudo certo" if not falhas else f"{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
