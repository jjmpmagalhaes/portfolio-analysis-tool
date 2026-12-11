"""Compara o PowerPoint gerado na página com o do gerador Python (a referência).

Para cada carteira de teste, gera os dois com os mesmos dados e entradas externas e compara,
diapositivo a diapositivo: formas, posições, textos (com tamanho, negrito, itálico e cor),
tabelas, dados dos gráficos e notas.

Uso (depois de `node APP/build.js`):
    python APP/tests/comparar_pptx.py [pasta_para_guardar_os_pptx] [--marca pasta --pagina pagina.html]
    (--marca e --pagina testam uma página montada com um pacote de marca guardado fora do repositório)
Requer: playwright (pip install playwright && playwright install chromium)
"""
import asyncio
import base64
import json
import re
import sys
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from RELATORIO.extrair import extrair  # noqa: E402
from RELATORIO.gerar_pptx import MARCA_NEUTRA, Relatorio  # noqa: E402
from RELATORIO.tests.casos_sinteticos import CASOS as SINTETICOS  # noqa: E402

PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
FIX = RAIZ / "TESTES" / "FIXTURES"
EXE = RAIZ / "RELATORIO" / "exemplos"
CASOS = [  # (ficheiro, externos, código)
    ("TC01_RevRankingISIN_excel.xlsx", None, "TC01"),
    ("TC12A_RevRankingISIN_excel.xlsx", None, "TC12A"),
    ("TC13_RevRankingISIN_excel.xlsx", None, None),
    ("DEMO_mista_RevRankingISIN_libreoffice.xlsx", "externos_DEMO_mista.json", "DEMO01"),
    ("DEMO_defensiva_RevRankingISIN_libreoffice.xlsx", "externos_DEMO_defensiva.json", "DEMO02"),
    ("SIMULACAO_ficticia_libreoffice.xlsx", None, "SIM001"),  # relatório em modo simulação
]
EMU = 914400


def cor(font):
    try:
        return str(font.color.rgb) if font.color and font.color.type is not None else None
    except AttributeError:
        return None


def paragrafos(tf):
    out = []
    for p in tf.paragraphs:
        runs = [(r.text, r.font.size.pt if r.font.size else None, bool(r.font.bold), bool(r.font.italic), cor(r.font))
                for r in p.runs if r.text]
        out.append(runs)
    while out and not out[-1]:
        out.pop()
    return out


def descrever(caminho):
    prs = Presentation(str(caminho))
    slides = []
    for sl in prs.slides:
        formas = []
        for sh in sl.shapes:
            g = tuple(round(v / EMU, 2) for v in (sh.left or 0, sh.top or 0, sh.width or 0, sh.height or 0))
            if sh.has_chart:
                ch = sh.chart
                plot = ch.plots[0]
                formas.append(("grafico", g, str(ch.chart_type).split(" ")[0], list(plot.categories),
                               [(s.name, [None if v is None else round(v, 6) for v in s.values]) for s in plot.series]))
            elif sh.has_table:
                t = sh.table
                formas.append(("tabela", g, [[paragrafos(c.text_frame) for c in r.cells] for r in t.rows]))
            elif sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                formas.append(("imagem", g))
            else:
                texto = paragrafos(sh.text_frame) if sh.has_text_frame else []
                formas.append(("forma", g, texto))
        notas = sl.notes_slide.notes_text_frame.text.strip() if sl.has_notes_slide else ""
        slides.append({"formas": formas, "notas": notas})
    return slides


def comparar(py, js):
    dif = []
    if len(py) != len(js):
        return [f"número de diapositivos: Python {len(py)}, página {len(js)}"]
    for n, (a, b) in enumerate(zip(py, js), 1):
        if a["notas"] != b["notas"]:
            dif.append(f"diap. {n} notas: {a['notas']!r} vs {b['notas']!r}")
        if len(a["formas"]) != len(b["formas"]):
            dif.append(f"diap. {n}: {len(a['formas'])} formas no Python, {len(b['formas'])} na página")
            continue
        for i, (fa, fb) in enumerate(zip(a["formas"], b["formas"])):
            if fa[0] != fb[0]:
                dif.append(f"diap. {n} forma {i}: {fa[0]} vs {fb[0]}")
                continue
            ga, gb = fa[1], fb[1]
            if any(abs(x - y) > 0.02 for x, y in zip(ga, gb)):
                dif.append(f"diap. {n} forma {i} ({fa[0]}) posição: {ga} vs {gb}")
            if fa[2:] != fb[2:]:
                dif.append(f"diap. {n} forma {i} ({fa[0]}) conteúdo:\n      py={fa[2:]}\n      js={fb[2:]}")
    return dif


async def gerar_na_pagina(page, xlsx: Path, externos, codigo):
    return await page.evaluate(
        """async ([b64, externos, codigo]) => {
            const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
            const livro = Extrator.lerLivro(bytes, XLSX, window.CONTRATO);
            const dados = Extrator.extrair(livro, window.CONTRATO, XLSX);
            const pres = GeradorPPTX.construir(PptxGenJS, dados, window.MARCA, externos, codigo, null);
            const saida = await GeradorPPTX.ficheiro(pres, JSZip);
            let bin = ""; for (const x of saida) bin += String.fromCharCode(x);
            return btoa(bin);
        }""",
        [base64.b64encode(xlsx.read_bytes()).decode(), externos, codigo],
    )


async def gerar_dados_na_pagina(page, dados, codigo):
    """Gera na página a partir de dados já extraídos (casos construídos)."""
    return await page.evaluate(
        """async ([dados, codigo]) => {
            const pres = GeradorPPTX.construir(PptxGenJS, dados, window.MARCA, null, codigo, null);
            const saida = await GeradorPPTX.ficheiro(pres, JSZip);
            let bin = ""; for (const x of saida) bin += String.fromCharCode(x);
            return btoa(bin);
        }""", [dados, codigo])


async def main(pasta: Path, marca: Path = MARCA_NEUTRA, pagina: Path = PAGINA):
    falhas = 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(offline=True)
        page = await ctx.new_page()
        erros = []
        page.on("pageerror", lambda e: erros.append(str(e)))
        await page.goto(pagina.as_uri())
        for nome, ext_nome, codigo in CASOS:
            ext = json.loads((EXE / ext_nome).read_text(encoding="utf-8")) if ext_nome else None
            dados = extrair(FIX / nome)
            py_path = pasta / f"{Path(nome).stem}_python.pptx"
            Relatorio(dados, marca, ext, codigo).construir().save(py_path)
            js_path = pasta / f"{Path(nome).stem}_pagina.pptx"
            js_path.write_bytes(base64.b64decode(await gerar_na_pagina(page, FIX / nome, ext, codigo)))
            dif = comparar(descrever(py_path), descrever(js_path))
            n = len(Presentation(str(py_path)).slides)
            print(f"{'OK    ' if not dif else 'FALHOU'} {nome}: {n} diapositivos, {len(dif)} diferenças")
            for d in dif[:25]:
                print("   ", d)
            falhas += bool(dif)
        # O fluxo real da performance: a página lê o PDF (fictício) e os dois geradores usam essa leitura
        # (números, gráficos e a tabela por ativo; a versão longa ocupa dois diapositivos).
        # A versão «ytd» tem outro período e um seguro Unit Linked que não está no Excel.
        for pdf in ("PERFORMANCE_ficticio.pdf", "PERFORMANCE_ficticio_longo.pdf", "PERFORMANCE_ficticio_ytd.pdf"):
            nome = "DEMO_mista_RevRankingISIN_libreoffice.xlsx"
            r = await page.evaluate(
                """async ([b64, xlsx]) => {
                    const r = await Performance.lerPerformance(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)), pdfjsLib);
                    const d = Extrator.extrair(Extrator.lerLivro(Uint8Array.from(atob(xlsx), (c) => c.charCodeAt(0)), XLSX, window.CONTRATO), window.CONTRATO, XLSX);
                    return { ...r, rec: Performance.reconciliar(r.composicao, d) }; }""",
                [base64.b64encode((FIX / pdf).read_bytes()).decode(), base64.b64encode((FIX / nome).read_bytes()).decode()])
            ext = json.loads((EXE / "externos_DEMO_mista.json").read_text(encoding="utf-8")) | {"performance": r["performance"]}
            ext["composicao_ativos"] = r["composicao"] | {"fonte": r["performance"]["fonte"]}
            if r["rec"]["fora"]:
                ext["fora_da_analise"] = {"linhas": r["rec"]["fora"], "total_pdf": r["rec"]["total_pdf"]}
            base = pasta / f"DEMO_mista_com_{Path(pdf).stem}"
            Relatorio(extrair(FIX / nome), marca, ext, "DEMO01").construir().save(f"{base}_python.pptx")
            Path(f"{base}_pagina.pptx").write_bytes(base64.b64decode(await gerar_na_pagina(page, FIX / nome, ext, "DEMO01")))
            py = descrever(f"{base}_python.pptx")
            dif = comparar(py, descrever(f"{base}_pagina.pptx"))
            imagens = sum(f[0] == "imagem" for sl in py for f in sl["formas"])
            tabelas = sum(1 for sl in py for f in sl["formas"] if f[0] == "tabela" and f[2][0][0] and f[2][0][0][0][0][0] == "Ativo")
            print(f"{'OK    ' if not dif else 'FALHOU'} DEMO mista + {pdf}: {len(dif)} diferenças, {imagens} imagens, "
                  f"{tabelas} diapositivo(s) de composição por ativo")
            for d in dif[:25]:
                print("   ", d)
            falhas += bool(dif)
        for nome, construir in SINTETICOS.items():
            dados = construir()
            base = pasta / re.sub(r"\W+", "_", nome)
            Relatorio(dados, marca, None, "SINT").construir().save(f"{base}_python.pptx")
            Path(f"{base}_pagina.pptx").write_bytes(base64.b64decode(await gerar_dados_na_pagina(page, dados, "SINT")))
            dif = comparar(descrever(f"{base}_python.pptx"), descrever(f"{base}_pagina.pptx"))
            print(f"{'OK    ' if not dif else 'FALHOU'} {nome}: {len(dif)} diferenças")
            for d in dif[:25]:
                print("   ", d)
            falhas += bool(dif)
        await b.close()
    if erros:
        print("Erros na página:", erros)
    print("\nRESULTADO:", "PowerPoints iguais" if not falhas and not erros else f"{falhas} carteira(s) com diferenças")
    return 1 if falhas or erros else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    opc = {args[i]: Path(args[i + 1]) for i in range(len(args) - 1) if args[i].startswith("--")}
    livres = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))]
    destino = Path(livres[0]) if livres else Path(tempfile.mkdtemp())
    destino.mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(main(destino, opc.get("--marca", MARCA_NEUTRA), opc.get("--pagina", PAGINA))))
