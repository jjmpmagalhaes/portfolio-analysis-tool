"""Teste do bloco «Dados das factsheets dos fundos», de ponta a ponta, num browser sem internet.

Carteira DEMO defensiva (fictícia) -> a página lista os fundos com dados em falta e gera o pedido
para a IA -> cola-se uma tabela com valores FICTÍCIOS (como a IA a devolveria, em Markdown, com
um ISIN inválido, um fundo fora da carteira e uma linha sem data) -> pré-visualização -> aplicar:
o Excel é descarregado e o relatório usa logo os valores novos.

Depois confirma, fora da página, que o Excel descarregado:
- tem os valores nas colunas certas da Base Fundos ETF e as fórmulas intactas;
- recalcula sem erros (LibreOffice) e o extrator Python lê os mesmos valores;
- gera no Python o mesmo diapositivo de obrigações que a página gerou a partir da memória.

Uso: python APP/tests/test_fichas.py
"""
import asyncio
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook
from playwright.async_api import async_playwright
from pptx import Presentation

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from RELATORIO.extrair import extrair  # noqa: E402
from RELATORIO.gerar_pptx import gerar  # noqa: E402

PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
EXCEL = RAIZ / "TESTES" / "FIXTURES" / "DEMO_defensiva_RevRankingISIN_libreoffice.xlsx"
RECALC = next(Path("/root/.claude/skills").rglob("xlsx/scripts/recalc.py"), None)

# Valores fictícios. IE00BH04GL39 e LU0119099819 estão na carteira DEMO defensiva.
TABELA = """Segue a tabela pedida:

| ISIN | Moeda-base | Cobertura | Acumulação/Distribuição | YTM (%) | Duration (anos) | Tipo | Rating | Data | Link |
|---|---|---|---|---|---|---|---|---|---|
| IE00BH04GL39 | EUR | Não aplicável | Distribuição | 2,65% | 6,8 | Modificada | AA- | 30/11/2026 | https://exemplo.invalid/ficha-gov.pdf |
| LU0119099819 | EUR | Não aplicável | Acumulação | 3,41% (yield to worst) | 4,2 | Efetiva | A- | 31/10/2026 | https://exemplo.invalid/ficha-corp.pdf |
| LU1270846881 | EUR | Não aplicável | Distribuição | 6,0 | 2,9 | Efetiva | B+ | | não encontrado |
| LU0000000000 | EUR | | | | | | | | |
| US0378331005 | USD | Não coberta | Acumulação | | | | | 31/10/2026 | https://exemplo.invalid/fora.pdf |

Dúvidas: nenhuma (exemplo fictício)."""


def textos_c2(pptx):
    for s in Presentation(str(pptx)).slides:
        t = [sh.text_frame.text for sh in s.shapes if sh.has_text_frame]
        t += [c.text for sh in s.shapes if sh.has_table for row in sh.table.rows for c in row.cells]
        if any("Obrigações e Liquidez" in x for x in t):
            return t
    return None


async def main():
    falhas = []

    def ver(cond, texto):
        print(("OK      " if cond else "FALHOU  ") + texto)
        if not cond:
            falhas.append(texto)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        async with async_playwright() as p:
            b = await p.chromium.launch()
            ctx = await b.new_context(offline=True, accept_downloads=True)
            page = await ctx.new_page()
            erros = []
            page.on("pageerror", lambda e: erros.append(str(e)))
            await page.goto(PAGINA.as_uri())
            await page.set_input_files("#escolher", str(EXCEL))
            await page.wait_for_selector("#area:not([hidden])", timeout=60000)

            ver(await page.is_visible("#bloco-fichas"), "bloco das factsheets visível")
            estado = await page.inner_text("#fichas-estado")
            ver("por completar" in estado and "YTM e duration em 0 de" in estado, f"estado inicial ({estado[:90]}…)")
            prompt = await page.input_value("#fichas-prompt")
            ver("IE00BH04GL39" in prompt and "nunca uses valores" in prompt, "pedido para a IA com a lista dos fundos")
            await page.click("#fichas-copiar")
            for _ in range(50):  # até 5 s; a página pode esperar 1,5 s pela área de transferência
                if await page.inner_text("#fichas-copiado"):
                    break
                await page.wait_for_timeout(100)
            ver(bool(await page.inner_text("#fichas-copiado")), "botão de copiar responde")

            await page.fill("#fichas-tabela", TABELA)
            await page.dispatch_event("#fichas-tabela", "input")
            previa = await page.inner_text("#fichas-previa")
            ver("YTM 2,65%" in previa and "duration 6,8 anos" in previa, "pré-visualização com os valores")
            ver("ISIN inválido" in previa, "ISIN inválido assinalado")

            # Formato do ChatGPT: links em Markdown com texto a seguir; o tipo de yield vem de cada célula.
            md = ("| ISIN | Moeda-base | Cobertura | Acum./Dist. | YTM média em % (ou yield to worst) | Duration | Tipo | Rating | Data | Link |\n"
                  "|---|---|---|---|---|---|---|---|---|---|\n"
                  "| XX0000000010 | EUR | Não aplicável | Distribuição | 5,30% (YTM) | 4,40 | Efetiva | | 31/10/2026 | [Ficha](https://exemplo.test/a.pdf) · rating não encontrado |\n"
                  "| XX0000000028 | EUR | Não aplicável | Distribuição | 6,17% (yield to worst) | 1,34 | | | 30/11/2026 | [Ficha](https://exemplo.test/b.pdf) |\n"
                  "| XX0000000036 | EUR | | | 4,00% | 2,00 | | | 30/11/2026 | não encontrado |\n"
                  "| XX0000000044 | | Coberta para EUR | Distribuição | | | | | | não encontrado |\n")
            r = await page.evaluate("(t) => Fichas.lerTabela(t).registos", md)
            f = {x["isin"]: x for x in r}
            ver("https://exemplo.test/a.pdf" in f["XX0000000010"]["valores"]["fonte"]
                and "worst" not in f["XX0000000010"]["valores"]["fonte"], "link em Markdown guardado e YTM não marcada como YTW")
            ver("yield to worst" in f["XX0000000028"]["valores"]["fonte"], "YTW assinalada quando a célula o diz")
            ver("tipo de yield não indicado" in f["XX0000000036"]["valores"]["fonte"], "yield sem tipo assinalada")
            ver(any("sem data nem link" in a for a in f["XX0000000044"]["avisos"]), "valores sem data nem link assinalados")
            ver("falta a data da factsheet" in previa, "linha sem data: métricas ignoradas")
            ver("não está na carteira" in previa, "fundo fora da carteira assinalado")
            ver(await page.is_visible("#fichas-aplicar"), "botão aplicar visível")

            async with page.expect_download(timeout=60000) as dl:
                await page.click("#fichas-aplicar")
            d = await dl.value
            xlsx = tmp / "DEMO_fichas.xlsx"
            await d.save_as(xlsx)
            final = await page.inner_text("#fichas-final")
            ver("Escrito para 3 fundo(s)" in final, f"mensagem final ({final[:60]}…)")
            estado = await page.inner_text("#fichas-estado")
            ver("YTM e duration em 2 de" in estado, f"página atualizada sem reabrir ({estado[:80]}…)")

            async with page.expect_download(timeout=120000) as dl:
                await page.click("#gerar")
            pptx_pagina = tmp / "pagina.pptx"
            await (await dl.value).save_as(pptx_pagina)
            ver(not erros, f"sem erros de JavaScript {erros[:1]}")
            await b.close()

        # Excel descarregado: valores nas colunas certas e fórmulas intactas.
        wb = load_workbook(xlsx)
        ws = wb["Base Fundos ETF"]
        cab = {c.value: c.column_letter for c in ws[1] if c.value}
        linha = next(r for r in range(2, ws.max_row + 1) if ws[f"A{r}"].value == "IE00BH04GL39")
        v = lambda col: ws[f"{cab[col]}{linha}"].value  # noqa: E731
        ver(v("YTM média") == 0.0265 and v("Duration") == 6.8 and v("Tipo de duration") == "Modificada",
            f"Base Fundos ETF: YTM {v('YTM média')}, duration {v('Duration')}")
        ver("exemplo.invalid/ficha-gov.pdf" in str(v("Fonte")) and str(v("Data da fonte"))[:10] == "2026-11-30", "fonte com link e data")
        ver(str(ws[f"{cab['Estado do look-through']}{linha}"].value).startswith("="), "fórmulas da tabela intactas")
        sem_data = next(r for r in range(2, ws.max_row + 1) if ws[f"A{r}"].value == "LU1270846881")
        ver(ws[f"{cab['YTM média']}{sem_data}"].value is None and ws[f"{cab['Moeda-base']}{sem_data}"].value == "EUR",
            "sem data: moeda escrita, YTM não")

        out = json.loads(subprocess.run([sys.executable, str(RECALC), str(xlsx), "300"], capture_output=True, text=True).stdout)
        ver(out.get("status") == "success" and out.get("total_errors") == 0, "recálculo sem erros")
        dados = extrair(xlsx)
        f = {x["isin"]: x for x in dados["fundos"]}
        ver(f["LU0119099819"]["ytm_media"] == 0.0341 and f["LU0119099819"]["data_fonte"] == "2026-10-31", "extrator Python lê os valores")
        pptx_py = gerar(dados, codigo="DEMO02", pasta=tmp)
        a, b2 = textos_c2(pptx_pagina), textos_c2(pptx_py)
        ver(a is not None and a == b2, "diapositivo de obrigações: página (memória) = Python (Excel recalculado)")
        ver(any("YTM média ponderada" in x for x in (a or [])), "relatório com YTM média ponderada")

    print("\ntudo certo" if not falhas else f"\n{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
