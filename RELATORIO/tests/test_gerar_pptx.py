"""Testes do gerador: JSON do contrato -> PowerPoint. Só carteiras fictícias e marca neutra."""
import json
import re
from pathlib import Path

import pytest
from pptx import Presentation

from RELATORIO.extrair import extrair
from RELATORIO.gerar_pptx import gerar, nome_ficheiro

RAIZ = Path(__file__).resolve().parents[2]
FIX = RAIZ / "TESTES" / "FIXTURES"
EXE = RAIZ / "RELATORIO" / "exemplos"


def carregar(nome):
    return json.loads((FIX / nome).read_text(encoding="utf-8"))


def textos(caminho):
    prs = Presentation(str(caminho))
    out = []
    for sl in prs.slides:
        t = []
        for sh in sl.shapes:
            if sh.has_text_frame:
                t.append(sh.text_frame.text)
            if sh.has_table:
                t += [c.text for row in sh.table.rows for c in row.cells]
        out.append("\n".join(t))
    return prs, out


def titulos(slides_txt):
    return [s.split("\n")[0] for s in slides_txt]


def test_nome_do_ficheiro_segue_a_regra():
    import datetime as dt
    assert nome_ficheiro("JP705123", dt.date(2026, 12, 4)) == "JP705123_AnaliseCarteira_04122026.pptx"
    assert nome_ficheiro(None, dt.date(2026, 12, 4)) == "CÓDIGO_CLIENTE_AnaliseCarteira_04122026.pptx"


def test_mista_secoes_sugeridas(tmp_path):
    ext = json.loads((EXE / "externos_DEMO_mista.json").read_text(encoding="utf-8"))
    f = gerar(carregar("DEMO_mista_contrato.json"), externos=ext, codigo="DEMO001", pasta=tmp_path)
    prs, txt = textos(f)
    tudo = "\n".join(txt)
    assert f.name.startswith("DEMO001_AnaliseCarteira_")
    assert prs.core_properties.title == "DEMO001 · Análise de Carteira"
    for t in ["Concentração", "Componente Acionista", "Componente Obrigacionista", "Cenário de Stress", "Performance da Carteira"]:
        assert any(t in x for x in txt), t
    assert "Obrigações e Liquidez" not in tudo
    assert "None" not in tudo and not re.search(r"\bnan\b", tudo)
    assert not re.search(r"≥ \d", tudo)  # sem valores mínimos
    assert "€145,0 mil" in tudo and "29%" in tudo


def test_defensiva_c2_c5_sem_c1_c3(tmp_path):
    ext = json.loads((EXE / "externos_DEMO_defensiva.json").read_text(encoding="utf-8"))
    f = gerar(carregar("DEMO_defensiva_contrato.json"), externos=ext, codigo="DEMO002", pasta=tmp_path)
    _, txt = textos(f)
    tudo = "\n".join(txt)
    assert "Obrigações e Liquidez" in tudo and "Produto Agrupado" in tudo
    assert "Componente Acionista" not in tudo and "Componente Obrigacionista" not in tudo
    assert "Performance da Carteira" not in "\n".join(titulos(txt))
    assert "Por confirmar" in tudo  # YTM e duration dos fundos em falta, nunca zero
    assert "None" not in tudo


def test_tc12a_minimos_e_sem_stress(tmp_path):
    dados = extrair(FIX / "TC12A_RevRankingISIN_excel.xlsx")
    f = gerar(dados, pasta=tmp_path)
    _, txt = textos(f)
    tudo = "\n".join(txt)
    assert f.name.startswith("CÓDIGO_CLIENTE_")
    assert "≥ 70%" in tudo
    assert "Dados por completar" in tudo
    assert "Cenário de Stress" not in tudo
    assert "None" not in tudo


def test_composicao_nd_nao_vira_zero_e_tema_usa_ranking_por_isin():
    """TC12A: classes n.d. e ranking mínimo. Não se classifica o perfil nem se fala de 0% em ações."""
    from RELATORIO.gerar_pptx import MARCA_NEUTRA, Relatorio, nf, pct

    rel = Relatorio(extrair(FIX / "TC12A_RevRankingISIN_excel.xlsx"), MARCA_NEUTRA, None, None)
    assert rel.perfil_carteira() == "por confirmar"
    assert rel.frase_composicao() == "composição por classe por confirmar"
    temas = [t for _, t in rel.temas_sugeridos()]
    assert temas[0].startswith("Rever o peso de EDP, S.A. (≥ 30%)")
    assert not any("em ações está alinhado" in t for t in temas)
    # Empates arredondam como o Excel.
    assert (nf(22.5), nf(-0.5), pct(0.225, 0)) == ("23", "−1", "23%")


def test_tc12a_diapositivos_sem_zeros_inventados(tmp_path):
    """Composição n.d. aparece como n.d.; a maior posição vem do ranking por ISIN, com «≥»."""
    dados = extrair(FIX / "TC12A_RevRankingISIN_excel.xlsx")
    caminho = gerar(dados, codigo="TC12A", pasta=tmp_path, data=None)
    tudo = "\n".join(textos(caminho)[1])
    assert "Carteira com composição por classe por confirmar" in tudo
    assert "Composição por confirmar" in tudo
    assert "A maior é EDP, S.A., com ≥ 30%" in tudo
    assert "Obrigações valem 0%" not in tudo
    assert "Sonae SGPS SA (25%)" not in tudo


def test_regras_moeda_emitente_e_liquidez_a_zero(tmp_path):
    """Correções do teste no banco (2026-12-09): origem da exposição cambial, GBX como GBP,
    maior emitente sem repetir nem chamar crédito a uma ação, contas a zero omitidas."""
    from RELATORIO.tests.casos_sinteticos import acoes_diretas, emitente_acao

    def tudo(dados):
        caminho = gerar(dados, codigo="TESTE", pasta=tmp_path, data=None)
        return "\n".join(textos(caminho)[1])

    t = tudo(acoes_diretas())
    assert "39% da carteira exposta ao USD sem cobertura cambial: 10% em títulos cotados em USD e 29% em fundos e ETF com moeda-base USD." in t
    assert "Cotação em EUR, USD e GBP." in t and "GBX" not in t
    assert "sobretudo através de fundos e ETF" not in t and "incluindo fundos e ETF cotados em EUR" not in t
    assert "Maior emitente direto" not in t                      # é a própria maior posição
    assert "Utilização conta margem" not in t and "Contas de liquidez com saldo zero não são mostradas." in t
    assert "7 + 1" in t
    assert "48% da carteira em ações expostas a moeda estrangeira sem cobertura" in t  # 29% via ETF + 10,5% USD + 8,9% GBX
    t2 = tudo(emitente_acao())
    assert "Exemplo Tech Inc é a maior exposição direta a um só emitente." in t2
    assert "exposição de crédito" not in t2

    demo = tudo(json.loads((FIX / "DEMO_mista_contrato.json").read_text(encoding="utf-8")))
    assert "29% da carteira exposta ao USD sem cobertura cambial, em fundos e ETF com moeda-base USD." in demo
    assert "The Goldman Sachs Group, Inc. é a maior exposição de crédito a um só emitente." in demo
    assert "Maior emitente de obrigações: The Goldman Sachs Group, Inc., com 14% da carteira." in demo


def test_performance_com_graficos_do_pdf(tmp_path):
    """Com os gráficos lidos do PDF do banco, o diapositivo usa-os em vez da série e diz a origem."""
    import base64
    import io

    from PIL import Image
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    from pptx.util import Inches

    def png(w, h):
        buf = io.BytesIO()
        Image.new("RGB", (w, h), "white").save(buf, "PNG")
        return {"data": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), "w": w, "h": h}

    esperado = carregar("PERFORMANCE_ficticio_esperado.json")
    ext = json.loads((EXE / "externos_DEMO_mista.json").read_text(encoding="utf-8"))
    ext["performance"] = {k: esperado[k] for k in ("ytd", "ultimo_ano", "anualizado", "acumulado", "metodo", "classes")} | {
        "inicio": "18/02/2025", "fonte": "relatório de performance do banco, posição a 09/12/2026",
        "graficos": {"evolucao": png(3035, 974), "acumulada": png(2917, 974)}}
    f = gerar(carregar("DEMO_mista_contrato.json"), externos=ext, codigo="DEMO001", pasta=tmp_path)
    prs, txt = textos(f)
    i = next(n for n, t in enumerate(txt) if "A carteira rende" in t)
    # Dois diapositivos: indicadores, rentabilidade acumulada e classes; depois a evolução em largura total.
    imagens = [[sh for sh in prs.slides[j].shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE and sh.width > Inches(3)] for j in (i, i + 1)]
    assert [len(x) for x in imagens] == [1, 1]
    assert all(abs(sh.width / sh.height - 3.0) < 0.15 for x in imagens for sh in x)  # sem deformar
    assert imagens[1][0].width >= Inches(12)  # evolução legível, em largura total
    assert "Rentabilidade acumulada no período" in txt[i] and "Evolução histórica da carteira" in txt[i + 1]
    assert "Performance da Carteira | Evolução" in txt[i + 1]
    assert "Rentabilidade acumulada no ano" not in txt[i]  # a série ilustrativa não aparece
    assert "A carteira rende +5,8% no ano e +4,9% ao ano desde 18/02/2025" in txt[i]
    assert "Rentabilidades e gráficos do relatório de performance do banco, posição a 09/12/2026, pelo método MWR (XIRR)." in txt[i]


def test_composicao_por_ativo_do_pdf(tmp_path):
    """Tabela por ativo do PDF de performance: vazio fica «—» (não zero), GBX aparece como GBP,
    grupos e total a negrito, e mais de 14 linhas passam para um diapositivo de continuação."""
    esperado = carregar("PERFORMANCE_ficticio_esperado.json")
    ext = json.loads((EXE / "externos_DEMO_mista.json").read_text(encoding="utf-8"))
    fonte = "relatório de performance do banco, posição a 09/12/2026"
    ext["composicao_ativos"] = {"data_posicao": "2026-12-09", "fonte": fonte, "linhas": esperado["composicao"]}
    f = gerar(carregar("DEMO_mista_contrato.json"), externos=ext, codigo="DEMO001", pasta=tmp_path)
    prs, txt = textos(f)
    i = next(n for n, t in enumerate(txt) if "Valia de preço" in t)
    t = txt[i]
    assert "Valias potenciais de €8.381: €8.446 de preço e −€65 de câmbio; €601 em juros e dividendos recebidos" in t
    # Somatório (A)+(B)+(C) do banco (2026-12-11); sem juros corridos no PDF, essa coluna não aparece.
    assert "Somatório (A+B+C)" in t and "8.982,10" in t and "Juros corridos" not in t
    assert "GBP" in t and "GBX" not in t
    assert "Depósitos à Ordem" in t and "8.250,00" in t and "—" in t
    assert "Exemplo Tecnologia Global Holdings Class A" in t and "−1.124,80" in t and "107.180,80" in t
    assert "Valor inicial (moeda)" not in t  # coluna vazia no extrato: não aparece
    assert f"Valores em euros, do {fonte}." in t
    assert "None" not in "\n".join(txt)

    ext["composicao_ativos"]["linhas"] = esperado["composicao_longo"]
    (tmp_path / "longo").mkdir()
    f = gerar(carregar("DEMO_mista_contrato.json"), externos=ext, codigo="DEMO001", pasta=tmp_path / "longo")
    _, txt = textos(f)
    assert sum(1 for x in txt if "Valia de preço" in x) == 3
    assert sum(1 for x in txt if "Composição por Ativo (cont.)" in x) == 2


def test_pdf_de_outro_periodo_e_ativo_fora_do_excel(tmp_path):
    """PDF tirado «desde o início do ano»: só as medidas que existem aparecem (sem anualizado).
    Um seguro Unit Linked que está no PDF mas não no Excel fica assinalado (visão geral e O3)."""
    E = carregar("PERFORMANCE_ficticio_esperado.json")["periodo_ytd"]
    fonte = "relatório de performance do banco, posição a 30/11/2026"
    ext = json.loads((EXE / "externos_DEMO_mista.json").read_text(encoding="utf-8"))
    ext["performance"] = {k: E[k] for k in ("ytd", "ultimo_ano", "anualizado", "acumulado", "outras", "classes",
                                             "classes_colunas", "periodo_grafico")} | {
        "inicio": "início por confirmar", "metodo": "MWR (XIRR)", "fonte": fonte}
    ext["composicao_ativos"] = {"data_posicao": "2026-11-30", "fonte": fonte, "linhas": E["composicao"]}
    ext["fora_da_analise"] = {"linhas": E["fora_do_excel"], "total_pdf": 205000.0}
    f = gerar(carregar("DEMO_mista_contrato.json"), externos=ext, codigo="DEMO001", pasta=tmp_path)
    prs, txt = textos(f)
    perf = next(t for t in txt if "A carteira rende" in t)
    assert "A carteira rende +3,1% no ano e +3,6% no último ano" in perf
    assert "Anualizado" not in perf and "Acumulado desde" not in perf and "Últimos 6 meses" in perf
    visao = next(t for t in txt if "Títulos + contas de liquidez" in t)
    assert ("Fora desta análise: Exemplo Alocação (fictício) (Seguros Unit Linked, €60.000), que está no relatório "
            "de performance do banco mas não no extrato de posições.") in visao
    comp = [t for t in txt if "Valia de preço" in t]
    assert len(comp) == 1  # 15 linhas: o Total não fica sozinho noutro diapositivo
    assert "Exemplo Alocação (fictício) †" in comp[0] and "† Não está no extrato de posições" in comp[0]
    # Gráfico por classe com as colunas do PDF
    sl = prs.slides[next(i for i, t in enumerate(txt) if "A carteira rende" in t)]
    ch = next(sh.chart for sh in sl.shapes if sh.has_chart)
    assert [s.name for s in ch.plots[0].series] == ["Últimos 6 meses", "No ano", "Último ano"]


def test_relatorio_em_modo_simulacao(tmp_path):
    """Simulação criada na página (D5 «… · simulação ilustrativa · perfil …»): marcada em todo o
    relatório, sem variação face ao custo, sem ganhos latentes, sem performance nem extrato do banco."""
    d = extrair(FIX / "SIMULACAO_ficticia_libreoffice.xlsx")
    assert d["derivados"]["simulacao"] == {"ativa": True, "perfil": "Intermédio (fictício)"}
    externos = {"performance": {"ytd": 0.05}, "composicao_ativos": {"linhas": [{"nome": "x"}]}}
    prs, sl = textos(gerar(d, externos=externos, codigo="SIM001", pasta=tmp_path))
    tudo = "\n".join(sl)
    assert "SIMULAÇÃO DE CARTEIRA" in sl[0] and "PERFIL INTERMÉDIO (FICTÍCIO)" in sl[0]
    conteudo = [s for s in sl[2:] if "DISCLAIMER" not in s and s.strip()]
    assert all("Simulação ilustrativa" in s for s in conteudo)
    assert "Var.*" not in tudo and "Ganhos latentes" not in tudo and "face ao custo médio" not in tudo
    assert "Performance da Carteira" not in tudo and "Composição por Ativo" not in tudo
    assert "extrato de posição" not in tudo and "simulação na página" in tudo
    assert "Perfil MiFID: Intermédio (fictício) (indicativo)" in tudo
    assert prs.core_properties.title == "SIM001 · Simulação de Carteira"


def test_relatorio_normal_nao_fica_em_modo_simulacao(tmp_path):
    d = extrair(FIX / "DEMO_mista_RevRankingISIN_libreoffice.xlsx")
    assert d["derivados"]["simulacao"] == {"ativa": False, "perfil": None}
    _, sl = textos(gerar(d, codigo="DEMO01", pasta=tmp_path))
    assert "ANÁLISE DE CARTEIRA" in sl[0] and not any("Simulação ilustrativa" in s for s in sl)


def test_ytm_e_duration_dos_fundos_com_factsheet(tmp_path):
    """Médias ponderadas pelo valor, só com os fundos que têm ficha; a falta não conta como zero."""
    from RELATORIO.tests.casos_sinteticos import fundos_com_ficha
    d = fundos_com_ficha()
    bf = [p for p in d["posicoes"] if p.get("instrumento") in ("Fundo", "ETF") and p.get("classe") in ("Obrigações", "Liquidez", "Monetário")]
    f = {x["isin"]: x for x in d["fundos"]}
    com = [p for p in bf if f.get(p["isin"], {}).get("ytm_media") is not None]
    ytm = sum(p["valor"] * f[p["isin"]]["ytm_media"] for p in com) / sum(p["valor"] for p in com)
    _, sl = textos(gerar(d, codigo="DEMO02", pasta=tmp_path))
    t = next(s for s in sl if "Análise de Carteira | Obrigações e Liquidez" in s)
    assert f"YTM média ponderada de {ytm * 100:.2f}".replace(".", ",") in t
    assert f"em {len(com)} de {len(bf)} fundos com ficha" in t
    assert "ficha mais antiga de 31/10/2026" in t and "2,65%" in t and "6,8" in t


def test_tipo_de_risco_pela_categoria_em_portugues_e_ingles():
    from RELATORIO.gerar_pptx import tipo_risco
    assert tipo_risco("Obrigações", "crédito corporativo eur") == "Crédito investment grade"
    assert tipo_risco("Obrigações", "obrigações corporate eur") == "Crédito investment grade"
    assert tipo_risco("Obrigações", "high yield europeu curta duração") == "High yield"
    assert tipo_risco("Obrigações", "obrigações soberanas zona euro") == "Dívida pública"
    assert tipo_risco("Liquidez", "mercado monetário eur") == "Monetário"
    assert tipo_risco("Obrigações", "obrigações flexíveis globais") == "Flexível / outro"


def test_ytm_e_duration_com_contagens_diferentes(tmp_path):
    """Um fundo só com YTM (ex.: yield to worst sem duration): cada medida diz em quantos fundos foi calculada."""
    from RELATORIO.tests.casos_sinteticos import fundos_com_ficha
    d = fundos_com_ficha()
    next(f for f in d["fundos"] if f["isin"] == "LU0119099819")["duration"] = None
    _, sl = textos(gerar(d, codigo="DEMO02", pasta=tmp_path))
    t = next(s for s in sl if "Análise de Carteira | Obrigações e Liquidez" in s)
    assert "(2 de 4 fundos) e duration de 6,8 anos (1 de 4); os restantes por confirmar." in t


def test_c3_escolhida_sem_obrigacoes_diretas_nao_aparece(tmp_path):
    """Teste no banco de 2026-12-11: C3 marcada numa carteira só de fundos dava «0 emissões, prazos entre
    Infinity e −Infinity» no sumário e uma frase sobre obrigações diretas no stress."""
    d = extrair(FIX / "SIMULACAO_ficticia_libreoffice.xlsx")
    assert not any(p.get("instrumento") == "Obrigação" for p in d["posicoes"])
    _, sl = textos(gerar(d, codigo="SIM001", pasta=tmp_path, incluir=["C3"]))
    tudo = "\n".join(sl)
    assert "Infinity" not in tudo and "Obrigações diretas" not in tudo
    assert "obrigações diretas" not in tudo
    assert "gere a maior parte" not in tudo


def test_monetario_a_parte_nas_medias_e_tema_de_liquidez(tmp_path):
    """Teste no banco de 2026-12-11: um fundo monetário com 50% da carteira e duration 0,01 puxava a
    duration média para 0,6 anos; e o tema de concentração falava em «diversificação»."""
    from RELATORIO.gerar_pptx import MARCA_NEUTRA, Relatorio
    d = extrair(FIX / "SIMULACAO_ficticia_libreoffice.xlsx")
    pos = [p for p in d["posicoes"] if p.get("instrumento") in ("Fundo", "ETF")]
    mon = dict(pos[0], isin="XX0000000010", nome="Fundo Monetário Fictício", classe="Liquidez", valor=500.0)
    obr = dict(pos[1], isin="XX0000000028", nome="Fundo Obrigações Fictício", classe="Obrigações", valor=500.0)
    r = Relatorio(d, MARCA_NEUTRA, {}, "SIM001")
    r.total = 1000.0
    f = {"XX0000000010": {"categoria": "Monetário", "ytm_media": 0.02, "duration": 0.01},
         "XX0000000028": {"categoria": "Crédito", "ytm_media": 0.05, "duration": 4.0, "data_fonte": "2026-10-31"}}
    txt, nota = r.metricas_c2([mon, obr], f)
    assert txt.startswith("Fundos de obrigações: YTM média ponderada de 5,00% e duration de 4,0 anos.")
    assert "Monetário à parte (50% da carteira, YTM de 2,00%)." in txt
    assert "sem os fundos monetários" in nota
    so_obr, _ = r.metricas_c2([obr], f)
    assert "Monetário" not in so_obr


def test_c2_sugerida_numa_simulacao_a_partir_de_15_por_cento():
    d = extrair(FIX / "SIMULACAO_ficticia_libreoffice.xlsx")
    via = d["derivados"]["obrig_monetario_via_fundos"]
    assert d["derivados"]["simulacao"]["ativa"]
    assert d["derivados"]["seccoes_sugeridas"]["C2"] == (via >= 0.15)
