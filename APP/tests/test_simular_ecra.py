"""Teste do ecrã «Simular carteira» (v1.5), com a configuração FICTÍCIA do repositório.

Constrói uma página com `--simulacao TESTES/FIXTURES/SIMULACAO_config_ficticia.json` (numa pasta
temporária, fora do repositório) e confirma, como um utilizador faria:
- o perfil carrega a carteira-modelo, com valores em € a partir do montante;
- a mistura (perfil «crescimento») é regulável e a outra parte acompanha;
- uma soma diferente de 100% bloqueia a criação do Excel;
- o Excel criado tem a simulação marcada no modelo (D5) e as linhas na Importação;
- a página neutra (sem configuração) deixa acrescentar produtos à mão.

Uso: python APP/tests/test_simular_ecra.py   (precisa de node e do Playwright)
"""
import asyncio
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook
from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "TESTES" / "FIXTURES" / "SIMULACAO_config_ficticia.json"
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevPromptIA.xlsx"
NEUTRA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"


async def main():
    falhas = []

    def ver(cond, texto):
        print(("OK      " if cond else "FALHOU  ") + texto)
        if not cond:
            falhas.append(texto)

    with tempfile.TemporaryDirectory() as tmp:
        pagina = Path(tmp) / "pagina_simulacao.html"
        subprocess.run(["node", str(RAIZ / "APP" / "build.js"), "--simulacao", str(CONFIG), "--saida", str(pagina)],
                       check=True, capture_output=True)
        async with async_playwright() as p:
            b = await p.chromium.launch()
            page = await b.new_page(accept_downloads=True)
            erros = []
            page.on("pageerror", lambda e: erros.append(str(e)))
            await page.goto(pagina.as_uri())

            opcoes = await page.locator("#sim-perfil option").all_inner_texts()
            ver(len(opcoes) == 4 and "Intermédio (fictício)" in opcoes, f"perfis da configuração na lista ({len(opcoes) - 1})")

            await page.fill("#sim-total", "250.000")
            await page.press("#sim-total", "Tab")  # como o utilizador: escrever e mudar de campo
            await page.select_option("#sim-perfil", "intermedio")
            linhas = page.locator("#sim-linhas tr")
            ver(await linhas.count() == 6, "carteira-modelo «intermédio» com 6 linhas")
            valor1 = await linhas.nth(0).locator("td").nth(5).inner_text()
            ver(valor1.replace(" ", " ") in ("62.500,00", "62 500,00"), f"25% de 250.000 € = 62.500,00 ({valor1})")
            resumo = await page.inner_text("#sim-resumo")
            ver("100%" in resumo and "Ações 35%" in resumo, f"resumo por classe ({resumo})")
            ver(await page.is_enabled("#sim-criar"), "soma 100%: pode criar o Excel")

            # Soma errada bloqueia
            pct = linhas.nth(0).locator("input[aria-label='Percentagem']")
            await pct.fill("30")
            await pct.press("Tab")
            ver(not await page.is_enabled("#sim-criar"), "soma 105%: botão bloqueado")
            ver("100" in await page.inner_text("#sim-problemas"), "erro da soma explicado")
            pct = page.locator("#sim-linhas tr").nth(0).locator("input[aria-label='Percentagem']")
            await pct.fill("25")
            await pct.press("Tab")
            ver(await page.evaluate("document.activeElement.getAttribute('aria-label')") == "Retirar Vanguard S&P 500 ETF"
                or await page.evaluate("document.activeElement.tagName") != "BODY", "o cursor segue para o campo seguinte")

            # Criar o Excel
            await page.fill("#sim-codigo", "sim001")
            async with page.expect_file_chooser() as fc:
                await page.click("#sim-criar")
            async with page.expect_download(timeout=60000) as dl:
                await (await fc.value).set_files(str(MODELO))
            d = await dl.value
            ver(d.suggested_filename.startswith("SIM001_Simulacao_"), f"nome do ficheiro ({d.suggested_filename})")
            f = Path(tmp) / "sim.xlsx"
            await d.save_as(f)
            ver(not await page.is_hidden("#sim-final"), "passo seguinte mostrado")

            # Mistura regulável
            await page.select_option("#sim-perfil", "crescimento")
            ver(await page.is_visible("#sim-mistura"), "mistura visível no perfil «crescimento»")
            entradas = page.locator("#sim-mistura input")
            ver(await entradas.count() == 2, "duas carteiras na mistura")
            await entradas.nth(0).fill("70")
            await entradas.nth(0).dispatch_event("change")
            outra = await page.locator("#sim-mistura input").nth(1).input_value()
            ver(outra == "30", f"a outra parte acompanha (30 = {outra})")
            resumo = await page.inner_text("#sim-resumo")
            ver("100%" in resumo, f"mistura soma 100% ({resumo})")
            ver(not erros, f"sem erros de JavaScript ({erros[:1]})")

            # Página neutra: sem perfis, linhas à mão
            page2 = await b.new_page()
            await page2.goto(NEUTRA.as_uri())
            ver(await page2.is_disabled("#sim-perfil"), "página neutra: sem perfis")
            await page2.click("#sim-mais")
            await page2.click("#sim-liquidez")
            ver(await page2.locator("#sim-linhas tr").count() == 2, "página neutra: linhas acrescentadas à mão")
            ver(not await page2.is_enabled("#sim-criar"), "página neutra: sem percentagens não cria")
            await b.close()

        wb = load_workbook(f)
        d5 = wb["Instruções"]["D5"].value or ""
        ver("SIM001" in d5 and "simulação" in d5, f"modelo marcado como simulação ({d5})")
        imp = wb["Importação"]
        isins = [imp.cell(r, 2).value for r in range(2, 40) if imp.cell(r, 2).value]
        ver(len(isins) == 5, f"5 títulos na Importação ({len(isins)})")

    print("\ntudo certo" if not falhas else f"\n{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
