"""Casos de teste construídos a partir da carteira DEMO mista (dados fictícios).

Servem para exercitar regras do relatório que as carteiras de teste não cobrem:
exposição cambial por títulos diretos, GBX, contas de liquidez a zero, o maior emitente e
YTM e duration dos fundos de obrigações vindas das factsheets.
Usados pelos testes do gerador Python e pela comparação com a página (APP/tests/comparar_pptx.py).
"""
import copy
import json
from pathlib import Path

FIX = Path(__file__).resolve().parents[2] / "TESTES" / "FIXTURES"


def _base():
    return json.loads((FIX / "DEMO_mista_contrato.json").read_text(encoding="utf-8"))


def acoes_diretas():
    """Duas posições passam a ações diretas, em USD e em GBX; duas contas de liquidez a zero;
    o maior emitente é a própria maior posição (não deve repetir-se)."""
    d = _base()
    pos = d["posicoes"]
    ct = next(p for p in pos if p["nome"].startswith("CT (Lux)"))
    ct.update(nome="Exemplo Tech Inc (fictício)", isin="US0000000AA1", instrumento="Ação", subtipo="Ação ordinária",
              moeda="USD", emitente="Exemplo Tech Inc")
    gov = next(p for p in pos if p["nome"].startswith("Vanguard EUR Eurozone"))
    gov.update(nome="Exemplo Defence PLC (fictício)", isin="GB0000000AA2", instrumento="Ação", subtipo="Ação ordinária",
               classe="Ações", moeda="GBX", emitente="Exemplo Defence PLC")
    for nome in ("Utilização conta margem (fictício)", "Saldo CFD (fictício)"):
        pos.append({k: None for k in pos[0]} | {"nome": nome, "instrumento": "Liquidez", "classe": "Liquidez",
                                                 "moeda": "EUR", "valor": 0, "peso": 0, "estado": "ok"})
    usd = d["derivados"]["exposicao_cambial_nao_coberta"]["USD"] + ct["peso"]
    d["derivados"]["exposicao_cambial_nao_coberta"] = {"USD": usd, "GBX": gov["peso"]}
    d["composicao"]["por_moeda_cotacao"] = [
        {"rotulo": "EUR", "peso": 1 - ct["peso"] - gov["peso"], "estado": "ok"},
        {"rotulo": "USD", "peso": ct["peso"], "estado": "ok"},
        {"rotulo": "GBX", "peso": gov["peso"], "estado": "ok"}]
    d["concentracao"]["maior_emitente"]["nome"]["valor"] = d["concentracao"]["maior_posicao"]["nome"]["valor"] + "."
    return d


def emitente_acao():
    """O maior emitente é uma empresa cotada sem obrigações na carteira: exposição direta, não de crédito."""
    d = acoes_diretas()
    d["concentracao"]["maior_emitente"]["nome"]["valor"] = "Exemplo Tech Inc"
    return d


def fundos_com_ficha():
    """Carteira DEMO defensiva com YTM e duration da factsheet em parte dos fundos de obrigações
    (valores fictícios): médias ponderadas só com os fundos que têm ficha, data da ficha mais antiga."""
    d = json.loads((FIX / "DEMO_defensiva_contrato.json").read_text(encoding="utf-8"))
    fichas = {"IE00BH04GL39": (0.0265, 6.8, "2026-11-30"), "LU0119099819": (0.0341, 4.2, "2026-10-31")}
    for f in d["fundos"]:
        if f["isin"] in fichas:
            y, dur, data = fichas[f["isin"]]
            f.update(ytm_media=y, duration=dur, tipo_duration="Modificada", data_fonte=data)
    return d


def ytm_sem_duration():
    """Um fundo com YTM mas sem duration (contagens diferentes) e categorias escritas em português."""
    d = fundos_com_ficha()
    for f in d["fundos"]:
        if f["isin"] == "LU0119099819":
            f.update(duration=None, categoria="Crédito corporativo EUR")
    return d


def monetario_maior():
    """O maior fundo passa a monetário (classe Liquidez, duration quase zero) e é a maior posição:
    médias das obrigações sem o monetário e tema de concentração sobre liquidez."""
    d = fundos_com_ficha()
    bf = [p for p in d["posicoes"] if p.get("instrumento") in ("Fundo", "ETF") and p.get("classe") == "Obrigações"]
    mp = max(bf, key=lambda p: p["valor"])
    mp.update(classe="Liquidez")
    for f in d["fundos"]:
        if f["isin"] == mp["isin"]:
            f.update(categoria="Monetário EUR", ytm_media=0.0205, duration=0.01, data_fonte="2026-10-30")
    d["concentracao"]["maior_posicao"]["nome"]["valor"] = mp["nome"]
    d["concentracao"]["maior_posicao"]["peso"]["valor"] = mp["peso"]
    d["derivados"]["seccoes_sugeridas"]["C4"] = True
    return d


CASOS = {"sintético: ações diretas, GBX e liquidez a zero": acoes_diretas,
         "sintético: maior emitente é uma ação": emitente_acao,
         "sintético: fundos de obrigações com factsheet": fundos_com_ficha,
         "sintético: YTM sem duration num fundo e categorias em português": ytm_sem_duration,
         "sintético: fundo monetário como maior posição": monetario_maior}
