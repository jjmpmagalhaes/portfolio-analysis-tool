/*
 * Regras do relatório usadas no ecrã: formatação pt-PT, secções sugeridas e temas.
 * Cópia fiel das regras de RELATORIO/gerar_pptx.py (referência até o gerador da página o igualar).
 */
(function (raiz) {
  "use strict";

  const CODIGO_VAZIO = "CÓDIGO_CLIENTE";
  const NOMES_CURTOS_MAX = 34;

  // ---------- formatação (igual a nf, pct, eur, mil em gerar_pptx.py) ----------
  function nf(v, d = 0) {
    const fixo = Math.abs(v).toFixed(d);
    const [int, dec] = fixo.split(".");
    const s = int.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + (dec ? "," + dec : "");
    return (v < 0 && Number(fixo) !== 0 ? "−" : "") + s;
  }
  const pct = (v, d = 1) => nf(v * 100, d) + "%";
  const eur = (v) => (v < 0 ? "−" : "") + "€" + nf(Math.abs(v), 0);
  const mil = (v, d = 1) => (v < 0 ? "−" : "") + "€" + nf(Math.abs(v) / 1000, d) + " mil";
  const num = (v) => (typeof v === "number" ? v : null);

  /* Apresenta um campo do contrato respeitando o estado. Devolve {texto, estado}. */
  function mostrar(campo, fmt) {
    const e = campo && campo.estado;
    if (e === "indisponivel") return { texto: "n.d.", estado: e };
    if (e === "pendente" || !campo || campo.valor === null) return { texto: "Por confirmar", estado: "pendente" };
    const t = fmt(campo.valor);
    return { texto: e === "minimo" ? "≥ " + t : t, estado: e };
  }

  // Pence de libra (GBX) é uma convenção de cotação: ao cliente mostra-se a moeda, GBP.
  const MOEDAS_CLIENTE = { GBX: "GBP", GBp: "GBP" };
  const moedaCliente = (m) => MOEDAS_CLIENTE[m] || m;
  function exposicaoCambial(d) {
    const out = {};
    for (const [m, v] of Object.entries(d.derivados.exposicao_cambial_nao_coberta)) out[moedaCliente(m)] = (out[moedaCliente(m)] || 0) + v;
    return out;
  }
  const juntar = (xs) => (xs.length <= 1 ? (xs[0] || "") : xs.slice(0, -1).join(", ") + " e " + xs[xs.length - 1]);
  /* Nomes da mesma entidade, ignorando pontuação e sufixos (ex.: «Palo Alto Networks Inc.»). */
  function mesmoNome(a, b) {
    const n = (x) => String(x || "").toLowerCase().replace(/[^a-z0-9]/g, "");
    const na = n(a), nb = n(b);
    return Boolean(na && nb) && (na.startsWith(nb) || nb.startsWith(na));
  }

  const curto = (nome) => (nome.length <= NOMES_CURTOS_MAX ? nome : nome.slice(0, NOMES_CURTOS_MAX - 1) + "…");

  function nomeFicheiro(codigo, data = new Date()) {
    const dd = (n) => String(n).padStart(2, "0");
    return `${codigo || CODIGO_VAZIO}_AnaliseCarteira_${dd(data.getDate())}${dd(data.getMonth() + 1)}${data.getFullYear()}.pptx`;
  }

  // ---------- secções ----------
  const SECCOES = [
    { cod: "C4", nome: "Concentração", regra: "Quando a maior posição pesa ≥ 20% ou o Top 3 ≥ 50%" },
    { cod: "C1", nome: "Componente acionista", regra: "Quando as ações pesam ≥ 20% da carteira" },
    { cod: "C2", nome: "Obrigações e liquidez via fundos", regra: "Quando monetário e obrigações via fundos pesam ≥ 40% (≥ 15% numa simulação)" },
    { cod: "C3", nome: "Obrigações diretas", regra: "Quando há obrigações diretas" },
    { cod: "C5", nome: "Produto agrupado", regra: "Precisa da lista de produtos agrupados", externo: "produtos" },
    { cod: "O2", nome: "Cenário de stress", regra: "Quando o stress do modelo está calculado" },
    { cod: "O1", nome: "Performance", regra: "Precisa dos dados do extrato de rentabilidade", externo: "performance" },
    { cod: "O3", nome: "Composição por ativo (extrato do banco)", regra: "Precisa da tabela por ativo do PDF de performance", externo: "composicao_ativos" },
  ];
  const FIXAS = ["Capa e índice", "Sumário executivo", "Enquadramento de mercado", "Visão geral", "Exposição",
    "Temas para a reunião", "Próximos passos", "Notas e disclaimer"];

  function seccoesSugeridas(dados, externos) {
    const s = { ...dados.derivados.seccoes_sugeridas };
    s.C5 = Boolean(externos.produtos && externos.produtos.length);
    s.O1 = Boolean(externos.performance);
    s.O3 = Boolean(externos.composicao_ativos && externos.composicao_ativos.linhas && externos.composicao_ativos.linhas.length);
    s.O2 = dados.stress.total.estado === "ok";
    return s;
  }

  // ---------- mensagens (igual a Relatorio em gerar_pptx.py) ----------
  const classes = (d) => Object.fromEntries(d.composicao.por_classe.map((l) => [l.rotulo, num(l.peso)]));
  const cl = (d, nome) => classes(d)[nome] || 0;

  /* Falso quando alguma classe está n.d.: sem informação não é o mesmo que 0%. */
  const composicaoConhecida = (d) => d.composicao.por_classe.every((l) => l.estado === "ok");

  function fraseComposicao(d) {
    if (!composicaoConhecida(d)) return "composição por classe por confirmar";
    const partes = ["Ações", "Obrigações", "Misto", "Liquidez"]
      .filter((c) => cl(d, c) > 0.005)
      .map((c) => `${pct(cl(d, c), 0)} em ${c.toLowerCase()}`);
    if (!partes.length) return "composição por confirmar";
    return partes.length > 1 ? partes.slice(0, -1).join(", ") + " e " + partes[partes.length - 1] : partes[0];
  }

  function perfilCarteira(d) {
    if (!composicaoConhecida(d)) return "por confirmar";
    const cresc = cl(d, "Ações") + cl(d, "Misto") / 2;
    if (cresc >= 0.6) return "orientada para o crescimento";
    if (cresc <= 0.25) return "essencialmente defensiva";
    return "equilibrada entre crescimento e proteção";
  }

  function maiorPosicao(d) {
    const pos = d.posicoes.filter((p) => p.instrumento !== "Liquidez");
    if (!pos.length) return null;
    return pos.reduce((a, b) => ((num(b.peso) || 0) > (num(a.peso) || 0) ? b : a));
  }

  function temasSugeridos(d, sec) {
    const temas = [];
    // Usa a maior posição do ranking por ISIN (validado), com «≥» quando é um mínimo.
    const mp = d.concentracao.maior_posicao;
    if (sec.C4 && mp.nome.valor && num(mp.peso.valor) !== null) {
      const mpPos = d.posicoes.find((p) => p.instrumento !== "Liquidez" && p.nome === mp.nome.valor);
      const peso = mostrar(mp.peso, (v) => pct(v, 0)).texto;
      if (mpPos && ["Fundo", "ETF"].includes(mpPos.instrumento) && ["Liquidez", "Monetário"].includes(mpPos.classe))
        temas.push(["↔", `Confirmar a liquidez necessária face aos ${peso} em ${curto(mp.nome.valor)} (monetário)`]);
      else temas.push(["↔", `Rever o peso de ${curto(mp.nome.valor)} (${peso}) e a diversificação das maiores posições`]);
    }
    // Tema cambial só com exposição sem cobertura relevante (≥ 10% da carteira), como no sumário.
    const fx = Object.entries(exposicaoCambial(d));
    if (fx.length && fx.reduce((a, [, v]) => a + v, 0) >= 0.10) {
      const [m, v] = fx.reduce((a, b) => (b[1] > a[1] ? b : a));
      temas.push(["?", `Avaliar a cobertura cambial de parte dos ${pct(v, 0)} expostos ao ${m}`]);
    }
    const prazos = d.derivados.prazo_residual_anos;
    if (prazos.length && Math.min(...prazos.map((p) => p.anos)) < 3)
      temas.push(["↑", "Avaliar alongar o prazo de parte das obrigações para fixar yields por mais tempo"]);
    if (composicaoConhecida(d) && cl(d, "Ações") < 0.2) temas.push(["?", `Confirmar se ${pct(cl(d, "Ações"), 0)} em ações está alinhado com o horizonte e os objetivos`]);
    const liq = num(d.resumo.liquidez_peso.valor) || 0;
    if (liq > 0.1) temas.push(["?", `Confirmar se ${pct(liq, 0)} em liquidez corresponde às necessidades do cliente`]);
    if (d.concentracao.ranking_minimo.valor) temas.push(["!", "Identificar as posições sem ISIN antes de concluir sobre a concentração"]);
    return temas.length ? temas.slice(0, 4) : [["?", "[Tema a definir pelo gestor]"]];
  }

  const api = {
    CODIGO_VAZIO, nf, pct, eur, mil, num, mostrar, curto, nomeFicheiro, moedaCliente, exposicaoCambial, juntar, mesmoNome,
    SECCOES, FIXAS, seccoesSugeridas, composicaoConhecida, fraseComposicao, perfilCarteira, maiorPosicao, temasSugeridos,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Regras = api;
})(typeof window !== "undefined" ? window : globalThis);
