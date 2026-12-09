"""Teste do ecrã «Colar posições», de ponta a ponta, num browser sem internet.

Colar a tabela fictícia -> ver verificações -> criar o Excel -> recalcular (LibreOffice,
em vez do Excel) -> largar o Excel na página -> gerar o PowerPoint.

Uso: python APP/tests/test_colar_ecra.py [pasta_para_capturas]
"""
import asyncio
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright
from pptx import Presentation

RAIZ = Path(__file__).resolve().parents[2]
PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
COLAGEM = RAIZ / "TESTES" / "FIXTURES" / "POSICOES_colagem_ficticia.txt"
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx"
RECALC = Path("/root/.claude/skills/synced/8d611721-0abe-4401-abb2-010c2ace5414_316738c7-7c26-4ce1-9e56-a9a1d3f91fae/xlsx/scripts/recalc.py")


async def main(capturas):
    pasta = Path(tempfile.mkdtemp())
    falhas = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(offline=True, accept_downloads=True, viewport={"width": 1440, "height": 1000})
        page = await ctx.new_page()
        rede, erros = [], []
        page.on("request", lambda r: rede.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
        page.on("pageerror", lambda e: erros.append(str(e)))
        await page.goto(PAGINA.as_uri())
        texto = COLAGEM.read_text(encoding="utf-8")
        await page.evaluate("""(t) => { const dt = new DataTransfer(); dt.setData("text/plain", t);
            document.getElementById("colar").dispatchEvent(new ClipboardEvent("paste", {clipboardData: dt, bubbles: true, cancelable: true})); }""", texto)
        resumo = await page.inner_text("#resumo-colagem")
        print("Resumo:", resumo)
        caixa = await page.input_value("#colar")
        if caixa or "6 posições" not in resumo:
            falhas.append("colagem")
        await page.fill("#codigo-colar", "teste01")
        await page.fill("#liquidez-colar", "5.000,00")
        if capturas:
            await page.screenshot(path=str(capturas / "colar_1.png"), full_page=True)
        async with page.expect_download(timeout=120000) as dl:
            await page.set_input_files("#modelo-colar", str(MODELO))
        d = await dl.value
        print("Excel criado:", d.suggested_filename, "|", await page.inner_text("#estado-modelo"))
        if not d.suggested_filename.startswith("TESTE01_Modelo_"):
            falhas.append("nome do Excel")
        xl = pasta / d.suggested_filename
        await d.save_as(xl)
        r = subprocess.run([sys.executable, str(RECALC), str(xl), "180"], capture_output=True, text=True)
        print("Recálculo LibreOffice:", '"status": "success"' in r.stdout)
        await page.set_input_files("#escolher", str(xl))
        await page.locator("#info-ficheiro", has_text=xl.name).wait_for(timeout=120000)
        print("Total na página:", await page.inner_text("#total"), "| código:", await page.input_value("#codigo"))
        async with page.expect_download(timeout=120000) as dl2:
            await page.click("#gerar")
        ppt = await dl2.value
        prs = Presentation(await ppt.path())
        print("PowerPoint:", ppt.suggested_filename, len(prs.slides), "diapositivos")
        if capturas:
            await page.screenshot(path=str(capturas / "colar_2.png"), full_page=True)
        if not ppt.suggested_filename.startswith("TESTE01_AnaliseCarteira_"):
            falhas.append("nome do PowerPoint")
        if (await page.inner_text("#total")) != "€124.187":  # 124.186,50 arredonda para cima, como o Excel
            falhas.append("total")
        print("Pedidos à rede:", rede or "nenhum", "| erros:", erros or "nenhum")
        if rede or erros:
            falhas.append("rede/erros")
        await b.close()
    print("\nRESULTADO:", "tudo certo" if not falhas else f"falhas: {falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    c = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if c:
        c.mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(main(c)))
