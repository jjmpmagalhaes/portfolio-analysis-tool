"""Extrator: lê um Excel do modelo de diagnóstico e produz o JSON do contrato de dados.

Uso:
    python -m RELATORIO.extrair carteira.xlsx -o carteira.json

O Excel tem de ter sido aberto, recalculado e gravado no Excel (ou noutro
programa que guarde os valores calculados). As regras estão em
DOCS/CONTRATO_DADOS.md e a definição em RELATORIO/contrato_dados_v1.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import openpyxl

CONTRATO = Path(__file__).with_name("contrato_dados_v1.json")


class ExcelNaoCalculado(Exception):
    """O ficheiro não tem valores calculados (foi gravado sem recálculo)."""


class CarteiraVazia(Exception):
    """O modelo está calculado, mas não tem posições."""


INDISPONIVEL = {"n.d.", "—", "-"}
NUMERICOS = {"eur", "fracao", "inteiro"}


# ---------- leitura de células ----------

def _normalizar(v):
    """Converte valores do Excel em valores JSON simples."""
    if isinstance(v, dt.datetime):
        return v.date().isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    if isinstance(v, str):
        return v.strip()
    return v


def _estado(v, minimo: bool = False) -> dict:
    """Aplica as regras de estado: ok, minimo, indisponivel, pendente."""
    v = _normalizar(v)
    if v is None or v == "":
        return {"valor": None, "estado": "pendente"}
    if isinstance(v, str) and v.lower() in INDISPONIVEL:
        return {"valor": None, "estado": "indisponivel"}
    if minimo and isinstance(v, (int, float)) and not isinstance(v, bool):
        return {"valor": v, "estado": "minimo"}
    return {"valor": v, "estado": "ok"}


def _celula(wb, origem: str):
    folha, ref = origem.split("!")
    return wb[folha][ref].value


def _colocar(destino: dict, chave: str, valor) -> None:
    """Coloca um valor num dicionário aninhado a partir de uma chave com pontos."""
    partes = chave.split(".")
    for p in partes[:-1]:
        destino = destino.setdefault(p, {})
    destino[partes[-1]] = valor


def _intervalo(origem: str):
    folha, ref = origem.split("!")
    a, b = ref.split(":")
    linha = lambda r: int(re.sub(r"\D", "", r))
    return folha, linha(a), linha(b)


# ---------- blocos ----------

def _campos(wb, contrato) -> dict:
    out: dict = {}
    for c in contrato["campos"]:
        minimo = bool(c.get("minimo_se")) and _celula(wb, c["minimo_se"]) is True
        v = _celula(wb, c["origem"])
        # Um campo numérico com texto (ex.: «Por confirmar» quando falta confirmar a liquidez) fica pendente.
        if c.get("tipo") in NUMERICOS and isinstance(v, str) and v.strip().lower() not in INDISPONIVEL:
            v = None
        _colocar(out, c["chave"], _estado(v, minimo))
    return out


def _tabelas(wb, contrato, out: dict) -> None:
    for t in contrato["tabelas"]:
        folha, r0, r1 = _intervalo(t["origem"])
        ws = wb[folha]
        excluir = set(t.get("excluir_rotulos", []))
        linhas = []
        for r in range(r0, r1 + 1):
            rotulo = _normalizar(ws[f"{t['colunas']['rotulo']}{r}"].value)
            if not rotulo or rotulo in excluir:
                continue
            linha = {"rotulo": rotulo, "estado": "ok"}
            for nome, col in t["colunas"].items():
                if nome != "rotulo":
                    v = _normalizar(ws[f"{col}{r}"].value)
                    if isinstance(v, str) and v.lower() in INDISPONIVEL:
                        v, linha["estado"] = None, "indisponivel"
                    linha[nome] = v
            linhas.append(linha)
        _colocar(out, t["chave"], linhas)


def _lista(wb, definicao) -> list[dict]:
    ws = wb[definicao["folha"]]
    r = definicao["linha_inicial"]
    linhas = []
    while _normalizar(ws[f"{definicao['parar_quando_vazio']}{r}"].value) not in (None, ""):
        linhas.append({k: _normalizar(ws[f"{c}{r}"].value) for k, c in definicao["colunas"].items()})
        r += 1
    return linhas


def _listas(wb, contrato, out: dict) -> None:
    for l in contrato["listas"]:
        linhas = _lista(wb, l)
        if l.get("filtrar_por_isin_em"):
            isins = {p.get("isin") for p in out[l["filtrar_por_isin_em"]] if p.get("isin")}
            linhas = [x for x in linhas if x.get("isin") in isins]
        _colocar(out, l["chave"], linhas)


def _derivados(out: dict, limiares: dict) -> dict:
    total = out["resumo"]["valor_total"]["valor"] or 0
    pos = out["posicoes"]
    fundos = {f["isin"]: f for f in out["fundos"]}

    # Exposição cambial não coberta, em fração da carteira.
    exposicao: dict[str, float] = {}
    for p in pos:
        if not isinstance(p.get("valor"), (int, float)) or not total:
            continue
        moeda = p.get("moeda")
        f = fundos.get(p.get("isin"))
        if f and f.get("moeda_base") and f["moeda_base"] != "EUR" \
                and str(f.get("cobertura_cambial", "")).lower().startswith("não"):
            moeda = f["moeda_base"]
        if moeda and moeda != "EUR":
            exposicao[moeda] = exposicao.get(moeda, 0) + p["valor"] / total

    # Prazo residual das obrigações diretas.
    ref = out["meta"]["data_referencia"]["valor"]
    prazos = []
    for o in out["obrigacoes"]:
        if ref and o.get("maturidade"):
            dias = (dt.date.fromisoformat(o["maturidade"]) - dt.date.fromisoformat(ref)).days
            prazos.append({"isin": o["isin"], "anos": round(dias / 365.25, 4)})

    # Custo estimado dos títulos.
    liq = out["resumo"]["liquidez"]["valor"] or 0
    pl = out["resumo"]["pl_estimado"]["valor"]
    custo = (total - liq - pl) if isinstance(pl, (int, float)) else None

    # Secções sugeridas (limiares de DOCS/RELATORIO_SECOES.md).
    num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
    classes = {l["rotulo"]: num(l.get("peso")) for l in out["composicao"]["por_classe"]}
    via_fundos = sum(p["peso"] for p in pos
                     if p.get("instrumento") in ("Fundo", "ETF")
                     and p.get("classe") in ("Obrigações", "Liquidez", "Monetário")
                     and isinstance(p.get("peso"), (int, float)))
    conc = out["concentracao"]
    maior = num(conc["maior_posicao"]["peso"]["valor"])
    top3 = num(conc["top3"]["peso"]["valor"])
    seccoes = {
        "C1": classes.get("Ações", 0) >= limiares["C1_acoes_min"],
        # Numa simulação, a componente de obrigações via fundos mostra-se a partir de 15% (o cliente escolhe os produtos).
        "C2": via_fundos >= (limiares["C2_simulacao_min"] if _simulacao(out["meta"]["referencia"]["valor"])["ativa"]
                             else limiares["C2_obrig_monetario_via_fundos_min"]),
        "C3": any(p.get("instrumento") == "Obrigação" for p in pos),
        "C4": maior >= limiares["C4_maior_posicao_min"] or top3 >= limiares["C4_top3_min"],
        "C5": False,  # ainda não existe campo de agrupamento por produto
    }
    return {
        "exposicao_cambial_nao_coberta": exposicao,
        "prazo_residual_anos": prazos,
        "custo_estimado": custo,
        "obrig_monetario_via_fundos": via_fundos,
        "seccoes_sugeridas": seccoes,
        "simulacao": _simulacao(out["meta"]["referencia"]["valor"]),
    }


def _simulacao(ref) -> dict:
    """Carteira simulada na página: Instruções!D5 «<código> · simulação ilustrativa[ · perfil <Nome>]»."""
    partes = [p.strip() for p in str(ref or "").split("·")]
    ativa = any(p.lower() == "simulação ilustrativa" for p in partes)
    perfil = next((p[len("perfil "):].strip() for p in partes if p.lower().startswith("perfil ")), None)
    return {"ativa": ativa, "perfil": (perfil or None) if ativa else None}


# ---------- função principal ----------

def extrair(caminho, contrato_path: Path = CONTRATO) -> dict:
    caminho = Path(caminho)
    contrato = json.loads(contrato_path.read_text(encoding="utf-8"))
    wb = openpyxl.load_workbook(caminho, data_only=True)

    # Uma célula de fórmula sem valor guardado indica que o ficheiro não foi recalculado.
    if _celula(wb, "Distribuições técnicas!JS23") is None:
        raise ExcelNaoCalculado(
            f"{caminho.name} não tem valores calculados. Abra-o no Excel, deixe recalcular e grave.")
    if not _celula(wb, "Indicadores!G6"):
        raise CarteiraVazia(f"{caminho.name} não tem posições preenchidas.")

    out = _campos(wb, contrato)
    _tabelas(wb, contrato, out)
    _listas(wb, contrato, out)
    out["derivados"] = _derivados(out, contrato["limiares"])
    out["externos"] = {e["chave"].split(".")[-1]: None for e in contrato["entradas_externas"]}
    out["meta"].update({
        "contrato_versao": contrato["versao"],
        "ficheiro": caminho.name,
        "ficheiro_sha256": hashlib.sha256(caminho.read_bytes()).hexdigest(),
        "extraido_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    })
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Excel do modelo -> JSON do contrato de dados")
    ap.add_argument("excel", type=Path)
    ap.add_argument("-o", "--saida", type=Path)
    a = ap.parse_args()
    dados = extrair(a.excel)
    texto = json.dumps(dados, ensure_ascii=False, indent=2)
    if a.saida:
        a.saida.write_text(texto, encoding="utf-8")
        print(f"JSON gravado em {a.saida}")
    else:
        print(texto)


if __name__ == "__main__":
    main()
