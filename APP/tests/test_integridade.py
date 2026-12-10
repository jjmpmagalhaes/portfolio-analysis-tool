"""Teste do controlo de integridade: ficheiros estragados de propósito têm de ser apanhados.

A partir da carteira DEMO mista (íntegra), cria variantes:
  1. uma fórmula da folha Indicadores trocada por um valor  -> erro
  2. um gráfico retirado                                     -> erro
  3. um instrumento escrito abaixo do fim da tabela da Base  -> aviso
  4. uma linha da Base com fonte «IA» e região fora da lista -> listada, com problema
e confirma que o ficheiro íntegro passa sem erros nem avisos.

Uso: python APP/tests/test_integridade.py   (depois de `node APP/build.js`)
"""
import asyncio
import base64
import io
import re
import sys
import zipfile
from pathlib import Path

from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parents[2]
PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
BASE = (RAIZ / "TESTES" / "FIXTURES" / "DEMO_mista_RevRankingISIN_libreoffice.xlsx").read_bytes()


def variante(alterar):
    """Copia o ficheiro aplicando alterar(nome, conteúdo) -> conteúdo (None retira a parte)."""
    zin = zipfile.ZipFile(io.BytesIO(BASE))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for info in zin.infolist():
            dados = alterar(info.filename, zin.read(info.filename))
            if dados is not None:
                z.writestr(info, dados)
    return out.getvalue()


def sem_formula(nome, d):
    if nome != "xl/worksheets/sheet4.xml":
        return d
    x = d.decode("utf-8")
    return re.sub(r"<f>[^<]*</f>", "", x, count=1).encode("utf-8")


def sem_grafico(nome, d):
    return None if nome == "xl/charts/chart5.xml" else d


def celula(x, ref, texto):
    """Escreve texto numa célula (cria a linha ou a célula se não existirem)."""
    linha = int(re.sub(r"\D", "", ref))
    c = f'<c r="{ref}" t="inlineStr"><is><t>{texto}</t></is></c>'
    m = re.search(rf'<c r="{ref}"(?: [^>]*)?(?:/>|>.*?</c>)', x, re.S)
    if m:
        return x[:m.start()] + c + x[m.end():]
    m = re.search(rf'<row r="{linha}"[^>]*?(/>|>)', x)
    if m:
        if m.group(1) == "/>":
            return x[:m.start()] + m.group(0)[:-2] + ">" + c + "</row>" + x[m.end():]
        return x[:m.end()] + c + x[m.end():]
    depois = next((mm for mm in re.finditer(r'<row r="(\d+)"', x) if int(mm.group(1)) > linha), None)
    pos = depois.start() if depois else x.index("</sheetData>")
    return x[:pos] + f'<row r="{linha}">{c}</row>' + x[pos:]


def fora_da_tabela(nome, d):
    if nome != "xl/worksheets/sheet9.xml":
        return d
    return celula(d.decode("utf-8"), "A71", "US0000000001").encode("utf-8")


def classificado_por_ia(nome, d):
    if nome != "xl/worksheets/sheet9.xml":
        return d
    x = celula(d.decode("utf-8"), "L2", "Classificação por IA (teste), a confirmar")
    return celula(x, "H2", "Reino Unido").encode("utf-8")


def isin_fora_da_base(nome, d):
    if nome != "xl/worksheets/sheet6.xml":  # Importação: um título com um ISIN que a Base ativos não tem
        return d
    return celula(d.decode("utf-8"), "B2", "US0000000001").encode("utf-8")


def saldos_por_confirmar(nome, d):
    if nome != "xl/worksheets/sheet1.xml":  # Instruções!D8 por confirmar, com saldos na folha Liquidez
        return d
    return celula(d.decode("utf-8"), "D8", "Por confirmar").encode("utf-8")


async def main():
    casos = {
        "íntegro": BASE, "fórmula apagada": variante(sem_formula), "gráfico retirado": variante(sem_grafico),
        "fora da tabela": variante(fora_da_tabela), "classificado por IA": variante(classificado_por_ia),
        "ISIN fora da base": variante(isin_fora_da_base), "saldos por confirmar": variante(saldos_por_confirmar),
    }
    falhas = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await (await b.new_context(offline=True)).new_page()
        await page.goto(PAGINA.as_uri())
        res = {}
        for nome, dados in casos.items():
            res[nome] = await page.evaluate(
                """async (b64) => {
                    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
                    const r = await Integridade.verificarFicheiro(bytes, JSZip);
                    const livro = Extrator.lerLivro(bytes, XLSX, window.CONTRATO);
                    r.ia = Integridade.classificacoesIA(livro, XLSX);
                    r.preenchimento = Integridade.verificarPreenchimento(livro, XLSX);
                    return r;
                }""", base64.b64encode(dados).decode())
            print(f"{nome}: erros={res[nome]['erros']} avisos={res[nome]['avisos']} ia={[(l['isin'], l['problemas']) for l in res[nome]['ia']]}")
        await b.close()

    def ver(cond, texto):
        print(("OK      " if cond else "FALHOU  ") + texto)
        if not cond:
            falhas.append(texto)

    r = res["íntegro"]
    ver(not r["erros"] and not r["avisos"] and not r["ia"] and not r["preenchimento"],
        "ficheiro íntegro: sem erros, avisos nem linhas de IA")
    pre = res["ISIN fora da base"]["preenchimento"]
    ver(len(pre) == 1 and pre[0].startswith("1 de 7 títulos não estão na Base ativos"), "ISIN fora da base: aviso com o passo a corrigir")
    pre = res["saldos por confirmar"]["preenchimento"]
    ver(len(pre) == 1 and "Instruções!D8 continua «Por confirmar»" in pre[0], "saldos com D8 por confirmar: aviso")
    ver(any("Indicadores" in e and "perdeu 1" in e for e in res["fórmula apagada"]["erros"]), "fórmula apagada: erro na folha Indicadores")
    ver(any("gráfico" in e for e in res["gráfico retirado"]["erros"]), "gráfico retirado: erro")
    ver(not res["fora da tabela"]["erros"] and any("abaixo do fim da tabela" in a for a in res["fora da tabela"]["avisos"]),
        "instrumento fora da tabela: aviso")
    ia = res["classificado por IA"]["ia"]
    ver(len(ia) == 1 and any("região fora da lista" in p for p in ia[0]["problemas"]), "linha da IA listada, com a região fora da lista")
    print("\nRESULTADO:", "tudo certo" if not falhas else f"{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
