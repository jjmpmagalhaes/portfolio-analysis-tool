/*
 * Controlo de integridade do Excel largado na página, antes de confiar nos números.
 * Pensado para ficheiros preenchidos fora da página (por exemplo, por uma IA).
 *
 * verificarFicheiro(bytes, JSZip) -> { erros, avisos }
 *   erros: o ficheiro perdeu fórmulas, folhas ou gráficos -> os números não são fiáveis.
 *   avisos: instrumentos fora das tabelas das bases (o modelo não os vê).
 * classificacoesIA(livro) -> linhas da Base ativos com fonte «IA», com problemas assinalados.
 *
 * Referência: contagens do modelo v11.3 limpo, iguais depois de gravar no Excel e no
 * LibreOffice (TC01, TC12A, DEMO mista). Uma folha com menos fórmulas foi alterada.
 */
(function (raiz) {
  "use strict";

  const FORMULAS_V113 = {
    "Instruções": 255, "Indicadores": 11579, "Importação": 1002, "Liquidez": 754,
    "Base ativos": 410, "Base Fundos ETF": 225, "Distribuições técnicas": 72059,
  };
  const FOLHAS_V113 = ["Instruções", "Relatorio", "Pendências", "Indicadores", "Posições da carteira", "Importação",
    "Liquidez", "Fluxos Obrigações", "Base ativos", "Base Obrigações", "Base Fundos ETF", "Carteira tratada",
    "Exposição Fundos e ETF", "Distribuições técnicas"];
  const GRAFICOS_V113 = 5;
  const TABELAS = { tblbaseativos: "Base ativos", tblBaseFundosETF: "Base Fundos ETF" };

  const LISTAS = {
    D: ["Ação", "Obrigação", "Fundo", "ETF", "Liquidez", "Produto estruturado", "Depósito", "Outro"],
    E: ["Ações", "Obrigações", "Liquidez", "Alternativos", "Imobiliário", "Misto", "Outros", "Não classificado"],
    H: ["EUA", "Europa", "Japão", "China", "Global", "Emergentes", "Outros", "Não classificado", "Não aplicável"],
    P: ["Ação ordinária", "ADR", "Equity REIT", "Mortgage REIT", "ETF acionista", "ETF obrigacionista", "Fundo acionista",
      "Fundo obrigacionista", "Fundo misto", "Obrigação corporate", "Obrigação soberana", "Produto estruturado", "Outro",
      "Note", "Nota estruturada"],
  };
  const NOMES_COL = { D: "tipo", E: "classe", H: "região", P: "subtipo" };

  async function folhas(zip) {
    const wb = await zip.file("xl/workbook.xml").async("string");
    const rels = await zip.file("xl/_rels/workbook.xml.rels").async("string");
    const alvo = {};
    for (const m of rels.matchAll(/<Relationship [^>]*>/g)) {
      const id = /Id="([^"]+)"/.exec(m[0]), t = /Target="([^"]+)"/.exec(m[0]);
      if (id && t) alvo[id[1]] = "xl/" + t[1].replace(/^\/?xl\//, "");
    }
    const out = {};
    for (const m of wb.matchAll(/<sheet [^>]*>/g)) {
      const nome = /name="([^"]+)"/.exec(m[0])[1].replace(/&amp;/g, "&");
      const id = /r:id="([^"]+)"/.exec(m[0])[1];
      out[nome] = alvo[id];
    }
    return out;
  }

  const ultimaLinha = (ref) => Number(/:[A-Z]+(\d+)$/.exec(ref)[1]);

  async function verificarFicheiro(bytes, JSZip) {
    const erros = [], avisos = [];
    const zip = await JSZip.loadAsync(bytes);
    const mapa = await folhas(zip);

    const faltam = FOLHAS_V113.filter((f) => !mapa[f]);
    if (faltam.length) erros.push(`Faltam folhas do modelo: ${faltam.join(", ")}.`);

    const graficos = Object.keys(zip.files).filter((n) => /^xl\/charts\/chart\d+\.xml$/.test(n)).length;
    if (graficos < GRAFICOS_V113) erros.push(`O ficheiro tem ${graficos} gráfico(s); o modelo tem ${GRAFICOS_V113}.`);

    for (const [folha, ref] of Object.entries(FORMULAS_V113)) {
      if (!mapa[folha] || !zip.file(mapa[folha])) continue;
      const xml = await zip.file(mapa[folha]).async("string");
      const n = (xml.match(/<f[ >/]/g) || []).length;
      if (n < ref) erros.push(`A folha «${folha}» perdeu ${ref - n} fórmula(s) (tem ${n}, o modelo tem ${ref}).`);
    }

    // Instrumentos escritos abaixo do fim das tabelas das bases: o modelo não os vê.
    for (const nome of Object.keys(zip.files).filter((n) => /^xl\/tables\/table\d+\.xml$/.test(n))) {
      const t = await zip.file(nome).async("string");
      const tabela = /<table [^>]*name="([^"]+)"/.exec(t)?.[1];
      const folha = TABELAS[tabela];
      if (!folha || !mapa[folha]) continue;
      const fim = ultimaLinha(/<table [^>]*ref="([^"]+)"/.exec(t)[1]);
      const xml = await zip.file(mapa[folha]).async("string");
      const fora = [...xml.matchAll(/<c r="A(\d+)"[^>]*?(?:\/>|>([\s\S]*?)<\/c>)/g)]
        .filter((m) => Number(m[1]) > fim && m[2] && /<(v|t)[ >]/.test(m[2])).length;
      if (fora) avisos.push(`${fora} instrumento(s) na folha «${folha}» estão abaixo do fim da tabela (linha ${fim}): `
        + "o modelo não os vê. No Excel, alargue a tabela para os incluir (as fórmulas copiam-se sozinhas).");
    }
    return { erros, avisos };
  }

  function isinValido(isin) {
    if (!/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(isin || "")) return false;
    const d = isin.split("").map((c) => (/[0-9]/.test(c) ? c : String(c.charCodeAt(0) - 55))).join("");
    let s = 0;
    for (let i = 0; i < d.length; i++) { let x = Number(d[d.length - 1 - i]); if (i % 2) { x *= 2; if (x > 9) x -= 9; } s += x; }
    return s % 10 === 0;
  }

  /* Linhas da Base ativos cuja fonte indica IA: para o gestor rever. */
  function classificacoesIA(livro, XLSX) {
    const ws = livro.Sheets["Base ativos"];
    if (!ws) return [];
    const linhas = XLSX.utils.sheet_to_json(ws, { header: "A", defval: null, raw: true }).slice(1);
    return linhas.filter((l) => l.A && /\bIA\b|intelig[eê]ncia artificial/i.test(String(l.L || ""))).map((l) => {
      const problemas = [];
      if (!isinValido(String(l.A).trim())) problemas.push("ISIN inválido");
      for (const col of Object.keys(LISTAS))
        if (l[col] && !LISTAS[col].includes(String(l[col]).trim())) problemas.push(`${NOMES_COL[col]} fora da lista do modelo («${l[col]}»)`);
      for (const [col, nome] of [["D", "tipo"], ["E", "classe"], ["F", "setor"], ["H", "região"]])
        if (!l[col]) problemas.push(`${nome} em falta`);
      return { isin: l.A, nome: l.C || l.B || "", tipo: l.D, classe: l.E, setor: l.F, regiao: l.H, pais: l.I, fonte: l.L, problemas };
    });
  }

  /* Controlos do preenchimento (feito pela IA ou à mão), com o passo a corrigir:
     - títulos da Importação cujo ISIN não está na Base ativos: ficam «Não classificado» e com
       pendência crítica, e a composição, a concentração e o stress ficam por confirmar;
     - saldos registados na folha Liquidez com Instruções!D8 ainda «Por confirmar»: a liquidez
       fica por confirmar. Devolve uma lista de avisos (texto). */
  function verificarPreenchimento(livro, XLSX) {
    const avisos = [];
    const linhas = (nome) => (livro.Sheets[nome] ? XLSX.utils.sheet_to_json(livro.Sheets[nome], { header: "A", defval: null, raw: true }) : null);
    const imp = linhas("Importação"), base = linhas("Base ativos");
    if (imp && base) {
      const naBase = new Set(base.filter((l) => l.__rowNum__ >= 1).map((l) => String(l.A || "").trim().toUpperCase()).filter(Boolean));
      const titulos = imp.filter((l) => l.__rowNum__ >= 1 && l.B && l.I !== "Liquidez");
      const faltam = titulos.filter((l) => !naBase.has(String(l.B).trim().toUpperCase()));
      if (faltam.length) {
        const total = titulos.length;
        avisos.push(`${faltam.length} de ${total} títulos não estão na Base ativos (${faltam.slice(0, 4).map((l) => l.A || l.B).join(", ")}`
          + `${faltam.length > 4 ? "…" : ""}): ficam sem classificação e a composição, a concentração e o stress ficam por confirmar. `
          + "Falta o passo 4 das instruções da IA: acrescentar cada ISIN à tabela da Base ativos (e dos fundos e ETF à Base Fundos ETF), dentro da tabela.");
      }
    }
    const ins = livro.Sheets["Instruções"], liq = linhas("Liquidez");
    const d8 = ins && ins.D8 ? String(ins.D8.v).trim() : "";
    const saldos = liq ? liq.filter((l) => l.__rowNum__ >= 6).filter((l) => typeof l.G === "number" || typeof l.I === "number").length : 0;
    if (d8 === "Por confirmar" && saldos)
      avisos.push(`Há ${saldos} saldo(s) na folha Liquidez, mas Instruções!D8 continua «Por confirmar»: a liquidez fica por confirmar. `
        + "Escolha «Saldos fornecidos» em D8 (lista da célula), grave e volte a largar o ficheiro.");
    return avisos;
  }

  const api = { verificarFicheiro, classificacoesIA, verificarPreenchimento, FORMULAS_V113 };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Integridade = api;
})(typeof window !== "undefined" ? window : globalThis);
