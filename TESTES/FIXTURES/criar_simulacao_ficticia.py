"""Cria SIMULACAO_ficticia_libreoffice.xlsx: simulação FICTÍCIA do perfil «Intermédio (fictício)».

Mesmo caminho do ecrã «Simular carteira»: carteira-modelo da configuração fictícia → 250.000 € →
Posicoes.preencherModelo (origem simulação, com perfil) → recálculo no LibreOffice.
Serve para comparar o relatório em modo simulação entre a página e o Python (comparar_pptx.py).

Uso: python TESTES/FIXTURES/criar_simulacao_ficticia.py   (precisa da página neutra em APP/dist)
"""
import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parents[2]
FIX = RAIZ / "TESTES" / "FIXTURES"
PAGINA = RAIZ / "APP" / "dist" / "Relatorio_Carteira.html"
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevPromptIA.xlsx"
CONFIG = json.loads((FIX / "SIMULACAO_config_ficticia.json").read_text(encoding="utf-8"))
RECALC = next(Path("/root/.claude/skills").rglob("xlsx/scripts/recalc.py"), None)
SAIDA = FIX / "SIMULACAO_ficticia_libreoffice.xlsx"

JS = """async ([cfg, modelo]) => {
  const pf = cfg.perfis.find((p) => p.id === "intermedio");
  const sim = { total: 250000, linhas: Simulacao.carteiraModelo(cfg, "intermedio") };
  const m = Simulacao.paraModelo(sim, pf);
  const out = await Posicoes.preencherModelo(Uint8Array.from(atob(modelo), (c) => c.charCodeAt(0)),
    { linhas: m.linhas, total: m.total, data_referencia: "2026-12-10" },
    { codigo: "SIM001", liquidez: m.liquidez ?? 0, data_referencia: "2026-12-10", origem: "simulacao",
      bases: cfg.bases, perfil: pf.nome }, JSZip);
  let s = "";
  for (let i = 0; i < out.length; i += 0x8000) s += String.fromCharCode(...out.subarray(i, i + 0x8000));
  return btoa(s);
}"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        await page.goto(PAGINA.as_uri())
        f64 = await page.evaluate(JS, [CONFIG, base64.b64encode(MODELO.read_bytes()).decode()])
        await b.close()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / SAIDA.name
        f.write_bytes(base64.b64decode(f64))
        out = json.loads(subprocess.run([sys.executable, str(RECALC), str(f), "300"], capture_output=True, text=True).stdout)
        if out.get("status") != "success" or out.get("total_errors"):
            sys.exit(f"Recálculo com problemas: {out}")
        shutil.copy(f, SAIDA)
    print(f"Gravado {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    asyncio.run(main())
