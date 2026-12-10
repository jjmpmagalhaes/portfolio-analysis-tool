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

from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from RELATORIO.extrair import extrair  # noqa: E402

PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevPromptIA.xlsx"
CONFIG = json.loads((RAIZ / "TESTES" / "FIXTURES" / "SIMULACAO_config_ficticia.json").read_text(encoding="utf-8"))
RECALC = next(Path("/root/.claude/skills").rglob("xlsx/scripts/recalc.py"), None)

JS = """async ([cfg, modelo]) => {
  const pf = cfg.perfis.find((p) => p.id === "intermedio");
  const sim = { total: 250000, linhas: cfg.carteiras_modelo.intermedio };
  const v = Simulacao.verificar(sim, pf), m = Simulacao.paraModelo(sim, pf);
  const out = await Posicoes.preencherModelo(Uint8Array.from(atob(modelo), (c) => c.charCodeAt(0)),
    { linhas: m.linhas, total: m.total, data_referencia: "2026-12-10" },
    { codigo: "SIM001", liquidez: m.liquidez, data_referencia: "2026-12-10", origem: "simulacao" }, JSZip);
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
    print("\nRESULTADO:", "tudo certo" if not falhas else f"{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
