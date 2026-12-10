"""Testes do extrator: Excel do modelo -> JSON do contrato de dados.

Usam apenas carteiras fictícias. TC01 e TC12A foram gravados pelo Microsoft Excel;
a DEMO mista foi recalculada no LibreOffice.
"""
from pathlib import Path

import pytest

from RELATORIO.extrair import ExcelNaoCalculado, extrair

RAIZ = Path(__file__).resolve().parents[2]
FIX = RAIZ / "TESTES" / "FIXTURES"
MODELO = RAIZ / "MODELOS" / "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx"


@pytest.fixture(scope="module")
def tc01():
    return extrair(FIX / "TC01_RevRankingISIN_excel.xlsx")


@pytest.fixture(scope="module")
def tc12a():
    return extrair(FIX / "TC12A_RevRankingISIN_excel.xlsx")


@pytest.fixture(scope="module")
def demo():
    return extrair(FIX / "DEMO_mista_RevRankingISIN_libreoffice.xlsx")


def test_modelo_por_calcular_e_recusado():
    with pytest.raises(ExcelNaoCalculado):
        extrair(MODELO)


def test_tc01_resumo_e_ranking_exato(tc01):
    assert tc01["resumo"]["valor_total"] == {"valor": 100000, "estado": "ok"}
    assert tc01["concentracao"]["ranking_minimo"]["valor"] is False
    assert tc01["concentracao"]["top3"]["peso"]["valor"] == pytest.approx(0.70)
    assert tc01["concentracao"]["top3"]["peso"]["estado"] == "ok"
    assert tc01["concentracao"]["top5"]["peso"]["valor"] == pytest.approx(0.90)
    assert tc01["stress"]["total"]["valor"] == pytest.approx(-11502, abs=0.01)


def test_tc12a_ranking_minimo_e_stress_indisponivel(tc12a):
    top3 = tc12a["concentracao"]["top3"]["peso"]
    assert top3 == {"valor": pytest.approx(0.70), "estado": "minimo"}
    assert tc12a["concentracao"]["valor_sem_isin"]["valor"] == pytest.approx(8000)
    assert tc12a["stress"]["total"]["estado"] == "indisponivel"
    assert tc12a["risco"]["metricas_suspensas"]["valor"] is True


def test_demo_tabelas_e_listas(demo):
    classes = {l["rotulo"]: l["peso"] for l in demo["composicao"]["por_classe"]}
    assert classes["Ações"] == pytest.approx(0.39448, abs=1e-5)
    assert classes["Obrigações"] == pytest.approx(0.41757, abs=1e-5)
    assert len(demo["posicoes"]) == 8
    assert {o["isin"] for o in demo["obrigacoes"]} == {"XS1796209010", "PTMEN2OM0007"}
    assert len(demo["fundos"]) == 5
    grupos = [g["rotulo"] for g in demo["stress"]["grupos"]]
    assert "Misto" in grupos and "Impacto total em euros" not in grupos


def test_demo_derivados(demo):
    d = demo["derivados"]
    assert d["exposicao_cambial_nao_coberta"]["USD"] == pytest.approx(42000 / 145000)
    prazos = {o["isin"]: o["anos"] for o in d["prazo_residual_anos"]}
    assert prazos["XS1796209010"] == pytest.approx(1.31, abs=0.01)
    assert prazos["PTMEN2OM0007"] == pytest.approx(3.48, abs=0.01)
    assert d["custo_estimado"] == pytest.approx(128198 - 6897.98, abs=0.01)
    s = d["seccoes_sugeridas"]
    assert (s["C1"], s["C2"], s["C3"], s["C4"], s["C5"]) == (True, False, True, True, False)


def test_meta_e_entradas_externas(demo):
    assert demo["meta"]["contrato_versao"] == "1.1"
    assert demo["meta"]["data_referencia"]["valor"] == "2026-11-30"
    assert len(demo["meta"]["ficheiro_sha256"]) == 64
    assert demo["externos"]["perfil_mifid"] is None
    assert demo["externos"]["performance"] is None


def test_tc12a_composicao_indisponivel_nao_vira_zero(tc12a):
    linhas = tc12a["composicao"]["por_classe"]
    assert all(l["estado"] == "indisponivel" and l["peso"] is None for l in linhas)


def test_tc13_isin_sem_base_ranking_exato():
    d = extrair(FIX / "TC13_RevRankingISIN_excel.xlsx")
    assert d["concentracao"]["top5"]["peso"] == {"valor": pytest.approx(0.90), "estado": "ok"}
    assert d["concentracao"]["ranking_minimo"]["valor"] is False
    assert d["stress"]["total"]["estado"] == "indisponivel"
    assert d["pendencias"]["lista"][0]["isin"] == "ZZ000TC13005"


def test_texto_em_campo_numerico_fica_pendente():
    """«Por confirmar» numa célula de valor (ex.: liquidez com Instruções!D8 por confirmar) não é um número:
    fica pendente, em vez de passar como texto (que dava «€NaN» na página e erro no Python)."""
    from RELATORIO.extrair import _campos

    class Celula:
        def __init__(self, v):
            self.value = v

    class Folha(dict):
        def __getitem__(self, ref):
            return Celula(self.get(ref))

    wb = {"Indicadores": Folha(G9="Por confirmar", G10="n.d.", G6=1000.0)}
    contrato = {"campos": [
        {"chave": "resumo.liquidez", "origem": "Indicadores!G9", "tipo": "eur"},
        {"chave": "resumo.liquidez_peso", "origem": "Indicadores!G10", "tipo": "fracao"},
        {"chave": "resumo.valor_total", "origem": "Indicadores!G6", "tipo": "eur"},
    ]}
    r = _campos(wb, contrato)["resumo"]
    assert r["liquidez"] == {"valor": None, "estado": "pendente"}
    assert r["liquidez_peso"] == {"valor": None, "estado": "indisponivel"}
    assert r["valor_total"] == {"valor": 1000.0, "estado": "ok"}
