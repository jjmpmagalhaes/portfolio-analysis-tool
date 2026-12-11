"""Cria PDFs de performance FICTÍCIOS com o formato do relatório de performance do banco.

Reproduz a ordem das páginas, os títulos e as colunas das tabelas que a página lê
(DOCS/FORMATO_PDF_PERFORMANCE.md), com nome, conta, valores e gráficos inventados.
Grava também os valores esperados, para testar a leitura com resultado conhecido.

    PERFORMANCE_ficticio.pdf             tabelas coerentes entre si
    PERFORMANCE_ficticio_divergente.pdf  a tabela por classe mostra, na coluna «Anualizado»,
                                         o valor total (erro conhecido destes extratos)
    PERFORMANCE_ficticio_longo.pdf       a composição por ativo ocupa duas páginas, com linhas
                                         que só têm o valor atual (PPR, plataformas)
    PERFORMANCE_ficticio_ytd.pdf         período «desde o início do ano»: colunas «Últimos 6 meses»,
                                         YTD e «Último ano» (sem anualizado nem acumulado); a carteira
                                         é a DEMO mista mais um seguro Unit Linked que não está no Excel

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

# Composição por ativo (pág. 3): grupo -> [(nome, moeda, VI EUR, VA EUR, valia cambial, valia preço, juros)].
# Nomes com «|» ocupam duas linhas, como no extrato real. None = célula em branco.
COMPOSICAO = {
    "Liquidez": [("Depósitos à Ordem", "EUR", None, 8250.00, None, None, None)],
    "Ações": [("Exemplo Tecnologia Global Holdings|Class A", "USD", 20000.00, 26480.50, -310.20, 6790.70, 112.40),
              ("Exemplo Energia PLC", "GBX", 15400.00, 14520.30, 245.10, -1124.80, 38.90)],
    "Obrigações": [("Exemplo Obrigação 3% 2029", "EUR", 30150.00, 30870.00, 0.00, 720.00, 450.00)],
    "Fundos": [('FUNDO EXEMPLO GLOBAL|"A" (EUR) ACC', "EUR", 25000.00, 27060.00, 0.00, 2060.00, 0.00)],
}


# Período «desde o início do ano» (caso visto num PDF real): outras colunas de rentabilidade.
POSICAO_YTD = "30-11-2026"
CLASSES_YTD = {  # últimos 6 meses, YTD, último ano
    "Liquidez": (0.10, 0.18, 0.20),
    "Obrigações": (1.20, 2.10, 2.40),
    "Ações": (-1.35, 6.20, 7.05),
    "Outros": (0.40, 1.10, 1.30),
}
TOTAL_YTD = {"Últimos 6 meses": -0.42, "ytd": 3.15, "ultimo_ano": 3.60}
# A carteira DEMO mista (TESTES/FIXTURES/DEMO_mista_*.xlsx), com nomes como no extrato do banco,
# mais um seguro Unit Linked que só aparece no PDF de performance.
COMPOSICAO_DEMO = {
    "Liquidez": [("Depósitos à Ordem", "EUR", None, 16802.00, None, None, None)],
    "ETFs": [("VANGUARD S&P 500|UCITS ETF", "EUR", 38500.00, 42000.00, 0.00, 3500.00, 0.00),
             ("VANGUARD EUR|EUROZONE GOVERNMENT|BOND UCITS ETF", "EUR", 13100.00, 12960.00, 0.00, -140.00, 95.20)],
    "Obrigações": [("GOLDMAN SACHS GROUP|2% 03/2028", "EUR", 19300.00, 19578.00, 0.00, 278.00, 390.00),
                   ("MOTA-ENGIL 4,5% 05/2030", "EUR", 9500.00, 9650.00, 0.00, 150.00, 427.50)],
    "Fundos": [('AMUNDI FUNDS EURO|CORPORATE BOND "A"|(EUR) ACC', "EUR", 18000.00, 18360.00, 0.00, 360.00, 0.00),
               ('CT (LUX) PAN|EUROPEAN EQUITIES|"AE" (EUR)', "EUR", 14100.00, 15200.00, 0.00, 1100.00, 0.00),
               ('BGF ESG MULTI-ASSET|"E2" (EUR)', "EUR", 10300.00, 10450.00, 0.00, 150.00, 0.00)],
    "Seguros Unit Linked": [("Exemplo Alocação (fictício)", "EUR", None, 60000.00, None, None, None)],
}


def composicao_longa():
    acoes = []
    for i in range(1, 27):
        vi = 4000.00 + 250 * i
        cambio, preco = round(((i % 5) - 2) * 37.15, 2), round(((i % 7) - 3) * 211.35, 2)
        acoes.append((f"Exemplo Ação {i:02d} (fictício)", ("USD", "EUR", "GBX")[i % 3], vi,
                      round(vi + cambio + preco, 2), cambio, preco, round((i % 4) * 9.85, 2)))
    return {
        "Plano Poupança Reforma": [("PPR Exemplo Ações", "EUR", None, 41250.75, None, None, None),
                                   ("PPR Exemplo Rendimento", "EUR", None, 18400.10, None, None, None)],
        "Plataformas": [("Plataforma Exemplo Trade", "EUR", None, 5120.40, None, None, None)],
        "Ações": acoes,
    }


def linhas_composicao(comp):
    """Linhas da tabela com subtotais e TOTAL calculados: [(tipo, nome, moeda, vi, va, cambio, preco, juros)]."""
    def soma(rows, i):
        vs = [r[i] for r in rows if r[i] is not None]
        return round(sum(vs), 2) if vs else None
    out, todos = [], []
    for grupo, rows in comp.items():
        out.append(("grupo", grupo, None) + tuple(soma(rows, i) for i in range(2, 7)))
        out += [("ativo",) + r for r in rows]
        todos += rows
    out.append(("total", "TOTAL", None) + tuple(soma(todos, i) for i in range(2, 7)))
    return out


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


# Colunas da composição por ativo: (cabeçalho em linhas, centro x). As células numéricas são
# alinhadas à direita, ligeiramente à direita do centro do cabeçalho, como no extrato real.
COLS = [(["Valor Inicial", "(Moeda)"], 205), (["Valor Inicial", "(EUR)"], 275), (["Valor Atual (EUR)"], 345),
        (["Cambiais"], 415), (["Preço"], 485), (["(B)", "Juros/Dividendos", "Recebidos"], 555),
        (["(C) Juros", "Corridos*"], 625), (["Somatório", "(A)+(B)+(C)"], 695), (["Rentabilidade**", "% Total"], 765)]
TOPO, FUNDO, PASSO = H - 160, 90, 16


def pagina_composicao(c, pagina, total):
    cabecalho(c, pagina, total)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "COMPOSIÇÃO DA CARTEIRA POR ATIVO A " + POSICAO)
    c.setFont("Helvetica", 8)
    c.drawCentredString(450, H - 100, "(A) Valias Potenciais (EUR)")
    c.drawCentredString(95, H - 118, "Ativo")
    c.drawCentredString(165, H - 118, "Moeda")
    for textos, x in COLS:
        for j, t in enumerate(textos):
            c.drawCentredString(x, H - 118 - 10 * j, t)


def composicao(c, comp, primeira, total_paginas):
    """Desenha a tabela a partir da página `primeira`; devolve o número de páginas usadas."""
    pagina, y = primeira, TOPO
    pagina_composicao(c, pagina, total_paginas)
    for tipo, nome, moeda, vi, va, cambio, preco, juros in linhas_composicao(comp):
        partes = nome.split("|")
        if y - PASSO * (len(partes) - 1) < FUNDO:
            c.showPage()
            pagina, y = pagina + 1, TOPO
            pagina_composicao(c, pagina, total_paginas)
        c.setFont("Helvetica" if tipo == "ativo" else "Helvetica-Bold", 8)
        c.drawString(32 if tipo == "total" else 40, y, partes[0])
        if moeda:
            c.drawString(155, y, moeda)
        soma = None if cambio is None else round(cambio + preco + (juros or 0), 2)
        rent = "--" if vi is None else num(100 * soma / vi, True)
        for v, (_, x) in zip([None, vi, va, cambio, preco, juros, None, soma], COLS):
            if v is not None:
                c.drawRightString(x + 30, y, num(v))
        c.drawRightString(COLS[8][1] + 30, y, rent)
        for extra in partes[1:]:
            y -= 11
            c.setFont("Helvetica", 8)
            c.drawString(40, y, extra)
        y -= PASSO
    c.setFont("Helvetica", 7)
    c.drawString(40, y - 4, "O Valor Inicial corresponde ao valor líquido dos ativos atualmente em carteira (texto fictício).")
    c.drawString(40, y - 14, "* Os Juros Corridos (C) correspondem aos juros corridos a receber (texto fictício).")
    return pagina - primeira + 1


def criar(destino, divergente=False, comp=COMPOSICAO, ytd=False):
    global POSICAO
    posicao_original = POSICAO
    if ytd:
        POSICAO = POSICAO_YTD
    try:
        _criar(destino, divergente, comp, ytd)
    finally:
        POSICAO = posicao_original


def _criar(destino, divergente, comp, ytd):
    extra = 1 if len(linhas_composicao(comp)) > 20 else 0  # a versão longa usa duas páginas na composição
    n = 12 + extra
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
    # 2. Composição (não lida). Tem «ALOCAÇÃO POR CLASSE DE ATIVO», como o extrato real.
    cabecalho(c, 2, n)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "COMPOSIÇÃO DA CARTEIRA")
    c.drawString(450, H - 95, "ALOCAÇÃO POR CLASSE DE ATIVO")
    c.showPage()
    # 3. Composição por ativo (lida até à coluna Juros/Dividendos)
    usadas = composicao(c, comp, 3, n)
    assert usadas == 1 + extra, usadas
    c.showPage()
    p0 = 3 + usadas
    # 4. Montantes por período (não lidos)
    cabecalho(c, p0, n)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "PERFORMANCE DA CARTEIRA (VÁRIOS PRAZOS)")
    c.showPage()
    # 5-6. Gráficos (imagens)
    for p, titulo, tipo in [(5 + extra, "EVOLUÇÃO HISTÓRICA DA CARTEIRA", "evolucao"),
                            (6 + extra, f"RENTABILIDADE ACUMULADA NO PERÍODO DE {'01-01-2026' if ytd else INICIO} A {POSICAO if ytd else FIM}", "acumulada")]:
        cabecalho(c, p, n)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, H - 70, titulo)
        c.drawImage(grafico(tipo), 40, H - 400, width=760, height=245)
        c.setFont("Helvetica", 8)
        c.drawString(40, H - 420, "O gráfico apresenta valores fictícios. A rentabilidade é calculada segundo o método MWR.")
        c.showPage()
    # 7. Por classe de ativo
    cabecalho(c, 7 + extra, n)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "RENTABILIDADE DA CARTEIRA POR CLASSE DE ATIVO E PERÍODO (%)")
    if ytd:
        linhas = [[k, num(a), num(b), num(cc)] for k, (a, b, cc) in CLASSES_YTD.items()]
        linhas.append([" Total", num(TOTAL_YTD["Últimos 6 meses"]), num(TOTAL_YTD["ytd"]), num(TOTAL_YTD["ultimo_ano"])])
        y = tabela(c, H - 110, [("Classe de Ativo", ""), ("Últimos 6 meses", ""), ("Desde o início", "do ano (YTD)"),
                                ("Último ano", "")], [40, 230, 330, 430], linhas)
    else:
        linhas = [[k, num(a), num(b), num(cc)] for k, (a, b, cc) in CLASSES.items()]
        anual_total = TOTAL["acumulado"] if divergente else TOTAL["anualizado"]
        linhas.append([" Total", num(TOTAL["ytd"]), num(TOTAL["ultimo_ano"]), num(anual_total)])
        y = tabela(c, H - 110, [("Classe de Ativo", ""), ("Desde o início", "do ano (YTD)"), ("Último ano", ""),
                                ("Completo*", "(Anualizado)")], [40, 230, 330, 430], linhas)
    c.setFont("Helvetica", 8)
    if not ytd:
        c.drawString(40, y - 6, f"* Período completo desde {INICIO} a {FIM}")
    c.showPage()
    # 8. Por ativo (a linha TOTAL tem as quatro medidas)
    cabecalho(c, 8 + extra, n)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 70, "RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (%)")
    if ytd:
        linhas = [[n, num(a), num(b), num(cc)] for n, a, b, cc, _ in ATIVOS]
        linhas.append(["TOTAL", num(TOTAL_YTD["Últimos 6 meses"], True), num(TOTAL_YTD["ytd"], True),
                       num(TOTAL_YTD["ultimo_ano"], True)])
        y = tabela(c, H - 110, [("Ativo", ""), ("Últimos 6 meses", ""), ("Desde o início", "do ano (YTD)"),
                                ("Último ano", "")], [40, 230, 330, 430], linhas)
    else:
        linhas = [[n, num(a), num(b), num(cc), num(d)] for n, a, b, cc, d in ATIVOS]
        linhas.append(["TOTAL", num(TOTAL["ytd"], True), num(TOTAL["ultimo_ano"], True),
                       num(TOTAL["anualizado"], True), num(TOTAL["acumulado"], True)])
        y = tabela(c, H - 110, [("Ativo", ""), ("Desde o início", "do ano (YTD)"), ("Último ano", ""),
                                ("Completo*", "(Anualizado)"), ("Completo*", "(Total)")], [40, 230, 330, 430, 530], linhas)
    c.setFont("Helvetica", 8)
    if not ytd:
        c.drawString(40, y - 6, f"* Período completo desde {INICIO} a {FIM}")
    c.showPage()
    # 9-12. Montantes, movimentos e notas (não lidos)
    for p, titulo in [(9, "RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (MONTANTE)"), (10, "MOVIMENTOS"),
                      (11, "NOTAS INFORMATIVAS"), (12, "NOTAS INFORMATIVAS")]:
        cabecalho(c, p + extra, n)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, H - 70, titulo)
        c.showPage()
    c.save()


def main():
    criar(PASTA / "PERFORMANCE_ficticio.pdf")
    criar(PASTA / "PERFORMANCE_ficticio_divergente.pdf", divergente=True)
    longa = composicao_longa()
    criar(PASTA / "PERFORMANCE_ficticio_longo.pdf", comp=longa)
    criar(PASTA / "PERFORMANCE_ficticio_ytd.pdf", comp=COMPOSICAO_DEMO, ytd=True)

    def esperado_comp(comp):
        chaves = ("tipo", "nome", "moeda", "vi_eur", "va_eur", "valia_cambial", "valia_preco", "juros_dividendos")
        out = [dict(zip(chaves, (t, n.replace("|", " "), m, *vs))) for t, n, m, *vs in linhas_composicao(comp)]
        for l in out:  # Somatório (A)+(B)+(C), como desenhado na tabela (sem juros corridos nos fictícios)
            l["somatorio"] = None if l["valia_cambial"] is None else round(l["valia_cambial"] + l["valia_preco"] + (l["juros_dividendos"] or 0), 2)
        return out
    esperado = {
        "data_posicao": "2026-12-09", "inicio": "2025-02-18", "fim": "2026-12-09", "metodo": "MWR (XIRR)",
        "ytd": TOTAL["ytd"], "ultimo_ano": TOTAL["ultimo_ano"], "anualizado": TOTAL["anualizado"],
        "acumulado": TOTAL["acumulado"], "classes": {k: list(v) for k, v in CLASSES.items()},
        "graficos": ["evolucao", "acumulada"],
        "composicao": esperado_comp(COMPOSICAO),
        "composicao_longo": esperado_comp(longa),
        "periodo_ytd": {
            "data_posicao": "2026-11-30", "ytd": TOTAL_YTD["ytd"], "ultimo_ano": TOTAL_YTD["ultimo_ano"],
            "anualizado": None, "acumulado": None, "outras": [{"rotulo": "Últimos 6 meses", "valor": TOTAL_YTD["Últimos 6 meses"]}],
            "classes": {k: list(v) for k, v in CLASSES_YTD.items()}, "classes_colunas": ["Últimos 6 meses", "No ano", "Último ano"],
            "periodo_grafico": "01/01/2026 a 30/11/2026", "composicao": esperado_comp(COMPOSICAO_DEMO),
            "fora_do_excel": [{"grupo": "Seguros Unit Linked", "nome": "Exemplo Alocação (fictício)", "valor": 60000.00}],
        },
    }
    (PASTA / "PERFORMANCE_ficticio_esperado.json").write_text(json.dumps(esperado, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Gravados PERFORMANCE_ficticio.pdf, _divergente.pdf, _longo.pdf, _ytd.pdf e o esperado.")


if __name__ == "__main__":
    main()
