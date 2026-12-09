"""Teste da página montada num browser real, sem internet.

Verifica: a página abre sem erros, lê as carteiras de teste (botão e arrastar),
os dados guardados coincidem com o extrator Python, o botão gera o PowerPoint
e um Excel por calcular é recusado.

Uso (depois de `node APP/build.js`):
    python APP/tests/test_pagina.py [pasta_para_capturas]
Requer: pip install playwright && playwright install chromium
"""
import asyncio
import base64
import json
import sys
import zipfile
from pathlib import Path

from playwright.async_api import async_playwright
from pptx import Presentation

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from RELATORIO.extrair import extrair  # noqa: E402
from RELATORIO.gerar_pptx import MARCA_NEUTRA, Relatorio  # noqa: E402

PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
FIX = RAIZ / "TESTES" / "FIXTURES"
MODELO_VAZIO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx"
VOLATEIS = {"ficheiro", "ficheiro_sha256", "extraido_em"}


def diferencas(a, b, caminho=""):
    if isinstance(a, bool) or isinstance(b, bool):
        return [] if a == b else [f"{caminho}: {a!r} vs {b!r}"]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return [] if abs(a - b) <= 1e-9 * max(1, abs(a)) else [f"{caminho}: {a} vs {b}"]
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in set(a) | set(b):
            if caminho == "meta" and k in VOLATEIS:
                continue
            out += diferencas(a.get(k), b.get(k), f"{caminho}.{k}" if caminho else k)
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{caminho}: {len(a)} vs {len(b)} elementos"]
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in diferencas(p, q, f"{caminho}[{i}]")]
    return [] if a == b else [f"{caminho}: {a!r} vs {b!r}"]


async def largar(page, ficheiro: Path):
    """Simula arrastar o ficheiro para um ponto qualquer da página."""
    dados = base64.b64encode(ficheiro.read_bytes()).decode()
    await page.evaluate(
        """([nome, b64]) => {
            const f = new File([Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))], nome);
            const dt = new DataTransfer(); dt.items.add(f);
            const alvo = document.elementFromPoint(window.innerWidth - 40, window.innerHeight - 40) || document.body;
            for (const tipo of ["dragenter", "dragover", "drop"])
                alvo.dispatchEvent(new DragEvent(tipo, {dataTransfer: dt, bubbles: true, cancelable: true}));
        }""",
        [ficheiro.name, dados],
    )


async def main(capturas: Path | None):
    falhas = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(accept_downloads=True, offline=True, viewport={"width": 1440, "height": 1000})
        page = await ctx.new_page()
        rede, erros = [], []
        page.on("request", lambda r: rede.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
        page.on("pageerror", lambda e: erros.append(str(e)))
        page.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
        await page.goto(PAGINA.as_uri())
        if capturas:
            await page.screenshot(path=str(capturas / "0_inicio.png"))

        # Excel por calcular: tem de ser recusado com uma mensagem clara.
        await page.set_input_files("#escolher", str(MODELO_VAZIO))
        await page.wait_for_selector("#erro:not([hidden])", timeout=60000)
        msg = await page.inner_text("#erro")
        print("Modelo por calcular:", msg.replace("\n", " "))
        if "cálculos" not in msg:
            falhas.append("mensagem de Excel por calcular")
        if capturas:
            await page.screenshot(path=str(capturas / "1_erro.png"))

        for i, f in enumerate(sorted(FIX.glob("*.xlsx"))):
            # Alterna entre o botão e arrastar, para testar as duas entradas.
            if i % 2:
                await largar(page, f)
                modo = "arrastar"
            else:
                await page.set_input_files("#escolher", str(f))
                modo = "botão"
            await page.locator("#info-ficheiro", has_text=f.name).wait_for(timeout=60000)
            await page.fill("#codigo", "tc 001")
            async with page.expect_download(timeout=30000) as dl:
                await page.click("#guardar-dados")
            d = await dl.value
            js = json.loads(Path(await d.path()).read_text(encoding="utf-8"))
            py = extrair(f)
            dif = diferencas(py, {k: v for k, v in js.items() if k not in ("escolhas",)} | {"externos": py["externos"]})
            nome_ok = d.suggested_filename.startswith("TC001_AnaliseCarteira_")
            # Secções sugeridas e temas têm de ser iguais aos do gerador Python.
            rel = Relatorio(py, MARCA_NEUTRA, None, None)
            dif += diferencas(rel.sec, js["escolhas"]["seccoes"], "seccoes")
            dif += diferencas([list(t) for t in rel.temas_sugeridos()], js["externos"]["temas_reuniao"], "temas")
            total = await page.inner_text("#total")
            print(f"{'OK ' if not dif and nome_ok else 'FALHOU'} {f.name} ({modo}) total={total} ficheiro={d.suggested_filename}")
            print("     secções:", {k: v for k, v in js["escolhas"]["seccoes"].items()}, "temas:", len(js["externos"]["temas_reuniao"]))
            if dif or not nome_ok:
                falhas.append(f.name)
                print("    ", dif[:10])
            # Botão «Gerar PowerPoint»: nome do ficheiro, código na capa e ficheiro sem pastas no ZIP.
            async with page.expect_download(timeout=60000) as dl2:
                await page.click("#gerar")
            ppt = await dl2.value
            prs = Presentation(await ppt.path())
            capa = " ".join(sh.text_frame.text for sh in prs.slides[0].shapes if sh.has_text_frame)
            pastas = [n for n in zipfile.ZipFile(await ppt.path()).namelist() if n.endswith("/")]
            ppt_ok = ppt.suggested_filename.startswith("TC001_AnaliseCarteira_") and "TC001" in capa and not pastas
            estado = await page.inner_text("#estado-gerar")
            print(f"     PowerPoint: {ppt.suggested_filename}, {len(prs.slides)} diapositivos, estado: {estado}")
            if not ppt_ok:
                falhas.append(f"{f.name} PowerPoint")
            if capturas:
                await page.screenshot(path=str(capturas / f"2_{f.stem}.png"), full_page=True)

        print("Pedidos à rede:", rede or "nenhum")
        print("Erros na página:", erros or "nenhum")
        if rede or erros:
            falhas.append("rede/erros")
        await b.close()
    print("\nRESULTADO:", "tudo certo" if not falhas else f"falhas: {falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if pasta:
        pasta.mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(main(pasta)))
