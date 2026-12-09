"""Cria o modelo v11.3 RevPromptIA: o RevRankingISIN com o prompt da IA revisto.

Altera só texto na folha Instruções: a célula A40 (prompt), a célula D19 (como entregar à
IA) e a altura da linha 19 para o texto caber. Nenhuma fórmula, folha, tabela ou gráfico
muda. Os textos vêm de DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md (fonte única).

Uso: python MODELOS/criar_rev_prompt_ia.py
"""
import re
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGEM = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx"
DESTINO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevPromptIA.xlsx"
DOC = RAIZ / "DOCS" / "INSTRUCOES_IA_PREENCHER_MODELO.md"
FOLHA = "xl/worksheets/sheet1.xml"  # Instruções


def bloco(doc, titulo):
    return doc.split(titulo, 1)[1].split("```text\n", 1)[1].split("```", 1)[0].rstrip("\n")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def trocar(xml, ref, texto):
    m = re.search(rf'<c r="{ref}"( s="\d+")?(?: t="\w+")?>(?:(?!</c>).)*</c>', xml, re.S)
    assert m and "<f>" not in m.group(0), f"{ref} não encontrada ou com fórmula"
    novo = f'<c r="{ref}"{m.group(1) or ""} t="inlineStr"><is><t xml:space="preserve">{esc(texto)}</t></is></c>'
    return xml[:m.start()] + novo + xml[m.end():]


def main():
    doc = DOC.read_text(encoding="utf-8")
    zin = zipfile.ZipFile(ORIGEM)
    xml = zin.read(FOLHA).decode("utf-8")
    xml = trocar(xml, "A40", bloco(doc, "## Texto da célula A40"))
    xml = trocar(xml, "D19", bloco(doc, "## Texto da célula D19"))
    xml, n = re.subn(r'(<row r="19"[^>]*?) ht="[\d.]+"', r'\1 ht="47.4"', xml, count=1)
    assert n == 1
    with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as z:
        for info in zin.infolist():
            z.writestr(info, xml.encode("utf-8") if info.filename == FOLHA else zin.read(info.filename))
    print(f"Gravado {DESTINO.name}: A40 e D19 de Instruções revistas.")


if __name__ == "__main__":
    main()
