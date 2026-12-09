"""Cria o modelo v11.3 RevIA: o RevRankingISIN com uma folha de texto «Instruções IA» no fim.

Não altera nenhuma fórmula, folha, gráfico ou nome existente: acrescenta a folha nova e
atualiza só os quatro ficheiros internos que listam as folhas. O texto vem do bloco
«Conteúdo da folha Instruções IA» de DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md.

Uso: python MODELOS/criar_rev_ia.py
"""
import re
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGEM = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx"
DESTINO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevIA.xlsx"
DOC = RAIZ / "DOCS" / "INSTRUCOES_IA_PREENCHER_MODELO.md"
NOME = "Instruções IA"
ALTERADOS = {"xl/workbook.xml", "xl/_rels/workbook.xml.rels", "[Content_Types].xml", "docProps/app.xml"}


def texto():
    doc = DOC.read_text(encoding="utf-8")
    bloco = doc.split("## Conteúdo da folha «Instruções IA»", 1)[1].split("```text\n", 1)[1].split("```", 1)[0]
    return bloco.rstrip("\n").split("\n")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def folha(linhas):
    rows = "".join(
        f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t xml:space="preserve">{esc(l)}</t></is></c></row>' if l.strip()
        else f'<row r="{i}"/>' for i, l in enumerate(linhas, 1))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<dimension ref="A1:A{len(linhas)}"/><sheetViews><sheetView workbookViewId="0"/></sheetViews>'
            '<sheetFormatPr defaultRowHeight="15"/><cols><col min="1" max="1" width="120" customWidth="1"/></cols>'
            f'<sheetData>{rows}</sheetData>'
            '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/></worksheet>')


def main():
    zin = zipfile.ZipFile(ORIGEM)
    nomes = zin.namelist()
    n = max(int(m.group(1)) for x in nomes if (m := re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", x))) + 1
    parte = f"xl/worksheets/sheet{n}.xml"

    wb = zin.read("xl/workbook.xml").decode("utf-8")
    sheet_id = max(int(x) for x in re.findall(r'<sheet [^>]*sheetId="(\d+)"', wb)) + 1
    rels = zin.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    rid = "rId%d" % (max(int(x) for x in re.findall(r'Id="rId(\d+)"', rels)) + 1)
    wb = wb.replace("</sheets>", f'<sheet name="{NOME}" sheetId="{sheet_id}" r:id="{rid}"/></sheets>', 1)
    rels = rels.replace("</Relationships>",
                        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        f'relationships/worksheet" Target="worksheets/sheet{n}.xml"/></Relationships>', 1)
    ct = zin.read("[Content_Types].xml").decode("utf-8")
    ct = ct.replace("</Types>", f'<Override PartName="/{parte}" ContentType="application/vnd.openxmlformats-'
                                'officedocument.spreadsheetml.worksheet+xml"/></Types>', 1)
    app = zin.read("docProps/app.xml").decode("utf-8")
    n_folhas = int(re.search(r"<vt:lpstr>Worksheets</vt:lpstr></vt:variant><vt:variant><vt:i4>(\d+)", app).group(1))
    app = app.replace(f"<vt:lpstr>Worksheets</vt:lpstr></vt:variant><vt:variant><vt:i4>{n_folhas}<",
                      f"<vt:lpstr>Worksheets</vt:lpstr></vt:variant><vt:variant><vt:i4>{n_folhas + 1}<", 1)
    titulos = re.search(r'<TitlesOfParts><vt:vector size="(\d+)" baseType="lpstr">((?:<vt:lpstr>.*?</vt:lpstr>)*)</vt:vector>', app)
    partes = re.findall(r"<vt:lpstr>(.*?)</vt:lpstr>", titulos.group(2))
    partes.insert(n_folhas, NOME)
    app = app.replace(titulos.group(0), f'<TitlesOfParts><vt:vector size="{len(partes)}" baseType="lpstr">'
                      + "".join(f"<vt:lpstr>{p}</vt:lpstr>" for p in partes) + "</vt:vector>")

    novos = {"xl/workbook.xml": wb, "xl/_rels/workbook.xml.rels": rels, "[Content_Types].xml": ct, "docProps/app.xml": app}
    with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as z:
        for info in zin.infolist():
            z.writestr(info, novos[info.filename].encode("utf-8") if info.filename in novos else zin.read(info.filename))
        z.writestr(parte, folha(texto()))
    print(f"Gravado {DESTINO.name}: folha «{NOME}» ({parte}), {len(texto())} linhas.")


if __name__ == "__main__":
    main()
