"""Gerador do relatório de reunião em PowerPoint a partir do JSON do contrato de dados.

Uso:
    python -m RELATORIO.gerar_pptx carteira.json --marca pasta_da_marca \
        [--externos externos.json] [--codigo JP705123] [--incluir C2] [--excluir O2] [-o pasta]

- O JSON vem do extrator (RELATORIO/extrair.py).
- A marca é uma pasta com marca.json e imagens. A neutra está em RELATORIO/marcas/neutra;
  a de uma instituição fica fora do repositório.
- Os externos (perfil MiFID, mercado, performance, temas, produtos, próximos passos) são opcionais.
- O nome do ficheiro segue <CÓDIGO>_AnaliseCarteira_<DDmmAAAA>. Sem código, usa CÓDIGO_CLIENTE.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import io
import json
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
from decimal import ROUND_HALF_UP, Decimal

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

MARCA_NEUTRA = Path(__file__).parent / "marcas" / "neutra"
CODIGO_VAZIO = "CÓDIGO_CLIENTE"


# =====================================================================
# Formatação (pt-PT)
# =====================================================================

def nf(v: float, d: int = 0) -> str:
    # Empates arredondam para longe do zero, como o ARRED do Excel (22,5 -> 23).
    q = Decimal(abs(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return ("−" if v < 0 and q != 0 else "") + s


def pct(v: float, d: int = 1) -> str:
    return nf(v * 100, d) + "%"


def spct(v: float, d: int = 1) -> str:
    return ("+" if v > 0 else "") + pct(v, d)


def eur(v: float) -> str:
    return ("−" if v < 0 else "") + "€" + nf(abs(v), 0)


def mil(v: float, d: int = 1) -> str:
    return ("−" if v < 0 else "") + "€" + nf(abs(v) / 1000, d) + " mil"


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def mostrar(campo: dict, fmt) -> str:
    """Apresenta um valor do contrato respeitando o estado."""
    e = campo.get("estado")
    if e == "indisponivel":
        return "n.d."
    if e == "pendente" or campo.get("valor") is None:
        return "Por confirmar"
    txt = fmt(campo["valor"])
    return "≥ " + txt if e == "minimo" else txt


# =====================================================================
# Construtor de diapositivos
# =====================================================================

def sem_estilo(shp):
    """Retira o estilo do tema (sombra e contorno herdados) de uma forma."""
    st = shp._element.find(qn("p:style"))
    if st is not None:
        shp._element.remove(st)
    return shp


class Deck:
    W, H = 13.333, 7.5

    def __init__(self, marca_dir: Path):
        self.dir = marca_dir
        self.m = json.loads((marca_dir / "marca.json").read_text(encoding="utf-8"))
        c = self.m["cores"]
        self.C = {k: RGBColor.from_string(v) for k, v in c.items()}
        self.F = self.m.get("fonte", "Calibri")
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(self.W), Inches(self.H)
        self.blank = self.prs.slide_layouts[6]
        self.n = 0
        self.etiqueta = None  # ex.: «Simulação ilustrativa», no canto de cada diapositivo de conteúdo

    # ---------- imagens da marca ----------
    def img(self, nome):
        p = self.m.get("imagens", {}).get(nome)
        return (self.dir / p) if p and (self.dir / p).exists() else None

    # ---------- primitivas ----------
    def rect(self, s, x, y, w, h, cor, redondo=False, raio=0.08, nome=None):
        shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if redondo else MSO_SHAPE.RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
        if redondo:
            shp.adjustments[0] = min(0.5, raio / min(w, h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = cor
        shp.line.fill.background()
        sem_estilo(shp)
        if nome:
            shp.name = nome
        return shp

    def text(self, s, x, y, w, h, conteudo, size=12, color=None, bold=False, italic=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, shape=None, espaco=0):
        """conteudo: str, ou lista de parágrafos; cada parágrafo é str ou lista de (texto, opções)."""
        if shape is None:
            shape = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        paras = conteudo if isinstance(conteudo, list) else [conteudo]
        for i, p in enumerate(paras):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = align
            if espaco:
                para.space_after = Pt(espaco)
            runs = p if isinstance(p, list) else [(p, {})]
            for t, o in runs:
                r = para.add_run()
                r.text = t
                f = r.font
                f.name = self.F
                f.size = Pt(o.get("size", size))
                f.bold = o.get("bold", bold)
                f.italic = o.get("italic", italic)
                f.color.rgb = o.get("color", color or self.C["texto"])
        return shape

    def label_box(self, s, x, y, w, h, texto, fill, color, size=12, bold=True, redondo=True):
        shp = self.rect(s, x, y, w, h, fill, redondo=redondo, raio=0.06)
        self.text(s, 0, 0, 0, 0, texto, size=size, color=color, bold=bold, align=PP_ALIGN.CENTER,
                  anchor=MSO_ANCHOR.MIDDLE, shape=shp)
        return shp

    def circle(self, s, x, y, d, texto, fill, size=12):
        shp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.fill.background()
        sem_estilo(shp)
        self.text(s, 0, 0, 0, 0, texto, size=size, color=RGBColor(255, 255, 255), bold=True,
                  align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=shp)
        return shp

    @staticmethod
    def _origem(img):
        """Caminho de ficheiro, ou imagem embutida {"data": "data:image/png;base64,…"} (ex.: gráficos do PDF)."""
        if isinstance(img, dict):
            return io.BytesIO(base64.b64decode(img["data"].split(",", 1)[1]))
        return str(img)

    def picture(self, s, path, x, y, w, h, cobrir=False):
        pic = s.shapes.add_picture(self._origem(path), Inches(x), Inches(y), Inches(w), Inches(h))
        if cobrir:  # recorta para preencher sem deformar
            iw, ih = Image.open(self._origem(path)).size
            alvo, real = w / h, iw / ih
            if real > alvo:
                corte = (1 - alvo / real) / 2
                pic.crop_left = pic.crop_right = corte
            else:
                corte = (1 - real / alvo) / 2
                pic.crop_top = pic.crop_bottom = corte
        return pic

    # ---------- elementos compostos ----------
    def canto_marca(self, s):
        if not self.m.get("canto_marca"):
            return
        tri = s.shapes.add_shape(MSO_SHAPE.RIGHT_TRIANGLE, Inches(12.06), Inches(6.32), Inches(1.28), Inches(1.1))
        tri._element.spPr.find(qn("a:xfrm")).set("flipH", "1")
        tri.fill.solid()
        tri.fill.fore_color.rgb = self.C["primaria"]
        tri.line.fill.background()
        sem_estilo(tri)
        logo = self.img("logo_claro")
        if logo:
            self.picture(s, logo, 12.72, 6.98, 0.5, 0.172)

    def base(self, titulo, mensagem, seccao=None):
        s = self.prs.slides.add_slide(self.blank)
        self.n += 1
        self.rect(s, 0, 7.42, self.W, 0.08, self.C["primaria"])
        self.text(s, 0.6, 0.32, 11.0, 0.52, titulo, size=24, bold=True, color=self.C["primaria"], anchor=MSO_ANCHOR.MIDDLE)
        self.text(s, 0.6, 0.86, 11.4, 0.62, mensagem, size=15)
        self.text(s, 0.6, 7.05, 0.5, 0.25, str(self.n), size=9, color=self.C["cinza"])
        if self.etiqueta:
            self.label_box(s, 10.75, 0.38, 2.0, 0.34, self.etiqueta, self.C["destaque"], RGBColor(255, 255, 255), size=10.5)
        self.canto_marca(s)
        return s

    def nota(self, s, texto):
        self.text(s, 1.15, 6.88, 10.6, 0.42, texto, size=9, color=self.C["cinza"])

    def falar(self, s, texto):
        s.notes_slide.notes_text_frame.text = texto

    def kpi(self, s, x, y, w, h, valor, rotulo, cor=None, fill=None):
        self.rect(s, x, y, w, h, fill or self.C["claro"], redondo=True)
        self.text(s, x + 0.18, y + 0.08, w - 0.3, h * 0.52, valor, size=24, bold=True,
                  color=cor or self.C["primaria"], anchor=MSO_ANCHOR.BOTTOM)
        self.text(s, x + 0.18, y + h * 0.6, w - 0.3, h * 0.36, rotulo, size=11)

    def ponto(self, s, n, x, y, w, titulo, corpo, hh=None, bh=0.75, fs=12, cor=None):
        if hh is None:  # títulos longos ocupam duas linhas
            hh = 0.6 if len(titulo) * 0.085 > (w - 0.5) else 0.36
        self.circle(s, x, y, 0.36, str(n), cor or self.C["primaria"])
        self.text(s, x + 0.5, y, w - 0.5, hh, titulo, size=13.5, bold=True, color=self.C["primaria"])
        self.text(s, x + 0.5, y + hh + 0.02, w - 0.5, bh, corpo, size=fs)

    def subtitulo(self, s, x, y, w, texto):
        self.text(s, x, y, w, 0.3, texto, size=12, bold=True, color=self.C["primaria"])

    def tabela(self, s, x, y, w, cabecalho, linhas, larguras, alinhar=None, fs=11, rh=0.4, cores=None):
        rows, cols = len(linhas) + 1, len(cabecalho)
        gf = s.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(rh * rows))
        t = gf.table
        t.first_row = True
        t.horz_banding = False
        for j, lw in enumerate(larguras):
            t.columns[j].width = Inches(lw)
        alinhar = alinhar or ["l"] * cols
        al = {"l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER}
        for i in range(rows):
            t.rows[i].height = Inches(rh)
            for j in range(cols):
                cell = t.cell(i, j)
                cell.margin_left = cell.margin_right = Inches(0.08)
                cell.margin_top = cell.margin_bottom = Inches(0.02)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.fill.solid()
                if i == 0:
                    cell.fill.fore_color.rgb = self.C["primaria"]
                    txt, color, bold = cabecalho[j], RGBColor(255, 255, 255), True
                else:
                    cell.fill.fore_color.rgb = RGBColor(255, 255, 255) if i % 2 else self.C["claro"]
                    v = linhas[i - 1][j]
                    txt = v if isinstance(v, str) else str(v)
                    color = (cores or {}).get((i - 1, j), self.C["texto"])
                    bold = (cores or {}).get(("bold", i - 1), False)
                tf = cell.text_frame
                tf.paragraphs[0].text = ""
                tf.paragraphs[0].alignment = al[alinhar[j]]
                r = tf.paragraphs[0].add_run()
                r.text = txt
                r.font.name, r.font.size, r.font.bold = self.F, Pt(fs), bold
                r.font.color.rgb = color
        return t

    def grafico_barras(self, s, x, y, w, h, rotulos, valores, cores, fmt='0.0"%"', horizontal=True,
                       maximo=None, minimo=None, rotulos_em_baixo=False, gap=50):
        cd = CategoryChartData()
        cd.categories = rotulos
        cd.add_series("Série", valores)
        tipo = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
        ch = s.shapes.add_chart(tipo, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
        ch.has_legend = False
        ch.has_title = False
        ch.font.name, ch.font.size = self.F, Pt(10.5)
        ch.font.color.rgb = self.C["texto"]
        plot = ch.plots[0]
        plot.gap_width = gap
        plot.vary_by_categories = False
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.number_format, dl.number_format_is_linked = fmt, False
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size = Pt(10)
        ser = plot.series[0]
        for i, c in enumerate(cores if isinstance(cores, list) else [cores] * len(valores)):
            pt = ser.points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = c
        va, ca = ch.value_axis, ch.category_axis
        va.visible = False
        va.has_major_gridlines = False
        if maximo is not None:
            va.maximum_scale = maximo
        if minimo is not None:
            va.minimum_scale = minimo
        ca.has_major_gridlines = False
        ca.format.line.color.rgb = self.C["linha"]
        ca.tick_labels.font.size = Pt(10.5)
        if horizontal:
            ca.reverse_order = True
        if rotulos_em_baixo:
            ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        return ch

    def grafico_donut(self, s, x, y, w, h, rotulos, valores, cores):
        cd = CategoryChartData()
        cd.categories = rotulos
        cd.add_series("Série", valores)
        ch = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
        ch.has_legend = False
        ch.has_title = False
        plot = ch.plots[0]
        for i, c in enumerate(cores):
            pt = plot.series[0].points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = c
            pt.format.line.color.rgb = RGBColor(255, 255, 255)
        hole = plot._element.find(qn("c:holeSize"))
        if hole is not None:
            hole.set("val", "62")
        return ch

    def grafico_linha(self, s, x, y, w, h, rotulos, valores, cor, fmt='0"%"'):
        cd = CategoryChartData()
        cd.categories = rotulos
        cd.add_series("Rentabilidade acumulada", valores)
        ch = s.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
        ch.has_legend = False
        ch.has_title = False
        ch.font.name, ch.font.size = self.F, Pt(9)
        ser = ch.plots[0].series[0]
        ser.smooth = False
        ser.marker.style = XL_MARKER_STYLE.NONE
        ser.format.line.color.rgb = cor
        ser.format.line.width = Pt(2)
        va = ch.value_axis
        va.has_major_gridlines = True
        va.major_gridlines.format.line.color.rgb = self.C["claro"]
        va.tick_labels.number_format, va.tick_labels.number_format_is_linked = fmt, False
        va.format.line.fill.background()
        ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        ch.category_axis.format.line.color.rgb = self.C["linha"]
        return ch

    def grafico_colunas_series(self, s, x, y, w, h, rotulos, series, cores, fmt="0.0"):
        cd = CategoryChartData()
        cd.categories = rotulos
        for nome, vals in series:
            cd.add_series(nome, vals)
        ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
        ch.font.name, ch.font.size = self.F, Pt(9.5)
        ch.has_title = False
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        plot = ch.plots[0]
        plot.gap_width = 60
        plot.has_data_labels = True
        plot.data_labels.number_format, plot.data_labels.number_format_is_linked = fmt, False
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        plot.data_labels.font.size = Pt(8.5)
        for ser, c in zip(plot.series, cores):
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = c
        ch.value_axis.visible = False
        ch.value_axis.has_major_gridlines = False
        ch.category_axis.format.line.color.rgb = self.C["linha"]
        return ch


# =====================================================================
# Regras de conteúdo
# =====================================================================

NOMES_CURTOS_MAX = 34


def curto(nome: str) -> str:
    return nome if len(nome) <= NOMES_CURTOS_MAX else nome[: NOMES_CURTOS_MAX - 1] + "…"


class Relatorio:
    def __init__(self, dados: dict, marca: Path, externos: dict | None, codigo: str | None,
                 incluir=(), excluir=()):
        self.d = dados
        self.x = {**dados.get("externos", {}), **(externos or {})}
        self.codigo = codigo or CODIGO_VAZIO
        self.k = Deck(marca)
        self.C = self.k.C
        self.total = num(dados["resumo"]["valor_total"]["valor"]) or 0
        self.pos = [p for p in dados["posicoes"] if p.get("instrumento") != "Liquidez"]
        self.classes = {l["rotulo"]: num(l.get("peso")) for l in dados["composicao"]["por_classe"]}
        self.data_ref = dados["meta"]["data_referencia"]["valor"] or ""
        sug = dict(dados["derivados"]["seccoes_sugeridas"])
        sug["C5"] = bool(self.x.get("produtos"))
        sug["O1"] = bool(self.x.get("performance"))
        sug["O3"] = bool((self.x.get("composicao_ativos") or {}).get("linhas"))
        sug["O2"] = dados["stress"]["total"]["estado"] == "ok"
        for c in incluir:
            sug[c] = True
        for c in excluir:
            sug[c] = False
        # Sem obrigações diretas não há secção C3, mesmo que tenha sido escolhida.
        if not any(p.get("instrumento") == "Obrigação" for p in self.pos):
            sug["C3"] = False
        # Simulação (carteira criada na página a partir de um perfil): sem histórico, sem extrato do banco.
        self.sim = bool((dados["derivados"].get("simulacao") or {}).get("ativa"))
        self.perfil_sim = (dados["derivados"].get("simulacao") or {}).get("perfil")
        if self.sim:
            for c in ("O1", "O3", "C5"):
                sug[c] = False
            self.k.etiqueta = "Simulação ilustrativa"
        self.sec = sug

    # ---------- utilitários ----------
    def data_pt(self) -> str:
        try:
            return dt.date.fromisoformat(self.data_ref).strftime("%d/%m/%Y")
        except ValueError:
            return "data por confirmar"

    # Ativos do relatório de performance que não estão no extrato de posições (ex.: seguros Unit Linked):
    # ficam fora dos cálculos do modelo e o relatório di-lo.
    FX_RELEVANTE = 0.10

    def fx_relevante(self) -> bool:
        """Exposição cambial sem cobertura que justifica destaque no sumário e nos temas (≥ 10% da carteira)."""
        return sum(self.exposicao_cambial().values()) >= self.FX_RELEVANTE

    def fora(self):
        return (self.x.get("fora_da_analise") or {}).get("linhas") or []

    def fora_txt(self) -> str:
        f = self.fora()
        if not f:
            return ""
        itens = [f"{l['nome']} ({l['grupo']}" + (f", {eur(l['valor'])}" if l.get("valor") is not None else "") + ")" for l in f]
        return (f" Fora desta análise: {juntar(itens)}, " + ("que estão" if len(f) > 1 else "que está")
                + " no relatório de performance do banco mas não no extrato de posições.")

    def fonte(self, extra="") -> str:
        origem = "simulação na página" if self.sim else "extrato de posição"
        base = f"Fonte: {origem} a {self.data_pt()}; modelo de diagnóstico v{self.d['meta']['versao_modelo']['valor']}."
        return (extra + " " + base).strip()

    def cl(self, nome):
        return self.classes.get(nome) or 0

    def ranking_minimo(self) -> bool:
        return self.d["concentracao"]["ranking_minimo"]["valor"] is True

    def maior_pos(self):
        """Maior posição segundo o ranking por ISIN do modelo (validado), não a maior linha.

        Devolve a primeira linha com esse nome (para instrumento e ISIN) e o campo de peso do
        ranking, que pode ser um mínimo («≥»). None se o ranking não tiver nome."""
        conc = self.d["concentracao"]["maior_posicao"]
        nome = conc["nome"]["valor"]
        if not nome:
            return None
        linha = next((p for p in self.pos if p.get("nome") == nome), {})
        return {**linha, "nome": nome, "peso_campo": conc["peso"]}

    def peso_maior(self, d=0) -> str:
        return mostrar(self.maior_pos()["peso_campo"], lambda v: pct(v, d))

    def cl_txt(self, nome, d=0) -> str:
        """Peso de uma classe para mostrar: n.d. quando a composição não é conhecida."""
        return pct(self.cl(nome), d) if self.composicao_conhecida() else "n.d."

    def fundos(self):
        return {f["isin"]: f for f in self.d["fundos"]}

    # ---------- mensagens ----------
    def composicao_conhecida(self) -> bool:
        """Falso quando alguma classe está n.d.: sem informação não é o mesmo que 0%."""
        return all(l["estado"] == "ok" for l in self.d["composicao"]["por_classe"])

    def frase_composicao(self) -> str:
        if not self.composicao_conhecida():
            return "composição por classe por confirmar"
        partes = [f"{pct(self.cl(c), 0)} em {c.lower()}" for c in ("Ações", "Obrigações", "Misto", "Liquidez") if self.cl(c) > 0.005]
        return ", ".join(partes[:-1]) + (" e " if len(partes) > 1 else "") + partes[-1] if partes else "composição por confirmar"

    def perfil_carteira(self) -> str:
        if not self.composicao_conhecida():
            return "por confirmar"
        cresc = self.cl("Ações") + self.cl("Misto") / 2
        if cresc >= 0.6:
            return "orientada para o crescimento"
        if cresc <= 0.25:
            return "essencialmente defensiva"
        return "equilibrada entre crescimento e proteção"

    def exposicao_cambial(self):
        """Exposição cambial sem cobertura, por moeda, com GBX (pence) mostrado como GBP."""
        out = {}
        for m, v in self.d["derivados"]["exposicao_cambial_nao_coberta"].items():
            out[moeda_cliente(m)] = out.get(moeda_cliente(m), 0) + v
        return out

    def moeda_exposicao(self, p):
        """Moeda a que a posição está exposta: a moeda-base de um fundo ou ETF sem cobertura,
        senão a moeda da posição (mesma regra do derivado do extrator)."""
        fi = self.fundos().get(p.get("isin")) or {}
        if fi.get("moeda_base") and fi["moeda_base"] != "EUR" and str(fi.get("cobertura_cambial") or "").lower().startswith("não"):
            return fi["moeda_base"]
        return p.get("moeda")

    def origem_cambial(self, moeda):
        """Peso da exposição a uma moeda por origem: títulos diretos, fundos e ETF, liquidez.
        Mesma regra do derivado do extrator: fundo ou ETF com moeda-base estrangeira e sem
        cobertura conta na moeda-base."""
        partes = {"titulos": 0.0, "fundos": 0.0, "liquidez": 0.0}
        for p in self.d["posicoes"]:
            if num(p.get("valor")) is None or not self.total:
                continue
            m = self.moeda_exposicao(p)
            if not m or moeda_cliente(m) != moeda:
                continue
            tipo = "fundos" if p.get("instrumento") in ("Fundo", "ETF") else "liquidez" if p.get("instrumento") == "Liquidez" else "titulos"
            partes[tipo] += p["valor"] / self.total
        return partes

    def frase_cambial(self):
        """Ex.: «40% da carteira exposta ao USD sem cobertura cambial, em fundos e ETF com moeda-base USD.»
        A moeda-base é uma aproximação: um fundo global em USD tem por dentro outras moedas."""
        m, v = max(self.exposicao_cambial().items(), key=lambda kv: kv[1])
        desc = {"titulos": f"em títulos cotados em {m}", "fundos": f"em fundos e ETF com moeda-base {m}",
                "liquidez": f"em contas de liquidez em {m}"}
        origens = [(peso, desc[k]) for k, peso in self.origem_cambial(m).items() if peso > 0.0005]
        base = f"{pct(v, 0)} da carteira exposta ao {m} sem cobertura cambial"
        if len(origens) == 1:
            return f"{base}, {origens[0][1]}."
        return f"{base}: " + juntar([f"{pct(peso, 0)} {d}" for peso, d in origens]) + "."

    def maior_emitente_txt(self):
        """Ponto do maior emitente direto, só quando acrescenta informação à maior posição."""
        e = self.d["concentracao"]["maior_emitente"]
        nome, mp = e["nome"]["valor"], self.maior_pos()
        if not nome or not num(e["peso"]["valor"]) or (mp and mesmo_nome(nome, mp["nome"])):
            return None
        credito = any(p.get("instrumento") == "Obrigação" and mesmo_nome(p.get("emitente") or "", nome) for p in self.pos)
        return [f"Maior emitente direto: {mostrar(e['peso'], lambda v: pct(v, 0))}",
                f"{nome} é a maior exposição {'de crédito' if credito else 'direta'} a um só emitente."]

    def temas_sugeridos(self):
        if self.x.get("temas_reuniao"):
            return self.x["temas_reuniao"]
        temas = []
        conc = self.d["concentracao"]
        mp_nome, mp_peso = conc["maior_posicao"]["nome"]["valor"], conc["maior_posicao"]["peso"]
        # Usa a maior posição do ranking por ISIN (validado), com «≥» quando é um mínimo.
        if self.sec.get("C4") and mp_nome and num(mp_peso["valor"]) is not None:
            mp_pos = next((p for p in self.pos if p.get("nome") == mp_nome), None)
            if mp_pos and mp_pos.get("instrumento") in ("Fundo", "ETF") and mp_pos.get("classe") in ("Liquidez", "Monetário"):
                temas.append(["↔", f"Confirmar a liquidez necessária face aos {mostrar(mp_peso, lambda v: pct(v, 0))} "
                                   f"em {curto(mp_nome)} (monetário)"])
            else:
                temas.append(["↔", f"Rever o peso de {curto(mp_nome)} ({mostrar(mp_peso, lambda v: pct(v, 0))}) "
                                   "e a diversificação das maiores posições"])
        fx = self.exposicao_cambial() if self.fx_relevante() else {}
        if fx:
            m, v = max(fx.items(), key=lambda kv: kv[1])
            temas.append(["?", f"Avaliar a cobertura cambial de parte dos {pct(v, 0)} expostos ao {m}"])
        prazos = self.d["derivados"]["prazo_residual_anos"]
        if prazos and min(p["anos"] for p in prazos) < 3:
            temas.append(["↑", "Avaliar alongar o prazo de parte das obrigações para fixar yields por mais tempo"])
        if self.composicao_conhecida() and self.cl("Ações") < 0.2:
            temas.append(["?", f"Confirmar se {pct(self.cl('Ações'), 0)} em ações está alinhado com o horizonte e os objetivos"])
        liq = num(self.d["resumo"]["liquidez_peso"]["valor"]) or 0
        if liq > 0.1:
            temas.append(["?", f"Confirmar se {pct(liq, 0)} em liquidez corresponde às necessidades do cliente"])
        if conc["ranking_minimo"]["valor"]:
            temas.append(["!", "Identificar as posições sem ISIN antes de concluir sobre a concentração"])
        return temas[:4] or [["?", "[Tema a definir pelo gestor]"]]

    # =================================================================
    # Diapositivos
    # =================================================================

    def capa(self):
        k, s = self.k, self.k.prs.slides.add_slide(self.k.blank)
        k.n += 1
        img = k.img("capa")
        if img:
            k.picture(s, img, 0, 0, 5.0, 7.5, cobrir=True)
        else:
            k.rect(s, 0, 0, 5.0, 7.5, self.C["primaria"])
        if k.m.get("canto_marca"):
            tri = s.shapes.add_shape(MSO_SHAPE.RIGHT_TRIANGLE, 0, 0, Inches(1.25), Inches(1.1))
            tri.rotation = 180
            tri._element.spPr.find(qn("a:xfrm")).set("flipH", "1")
            tri.fill.solid()
            tri.fill.fore_color.rgb = self.C["primaria"]
            tri.line.fill.background()
            sem_estilo(tri)
            if k.img("logo_claro"):
                k.picture(s, k.img("logo_claro"), 0.17, 0.2, 0.48, 0.165)
        k.rect(s, 5.82, 2.08, 7.48, 0.9, self.C["primaria"], redondo=True, raio=0.12)
        if k.img("icone_capa"):
            k.picture(s, k.img("icone_capa"), 6.0, 2.18, 0.7, 0.7)
        k.text(s, 6.8, 2.08, 6.3, 0.9, "SIMULAÇÃO DE CARTEIRA" if self.sim else "ANÁLISE DE CARTEIRA", size=28,
               color=RGBColor(255, 255, 255), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        rotulo = ("SIMULAÇÃO ILUSTRATIVA" + (f" · PERFIL {self.perfil_sim.upper()}" if self.perfil_sim else "")) \
            if self.sim else "REUNIÃO DE ACOMPANHAMENTO"
        k.label_box(s, 5.82, 3.07, 7.48, 0.41, rotulo, self.C["claro"], self.C["primaria"], size=13)
        meses = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
        hoje = dt.date.today()
        k.text(s, 7.8, 3.6, 3.4, 0.32, f"{meses[hoje.month - 1]} {hoje.year}", size=12, align=PP_ALIGN.CENTER)
        k.text(s, 6.2, 4.45, 6.6, 0.45, self.codigo, size=20, bold=True, align=PP_ALIGN.CENTER)
        if k.img("logo_cor"):
            k.picture(s, k.img("logo_cor"), 9.12, 6.79, 0.52, 0.33)
        k.falar(s, "Capa. Nunca usar o nome do cliente: só o código de cliente.")

    def indice(self, itens):
        k, s = self.k, self.k.prs.slides.add_slide(self.k.blank)
        k.n += 1
        img = k.img("indice")
        if img:
            k.picture(s, img, 0, 0, 5.88, 7.5, cobrir=True)
        else:
            k.rect(s, 0, 0, 5.88, 7.5, self.C["claro"])
        k.rect(s, 5.88, 0.72, 0.26, 1.03, self.C["primaria"])
        k.text(s, 6.55, 0.78, 5, 0.9, "ÍNDICE", size=40, color=self.C["primaria"], anchor=MSO_ANCHOR.MIDDLE)
        for i, t in enumerate(itens):
            k.text(s, 6.74, 2.0 + i * 0.52, 5.6, 0.4, f"{i + 1}.   {t}", size=17, anchor=MSO_ANCHOR.MIDDLE)
        k.canto_marca(s)

    def sumario(self):
        k, d = self.k, self.d
        conc, mp = d["concentracao"], self.maior_pos()
        fx = self.exposicao_cambial() if self.fx_relevante() else {}
        perfil = self.perfil_carteira()
        destaque = []
        if self.sec.get("C4"):
            destaque.append("concentrada nas maiores posições")
        if fx:
            destaque.append("com exposição cambial sem cobertura")
        base_msg = (f"Carteira simulada {perfil}" if self.sim else f"Carteira {perfil}") if self.composicao_conhecida() \
            else "Carteira com composição por classe por confirmar"
        msg = base_msg + (", mas " + " e ".join(destaque) if destaque else "")
        s = k.base("Sumário Executivo", msg)
        if self.composicao_conhecida():
            pontos = [[perfil[0].upper() + perfil[1:], self.frase_composicao().capitalize() + "."]]
        else:
            pontos = [["Composição por confirmar", "Há posições sem classe atribuída no modelo."]]
        if mp:
            pontos.append(["Concentração",
                           f"As 3 maiores posições valem {mostrar(conc['top3']['peso'], lambda v: pct(v, 0))}. "
                           f"A maior é {curto(mp['nome'])}, com {self.peso_maior()}."])
        if fx:
            m, v = max(fx.items(), key=lambda kv: kv[1])
            pontos.append([f"{m} sem cobertura" if len(fx) == 1 else "Moeda sem cobertura", self.frase_cambial()])
        if self.sec.get("C3"):
            prazos = d["derivados"]["prazo_residual_anos"]
            pontos.append(["Obrigações diretas", f"{len(prazos)} emissões, com prazos residuais entre {nf(min(p['anos'] for p in prazos), 1)} e {nf(max(p['anos'] for p in prazos), 1)} anos."])
        elif self.sec.get("C2"):
            pontos.append(["Obrigações via fundos", f"{pct(d['derivados']['obrig_monetario_via_fundos'], 0)} da carteira em fundos e ETF de obrigações e monetário."])
        if conc["ranking_minimo"]["valor"]:
            pontos.append(["Dados por completar", f"{eur(conc['valor_sem_isin']['valor'])} em posições sem ISIN: a concentração é um mínimo."])
        for i, (t, c) in enumerate(pontos[:4]):
            k.ponto(s, i + 1, 0.6, 1.8 + i * 1.12, 7.4, t, c, bh=0.62, fs=12.5)
        pl = d["resumo"]["pl_estimado"]
        custo = d["derivados"]["custo_estimado"]
        k.kpi(s, 8.55, 1.75, 2.1, 1.35, mil(self.total), "Montante simulado" if self.sim else "Património total")
        if self.sim:
            k.kpi(s, 10.8, 1.75, 2.1, 1.35, self.perfil_sim or "—", "Perfil (indicativo)")
        elif num(pl["valor"]) is not None and custo:
            k.kpi(s, 10.8, 1.75, 2.1, 1.35, spct(pl["valor"] / custo), f"Ganhos latentes estimados ({mil(pl['valor'])})",
                  self.C["positivo"] if pl["valor"] >= 0 else self.C["negativo"])
        else:
            k.kpi(s, 10.8, 1.75, 2.1, 1.35, "Por confirmar", "Ganhos latentes estimados")
        k.kpi(s, 8.55, 3.3, 2.1, 1.35, mostrar(conc["top3"]["peso"], lambda v: pct(v, 0)), "Peso das 3 maiores posições", self.C["destaque"])
        if fx:
            k.kpi(s, 10.8, 3.3, 2.1, 1.35, pct(sum(fx.values()), 0), "Exposição cambial sem cobertura", self.C["destaque"])
        else:
            k.kpi(s, 10.8, 3.3, 2.1, 1.35, self.cl_txt("Obrigações"), "Em obrigações", self.C["destaque"])
        k.rect(s, 8.55, 4.85, 4.35, 1.25, self.C["tint"], redondo=True)
        fora = self.fora()
        if self.sim:
            k.text(s, 8.75, 4.95, 4.0, 1.1, [[("Simulação ilustrativa", {"bold": True, "color": self.C["primaria"]})],
                   "Carteira-modelo" + (f" do perfil {self.perfil_sim}" if self.perfil_sim else "")
                   + ", ajustável na reunião. Não é uma carteira existente nem uma recomendação personalizada."], size=11)
        elif fora:
            # Âmbito: ativos do relatório do banco que não estão no extrato de posições ficam fora da análise.
            tot = (self.x.get("fora_da_analise") or {}).get("total_pdf")
            v = sum(f.get("valor") or 0 for f in fora)
            k.text(s, 8.75, 4.95, 4.0, 1.1, [[("Âmbito desta análise", {"bold": True, "color": self.C["primaria"]})],
                   f"{mil(self.total)} em títulos e liquidez. Fica de fora {juntar([f['nome'] for f in fora])} ({mil(v)}"
                   + (f", {pct(v / tot, 0)} do património no relatório do banco" if tot else "")
                   + "), sem composição documentada."], size=11)
        else:
            k.text(s, 8.75, 4.97, 4.0, 1.05, [[("Para decidir na reunião", {"bold": True, "color": self.C["primaria"]})],
                   "Se o perfil, o horizonte e as necessidades de liquidez do cliente pedem ajustes à carteira atual."], size=12)
        k.nota(s, self.fonte("Simulação: valores = montante indicado × percentagem de cada produto; sem histórico nem custo médio."
                             if self.sim else "Ganhos latentes: estimativa face ao custo médio, sem rendimentos, custos ou fiscalidade."))
        k.falar(s, "Conclusões logo no início. Os pontos resumem as secções de análise.")

    def mercado(self):
        k = self.k
        m = self.x.get("enquadramento_mercado")
        if not m:
            s = k.base("Enquadramento de Mercado", "[Mensagem principal da visão de mercado — a preencher]")
            for i in range(4):
                x = 0.6 + i * 3.05
                k.rect(s, x, 1.75, 2.85, 2.0, self.C["claro"], redondo=True)
                k.ponto(s, i + 1, x + 0.15, 1.95, 2.6, "[Tema]", "[Texto a preencher]", hh=0.6, bh=1.05)
            k.nota(s, "Visão de mercado por preencher antes da reunião.")
            return
        s = k.base("Enquadramento de Mercado", m["titulo"])
        for i, (t, c) in enumerate(m.get("pontos", [])[:4]):
            x = 0.6 + i * 3.05
            k.rect(s, x, 1.75, 2.85, 2.0, self.C["claro"], redondo=True)
            k.ponto(s, i + 1, x + 0.15, 1.95, 2.6, t, c, hh=0.6, bh=1.05, fs=12.5)
        for i, (t, c) in enumerate(m.get("destaques", [])[:2]):
            x = 0.6 + i * 6.1
            k.rect(s, x, 4.0, 5.9, 1.3, self.C["primaria"], redondo=True)
            k.text(s, x + 0.25, 4.12, 5.4, 1.08, [[(t, {"bold": True, "size": 15})], [(c, {"size": 12.5})]],
                   color=RGBColor(255, 255, 255), anchor=MSO_ANCHOR.MIDDLE)
        if m.get("conclusao"):
            k.text(s, 0.6, 5.6, 11.3, 0.5, m["conclusao"], size=13, italic=True, color=self.C["primaria"])
        autor = k.m["textos"].get("autor_mercado", "Visão de mercado")
        k.nota(s, f"{autor}, {m.get('data', 'data por indicar')}. Texto comum às reuniões: atualizar antes de cada utilização.")

    def visao_geral(self):
        k, d = self.k, self.d
        mp = self.maior_pos()
        msg = (f"Carteira simulada de {mil(self.total)} em {len(self.pos)} produtos" if self.sim
               else f"Carteira de {mil(self.total)} em {len(self.pos)} títulos e liquidez") + \
              (f", com {curto(mp['nome'])} como maior posição ({self.peso_maior()})" if mp else "")
        s = k.base("Análise de Carteira | Visão Geral", msg)
        linhas, cores = [], {}
        # Contas de liquidez com saldo zero confirmado não entram na tabela nem na contagem.
        mostrar_pos = [p for p in d["posicoes"] if not (p.get("instrumento") == "Liquidez" and num(p.get("valor")) == 0)]
        omitidas = len(d["posicoes"]) - len(mostrar_pos)
        for i, p in enumerate(mostrar_pos[:12]):
            v = num(p.get("variacao_pct"))
            linhas.append([curto(p["nome"]), p.get("classe") or "—", p.get("instrumento") or "—",
                           nf(p["valor"]) if num(p.get("valor")) is not None else "Por confirmar",
                           pct(p["peso"]) if num(p.get("peso")) is not None else "—",
                           spct(v, 2) if v is not None else "–"])
            if v is not None:
                cores[(i, 5)] = self.C["positivo"] if v >= 0 else self.C["negativo"]
        linhas.append(["Total", "", "", nf(self.total), "100%", ""])
        cores[("bold", len(linhas) - 1)] = True
        rh = min(0.42, 5.0 / (len(linhas) + 1))
        if self.sim:  # sem custo médio: sem coluna de variação
            k.tabela(s, 0.6, 1.7, 8.9, ["Produto", "Classe", "Instrumento", "Valor (€)", "Peso"], [l[:5] for l in linhas],
                     [4.3, 1.2, 1.15, 1.25, 1.0], ["l", "l", "l", "r", "r"], cores=cores, rh=rh)
        else:
            k.tabela(s, 0.6, 1.7, 8.9, ["Posição", "Classe", "Instrumento", "Valor (€)", "Peso", "Var.*"], linhas,
                     [3.25, 1.2, 1.15, 1.25, 1.0, 1.05], ["l", "l", "l", "r", "r", "r"], cores=cores, rh=rh)
        liq = d["resumo"]["liquidez_peso"]
        k.kpi(s, 9.85, 1.7, 2.9, 1.05, mil(self.total), "Montante simulado" if self.sim else "Património total")
        k.kpi(s, 9.85, 2.9, 2.9, 1.05, f"{len(self.pos)} + {len(mostrar_pos) - len(self.pos)}", "Títulos + contas de liquidez")
        k.kpi(s, 9.85, 4.1, 2.9, 1.05, self.cl_txt("Ações"), "Exposição a ações (sem misto)")
        k.kpi(s, 9.85, 5.3, 2.9, 1.05, mostrar(liq, lambda v: pct(v, 0)), "Liquidez em conta")
        extra = " Tabela limitada às 12 primeiras posições." if len(mostrar_pos) > 12 else ""
        if omitidas:
            extra += " Contas de liquidez com saldo zero não são mostradas."
        extra += self.fora_txt()
        k.nota(s, self.fonte(("Simulação: valores = montante indicado × percentagem." if self.sim
                              else "* Variação face ao custo médio, em EUR, conforme o extrato.") + extra))

    def exposicao(self):
        k, d = self.k, self.d
        s = k.base("Análise de Carteira | Exposição",
                   f"Carteira {self.perfil_carteira()}: {self.frase_composicao()}" if self.composicao_conhecida()
                   else "Composição por classe por confirmar: há posições sem classe atribuída no modelo")
        cls = [(r, v) for r, v in self.classes.items() if v and v > 0.0005]
        paleta = [self.C["primaria"], self.C["destaque"], self.C["aux2"], self.C["aux1"], self.C["cinza"], self.C["linha"]]
        k.subtitulo(s, 0.6, 1.65, 4, "Classe de ativos  (% da carteira)")
        if cls:
            k.grafico_donut(s, 0.5, 2.0, 3.7, 3.7, [c[0] for c in cls], [round(c[1] * 100, 1) for c in cls], paleta[: len(cls)])
            k.text(s, 1.35, 3.4, 2.0, 0.85, [[(mil(self.total), {"bold": True, "size": 18, "color": self.C["primaria"]})],
                   [("património", {"size": 11, "color": self.C["cinza"]})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            for i, (r, v) in enumerate(cls[:6]):
                x, y = 0.6 + (i % 2) * 1.95, 5.85 + (i // 2) * 0.32
                k.rect(s, x, y + 0.08, 0.16, 0.16, paleta[i])
                k.text(s, x + 0.24, y, 1.7, 0.3, f"{r} {pct(v)}", size=11, anchor=MSO_ANCHOR.MIDDLE)
        else:
            k.text(s, 0.6, 2.2, 3.6, 1, "Composição por classe indisponível enquanto houver pendências críticas.", size=12, color=self.C["cinza"])
        reg = [(l["rotulo"] if l["rotulo"] != "Outros" else ("Liquidez e outros" if num(d["resumo"]["liquidez_peso"]["valor"]) else "Outros"), num(l.get("peso")))
               for l in d["composicao"]["por_regiao"] if num(l.get("peso"))]
        k.subtitulo(s, 4.65, 1.65, 4, "Região de investimento  (% da carteira)")
        if reg:
            k.grafico_barras(s, 4.55, 2.0, 4.1, 3.3, [r[0] for r in reg], [round(r[1] * 100, 1) for r in reg],
                             self.C["primaria"], maximo=max(r[1] for r in reg) * 100 * 1.3)
        fx = self.exposicao_cambial()
        k.rect(s, 9.0, 1.75, 3.85, 1.85, self.C["claro"], redondo=True)
        moedas = list(dict.fromkeys(moeda_cliente(l["rotulo"]) for l in d["composicao"]["por_moeda_cotacao"] if num(l.get("peso"))))
        if fx:
            txt = f"Cotação em {juntar(moedas)}. {self.frase_cambial()}"
        else:
            txt = f"Cotação em {juntar(moedas) or 'EUR'} e sem exposição cambial não coberta identificada nos fundos documentados."
        k.text(s, 9.2, 1.88, 3.5, 1.6, [[("Moeda: o que a cotação não mostra", {"bold": True, "size": 13.5, "color": self.C["primaria"]})],
               [(txt, {"size": 12})]])
        k.rect(s, 9.0, 3.8, 3.85, 1.85, self.C["primaria"], redondo=True)
        perfil = self.x.get("perfil_mifid") or (f"{self.perfil_sim} (indicativo)" if self.sim and self.perfil_sim else None)
        branco = RGBColor(255, 255, 255)
        k.text(s, 9.2, 3.93, 3.5, 1.6, [[(f"Perfil da carteira: {self.perfil_carteira()}", {"bold": True, "size": 13.5})],
               [(("Descrição da carteira simulada. A adequação" if self.sim else "Descrição da carteira atual. A adequação")
                 + " depende do perfil MiFID do cliente: ", {"size": 12.5}),
                (perfil if perfil else "[a preencher pelo gestor]", {"size": 12.5, "italic": not perfil, "bold": bool(perfil)})]],
               color=branco)
        k.nota(s, self.fonte("Classes em look-through quando há composição documentada. Exposição cambial a partir da moeda-base e cobertura dos fundos e ETF documentados."))

    def concentracao(self):
        k, d = self.k, self.d
        conc = d["concentracao"]
        mp = self.maior_pos()
        f = self.fundos()
        veic = mp and mp.get("instrumento") in ("ETF", "Fundo")
        msg = f"Três posições valem {mostrar(conc['top3']['peso'], lambda v: pct(v, 0))} da carteira" + \
              (f"; a maior é {'um ETF' if mp['instrumento'] == 'ETF' else 'um fundo'}, diversificado por natureza" if veic else "")
        s = k.base("Análise de Carteira | Concentração", msg)
        ordem = sorted([p for p in self.pos if num(p.get("peso")) is not None and p.get("isin")], key=lambda p: -p["peso"])[:10]
        k.subtitulo(s, 0.6, 1.65, 6.5, "Peso de cada posição  (% da carteira, sem liquidez em conta)")
        if ordem:
            k.grafico_barras(s, 0.5, 1.95, 6.6, 4.6, [curto(p["nome"]) for p in ordem], [round(p["peso"] * 100, 1) for p in ordem],
                             [self.C["primaria"] if i < 3 else self.C["aux2"] for i in range(len(ordem))],
                             maximo=ordem[0]["peso"] * 100 * 1.25, gap=45)
        k.kpi(s, 7.45, 1.75, 1.7, 1.15, mostrar(conc["maior_posicao"]["peso"], lambda v: pct(v, 0)), "Maior posição", self.C["destaque"])
        k.kpi(s, 9.3, 1.75, 1.7, 1.15, mostrar(conc["top3"]["peso"], lambda v: pct(v, 0)), "Top 3", self.C["destaque"])
        k.kpi(s, 11.15, 1.75, 1.7, 1.15, mostrar(conc["top5"]["peso"], lambda v: pct(v, 0)), "Top 5")
        pts = []
        if mp:
            if veic:
                cat = (f.get(mp["isin"]) or {}).get("categoria") or "carteira diversificada"
                pts.append(["Concentração de veículo, não de empresa", f"{curto(mp['nome'])} investe em {cat[0].lower() + cat[1:] if cat[:2] != cat[:2].upper() else cat}: o risco está na estratégia e na região, não num só emitente."])
            else:
                pts.append(["Concentração num emitente", f"{curto(mp['nome'])} pesa {self.peso_maior()}: risco específico relevante."])
        g = conc["principal_gestora"]
        if g["nome"]["valor"]:
            pts.append([f"Uma gestora com {mostrar(g['peso'], lambda v: pct(v, 0))}", f"{g['nome']['valor']} é a gestora com mais peso nos fundos e ETF. Os ativos de fundos UCITS estão segregados dos da gestora."])
        if self.maior_emitente_txt():
            pts.append(self.maior_emitente_txt())
        for i, (t, c) in enumerate(pts[:3]):
            k.ponto(s, i + 1, 7.45, 3.2 + i * 1.1, 5.4, t, c, bh=0.72)
        extra = " Valores mínimos («≥»): há posições sem ISIN fora do ranking." if self.ranking_minimo() else ""
        k.nota(s, self.fonte("Ranking por ISIN, sem liquidez em conta, com pesos sobre a carteira total." + extra))

    def acionista(self):
        k, d = self.k, self.d
        acc = [p for p in self.pos if p.get("classe") == "Ações" and num(p.get("valor"))]
        total_acc = sum(p["valor"] for p in acc)
        if not acc:
            return
        acc.sort(key=lambda p: -p["valor"])
        top = acc[0]
        f = self.fundos()
        s = k.base("Análise de Carteira | Componente Acionista",
                   f"Bloco acionista de {mil(total_acc)}, com {curto(top['nome'])} a representar {pct(top['valor'] / total_acc, 0)}")
        k.subtitulo(s, 0.6, 1.65, 5.6, "Componente acionista por posição  (% do bloco" + (f", 6 maiores de {len(acc)})" if len(acc) > 6 else ")"))
        rot = [f"{curto(p['nome'])} · {p.get('regiao') or '—'}" for p in acc[:6]]
        k.grafico_barras(s, 0.5, 1.95, 5.9, 2.0, rot, [round(p["valor"] / total_acc * 100, 1) for p in acc[:6]],
                         self.C["primaria"], maximo=100, gap=40)
        regioes = {}
        for p in acc:
            regioes[p.get("regiao") or "—"] = regioes.get(p.get("regiao") or "—", 0) + p["valor"]
        var = [(curto(p["nome"]), num(p.get("variacao_pct"))) for p in acc[:6] if num(p.get("variacao_pct")) is not None]
        if self.sim:  # sem custo médio: distribuição por região no lugar da valorização
            k.subtitulo(s, 0.6, 4.05, 5.6, "Bloco acionista por região  (%)")
            reg = sorted(regioes.items(), key=lambda kv: -kv[1])
            k.grafico_barras(s, 0.5, 4.35, 5.9, 2.0, [r for r, _ in reg], [round(v / total_acc * 100, 1) for _, v in reg],
                             self.C["destaque"], maximo=100, gap=40)
        else:
            k.subtitulo(s, 0.6, 4.05, 5.6, "Valorização face ao custo médio  (%)")
        if var and not self.sim:
            k.grafico_barras(s, 0.5, 4.35, 5.9, 2.0, [v[0] for v in var], [round(v[1] * 100, 1) for v in var],
                             [self.C["positivo"] if v[1] >= 0 else self.C["negativo"] for v in var], fmt='+0.0"%";−0.0"%"',
                             maximo=max(abs(v[1]) for v in var) * 100 * 1.35, minimo=min(0, min(v[1] for v in var) * 135),
                             rotulos_em_baixo=True, gap=40)
        reg_txt = ", ".join(f"{r} {pct(v / total_acc, 0)}" for r, v in sorted(regioes.items(), key=lambda kv: -kv[1]))
        pts = [["Distribuição geográfica", f"{reg_txt}. Sem exposição dedicada às regiões ausentes desta lista."]]
        fx = self.exposicao_cambial()
        # Ações diretas cotadas em moeda estrangeira e fundos ou ETF com moeda-base estrangeira sem cobertura.
        nao_cob = [p for p in acc if self.moeda_exposicao(p) not in (None, "EUR")]
        if nao_cob:
            peso = sum(p["peso"] for p in nao_cob)
            pts.append(["Moeda sem cobertura", f"{pct(peso, 0)} da carteira em ações expostas a moeda estrangeira sem cobertura: a valorização do euro reduz o retorno."])
        ganhos = [p for p in acc if num(p.get("variacao_eur")) and p["variacao_eur"] > 0]
        if ganhos:
            pts.append(["Ganhos latentes a considerar", f"+{mil(sum(p['variacao_eur'] for p in ganhos))} em ações. Um rebalanceamento deve ponderar o impacto fiscal."])
        if self.cl("Misto") > 0:
            pts.append(["Fundo misto à parte", f"O fundo misto ({pct(self.cl('Misto'))}) também tem ações, sem decomposição disponível."])
        for i, (t, c) in enumerate(pts[:4]):
            k.ponto(s, i + 1, 6.95, 1.8 + i * 1.25, 5.9, t, c, bh=0.85)
        k.nota(s, self.fonte("Ações em sentido económico, sem fundos mistos." + ("" if self.sim else " Variação face ao custo médio, em EUR.")))

    @staticmethod
    def metricas_fundos(bf, f):
        """YTM e duration médias ponderadas pelo valor, só com os fundos que têm o dado da ficha (nunca 0 por falta)."""
        def media(campo):
            com = [(p["valor"], num((f.get(p["isin"]) or {}).get(campo))) for p in bf]
            com = [(v, x) for v, x in com if x is not None]
            return (sum(v * x for v, x in com) / sum(v for v, _ in com), len(com)) if com else (None, 0)
        (ytm, n_y), (dur, n_d) = media("ytm_media"), media("duration")
        if ytm is None and dur is None:
            return "YTM e duration médias dos fundos por confirmar nas fichas.", "YTM e duration dos fundos só quando documentadas."
        partes = ([f"YTM média ponderada de {pct(ytm, 2)}"] if ytm is not None else []) + \
                 ([f"duration de {nf(dur, 1)} anos"] if dur is not None else [])
        m = len(bf)
        if n_y == m and n_d in (0, m) or n_d == m and n_y == 0:
            txt = " e ".join(partes) + "."
        elif ytm is None or dur is None or n_y == n_d:
            txt = " e ".join(partes) + f", em {max(n_y, n_d)} de {m} fundos com ficha (os restantes por confirmar)."
        else:  # contagens diferentes: cada medida diz em quantos fundos foi calculada
            txt = f"{partes[0]} ({n_y} de {m} fundos) e {partes[1]} ({n_d} de {m}); os restantes por confirmar."
        datas = sorted(d for d in ((f.get(p["isin"]) or {}).get("data_fonte") for p in bf
                                   if num((f.get(p["isin"]) or {}).get("ytm_media")) is not None
                                   or num((f.get(p["isin"]) or {}).get("duration")) is not None) if d)
        nota = "YTM e duration das fichas das gestoras" + \
               (f" (ficha mais antiga de {'/'.join(reversed(datas[0].split('-')))})" if datas else "") + \
               ", ponderadas pelo valor: indicativas, mudam todos os meses."
        return txt[0].upper() + txt[1:], nota

    def metricas_c2(self, bf, f):
        """Médias dos fundos de obrigações sem os monetários (duration quase zero desequilibrava a média);
        o monetário aparece à parte, com a sua YTM quando documentada."""
        tipo = lambda p: tipo_risco(p.get("classe"), ((f.get(p["isin"]) or {}).get("categoria") or "").lower())  # noqa: E731
        ob, mon = [p for p in bf if tipo(p) != "Monetário"], [p for p in bf if tipo(p) == "Monetário"]
        if not ob or not mon:
            return self.metricas_fundos(bf, f)
        txt, nota = self.metricas_fundos(ob, f)
        txt = "Fundos de obrigações: " + (txt if txt.startswith("YTM") else txt[0].lower() + txt[1:])
        com = [(p["valor"], num((f.get(p["isin"]) or {}).get("ytm_media"))) for p in mon]
        com = [(v, x) for v, x in com if x is not None]
        peso = sum(p["valor"] for p in mon) / self.total
        txt += f" Monetário à parte ({pct(peso, 0)} da carteira" + \
               (f", YTM de {pct(sum(v * x for v, x in com) / sum(v for v, _ in com), 2)})." if com else ").")
        return txt, nota.replace(", ponderadas pelo valor", ", ponderadas pelo valor e sem os fundos monetários")

    def obrig_fundos(self):
        k, d = self.k, self.d
        f = self.fundos()
        bf = [p for p in self.pos if p.get("instrumento") in ("Fundo", "ETF") and p.get("classe") in ("Obrigações", "Liquidez", "Monetário")]
        if not bf:
            return
        bf.sort(key=lambda p: -p["valor"])
        total_bf = sum(p["valor"] for p in bf)
        liq = num(d["resumo"]["liquidez"]["valor"]) or 0
        s = k.base("Análise de Carteira | Obrigações e Liquidez",
                   f"{pct((total_bf + liq) / self.total, 0)} da carteira em obrigações via fundos e liquidez: o núcleo defensivo")
        k.subtitulo(s, 0.6, 1.65, 6, "Núcleo defensivo  (% da carteira)")
        rot = [curto(p["nome"]) for p in bf] + ["Liquidez em conta"]
        val = [round(p["peso"] * 100, 1) for p in bf] + [round(liq / self.total * 100, 1)]
        k.grafico_barras(s, 0.5, 1.95, 6.0, 2.3, rot, val, [self.C["primaria"]] * len(bf) + [self.C["aux2"]],
                         maximo=max(val) * 1.3, gap=40)
        linhas, cores = [], {}
        for i, p in enumerate(bf[:6]):
            fi = f.get(p["isin"]) or {}
            if fi.get("moeda_base") or fi.get("cobertura_cambial"):
                mc = f"{fi.get('moeda_base') or 'Por confirmar'} · {fi.get('cobertura_cambial') or 'por confirmar'}"
            else:
                mc = "Por confirmar"
            ytm, dur = num(fi.get("ytm_media")), num(fi.get("duration"))
            linhas.append([curto(p["nome"]), fi.get("gestora") or "Por confirmar", mc, nf(p["valor"]), pct(p["peso"]),
                           pct(ytm, 2) if ytm is not None else "Por confirmar", nf(dur, 2 if dur < 0.1 else 1) if dur is not None else "Por confirmar"])
            for j in (1, 2, 5, 6):
                if linhas[-1][j] == "Por confirmar":
                    cores[(i, j)] = self.C["cinza"]
        k.tabela(s, 0.6, 4.45, 12.2, ["Fundo / ETF", "Gestora", "Moeda-base · cobertura", "Valor (€)", "Peso", "YTM média", "Duration"],
                 linhas, [3.3, 2.5, 2.0, 1.2, 0.8, 1.2, 1.2], ["l", "l", "l", "r", "r", "r", "r"], fs=10, rh=0.3, cores=cores)
        tipos = {}
        for p in bf:
            cat = ((f.get(p["isin"]) or {}).get("categoria") or "").lower()
            t = tipo_risco(p.get("classe"), cat)
            tipos[t] = tipos.get(t, 0) + p["valor"]
        tipos_txt = ", ".join(f"{t} {pct(v / total_bf, 0)}" for t, v in sorted(tipos.items(), key=lambda kv: -kv[1]))
        k.ponto(s, 1, 6.95, 1.8, 5.9, "Tipo de risco de crédito", f"{tipos_txt} dos fundos de obrigações e monetário.", bh=0.8)
        hy = tipos.get("High yield", 0)
        texto_m, nota_m = self.metricas_c2(bf, f)
        k.ponto(s, 2, 6.95, 2.85, 5.9, "Risco e prazo",
                (f"High yield com {pct(hy / self.total, 0)} da carteira: maior rendimento e maior risco de crédito. " if hy else "") +
                texto_m, bh=1.05)
        k.nota(s, self.fonte("Categorias, moeda-base e cobertura segundo a base de fundos e ETF do modelo. " + nota_m))
        k.falar(s, "Secção C2: sugerida quando monetário e obrigações via fundos ≥ 40% (≥ 15% numa simulação).")

    def obrig_diretas(self):
        k, d = self.k, self.d
        bd = [p for p in self.pos if p.get("instrumento") == "Obrigação"]
        if not bd:
            return
        ob = {o["isin"]: o for o in d["obrigacoes"]}
        prazos = {p["isin"]: p["anos"] for p in d["derivados"]["prazo_residual_anos"]}
        tot_ob = self.cl("Obrigações") * self.total
        tot_bd = sum(p["valor"] for p in bd)
        if tot_ob:
            msg = f"Obrigações valem {pct(self.cl('Obrigações'), 0)}: {pct(tot_bd / tot_ob, 0)} do bloco em {len(bd)} emissões diretas"
        else:
            msg = f"{len(bd)} emissões diretas, no valor de {mil(tot_bd)}; peso do bloco obrigacionista por confirmar"
        s = k.base("Análise de Carteira | Componente Obrigacionista", msg)
        partes = [("Obrigações diretas", tot_bd)] + [((self.fundos().get(p["isin"]) or {}).get("categoria") or curto(p["nome"]), p["valor"])
                                                       for p in self.pos if p.get("classe") == "Obrigações" and p.get("instrumento") != "Obrigação"]
        if tot_ob:
            k.subtitulo(s, 0.6, 1.65, 5.5, f"Bloco obrigacionista: {mil(tot_ob)}  (% do bloco)")
            k.grafico_barras(s, 0.5, 1.95, 5.4, 2.0, [curto(p[0]) for p in partes], [round(p[1] / tot_ob * 100, 1) for p in partes],
                             self.C["primaria"], maximo=max(p[1] for p in partes) / tot_ob * 130, gap=40)
        linhas, cores = [], {}
        for i, p in enumerate(bd[:6]):
            o = ob.get(p["isin"], {})
            ytm, dur = num(o.get("ytm")), num(o.get("duration_modificada"))
            mat = o.get("maturidade")
            linhas.append([curto(p["nome"]), nf(p["valor"]), pct(p["peso"]),
                           (pct(o["cupao"], 2) + " " + (o.get("frequencia") or "").lower()) if num(o.get("cupao")) is not None else "Por confirmar",
                           dt.date.fromisoformat(mat).strftime("%d/%m/%Y") if mat else "Por confirmar",
                           nf(prazos[p["isin"]], 1) + " anos" if p["isin"] in prazos else "—",
                           pct(ytm, 2) if ytm is not None else "Por confirmar", nf(dur, 2) if dur is not None else "Por confirmar"])
        k.tabela(s, 0.6, 4.3, 11.2, ["Obrigação direta", "Valor (€)", "Peso", "Cupão", "Maturidade", "Prazo", "YTM*", "Duration*"], linhas,
                 [2.75, 1.15, 0.95, 1.75, 1.3, 1.1, 1.05, 1.15], ["l", "r", "r", "c", "c", "c", "c", "c"], cores=cores)
        pend = [o for o in ob.values() if o.get("isin") in {p["isin"] for p in bd} and (o.get("estado") or "").upper() not in ("VALIDADO", "")]
        anos = sorted(prazos.values())
        k.ponto(s, 1, 6.35, 1.8, 6.5, "Prazos residuais",
                f"Entre {nf(anos[0], 1)} e {nf(anos[-1], 1)} anos: " + ("pouca sensibilidade a taxas, mas pouco tempo a fixar as yields atuais." if anos[-1] < 4 else "sensibilidade relevante a variações de taxas."), bh=0.8)
        por_emitente = {}
        for p in bd:
            if p.get("emitente") and num(p.get("peso")) is not None:
                por_emitente[p["emitente"]] = por_emitente.get(p["emitente"], 0) + p["peso"]
        if por_emitente:
            em, pe = max(por_emitente.items(), key=lambda kv: kv[1])
            k.ponto(s, 2, 6.35, 2.95, 6.5, "Crédito", f"Maior emitente de obrigações: {em}, com {pct(pe, 0)} da carteira.", bh=0.6)
        else:
            k.ponto(s, 2, 6.35, 2.95, 6.5, "Crédito", "Emitentes das obrigações por confirmar.", bh=0.6)
        if pend or any(r[6] == "Por confirmar" for r in linhas):
            k.label_box(s, 0.6, 5.65, 2.6, 0.3, "YTM e duration indicativos", self.C["destaque"], RGBColor(255, 255, 255), size=10)
            k.text(s, 3.35, 5.6, 8.4, 0.45, "Valores das fontes registadas, ainda por confirmar no modelo. A agenda de cupões fica disponível após confirmar o nominal detido.", size=11, anchor=MSO_ANCHOR.MIDDLE)
        k.nota(s, self.fonte("* YTM e duration modificada das fontes registadas na base de obrigações, com data. Prazo residual à data de referência."))
        k.falar(s, "Pendências internas das obrigações: ver lista de pendências do modelo (não mostrar ao cliente).")

    def produtos(self):
        k = self.k
        prods = self.x.get("produtos") or []
        por_isin = {p["isin"]: p for p in self.pos if p.get("isin")}
        dados = []
        for pr in prods:
            pos = [por_isin[i] for i in pr.get("isins", []) if i in por_isin]
            atual = sum(p["valor"] for p in pos)
            dados.append((pr, pos, atual))
        if not dados:
            return
        pr0, pos0, at0 = dados[0]
        inv0 = pr0.get("investido")
        var0 = (at0 / inv0 - 1) if inv0 else None
        s = k.base("Análise de Carteira | " + (pr0.get("titulo") or "Produto Agrupado"),
                   f"{pr0['nome']}: {mil(inv0) if inv0 else 'montante por confirmar'} investidos valem hoje {mil(at0)}"
                   + (f" ({spct(var0)})" if var0 is not None else ""))
        k.subtitulo(s, 0.6, 1.65, 5.5, "Investido vs. valor atual  (€)")
        cd_rot = [p[0]["nome"] for p in dados]
        ch = k.grafico_colunas_series(s, 0.5, 1.95, 5.6, 3.9, [curto(r) for r in cd_rot],
                                      [("Investido", [p[0].get("investido") or 0 for p in dados]), ("Valor atual", [p[2] for p in dados])],
                                      [self.C["aux2"], self.C["primaria"]], fmt='#,##0')
        linhas = [[curto(p["nome"]), nf(p["valor"]), pct(p["valor"] / at0) if at0 else "—", pct(p["peso"])] for p in pos0]
        k.tabela(s, 6.6, 1.75, 6.2, ["Fundo no produto", "Valor (€)", "% do produto", "% da carteira"], linhas,
                 [3.0, 1.1, 1.05, 1.05], ["l", "r", "r", "r"], fs=10.5, rh=0.36)
        k.ponto(s, 1, 6.6, 4.4, 6.2, "Base de cálculo", "Montante investido vs. valor atual. Não inclui rendimentos distribuídos nem custos; não é a performance MWR.", bh=0.7)
        k.nota(s, self.fonte(f"Montante investido: {pr0.get('fonte_investido', 'listagem de operações')}."))
        k.falar(s, "Secção C5: aparece quando há produtos agrupados nos dados externos.")

    def stress(self):
        k, d = self.k, self.d
        st = d["stress"]
        grupos = [g for g in st["grupos"] if num(g.get("valor"))]
        s = k.base("Análise de Carteira | Cenário de Stress",
                   f"Num ano como {st['ano_cenario']['valor'] or 'o cenário de referência'}, a carteira perderia cerca de "
                   f"{mostrar(st['total_peso'], lambda v: pct(-v, 0))} ({mostrar(st['total'], mil)})")
        k.subtitulo(s, 0.6, 1.65, 5, "Impacto estimado por grupo  (€)")
        if grupos:
            imp = [round(num(g.get("impacto")) or 0) for g in grupos]
            k.grafico_barras(s, 0.5, 1.95, 6.4, 4.4, [g["rotulo"] for g in grupos], imp, self.C["destaque"], fmt="#,##0",
                             maximo=0, minimo=min(imp) * 1.3 if min(imp) < 0 else -1, rotulos_em_baixo=True, gap=45)
        k.kpi(s, 7.3, 1.75, 2.6, 1.15, mostrar(st["total"], mil), "Impacto estimado", self.C["destaque"])
        k.kpi(s, 10.1, 1.75, 2.75, 1.15, mostrar(st["total_peso"], pct), "Do valor da carteira", self.C["destaque"])
        choques = {g["rotulo"]: num(g.get("choque")) for g in grupos}
        k.ponto(s, 1, 7.3, 3.15, 5.5, f"Cenário: pior ano civil recente ({st['ano_cenario']['valor'] or '—'})",
                "Choques editáveis: " + ", ".join(f"{r} {pct(c, 1)}" for r, c in choques.items() if c) + ".", bh=0.8)
        if self.sec.get("C3"):
            k.ponto(s, 2, 7.3, 4.3, 5.5, "Obrigações de prazo curto: impacto provavelmente sobrestimado",
                    "O choque vem de um índice com duration superior à das obrigações diretas.", bh=0.75)
        liq = num(d["resumo"]["liquidez_peso"]["valor"]) or 0
        k.ponto(s, 3 if self.sec.get("C3") else 2, 7.3, 5.6 if self.sec.get("C3") else 4.3, 5.5, "Liquidez como amortecedor",
                f"{pct(liq, 0)} em liquidez sem impacto neste cenário, com câmbios constantes.", bh=0.55)
        k.nota(s, self.fonte("Cenário hipotético, não é uma previsão. Câmbios constantes. Choques editáveis."))

    def performance(self):
        k, P = self.k, self.x["performance"]
        # As medidas disponíveis dependem do período escolhido ao tirar o PDF; as que faltam não aparecem.
        outras = P.get("outras") or []
        if P.get("ytd") is not None and P.get("anualizado") is not None:
            msg = f"A carteira rende {spct(P['ytd'] / 100)} no ano e {spct(P['anualizado'] / 100)} ao ano desde {P['inicio']}"
        else:
            partes = []
            if P.get("ytd") is not None:
                partes.append(f"{spct(P['ytd'] / 100)} no ano")
            if P.get("ultimo_ano") is not None:
                partes.append(f"{spct(P['ultimo_ano'] / 100)} no último ano")
            if not partes and outras:
                partes.append(f"{spct(outras[0]['valor'] / 100)} ({outras[0]['rotulo'].lower()})")
            msg = f"A carteira rende {juntar(partes)}" if partes else "Rentabilidade do relatório de performance do banco"
        s = k.base("Performance da Carteira", msg)
        if P.get("ilustrativo"):
            k.label_box(s, 9.6, 0.4, 3.2, 0.3, "ILUSTRATIVO · DADOS FICTÍCIOS", self.C["destaque"], RGBColor(255, 255, 255), size=10)
        kpis = [(P.get("ytd"), "No ano (YTD)"), (P.get("ultimo_ano"), "Último ano"),
                (P.get("acumulado"), f"Acumulado desde {P.get('inicio')}"), (P.get("anualizado"), "Anualizado")]
        kpis = [(v, r) for v, r in kpis + [(o["valor"], o["rotulo"]) for o in outras] if v is not None][:4]
        G = P.get("graficos") or {}
        fora = self.fora()
        if G.get("evolucao") or G.get("acumulada"):
            nota = (f"Rentabilidades e gráficos do {P['fonte']}, pelo método {P.get('metodo') or 'MWR'}. "
                    "Não misturar com a variação face ao custo médio.")
        else:
            nota = (f"Rentabilidades pelo método {P.get('metodo', 'MWR')}, do extrato de rentabilidade ({P.get('fonte', 'PDF')}). "
                    "Não misturar com a variação face ao custo médio.")
        if fora:
            nota += f" As rentabilidades são da conta no relatório do banco, incluindo {juntar([f['nome'] for f in fora])}."

        def classes(sl, x, y, w, h):
            if not P.get("classes"):
                return
            k.subtitulo(sl, x + 0.1, y - 0.3, w, "Por classe de ativos  (%)")
            cl = list(P["classes"].keys())
            n = len(P["classes"][cl[0]])
            nomes = P.get("classes_colunas") if len(P.get("classes_colunas") or []) == n else ["No ano", "Último ano", "Anualizado"][:n]
            k.grafico_colunas_series(sl, x, y, w, h, cl,
                                     [(nome, [P["classes"][c][j] for c in cl]) for j, nome in enumerate(nomes)],
                                     [self.C["primaria"], self.C["aux1"], self.C["aux2"], self.C["destaque"]][:n])

        def imagem(sl, im, x, y, wmax, hmax):
            w = wmax
            h = w * im["h"] / im["w"]
            if h > hmax:
                h = hmax
                w = h * im["w"] / im["h"]
            k.picture(sl, im, x, y, w, h)

        if G.get("evolucao") or G.get("acumulada"):
            # Gráficos do relatório do banco (lidos do PDF), em tamanho legível: indicadores em linha,
            # rentabilidade acumulada e classes neste diapositivo; evolução histórica no seguinte.
            n = len(kpis)
            wk = (12.2 - 0.25 * (n - 1)) / max(1, n)
            for i, (v, r) in enumerate(kpis):
                k.kpi(s, 0.6 + i * (wk + 0.25), 1.6, wk, 1.05, spct(v / 100), r)
            if G.get("acumulada"):
                k.subtitulo(s, 0.7, 2.9, 7.2, "Rentabilidade acumulada no período"
                            + (f" ({P['periodo_grafico']})" if P.get("periodo_grafico") else ""))
                imagem(s, G["acumulada"], 0.6, 3.2, 7.4, 3.3)
                classes(s, 8.3, 3.2, 4.5, 3.3)
            else:
                classes(s, 0.6, 3.2, 12.2, 3.3)
            k.nota(s, nota)
            if G.get("evolucao"):
                s2 = k.base("Performance da Carteira | Evolução",
                            "Evolução do valor da carteira e da rentabilidade, segundo o relatório do banco")
                k.subtitulo(s2, 0.7, 1.65, 8, "Evolução histórica da carteira")
                imagem(s2, G["evolucao"], 0.6, 1.95, 12.2, 4.6)
                k.nota(s2, nota)
            return
        for i, (v, r) in enumerate(kpis):
            k.kpi(s, 0.6, 1.75 + i * 1.25, 2.0, 1.1, spct(v / 100), r)
        if P.get("serie"):
            k.subtitulo(s, 2.95, 1.65, 5, "Rentabilidade acumulada no ano  (%)")
            mes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
            rot = [f"{dt.date.fromisoformat(a).day} {mes[dt.date.fromisoformat(a).month - 1]}" for a, _ in P["serie"]]
            ch = k.grafico_linha(s, 2.85, 1.95, 5.4, 4.6, rot, [v for _, v in P["serie"]], self.C["primaria"])
            ch.category_axis.tick_labels.font.size = Pt(8.5)
        classes(s, 8.5, 1.95, 4.4, 4.0)
        k.nota(s, nota)

    def composicao_ativos(self):
        """Tabela «Composição da carteira por ativo» do relatório de performance do banco, até Juros/Dividendos."""
        k, A = self.k, self.x["composicao_ativos"]
        total = next((l for l in A["linhas"] if l["tipo"] == "total"), {})
        com_moeda = any(l.get("vi_moeda") is not None for l in A["linhas"])
        com_jc = any(l.get("juros_corridos") is not None for l in A["linhas"])
        # Somatório (A)+(B)+(C) do banco (pedido do responsável, 2026-12-11); juros corridos só se tiverem valores.
        campos = (["vi_moeda"] if com_moeda else []) + ["vi_eur", "va_eur", "valia_cambial", "valia_preco", "juros_dividendos"] \
            + (["juros_corridos"] if com_jc else []) + ["somatorio"]
        rotulos = {"vi_moeda": "Valor inicial (moeda)", "vi_eur": "Valor inicial", "va_eur": "Valor atual",
                   "valia_cambial": "Valia cambial", "valia_preco": "Valia de preço", "juros_dividendos": "Juros e dividendos",
                   "juros_corridos": "Juros corridos", "somatorio": "Somatório (A+B+C)"}
        cw = 1.35 if len(campos) <= 6 else 1.15 if len(campos) == 7 else 1.05
        w_nome = 12.2 - 0.75 - cw * len(campos)
        lim = 52 if w_nome >= 4 else 45 if w_nome >= 3.3 else 38

        def cortar(n):
            return n if len(n) <= lim else n[: lim - 1] + "…"

        msg = "Valores por ativo do relatório de performance do banco"
        if total.get("valia_cambial") is not None and total.get("valia_preco") is not None:
            msg = (f"Valias potenciais de {eur(total['valia_cambial'] + total['valia_preco'])}: "
                   f"{eur(total['valia_preco'])} de preço e {eur(total['valia_cambial'])} de câmbio")
            if total.get("juros_dividendos"):
                msg += f"; {eur(total['juros_dividendos'])} em juros e dividendos recebidos"
        # Páginas de até 14 linhas; um grupo não fica sozinho no fim de uma página.
        maximo, partes, atual = 14, [], []
        for l in A["linhas"]:
            if len(atual) == maximo:
                if atual[-1]["tipo"] == "grupo":
                    ultimo = atual.pop()
                    partes.append(atual)
                    atual = [ultimo]
                else:
                    partes.append(atual)
                    atual = []
            atual.append(l)
        if atual:
            partes.append(atual)
        # O Total nunca fica sozinho num diapositivo: junta-se ao anterior (15 linhas).
        if len(partes) > 1 and len(partes[-1]) == 1:
            partes[-2].append(partes.pop()[0])
        for n, parte in enumerate(partes):
            s = k.base("Composição por Ativo (cont.)" if n else "Composição por Ativo", msg)
            linhas, cores = [], {}
            for i, l in enumerate(parte):
                marca = " †" if l["tipo"] == "ativo" and any(f["nome"] == l["nome"] for f in self.fora()) else ""
                linhas.append(["Total" if l["tipo"] == "total" else cortar(l["nome"]) + marca,
                               moeda_cliente(l["moeda"]) if l.get("moeda") else ""]
                              + ["—" if l.get(c) is None else nf(l[c], 2) for c in campos])
                if l["tipo"] != "ativo":
                    cores[("bold", i)] = True
                for c in ("valia_cambial", "valia_preco", "somatorio"):
                    if l.get(c):
                        cores[(i, 2 + campos.index(c))] = self.C["positivo"] if l[c] > 0 else self.C["negativo"]
            rh = min(0.4, 5.0 / (len(parte) + 2))
            k.tabela(s, 0.6, 1.7, 12.2, ["Ativo", "Moeda"] + [rotulos[c] for c in campos], linhas,
                     [w_nome, 0.75] + [cw] * len(campos), ["l", "l"] + ["r"] * len(campos), fs=10, rh=rh, cores=cores)
            k.nota(s, f"Valores em euros, do {A['fonte']}. Valia potencial (A) = valor atual − valor inicial (câmbio da liquidação "
                      "de cada lote): não está realizada. Somatório = (A) + juros e dividendos recebidos (B) + juros corridos (C), "
                      "como no extrato. Não misturar com a rentabilidade MWR."
                      + (" † Não está no extrato de posições: fora da análise do modelo."
                         if any(l["tipo"] == "ativo" and any(f["nome"] == l["nome"] for f in self.fora()) for l in parte) else ""))

    def temas(self):
        k, d = self.k, self.d
        temas = self.temas_sugeridos()
        fora = self.fora()
        if fora and not any(fora[0]["nome"] in t for _, t in temas):
            tot = (self.x.get("fora_da_analise") or {}).get("total_pdf")
            v = sum(f.get("valor") or 0 for f in fora)
            temas = [["!", f"Analisar {juntar([f['nome'] for f in fora])}"
                           + (f" ({pct(v / tot, 0)} do património no relatório do banco)" if tot else "")
                           + ": fora desta análise, composição a confirmar com a ficha do produto"]] + list(temas)
        s = k.base("Temas para a Reunião", "Diagnóstico, mercado e perfil do cliente orientam os temas a discutir")
        fx = self.exposicao_cambial() if self.fx_relevante() else {}
        diag = [f"{self.frase_composicao().capitalize()}"]
        if self.maior_pos():
            diag.append(f"Maior posição: {self.peso_maior()} da carteira")
        if fx:
            diag.append(f"{pct(sum(fx.values()), 0)} com exposição cambial sem cobertura")
        m = self.x.get("enquadramento_mercado") or {}
        merc = [t for t, _ in m.get("destaques", [])] + [t for t, _ in m.get("pontos", [])][:2] or ["[Pontos da visão de mercado]"]
        perfil = self.x.get("perfil_mifid")
        if self.sim and not perfil and self.perfil_sim:
            perfil = f"{self.perfil_sim} (indicativo)"
        cli = [f"Perfil MiFID: {perfil}" if perfil else "Perfil MiFID: [a preencher]", "Horizonte temporal: [a preencher]",
               "Necessidades de liquidez: [a preencher]", "Preferências e convicções: [a preencher]"]
        for i, (tit, itens) in enumerate([("Diagnóstico da carteira", diag), ("Enquadramento de mercado", merc[:4]), ("Perfil do cliente", cli)]):
            x = 0.6 + i * 4.15
            k.label_box(s, x, 1.7, 3.95, 0.42, tit, self.C["destaque"] if i == 2 else self.C["primaria"], RGBColor(255, 255, 255), size=13)
            k.rect(s, x, 2.2, 3.95, 1.45, self.C["claro"], redondo=True, raio=0.06)
            k.text(s, x + 0.15, 2.3, 3.65, 1.3, [[("•  " + t, {"italic": "[a preencher]" in t, "color": self.C["cinza"] if "[" in t else self.C["texto"]})] for t in itens], size=12, espaco=3)
        k.text(s, 0.6, 3.95, 4, 0.32, "Temas a discutir", size=13.5, bold=True, color=self.C["primaria"])
        k.label_box(s, 9.85, 3.95, 3.0, 0.3, "Sugestões da ferramenta · editáveis", self.C["aux1"], RGBColor(255, 255, 255), size=10)
        for i, (sim, txt) in enumerate(temas[:4]):
            y = 4.45 + i * 0.56
            k.circle(s, 0.6, y, 0.38, sim, self.C["primaria"], size=13)
            k.text(s, 1.15, y - 0.02, 10.6, 0.42, txt, size=13, anchor=MSO_ANCHOR.MIDDLE)
        k.nota(s, "A magnitude de cada ajuste é calibrada com o cliente, em função do perfil MiFID, dos objetivos e das necessidades de liquidez. Não constitui recomendação de investimento.")
        k.falar(s, "Temas sugeridos a partir do diagnóstico. O gestor edita, apaga ou acrescenta.")

    def proximos(self):
        k = self.k
        passos = self.x.get("proximos_passos") or ([
            ["Confirmar objetivos e perfil", "Horizonte temporal, necessidades de liquidez, tolerância a perdas e perfil MiFID."],
            ["Ajustar a carteira simulada", "Pesos por classe e produtos, em linha com o perfil e as preferências do cliente."],
            ["Formalizar a proposta", "Documentação de adequação, seleção final de produtos e calendário de execução."]] if self.sim else [
            ["Confirmar objetivos e perfil", "Horizonte temporal, necessidades de liquidez, tolerância a perdas e perfil MiFID."],
            ["Decidir a alocação-alvo", "Peso-alvo de liquidez, obrigações e ações, em linha com o perfil definido."],
            ["Escolher a implementação", "Seleção de fundos, ETF e/ou obrigações, cobertura cambial e calendário de execução."]])
        s = k.base("Próximos Passos", "Três passos para passar da simulação a uma proposta à medida do cliente" if self.sim
                   else "Três decisões para transformar o diagnóstico numa carteira à medida do cliente")
        for i, (t, c) in enumerate(passos[:3]):
            y = 1.85 + i * 1.5
            k.rect(s, 0.6, y, 11.6, 1.2, self.C["claro"], redondo=True)
            k.circle(s, 0.9, y + 0.3, 0.6, str(i + 1), self.C["primaria"], size=20)
            k.text(s, 1.8, y + 0.12, 10.1, 0.96, [[(t, {"bold": True, "size": 16, "color": self.C["primaria"]})], [(c, {"size": 13})]], anchor=MSO_ANCHOR.MIDDLE)

    def notas(self):
        k = self.k
        s = k.base("Notas Metodológicas e Fontes", "Cada indicador tem uma base e uma fonte identificadas")
        notas = [
            ("Simulação ilustrativa", "Carteira-modelo ajustável: valores = montante indicado × percentagem. Sem histórico, custo médio nem performance."),
            ("Perfil", "Indicativo, do questionário do cliente. Não limita a escolha de produtos nem afirma adequação."),
        ] if self.sim else [
            ("Variação das posições", "Face ao custo médio, em EUR, conforme o extrato de posição."),
            ("Performance", "Valores do extrato de rentabilidade (método MWR). Nunca misturados com a variação face ao custo."),
            ("Produtos agrupados", "Montante investido vs. valor atual, sem rendimentos distribuídos."),
        ]
        notas += [
            ("Classes de ativos", "Classe económica, com look-through dos fundos e ETF quando a composição está documentada."),
            ("Concentração", "Ranking por ISIN, sem liquidez em conta. Posições sem ISIN ficam fora e os valores passam a mínimos («≥»)."),
            ("Obrigações", "Cupão e maturidade contratuais. YTM e duration das fontes registadas, com data; indicativos até confirmação."),
            ("Stress", "Cenário hipotético baseado no pior ano civil recente dos índices de referência, com câmbios constantes."),
            ("Dados em falta", "Informação em falta aparece como «Por confirmar» ou «n.d.», nunca como zero."),
        ]
        for i, (t, c) in enumerate(notas):
            y = 1.7 + i * 0.6
            k.text(s, 0.6, y, 2.6, 0.5, t, size=12.5, bold=True, color=self.C["primaria"], anchor=MSO_ANCHOR.MIDDLE)
            k.text(s, 3.3, y, 8.9, 0.5, c, size=12, anchor=MSO_ANCHOR.MIDDLE)
        k.nota(s, f"Dados a {self.data_pt()}. Modelo de diagnóstico v{self.d['meta']['versao_modelo']['valor']}; contrato de dados v{self.d['meta']['contrato_versao']}.")

    def disclaimer(self):
        k = self.k
        s = k.prs.slides.add_slide(k.blank)
        k.n += 1
        txt = k.m["textos"]
        k.text(s, 0.9, 0.9, 6, 0.4, "DISCLAIMER", size=16, bold=True, color=self.C["primaria"])
        k.text(s, 0.9, 1.4, 10.4, 4.2, txt.get("disclaimer", []), size=11.5, color=self.C["cinza"], align=PP_ALIGN.JUSTIFY, espaco=5)
        if txt.get("assinatura"):
            k.text(s, 0.9, 5.75, 8, 0.3, txt["assinatura"], size=12, bold=True, color=self.C["cinza"])
        k.rect(s, 0, 7.42, k.W, 0.08, self.C["primaria"])
        k.canto_marca(s)

    def fecho(self):
        k = self.k
        img = k.img("fecho")
        if not img:
            return
        s = k.prs.slides.add_slide(k.blank)
        k.n += 1
        k.picture(s, img, 0, 0, k.W, k.H)

    # =================================================================
    def construir(self) -> Presentation:
        itens = ["Sumário Executivo", "Enquadramento de Mercado", "Análise de Carteira"]
        if self.sec.get("O1"):
            itens.append("Performance da Carteira")
        elif self.sec.get("O3"):
            itens.append("Composição por Ativo")
        itens += ["Temas para a Reunião", "Próximos Passos"]
        self.capa()
        self.indice(itens)
        self.sumario()
        self.mercado()
        self.visao_geral()
        self.exposicao()
        for cod, fn in [("C4", self.concentracao), ("C1", self.acionista), ("C2", self.obrig_fundos),
                        ("C3", self.obrig_diretas), ("C5", self.produtos), ("O2", self.stress)]:
            if self.sec.get(cod):
                fn()
        if self.sec.get("O1"):
            self.performance()
        if self.sec.get("O3"):
            self.composicao_ativos()
        self.temas()
        self.proximos()
        self.notas()
        self.disclaimer()
        self.fecho()
        cp = self.k.prs.core_properties
        cp.title = f"{self.codigo} · {'Simulação de Carteira' if self.sim else 'Análise de Carteira'}"
        cp.author = cp.last_modified_by = self.k.m.get("autor", "")
        cp.subject = "Reunião de acompanhamento"
        cp.keywords = cp.comments = ""
        return self.k.prs


MOEDAS_CLIENTE = {"GBX": "GBP", "GBp": "GBP"}  # pence de libra: cotação, não moeda


def tipo_risco(classe, cat: str) -> str:
    """Tipo de risco de um fundo de obrigações pela categoria (a IA escreve em português ou inglês)."""
    tem = lambda *ps: any(x in cat for x in ps)  # noqa: E731
    if classe != "Obrigações" or tem("monet", "money market"):
        return "Monetário"
    if tem("soberan", "government", "governo", "dívida pública", "divida publica"):
        return "Dívida pública"
    if tem("high yield"):
        return "High yield"
    if tem("corporate", "corporativ", "crédito", "credito", "credit"):
        return "Crédito investment grade"
    return "Flexível / outro"


def moeda_cliente(m: str) -> str:
    return MOEDAS_CLIENTE.get(m, m)


def juntar(itens) -> str:
    itens = list(itens)
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1] if itens else ""


def mesmo_nome(a: str, b: str) -> bool:
    """Nomes da mesma entidade, ignorando pontuação e sufixos (ex.: «Palo Alto Networks Inc.»)."""
    na, nb = re.sub(r"[^a-z0-9]", "", a.lower()), re.sub(r"[^a-z0-9]", "", b.lower())
    return bool(na and nb) and (na.startswith(nb) or nb.startswith(na))


def nome_ficheiro(codigo: str | None, data: dt.date | None = None) -> str:
    return f"{codigo or CODIGO_VAZIO}_AnaliseCarteira_{(data or dt.date.today()).strftime('%d%m%Y')}.pptx"


def gerar(dados: dict, marca: Path = MARCA_NEUTRA, externos: dict | None = None, codigo: str | None = None,
          pasta: Path = Path("."), incluir=(), excluir=(), data: dt.date | None = None) -> Path:
    prs = Relatorio(dados, marca, externos, codigo, incluir, excluir).construir()
    saida = Path(pasta) / nome_ficheiro(codigo, data)
    prs.save(saida)
    return saida


def main() -> None:
    ap = argparse.ArgumentParser(description="JSON do contrato -> PowerPoint do relatório de reunião")
    ap.add_argument("dados", type=Path)
    ap.add_argument("--marca", type=Path, default=MARCA_NEUTRA)
    ap.add_argument("--externos", type=Path)
    ap.add_argument("--codigo")
    ap.add_argument("--incluir", nargs="*", default=[])
    ap.add_argument("--excluir", nargs="*", default=[])
    ap.add_argument("-o", "--pasta", type=Path, default=Path("."))
    a = ap.parse_args()
    dados = json.loads(a.dados.read_text(encoding="utf-8"))
    ext = json.loads(a.externos.read_text(encoding="utf-8")) if a.externos else None
    if not a.codigo:
        print("Aviso: sem código de cliente. O ficheiro usa CÓDIGO_CLIENTE; indique --codigo.")
    print(f"PowerPoint gravado em {gerar(dados, a.marca, ext, a.codigo, a.pasta, a.incluir, a.excluir)}")


if __name__ == "__main__":
    main()
