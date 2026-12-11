"""Teste da leitura do relatório de performance (PDF) na página.

Usa os PDF fictícios de TESTES/FIXTURES (criados por criar_performance_ficticio.py):
  1. PERFORMANCE_ficticio.pdf            -> valores iguais ao esperado, sem avisos
  2. PERFORMANCE_ficticio_divergente.pdf -> mesmos valores (tabela por ativo), sem aviso: o
     «Anualizado» do Total da tabela por classe com o acumulado é um erro conhecido destes extratos
  3. PERFORMANCE_ficticio_longo.pdf      -> composição por ativo em duas páginas, com células vazias
  3b. PERFORMANCE_ficticio_ytd.pdf       -> período «desde o início do ano»: outras colunas, sem anualizado;
      comparado com o Excel DEMO mista, só o seguro Unit Linked fica «no PDF e não no Excel»
  4. um PDF que não é de performance     -> erro claro
Confirma a tabela «Composição por ativo» (grupos, nomes em duas linhas, vazio ≠ zero).
Confirma também que os dois gráficos do banco são lidos como imagens.

Uso: python APP/tests/test_performance.py   (depois de `node APP/build.js`)
"""
import asyncio
import base64
import io
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parents[2]
PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
FIX = RAIZ / "TESTES" / "FIXTURES"
CAPTURA = sys.argv[1] if len(sys.argv) > 1 else None  # opcional: imagem do bloco de performance
ESPERADO = json.loads((FIX / "PERFORMANCE_ficticio_esperado.json").read_text(encoding="utf-8"))

LER = """async (b64) => {
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const r = await Performance.lerPerformance(bytes, pdfjsLib);
  if (r.performance) for (const [k, g] of Object.entries(r.performance.graficos))
    r.performance.graficos[k] = { w: g.w, h: g.h, png: g.data.startsWith("data:image/png;base64,"), kb: Math.round(g.data.length / 1024) };
  return r;
}"""


def outro_pdf():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, "Outro documento, sem rentabilidades.")
    c.save()
    return buf.getvalue()


def b64(p):
    return base64.b64encode(Path(p).read_bytes()).decode()


def confere(nome, r, falhas, avisos_esperados):
    P = r["performance"]
    if not P:
        falhas.append(f"{nome}: sem resultado ({r['erros']})")
        return
    for k in ("ytd", "ultimo_ano", "anualizado", "acumulado", "metodo", "data_posicao"):
        if P[k] != ESPERADO[k]:
            falhas.append(f"{nome}: {k} = {P[k]!r}, esperado {ESPERADO[k]!r}")
    if P["inicio_iso"] != ESPERADO["inicio"] or P["fim_iso"] != ESPERADO["fim"]:
        falhas.append(f"{nome}: período {P['inicio_iso']}–{P['fim_iso']}")
    if P["classes"] != ESPERADO["classes"]:
        falhas.append(f"{nome}: classes {P['classes']}")
    if sorted(P["graficos"]) != sorted(ESPERADO["graficos"]):
        falhas.append(f"{nome}: gráficos {sorted(P['graficos'])}")
    for k, g in P["graficos"].items():
        if not g["png"] or g["w"] < 2000 or not 2.5 < g["w"] / g["h"] < 3.5:
            falhas.append(f"{nome}: gráfico {k} estranho {g}")
    comp = r["composicao"]
    chave = "composicao_longo" if nome == "longo" else "composicao"
    if not comp:
        falhas.append(f"{nome}: composição não lida")
    else:
        # Somatório do banco = (A) + (B) + (C); em branco quando o ativo não tem valias (ex.: liquidez).
        for l in comp["linhas"]:
            esp = None if l["valia_cambial"] is None else round(l["valia_cambial"] + l["valia_preco"] + (l["juros_dividendos"] or 0) + (l["juros_corridos"] or 0), 2)
            if l["somatorio"] != esp:
                falhas.append(f"{nome}: somatório de {l['nome']} {l['somatorio']} != {esp}")
                break
        lidas = [{k: l[k] for k in ESPERADO[chave][0]} for l in comp["linhas"]]
        if lidas != ESPERADO[chave]:
            for a, b in zip(lidas, ESPERADO[chave]):
                if a != b:
                    falhas.append(f"{nome}: composição {a} != {b}")
                    break
            if len(lidas) != len(ESPERADO[chave]):
                falhas.append(f"{nome}: {len(lidas)} linhas na composição, esperado {len(ESPERADO[chave])}")
        if comp["data_posicao"] != ESPERADO["data_posicao"]:
            falhas.append(f"{nome}: data da composição {comp['data_posicao']}")
    if len(r["avisos"]) != avisos_esperados:
        falhas.append(f"{nome}: avisos {r['avisos']}")


async def main():
    falhas = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        erros_js = []
        page.on("pageerror", lambda e: erros_js.append(str(e)))
        await page.goto(PAGINA.as_uri())

        r1 = await page.evaluate(LER, b64(FIX / "PERFORMANCE_ficticio.pdf"))
        confere("normal", r1, falhas, 0)
        r2 = await page.evaluate(LER, b64(FIX / "PERFORMANCE_ficticio_divergente.pdf"))
        confere("divergente", r2, falhas, 0)
        r4 = await page.evaluate(LER, b64(FIX / "PERFORMANCE_ficticio_longo.pdf"))
        confere("longo", r4, falhas, 0)
        r5 = await page.evaluate(LER, b64(FIX / "PERFORMANCE_ficticio_ytd.pdf"))
        E = ESPERADO["periodo_ytd"]
        P5 = r5["performance"]
        if not P5 or r5["avisos"]:
            falhas.append(f"ytd: {r5['erros']} {r5['avisos']}")
        else:
            for k in ("data_posicao", "ytd", "ultimo_ano", "anualizado", "acumulado", "outras", "classes", "classes_colunas", "periodo_grafico"):
                if P5[k] != E[k]:
                    falhas.append(f"ytd: {k} = {P5[k]!r}, esperado {E[k]!r}")
            lidas = [{k: l[k] for k in E["composicao"][0]} for l in r5["composicao"]["linhas"]]
            if lidas != E["composicao"]:
                falhas.append("ytd: composição diferente do esperado")
        rec = await page.evaluate("""async ([pdf, xlsx]) => {
            const r = await Performance.lerPerformance(Uint8Array.from(atob(pdf), (c) => c.charCodeAt(0)), pdfjsLib);
            const d = Extrator.extrair(Extrator.lerLivro(Uint8Array.from(atob(xlsx), (c) => c.charCodeAt(0)), XLSX, window.CONTRATO), window.CONTRATO, XLSX);
            return Performance.reconciliar(r.composicao, d); }""",
            [b64(FIX / "PERFORMANCE_ficticio_ytd.pdf"), b64(FIX / "DEMO_mista_RevRankingISIN_libreoffice.xlsx")])
        if rec["fora"] != E["fora_do_excel"] or rec["so_no_excel"]:
            falhas.append(f"reconciliação: {rec}")

        # Um PDF qualquer, que não é relatório de performance.
        r3 = await page.evaluate(LER, base64.b64encode(outro_pdf()).decode())
        # No ecrã: abrir o Excel, juntar o PDF e confirmar que a secção de Performance fica escolhida.
        await page.set_input_files("#escolher", str(FIX / "DEMO_mista_RevRankingISIN_libreoffice.xlsx"))
        await page.wait_for_selector("#area:not([hidden])")
        antes = await page.is_disabled("#sec-O1")
        await page.set_input_files("#escolher-pdf", str(FIX / "PERFORMANCE_ficticio_ytd.pdf"))
        await page.wait_for_selector("#perf-lido:not([hidden])")
        ecra = {
            "bloqueada_antes": antes,
            "escolhida_depois": await page.is_checked("#sec-O1") and await page.is_checked("#sec-O3"),
            "graficos": await page.locator("#perf-graficos img").count(),
            "numeros": await page.locator("#perf-numeros dd").all_inner_texts(),
            "avisos": await page.locator("#perf-avisos p").all_inner_texts(),
            "composicao": await page.locator("#perf-composicao").inner_text(),
        }
        if CAPTURA:
            await page.locator("#bloco-performance").screenshot(path=CAPTURA)
        await page.click("#retirar-pdf")
        ecra["retirado"] = (await page.is_hidden("#perf-lido") and not await page.is_checked("#sec-O1")
                            and await page.is_disabled("#sec-O3"))
        await b.close()

    if erros_js:
        falhas.append(f"erros JavaScript: {erros_js}")
    print("normal:    ", {k: r1["performance"][k] for k in ("ytd", "ultimo_ano", "anualizado", "acumulado")} if r1["performance"] else r1["erros"])
    print("divergente:", r2["avisos"] or "sem avisos (erro conhecido do Total)")
    print("ytd:       ", {k: r5["performance"][k] for k in ("ytd", "ultimo_ano", "anualizado", "outras")} if r5["performance"] else r5["erros"])
    print("no PDF e não no Excel:", [f["nome"] for f in rec["fora"]])
    print("composição:", len(r1["composicao"]["linhas"]) if r1["composicao"] else None, "linhas;",
          "longa:", len(r4["composicao"]["linhas"]) if r4["composicao"] else None, "linhas")
    print("gráficos:  ", r1["performance"]["graficos"] if r1["performance"] else "-")
    print("outro PDF: ", r3["erros"])
    print("ecrã:      ", ecra)
    if not (ecra["bloqueada_antes"] and ecra["escolhida_depois"] and ecra["graficos"] == 2 and ecra["retirado"]
            and ecra["numeros"] == ["+3,1%", "+3,6%", "−0,4%"]
            and len(ecra["avisos"]) == 1 and ecra["avisos"][0].startswith("No PDF e não no Excel: Exemplo Alocação (fictício)")):
        falhas.append("o ecrã da performance não se comportou como esperado")
    if r3["performance"] or not r3["erros"]:
        falhas.append("um PDF que não é de performance foi aceite")
    if falhas:
        print("FALHAS:\n  " + "\n  ".join(falhas))
        sys.exit(1)
    print("tudo certo")


asyncio.run(main())
