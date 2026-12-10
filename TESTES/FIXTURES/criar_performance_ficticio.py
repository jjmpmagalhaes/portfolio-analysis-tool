"""Cria PDFs de performance FICTÍCIOS com o formato do relatório de performance do banco.

Reproduz a ordem das páginas, os títulos e as colunas das tabelas que a página lê
(DOCS/FORMATO_PDF_PERFORMANCE.md), com nome, conta, valores e gráficos inventados.
Grava também os valores esperados, para testar a leitura com resultado conhecido.

    PERFORMANCE_ficticio.pdf             tabelas coerentes entre si
    PERFORMANCE_ficticio_divergente.pdf  a tabela por classe mostra, na coluna «Anualizado»,
                                         o valor total (caso visto num extrato real)

Uso: python TESTES/FIXTURES/criar_performance_ficticio.py
"""
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib.pagesizes import A4, landscape  # noqa: E402
from reportlab.lib.utils import ImageReader  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

PASTA = Path(__file__).resolve().parent
W, H = landscape(A4)

INICIO, FIM, POSICAO = "18-02-2025", "09-12-2026", "09-12-2026"
CLASSES = {  # YTD, último ano, completo anualizado
    "Liquidez": (0.12, 0.15, 0.41),
    "Obrigações": (2.35, 2.80, 3.10),
    "Ações": (8.42, 9.10, 6.75),
    "Outros": (1.05, 1.20, 1.60),
}
TOTAL = {"ytd": 5.83, "ultimo_ano": 6.40, "anualizado": 4.92, "acumulado": 9.37}
ATIVOS = [  # nome, YTD, último ano, anualizado, total (None = em branco)
    ("Ações", 8.42, 9.10, 6.75, 12.88),
    ("Exemplo Tecnologia SA", 10.51, 11.02, 7.90, 15.12),
    ("Exemplo Energia PLC", -3.20, -2.95, None, -2.95),
    ("Obrigações", 2.35, 2.80, 3.10, 5.91),
    ("Exemplo Obrigação 3% 2029", 2.35, 2.80, 3.10, 5.91),
    ("Fundos", 4.10, 4.60, 3.80, 7.25),
    ("Fundo Exemplo Global Acc", 4.10, 4.60, 3.80, 7.25),
]


def num(v, pctg=False):
    if v is None:
        return ""
    s = f"{abs(v):,.2f}".replace(",", " ").replace(".", ",")
    return ("-" if v < 0 else "") + s + ("%" if pctg else "")


def grafico(tipo):
    fig, ax = plt.subplots(figsize=(10.1, 3.25), dpi=300)
    if tipo == "evolucao":
        xs = list(range(60))
        ax.fill_between(xs, [100000 + 900 * x + (x % 7) * 400 for x in xs], color="#c9d7e3")
        ax2 = ax.twinx()
        ax2.plot(xs, [0.16 * x for x in xs], color="#e75924")
        ax.set_title("Valor da carteira e rentabilidade acumulada (fictício)")
    else:
        for i, (c, cor) in enumerate([("Ações", "#104862"), ("Obrigações", "#e75924"), ("Total", "#7f7f7f")]):
            ax.plot(range(60), [(i + 1) * 0.08 * x for x in range(60)], label=c, color=cor)
        ax.legend()
        ax.set_title("Rentabilidade acumulada por classe (fictício)")
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return ImageReader(buf)


def cabecalho(c, pagina, total=12):
    c.setFont("Helvetica", 9)
    c.drawRightString(W - 30, H - 30, "RELATÓRIO DE PERFORMANCE")
    c.drawString(30, 20, "Banco Exemplo, S.A. (fictício)")
    c.drawRightString(W - 30, 20, f"Página {pagina} / {total}")


def tabela(c, y, cabecalhos, xs, linhas, negrito=("Total", "TOTAL")):
    c.setFont("Helvetica", 8)
    for (t1, t2), x in zip(cabecalhos, xs):
        c.drawString(x, y, t1)
        if t2:
            c.drawString(x, y - 10, t2)
    y -= 34
    for linha in linhas:
        c.setFont("Helvetica-Bold" if linha[0].strip() in negrito else "Helvetica", 8)
        c.drawString(40, y, linha[0])
        for v, x in zip(linha[1:], xs[1:]):
            c.drawRightString(x + 60, y, v)
        y -= 16
    return y


def criar(destino, divergente=False):
    c = canvas.Canvas(str(destino), pagesize=(W, H))
    c.setTitle("Relatório de performance (fictício)")
    # 1. Capa (o nome e a conta são ignorados pela página)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(40, H - 80, "RELATÓRIO DE")
    c.drawString(40, H - 106, "PERFORMANCE")
    c.setFont("Helvetica", 10)
    y = H - 200
    for rot, val in [("NOME DO CLIENTE", "Cliente Fictício"), ("NÚMERO DA CONTA", "000000"),
                     ("DATA DE EMISSÃO", FIM), ("DATA DE POSIÇÃO", POSICAO), ("MOEDA", "EUR"),
                     ("TIPO DE RENTABILIDADE", "MWR (XIRR)")]:
        c.drawString(80, y, rot)
        c.drawString(80, y - 14, val)
        y -= 36
    c.showPage()
    # 2-4. Composição e montantes (não lidos)
    for p, titulo in [(2, "COMPOSIÇÃO DA CARTEIRA"), (3, "COMPOSIÇÃO DA CARTEIRA POR ATIVO A " + POSICAO),
                      (4, "PERFORMANCE DA CARTEIRA (VÁRIOS PRAZOS)")]:
        cabecalho(c, p)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, H - 70, titulo)
        c.showPage()
    # 5-6. Gráficos (imagens)
    for p, titulo, tipo in [(5, "EVOLUÇÃO HISTÓRICA DA CARTEIRA", "evolucao"),
                            (6, f"RENTABILIDADE ACUMULADA NO PERÍODO DE {INICIO} A {FIM}", "acumulada")]:
        cabecalho(c, p)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, H - 70, titulo)
        c.drawImage(grafico(tipo), 40, H - 400, width=760, height=245)
        c.setFont("Helvetica", 8)
        c.drawString(40, H - 420, "O gráfico apresenta valores fictícios. A rentabilidade é calculada segundo o método MWR.")
        c.showPage()
    # 7. Por classe de ativo
    cabecalho(c, 7)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "RENTABILIDADE DA CARTEIRA POR CLASSE DE ATIVO E PERÍODO (%)")
    linhas = [[k, num(a), num(b), num(cc)] for k, (a, b, cc) in CLASSES.items()]
    anual_total = TOTAL["acumulado"] if divergente else TOTAL["anualizado"]
    linhas.append([" Total", num(TOTAL["ytd"]), num(TOTAL["ultimo_ano"]), num(anual_total)])
    y = tabela(c, H - 110, [("Classe de Ativo", ""), ("Desde o início", "do ano (YTD)"), ("Último ano", ""),
                            ("Completo*", "(Anualizado)")], [40, 230, 330, 430], linhas)
    c.setFont("Helvetica", 8)
    c.drawString(40, y - 6, f"* Período completo desde {INICIO} a {FIM}")
    c.showPage()
    # 8. Por ativo (a linha TOTAL tem as quatro medidas)
    cabecalho(c, 8)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (%)")
    linhas = [[n, num(a), num(b), num(cc), num(d)] for n, a, b, cc, d in ATIVOS]
    linhas.append(["TOTAL", num(TOTAL["ytd"], True), num(TOTAL["ultimo_ano"], True),
                   num(TOTAL["anualizado"], True), num(TOTAL["acumulado"], True)])
    y = tabela(c, H - 110, [("Ativo", ""), ("Desde o início", "do ano (YTD)"), ("Último ano", ""),
                            ("Completo*", "(Anualizado)"), ("Completo*", "(Total)")], [40, 230, 330, 430, 530], linhas)
    c.setFont("Helvetica", 8)
    c.drawString(40, y - 6, f"* Período completo desde {INICIO} a {FIM}")
    c.showPage()
    # 9-12. Montantes, movimentos e notas (não lidos)
    for p, titulo in [(9, "RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (MONTANTE)"), (10, "MOVIMENTOS"),
                      (11, "NOTAS INFORMATIVAS"), (12, "NOTAS INFORMATIVAS")]:
        cabecalho(c, p)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, H - 70, titulo)
        c.showPage()
    c.save()


def main():
    criar(PASTA / "PERFORMANCE_ficticio.pdf")
    criar(PASTA / "PERFORMANCE_ficticio_divergente.pdf", divergente=True)
    esperado = {
        "data_posicao": "2026-12-09", "inicio": "2025-02-18", "fim": "2026-12-09", "metodo": "MWR (XIRR)",
        "ytd": TOTAL["ytd"], "ultimo_ano": TOTAL["ultimo_ano"], "anualizado": TOTAL["anualizado"],
        "acumulado": TOTAL["acumulado"], "classes": {k: list(v) for k, v in CLASSES.items()},
        "graficos": ["evolucao", "acumulada"],
    }
    (PASTA / "PERFORMANCE_ficticio_esperado.json").write_text(json.dumps(esperado, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Gravados PERFORMANCE_ficticio.pdf, PERFORMANCE_ficticio_divergente.pdf e o esperado.")


if __name__ == "__main__":
    main()
