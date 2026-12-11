/*
 * Extrator em JavaScript: workbook do modelo (lido com SheetJS) -> dados do contrato.
 * Segue RELATORIO/extrair.py, que serve de verificador nos testes.
 * Funciona no browser (window.Extrator) e no Node (module.exports).
 */
(function (raiz) {
  "use strict";

  const INDISPONIVEL = new Set(["n.d.", "—", "-"]);
  const NUMERICOS = new Set(["eur", "fracao", "inteiro"]);

  class ExcelNaoCalculado extends Error {}
  class CarteiraVazia extends Error {}

  // ---------- leitura de células ----------

  function serialParaISO(serial, SSF) {
    const p = SSF.parse_date_code(serial);
    const dd = (n) => String(n).padStart(2, "0");
    return `${p.y}-${dd(p.m)}-${dd(p.d)}`;
  }

  function lerCelula(wb, folha, ref, SSF) {
    const ws = wb.Sheets[folha];
    if (!ws) throw new Error(`Folha em falta: ${folha}`);
    const c = ws[ref];
    if (!c || c.t === "z" || c.t === "e") return null;
    if (c.t === "n" && c.z && SSF.is_date(c.z)) return serialParaISO(c.v, SSF);
    if (c.t === "d") return c.v.toISOString().slice(0, 10);
    if (c.t === "s") {
      const s = c.v.trim();
      return s === "" ? null : s;
    }
    return c.v;
  }

  function estado(v, minimo) {
    if (v === null || v === undefined || v === "") return { valor: null, estado: "pendente" };
    if (typeof v === "string" && INDISPONIVEL.has(v.toLowerCase())) return { valor: null, estado: "indisponivel" };
    if (minimo && typeof v === "number") return { valor: v, estado: "minimo" };
    return { valor: v, estado: "ok" };
  }

  function colocar(destino, chave, valor) {
    const partes = chave.split(".");
    for (const p of partes.slice(0, -1)) destino = destino[p] = destino[p] || {};
    destino[partes[partes.length - 1]] = valor;
  }

  const num = (v) => (typeof v === "number" ? v : null);

  // ---------- extração ----------

  function extrair(wb, contrato, XLSX) {
    const SSF = XLSX.SSF;
    const cel = (origem) => {
      const [folha, ref] = origem.split("!");
      return lerCelula(wb, folha, ref, SSF);
    };

    if (cel("Distribuições técnicas!JS23") === null)
      throw new ExcelNaoCalculado("O ficheiro não tem valores calculados. Abra-o no Excel, deixe recalcular e grave.");
    if (!cel("Indicadores!G6")) throw new CarteiraVazia("O modelo não tem posições preenchidas.");

    const out = {};
    for (const c of contrato.campos) {
      const minimo = Boolean(c.minimo_se) && cel(c.minimo_se) === true;
      let v = cel(c.origem);
      // Um campo numérico com texto (ex.: «Por confirmar» quando falta confirmar a liquidez) fica pendente.
      if (NUMERICOS.has(c.tipo) && typeof v === "string" && !INDISPONIVEL.has(v.toLowerCase())) v = null;
      colocar(out, c.chave, estado(v, minimo));
    }

    for (const t of contrato.tabelas) {
      const [folha, intervalo] = t.origem.split("!");
      const [a, b] = intervalo.split(":").map((r) => parseInt(r.replace(/\D/g, ""), 10));
      const excluir = new Set(t.excluir_rotulos || []);
      const linhas = [];
      for (let r = a; r <= b; r++) {
        const rotulo = lerCelula(wb, folha, t.colunas.rotulo + r, SSF);
        if (!rotulo || excluir.has(rotulo)) continue;
        const linha = { rotulo, estado: "ok" };
        for (const [nome, col] of Object.entries(t.colunas)) {
          if (nome === "rotulo") continue;
          let v = lerCelula(wb, folha, col + r, SSF);
          if (typeof v === "string" && INDISPONIVEL.has(v.toLowerCase())) {
            v = null;
            linha.estado = "indisponivel";
          }
          linha[nome] = v;
        }
        linhas.push(linha);
      }
      colocar(out, t.chave, linhas);
    }

    for (const l of contrato.listas) {
      let linhas = [];
      for (let r = l.linha_inicial; lerCelula(wb, l.folha, l.parar_quando_vazio + r, SSF) !== null; r++) {
        const linha = {};
        for (const [k, col] of Object.entries(l.colunas)) linha[k] = lerCelula(wb, l.folha, col + r, SSF);
        linhas.push(linha);
      }
      if (l.filtrar_por_isin_em) {
        const isins = new Set(out[l.filtrar_por_isin_em].map((p) => p.isin).filter(Boolean));
        linhas = linhas.filter((x) => isins.has(x.isin));
      }
      colocar(out, l.chave, linhas);
    }

    out.derivados = derivados(out, contrato.limiares);
    out.externos = {};
    for (const e of contrato.entradas_externas) out.externos[e.chave.split(".").pop()] = null;
    out.meta.contrato_versao = contrato.versao;
    return out;
  }

  function derivados(out, lim) {
    const total = num(out.resumo.valor_total.valor) || 0;
    const pos = out.posicoes;
    const fundos = Object.fromEntries(out.fundos.map((f) => [f.isin, f]));

    const exposicao = {};
    for (const p of pos) {
      if (typeof p.valor !== "number" || !total) continue;
      let moeda = p.moeda;
      const f = fundos[p.isin];
      if (f && f.moeda_base && f.moeda_base !== "EUR" && String(f.cobertura_cambial || "").toLowerCase().startsWith("não"))
        moeda = f.moeda_base;
      if (moeda && moeda !== "EUR") exposicao[moeda] = (exposicao[moeda] || 0) + p.valor / total;
    }

    const ref = out.meta.data_referencia.valor;
    const prazos = [];
    for (const o of out.obrigacoes) {
      if (ref && o.maturidade) {
        const dias = (Date.parse(o.maturidade + "T00:00:00Z") - Date.parse(ref + "T00:00:00Z")) / 864e5;
        prazos.push({ isin: o.isin, anos: Math.round((dias / 365.25) * 1e4) / 1e4 });
      }
    }

    const liq = num(out.resumo.liquidez.valor) || 0;
    const pl = out.resumo.pl_estimado.valor;
    const custo = typeof pl === "number" ? total - liq - pl : null;

    const n0 = (v) => (typeof v === "number" ? v : 0);
    const classes = Object.fromEntries(out.composicao.por_classe.map((l) => [l.rotulo, n0(l.peso)]));
    let viaFundos = 0;
    for (const p of pos)
      if (["Fundo", "ETF"].includes(p.instrumento) && ["Obrigações", "Liquidez", "Monetário"].includes(p.classe) && typeof p.peso === "number")
        viaFundos += p.peso;
    const c = out.concentracao;
    const maior = n0(c.maior_posicao.peso.valor), top3 = n0(c.top3.peso.valor);
    return {
      exposicao_cambial_nao_coberta: exposicao,
      prazo_residual_anos: prazos,
      custo_estimado: custo,
      obrig_monetario_via_fundos: viaFundos,
      seccoes_sugeridas: {
        C1: (classes["Ações"] || 0) >= lim.C1_acoes_min,
        // Numa simulação, a componente de obrigações via fundos mostra-se a partir de 15% (o cliente escolhe os produtos).
        C2: viaFundos >= (simulacao(out.meta.referencia.valor).ativa ? lim.C2_simulacao_min : lim.C2_obrig_monetario_via_fundos_min),
        C3: pos.some((p) => p.instrumento === "Obrigação"),
        C4: maior >= lim.C4_maior_posicao_min || top3 >= lim.C4_top3_min,
        C5: false,
      },
      simulacao: simulacao(out.meta.referencia.valor),
    };
  }

  // Carteira simulada na página: Instruções!D5 «<código> · simulação ilustrativa[ · perfil <Nome>]».
  function simulacao(ref) {
    const partes = String(ref ?? "").split("·").map((p) => p.trim());
    const ativa = partes.some((p) => p.toLowerCase() === "simulação ilustrativa");
    const p = partes.find((x) => x.toLowerCase().startsWith("perfil "));
    return { ativa, perfil: ativa && p ? p.slice("perfil ".length).trim() || null : null };
  }

  // Folhas do modelo que o contrato usa (as outras não são lidas, o que poupa tempo).
  function folhasDoContrato(contrato) {
    const f = new Set();
    for (const c of contrato.campos) {
      f.add(c.origem.split("!")[0]);
      if (c.minimo_se) f.add(c.minimo_se.split("!")[0]);
    }
    for (const t of contrato.tabelas) f.add(t.origem.split("!")[0]);
    for (const l of contrato.listas) f.add(l.folha);
    // Para os controlos do preenchimento (classificações por IA, ISIN sem classificação, estado dos saldos).
    for (const extra of ["Base ativos", "Importação", "Instruções", "Liquidez"]) f.add(extra);
    return [...f];
  }

  // Lê os bytes do ficheiro. cellNF guarda o formato de cada célula, necessário para reconhecer
  // datas. Com o contrato, só lê as folhas usadas e dispensa fórmulas e texto formatado.
  function lerLivro(bytes, XLSX, contrato) {
    const opcoes = { type: "array", cellNF: true };
    if (contrato) Object.assign(opcoes, { sheets: folhasDoContrato(contrato), cellFormula: false, cellHTML: false, cellText: false });
    return XLSX.read(bytes, opcoes);
  }

  const api = { extrair, lerLivro, folhasDoContrato, ExcelNaoCalculado, CarteiraVazia };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Extrator = api;
})(typeof window !== "undefined" ? window : globalThis);
