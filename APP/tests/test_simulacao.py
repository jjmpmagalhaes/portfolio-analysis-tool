"""Teste da simulação (v1.5): a carteira-modelo fictícia é verificada na página, preenche o modelo limpo
(RevPromptIA), o LibreOffice recalcula e o extrator lê o resultado. Confirma que o Excel validado calcula
uma carteira simulada só com valores (sem quantidade nem custo) e que nada fica a zero por engano.

Uso: python APP/tests/test_simulacao.py   (depois de `node APP/build.js`; demora 2 a 3 minutos)
"""
import asyncio
import base64
import json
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
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevPromptIA.xlsx"
CONFIG = json.loads((RAIZ / "TESTES" / "FIXTURES" / "SIMULACAO_config_ficticia.json").read_text(encoding="utf-8"))
RECALC = next(Path("/root/.claude/skills").rglob("xlsx/scripts/recalc.py"), None)

# Como o ecrã: sem linha de liquidez, a liquidez da simulação é um zero confirmado (m.liquidez ?? 0).
JS = """async ([cfg, modelo, linhas, bases]) => {
  const pf = cfg.perfis.find((p) => p.id === "intermedio");
  const sim = { total: 250000, linhas: linhas || cfg.carteiras_modelo.intermedio };
  const v = Simulacao.verificar(sim, pf), m = Simulacao.paraModelo(sim, pf);
  const out = await Posicoes.preencherModelo(Uint8Array.from(atob(modelo), (c) => c.charCodeAt(0)),
    { linhas: m.linhas, total: m.total, data_referencia: "2026-12-10" },
    { codigo: "SIM001", liquidez: m.liquidez ?? 0, data_referencia: "2026-12-10", origem: "simulacao", ...(bases ? { bases } : {}) }, JSZip);
  let s = ""; for (let i = 0; i < out.length; i += 0x8000) s += String.fromCharCode(...out.subarray(i, i + 0x8000));
  return { config: Simulacao.validarConfig(cfg), verificacao: v, ficheiro: btoa(s) };
}"""


async def main():
    falhas = []

    def ver(cond, texto):
        print(("OK      " if cond else "FALHOU  ") + texto)
        if not cond:
            falhas.append(texto)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        await page.goto(PAGINA.as_uri())
        r = await page.evaluate(JS, [CONFIG, base64.b64encode(MODELO.read_bytes()).decode()])
        await b.close()
    ver(r["config"] == [], "configuração fictícia válida")
    ver(not r["verificacao"]["erros"] and not r["verificacao"]["avisos"], "carteira-modelo dentro do perfil")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "SIM001_Modelo.xlsx"
        f.write_bytes(base64.b64decode(r["ficheiro"]))
        if RECALC is None:
            print("Sem o recalc.py do LibreOffice: não é possível recalcular aqui.")
            return 1
        out = json.loads(subprocess.run([sys.executable, str(RECALC), str(f), "300"], capture_output=True, text=True).stdout)
        ver(out.get("status") == "success" and out.get("total_errors") == 0, f"recálculo sem erros ({out.get('total_formulas')} fórmulas)")
        d = extrair(f)
    cl = {c["rotulo"]: c["peso"] for c in d["composicao"]["por_classe"]}
    ver(d["resumo"]["valor_total"]["valor"] == 250000, "total = 250 000 €")
    ver({k: round(v, 4) for k, v in cl.items() if v} == {"Ações": 0.35, "Obrigações": 0.45, "Misto": 0.1, "Liquidez": 0.1},
        f"composição por classe calculada pelo modelo: {cl}")
    ver(d["resumo"]["pl_estimado"]["estado"] == "indisponivel", "mais/menos-valia n.d. (sem custo), nunca zero")
    ver(d["concentracao"]["maior_posicao"]["peso"]["valor"] == 0.25, "maior posição 25%")
    ver("simulação ilustrativa" in (d["meta"]["referencia"]["valor"] or ""), "referência marcada como simulação ilustrativa")
    ver(d["pendencias"]["resumo"]["valor"].startswith("0 críticas"), "sem pendências críticas")

    # Sem linha de liquidez: zero confirmado (D8 «Saldos fornecidos»), nunca «Por confirmar».
    sem_liq = [{**l, "peso": w} for l, w in zip(
        [l for l in CONFIG["carteiras_modelo"]["prudente"] if l["classe"] != "Liquidez"], (0.55, 0.35, 0.10))]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        await page.goto(PAGINA.as_uri())
        r = await page.evaluate(JS, [CONFIG, base64.b64encode(MODELO.read_bytes()).decode(), sem_liq])
        await b.close()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "SIM002_Modelo.xlsx"
        f.write_bytes(base64.b64decode(r["ficheiro"]))
        out = json.loads(subprocess.run([sys.executable, str(RECALC), str(f), "300"], capture_output=True, text=True).stdout)
        ver(out.get("status") == "success" and out.get("total_errors") == 0, "sem liquidez: recálculo sem erros")
        d = extrair(f)
    cl = {c["rotulo"]: c for c in d["composicao"]["por_classe"]}
    liq = cl.get("Liquidez", {})
    ver(liq.get("peso") == 0 and liq.get("estado", "ok") == "ok", f"sem liquidez: liquidez 0% confirmada ({liq})")
    ver(d["concentracao"]["maior_posicao"]["peso"]["valor"] == 0.55, "sem liquidez: maior posição 55%")
    ver(d["pendencias"]["resumo"]["valor"].startswith("0 críticas"), f"sem liquidez: sem pendências críticas ({d['pendencias']['resumo']['valor']})")

    # Fundo fora do modelo, com linhas das bases na configuração: a página acrescenta-as às tabelas
    # (sem passo da IA) e o modelo classifica-o como os outros.
    com_base = [dict(l) for l in CONFIG["carteiras_modelo"]["intermedio"]]
    com_base[1] = {"nome": "Fundo Fictício Obrigações Globais", "isin": "XX0000000010", "moeda": "EUR", "classe": "Obrigações", "peso": 0.25}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        await page.goto(PAGINA.as_uri())
        r = await page.evaluate(JS, [CONFIG, base64.b64encode(MODELO.read_bytes()).decode(), com_base, CONFIG["bases"]])
        await b.close()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "SIM003_Modelo.xlsx"
        f.write_bytes(base64.b64decode(r["ficheiro"]))
        wb = load_workbook(f)
        refs = {t.name: t.ref for ws in wb.worksheets for t in ws.tables.values()}
        ver(refs["tblbaseativos"] == "A1:T71" and refs["tblBaseFundosETF"] == "A1:Y47",
            f"bases: tabelas alargadas uma linha ({refs['tblbaseativos']}, {refs['tblBaseFundosETF']})")
        ver(str(wb["Base ativos"]["N71"].value).startswith("=IF(COUNTA(A71:M71"), "bases: colunas calculadas com a fórmula da linha 71")
        out = json.loads(subprocess.run([sys.executable, str(RECALC), str(f), "300"], capture_output=True, text=True).stdout)
        ver(out.get("status") == "success" and out.get("total_errors") == 0, "bases: recálculo sem erros")
        v = load_workbook(f, data_only=True)
        ver(v["Base ativos"]["N71"].value == "VALIDADO" and not v["Base ativos"]["O71"].value,
            f"bases: Estado {v['Base ativos']['N71'].value!r}, nota {v['Base ativos']['O71'].value!r}")
        ver(v["Base Fundos ETF"]["Y47"].value == 70, f"bases: Base Fundos ETF liga à linha da Base ativos ({v['Base Fundos ETF']['Y47'].value})")
        d = extrair(f)
    cl = {c["rotulo"]: c["peso"] for c in d["composicao"]["por_classe"]}
    ver(round(cl.get("Obrigações", 0), 4) == 0.45 and not cl.get("Não classificado"), f"bases: fundo novo classificado ({cl})")
    ver(d["pendencias"]["resumo"]["valor"].startswith("0 críticas"), "bases: sem pendências críticas")
    print("\nRESULTADO:", "tudo certo" if not falhas else f"{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
