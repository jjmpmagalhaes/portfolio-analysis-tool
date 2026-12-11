/*
 * Gerador do relatório de reunião em PowerPoint, dentro da página (PptxGenJS).
 * Porte de RELATORIO/gerar_pptx.py: mesmas secções, textos, tabelas e gráficos.
 * O Python é a referência; o teste APP/tests/test_pagina.py compara os dois.
 *
 * Uso: GeradorPPTX.construir(PptxGenJS, dados, marca, externos, codigo, escolhas) -> apresentação
 *   marca: objeto como marca.json, com imagens já embutidas: {data: "data:image/...;base64,...", w, h}
 *   escolhas: {C1: true, O2: false, ...} sobrepõe-se às secções sugeridas.
 */
(function (raiz) {
  "use strict";
  const R = typeof module !== "undefined" && module.exports ? require("./regras.js") : raiz.Regras;
  const { nf, pct, eur, mil, num, curto, CODIGO_VAZIO, moedaCliente, juntar, mesmoNome } = R;

  const mostrar = (campo, fmt) => R.mostrar(campo, fmt).texto;
  const spct = (v, d = 1) => (v > 0 ? "+" : "") + pct(v, d);
  const capitalizar = (s) => (s ? s[0].toUpperCase() + s.slice(1).toLowerCase() : s);
  const BRANCO = "FFFFFF";
  const MESES = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"];
  const FX_RELEVANTE = 0.10;
  const MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  const dataPt = (iso) => (/^\d{4}-\d{2}-\d{2}$/.test(iso || "") ? iso.split("-").reverse().join("/") : null);

  /* round() do Python: valor binário exato, empates para o par. */
  function pyRound(x, d = 0) {
    const s = Math.abs(x).toFixed(60);
    const [int, frac] = s.split(".");
    const manter = int + frac.slice(0, d);
    const resto = frac.slice(d);
    let n = BigInt(manter);
    const primeiro = resto[0];
    const empate = primeiro === "5" && /^0*$/.test(resto.slice(1));
    if (primeiro > "5" || (primeiro === "5" && !empate) || (empate && n % 2n === 1n)) n += 1n;
    const v = Number(n) / 10 ** d;
    return x < 0 ? -v : v;
  }
  const soma = (xs) => xs.reduce((a, b) => a + b, 0);
  // Tipo de risco de um fundo de obrigações pela categoria (a IA escreve em português ou inglês). Igual a tipo_risco do Python.
  function tipoRisco(classe, cat) {
    const tem = (...ps) => ps.some((x) => cat.includes(x));
    if (classe !== "Obrigações" || tem("monet", "money market")) return "Monetário";
    if (tem("soberan", "government", "governo", "dívida pública", "divida publica")) return "Dívida pública";
    if (tem("high yield")) return "High yield";
    if (tem("corporate", "corporativ", "crédito", "credito", "credit")) return "Crédito investment grade";
    return "Flexível / outro";
  }
  const maxPor = (xs, f) => xs.reduce((a, b) => (f(b) > f(a) ? b : a));
  const ordenarDesc = (xs, f) => [...xs].sort((a, b) => f(b) - f(a));

  // =====================================================================
  // Construtor de diapositivos
  // =====================================================================
  class Deck {
    constructor(P, marca) {
      this.m = marca;
      this.C = marca.cores;
      this.F = marca.fonte || "Calibri";
      this.prs = new P();
      this.prs.defineLayout({ name: "RELATORIO", width: 13.333, height: 7.5 });
      this.prs.layout = "RELATORIO";
      this.W = 13.333;
      this.H = 7.5;
      this.ST = this.prs.ShapeType;
      this.CT = this.prs.ChartType;
      this.n = 0;
      this.etiqueta = null; // ex.: «Simulação ilustrativa», no canto de cada diapositivo de conteúdo
    }

    img(nome) { return (this.m.imagens || {})[nome] || null; }
    novo() { return this.prs.addSlide(); }

    rect(s, x, y, w, h, cor, redondo = false, raio = 0.08) {
      const o = { x, y, w, h, fill: { color: cor } };
      if (redondo) o.rectRadius = Math.min(raio, Math.min(w, h) * 0.5);
      s.addShape(redondo ? this.ST.roundRect : this.ST.rect, o);
    }

    /* conteudo: texto, ou lista de parágrafos; cada parágrafo é texto ou lista de [texto, opções]. */
    corridas(conteudo, { size = 12, color = null, bold = false, italic = false, align = "left", espaco = 0 } = {}) {
      const paras = Array.isArray(conteudo) ? conteudo : [conteudo];
      const out = [];
      paras.forEach((p, i) => {
        const runs = Array.isArray(p) ? p : [[p, {}]];
        runs.forEach(([t, o], j) => {
          const op = {
            fontFace: this.F, fontSize: o.size ?? size, bold: o.bold ?? bold, italic: o.italic ?? italic,
            color: o.color ?? (color || this.C.texto), align,
          };
          if (espaco) op.paraSpaceAfter = espaco;
          if (j === runs.length - 1 && i < paras.length - 1) op.breakLine = true;
          out.push({ text: t, options: op });
        });
      });
      return out;
    }

    text(s, x, y, w, h, conteudo, o = {}) {
      s.addText(this.corridas(conteudo, o), {
        x, y, w, h, margin: 0, valign: o.anchor || "top", wrap: true, fit: "none", isTextBox: true,
      });
    }

    label_box(s, x, y, w, h, texto, fill, color, size = 12, bold = true) {
      s.addText(this.corridas(texto, { size, color, bold, align: "center" }), {
        shape: this.ST.roundRect, x, y, w, h, fill: { color: fill }, rectRadius: Math.min(0.06, Math.min(w, h) * 0.5),
        margin: 0, valign: "middle", wrap: true,
      });
    }

    circle(s, x, y, d, texto, fill, size = 12) {
      s.addText(this.corridas(texto, { size, color: BRANCO, bold: true, align: "center" }), {
        shape: this.ST.ellipse, x, y, w: d, h: d, fill: { color: fill }, margin: 0, valign: "middle",
      });
    }

    picture(s, im, x, y, w, h, cobrir = false) {
      if (cobrir) s.addImage({ data: im.data, x, y, w: im.w / 96, h: im.h / 96, sizing: { type: "cover", w, h } });
      else s.addImage({ data: im.data, x, y, w, h });
    }

    canto_marca(s) {
      if (!this.m.canto_marca) return;
      s.addShape(this.ST.rtTriangle, { x: 12.06, y: 6.32, w: 1.28, h: 1.1, flipH: true, fill: { color: this.C.primaria } });
      const logo = this.img("logo_claro");
      if (logo) this.picture(s, logo, 12.72, 6.98, 0.5, 0.172);
    }

    base(titulo, mensagem) {
      const s = this.novo();
      this.n += 1;
      this.rect(s, 0, 7.42, this.W, 0.08, this.C.primaria);
      this.text(s, 0.6, 0.32, 11.0, 0.52, titulo, { size: 24, bold: true, color: this.C.primaria, anchor: "middle" });
      this.text(s, 0.6, 0.86, 11.4, 0.62, mensagem, { size: 15 });
      this.text(s, 0.6, 7.05, 0.5, 0.25, String(this.n), { size: 9, color: this.C.cinza });
      if (this.etiqueta) this.label_box(s, 10.75, 0.38, 2.0, 0.34, this.etiqueta, this.C.destaque, BRANCO, 10.5);
      this.canto_marca(s);
      return s;
    }

    nota(s, texto) { this.text(s, 1.15, 6.88, 10.6, 0.42, texto, { size: 9, color: this.C.cinza }); }
    falar(s, texto) { s.addNotes(texto); }

    kpi(s, x, y, w, h, valor, rotulo, cor = null, fill = null) {
      this.rect(s, x, y, w, h, fill || this.C.claro, true);
      this.text(s, x + 0.18, y + 0.08, w - 0.3, h * 0.52, valor, { size: 24, bold: true, color: cor || this.C.primaria, anchor: "bottom" });
      this.text(s, x + 0.18, y + h * 0.6, w - 0.3, h * 0.36, rotulo, { size: 11 });
    }

    ponto(s, n, x, y, w, titulo, corpo, { hh = null, bh = 0.75, fs = 12, cor = null } = {}) {
      if (hh === null) hh = Array.from(titulo).length * 0.085 > w - 0.5 ? 0.6 : 0.36;
      this.circle(s, x, y, 0.36, String(n), cor || this.C.primaria);
      this.text(s, x + 0.5, y, w - 0.5, hh, titulo, { size: 13.5, bold: true, color: this.C.primaria });
      this.text(s, x + 0.5, y + hh + 0.02, w - 0.5, bh, corpo, { size: fs });
    }

    subtitulo(s, x, y, w, texto) { this.text(s, x, y, w, 0.3, texto, { size: 12, bold: true, color: this.C.primaria }); }

    tabela(s, x, y, w, cabecalho, linhas, larguras, { alinhar = null, fs = 11, rh = 0.4, cores = {} } = {}) {
      alinhar = alinhar || cabecalho.map(() => "l");
      const al = { l: "left", r: "right", c: "center" };
      const celula = (texto, fill, color, bold, j) => ({
        text: texto,
        options: {
          fill: { color: fill }, color, bold, fontFace: this.F, fontSize: fs, align: al[alinhar[j]], valign: "middle",
          margin: [0.02, 0.08, 0.02, 0.08], border: { type: "solid", pt: 1, color: BRANCO },
        },
      });
      const rows = [cabecalho.map((t, j) => celula(t, this.C.primaria, BRANCO, true, j))];
      linhas.forEach((l, i) => {
        rows.push(l.map((v, j) => celula(typeof v === "string" ? v : String(v), (i + 1) % 2 ? BRANCO : this.C.claro,
          cores[`${i},${j}`] || this.C.texto, Boolean(cores[`bold,${i}`]), j)));
      });
      s.addTable(rows, { x, y, w, h: rh * rows.length, colW: larguras, rowH: rows.map(() => rh) });
    }

    grafico_barras(s, x, y, w, h, rotulos, valores, cores, { fmt = '0.0"%"', horizontal = true, maximo = null, minimo = null,
      rotulosEmBaixo = false, gap = 50 } = {}) {
      const o = {
        x, y, w, h, barDir: horizontal ? "bar" : "col", showLegend: false, showTitle: false,
        chartColors: Array.isArray(cores) ? cores : valores.map(() => cores),
        barGapWidthPct: gap, showValue: true, dataLabelFormatCode: fmt, dataLabelPosition: "outEnd",
        dataLabelFontSize: 10, dataLabelFontFace: this.F, dataLabelColor: this.C.texto,
        valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
        catAxisLineColor: this.C.linha, catAxisLabelFontSize: 10.5, catAxisLabelFontFace: this.F, catAxisLabelColor: this.C.texto,
        catAxisOrientation: horizontal ? "maxMin" : "minMax",
      };
      if (o.chartColors.length === 1) o.chartColors = [o.chartColors[0], o.chartColors[0]];
      if (maximo !== null) o.valAxisMaxVal = maximo;
      if (minimo !== null) o.valAxisMinVal = minimo;
      if (rotulosEmBaixo) o.catAxisLabelPos = "low";
      s.addChart(this.CT.bar, [{ name: "Série", labels: rotulos, values: valores }], o);
    }

    grafico_donut(s, x, y, w, h, rotulos, valores, cores) {
      s.addChart(this.CT.doughnut, [{ name: "Série", labels: rotulos, values: valores }], {
        x, y, w, h, holeSize: 62, chartColors: cores, dataBorder: { pt: 1, color: BRANCO },
        showLegend: false, showTitle: false, showValue: false, showPercent: false, showLabel: false,
      });
    }

    grafico_linha(s, x, y, w, h, rotulos, valores, cor, fmt = '0"%"') {
      s.addChart(this.CT.line, [{ name: "Rentabilidade acumulada", labels: rotulos, values: valores }], {
        x, y, w, h, showLegend: false, showTitle: false, chartColors: [cor], lineSize: 2, lineDataSymbol: "none",
        valGridLine: { color: this.C.claro, size: 1 }, catGridLine: { style: "none" }, valAxisLabelFormatCode: fmt,
        valAxisLineShow: false, catAxisLabelPos: "low", catAxisLineColor: this.C.linha,
        catAxisLabelFontSize: 8.5, valAxisLabelFontSize: 9, catAxisLabelFontFace: this.F, valAxisLabelFontFace: this.F,
      });
    }

    grafico_colunas_series(s, x, y, w, h, rotulos, series, cores, fmt = "0.0") {
      s.addChart(this.CT.bar, series.map(([nome, vals]) => ({ name: nome, labels: rotulos, values: vals })), {
        x, y, w, h, barDir: "col", showTitle: false, showLegend: true, legendPos: "b", legendFontSize: 9.5, legendFontFace: this.F,
        barGapWidthPct: 60, showValue: true, dataLabelFormatCode: fmt, dataLabelPosition: "outEnd", dataLabelFontSize: 8.5,
        chartColors: cores, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
        catAxisLineColor: this.C.linha, catAxisLabelFontSize: 9.5, catAxisLabelFontFace: this.F,
      });
    }
  }

  // =====================================================================
  // Relatório
  // =====================================================================
  class Relatorio {
    constructor(P, dados, marca, externos, codigo, escolhas) {
      this.d = dados;
      this.x = { ...(dados.externos || {}), ...(externos || {}) };
      this.codigo = codigo || CODIGO_VAZIO;
      this.k = new Deck(P, marca);
      this.C = this.k.C;
      this.total = num(dados.resumo.valor_total.valor) || 0;
      this.pos = dados.posicoes.filter((p) => p.instrumento !== "Liquidez");
      this.classes = Object.fromEntries(dados.composicao.por_classe.map((l) => [l.rotulo, num(l.peso)]));
      this.dataRef = dados.meta.data_referencia.valor || "";
      this.sec = { ...R.seccoesSugeridas(dados, this.x), ...(escolhas || {}) };
      // Sem obrigações diretas não há secção C3, mesmo que tenha sido escolhida.
      if (!this.pos.some((p) => p.instrumento === "Obrigação")) this.sec.C3 = false;
      // Simulação (carteira criada na página a partir de um perfil): sem histórico, sem extrato do banco.
      const sim = dados.derivados.simulacao || {};
      this.sim = Boolean(sim.ativa);
      this.perfilSim = sim.perfil || null;
      if (this.sim) {
        for (const c of ["O1", "O3", "C5"]) this.sec[c] = false;
        this.k.etiqueta = "Simulação ilustrativa";
      }
    }

    // ---------- utilitários ----------
    data_pt() { return dataPt(this.dataRef) || "data por confirmar"; }
    fonte(extra = "") {
      const origem = this.sim ? "simulação na página" : "extrato de posição";
      return (extra + " " + `Fonte: ${origem} a ${this.data_pt()}; modelo de diagnóstico v${this.d.meta.versao_modelo.valor}.`).trim();
    }
    cl(nome) { return this.classes[nome] || 0; }
    // Ativos do relatório de performance que não estão no extrato de posições (ex.: seguros Unit Linked):
    // ficam fora dos cálculos do modelo e o relatório di-lo.
    fora() { return (this.x.fora_da_analise && this.x.fora_da_analise.linhas) || []; }
    fora_txt() {
      const f = this.fora();
      if (!f.length) return "";
      return ` Fora desta análise: ${juntar(f.map((l) => `${l.nome} (${l.grupo}${l.valor !== null && l.valor !== undefined ? ", " + eur(l.valor) : ""})`))}, `
        + (f.length > 1 ? "que estão" : "que está") + " no relatório de performance do banco mas não no extrato de posições.";
    }
    ranking_minimo() { return this.d.concentracao.ranking_minimo.valor === true; }
    composicao_conhecida() { return R.composicaoConhecida(this.d); }
    cl_txt(nome, d = 0) { return this.composicao_conhecida() ? pct(this.cl(nome), d) : "n.d."; }

    maior_pos() {
      const conc = this.d.concentracao.maior_posicao;
      const nome = conc.nome.valor;
      if (!nome) return null;
      const linha = this.pos.find((p) => p.nome === nome) || {};
      return { ...linha, nome, peso_campo: conc.peso };
    }
    peso_maior(d = 0) { return mostrar(this.maior_pos().peso_campo, (v) => pct(v, d)); }
    fundos() { return Object.fromEntries(this.d.fundos.map((f) => [f.isin, f])); }
    frase_composicao() { return R.fraseComposicao(this.d); }
    perfil_carteira() { return R.perfilCarteira(this.d); }
    exposicao_cambial() { return R.exposicaoCambial(this.d); }

    /* Moeda a que a posição está exposta: moeda-base de um fundo ou ETF sem cobertura, senão a da posição. */
    moeda_exposicao(p) {
      const fi = this.fundos()[p.isin] || {};
      if (fi.moeda_base && fi.moeda_base !== "EUR" && String(fi.cobertura_cambial ?? "").toLowerCase().startsWith("não")) return fi.moeda_base;
      return p.moeda;
    }

    /* Peso da exposição a uma moeda por origem: títulos diretos, fundos e ETF, liquidez. */
    origem_cambial(moeda) {
      const partes = { titulos: 0, fundos: 0, liquidez: 0 };
      for (const p of this.d.posicoes) {
        if (num(p.valor) === null || !this.total) continue;
        const m = this.moeda_exposicao(p);
        if (!m || moedaCliente(m) !== moeda) continue;
        const tipo = ["Fundo", "ETF"].includes(p.instrumento) ? "fundos" : p.instrumento === "Liquidez" ? "liquidez" : "titulos";
        partes[tipo] += p.valor / this.total;
      }
      return partes;
    }

    frase_cambial() {
      const [m, v] = this.maiorFx();
      // A moeda-base é uma aproximação: um fundo global em USD tem por dentro outras moedas.
      const desc = { titulos: `em títulos cotados em ${m}`, fundos: `em fundos e ETF com moeda-base ${m}`, liquidez: `em contas de liquidez em ${m}` };
      const origens = Object.entries(this.origem_cambial(m)).filter(([, peso]) => peso > 0.0005).map(([k, peso]) => [peso, desc[k]]);
      const base = `${pct(v, 0)} da carteira exposta ao ${m} sem cobertura cambial`;
      if (origens.length === 1) return `${base}, ${origens[0][1]}.`;
      return `${base}: ` + juntar(origens.map(([peso, d]) => `${pct(peso, 0)} ${d}`)) + ".";
    }

    maior_emitente_txt() {
      const e = this.d.concentracao.maior_emitente, nome = e.nome.valor, mp = this.maior_pos();
      if (!nome || !num(e.peso.valor) || (mp && mesmoNome(nome, mp.nome))) return null;
      const credito = this.pos.some((p) => p.instrumento === "Obrigação" && mesmoNome(p.emitente || "", nome));
      return [`Maior emitente direto: ${mostrar(e.peso, (v) => pct(v, 0))}`,
        `${nome} é a maior exposição ${credito ? "de crédito" : "direta"} a um só emitente.`];
    }
    maiorFx() { return maxPor(Object.entries(this.exposicao_cambial()), (kv) => kv[1]); }
    temFx() { return Object.keys(this.exposicao_cambial()).length > 0; }
    // Exposição cambial sem cobertura que justifica destaque no sumário e nos temas (≥ 10% da carteira).
    fxRelevante() { return soma(Object.values(this.exposicao_cambial())) >= FX_RELEVANTE; }
    temas_sugeridos() {
      const t = this.x.temas_reuniao;
      return t && t.length ? t : R.temasSugeridos(this.d, this.sec);
    }

    // =================================================================
    // Diapositivos
    // =================================================================
    capa() {
      const k = this.k, s = k.novo();
      k.n += 1;
      const img = k.img("capa");
      if (img) k.picture(s, img, 0, 0, 5.0, 7.5, true);
      else k.rect(s, 0, 0, 5.0, 7.5, this.C.primaria);
      if (k.m.canto_marca) {
        s.addShape(k.ST.rtTriangle, { x: 0, y: 0, w: 1.25, h: 1.1, rotate: 180, flipH: true, fill: { color: this.C.primaria } });
        if (k.img("logo_claro")) k.picture(s, k.img("logo_claro"), 0.17, 0.2, 0.48, 0.165);
      }
      k.rect(s, 5.82, 2.08, 7.48, 0.9, this.C.primaria, true, 0.12);
      if (k.img("icone_capa")) k.picture(s, k.img("icone_capa"), 6.0, 2.18, 0.7, 0.7);
      k.text(s, 6.8, 2.08, 6.3, 0.9, this.sim ? "SIMULAÇÃO DE CARTEIRA" : "ANÁLISE DE CARTEIRA", { size: 28, color: BRANCO, align: "center", anchor: "middle" });
      const rotulo = this.sim ? "SIMULAÇÃO ILUSTRATIVA" + (this.perfilSim ? ` · PERFIL ${this.perfilSim.toUpperCase()}` : "") : "REUNIÃO DE ACOMPANHAMENTO";
      k.label_box(s, 5.82, 3.07, 7.48, 0.41, rotulo, this.C.claro, this.C.primaria, 13);
      const hoje = new Date();
      k.text(s, 7.8, 3.6, 3.4, 0.32, `${MESES[hoje.getMonth()]} ${hoje.getFullYear()}`, { size: 12, align: "center" });
      k.text(s, 6.2, 4.45, 6.6, 0.45, this.codigo, { size: 20, bold: true, align: "center" });
      if (k.img("logo_cor")) k.picture(s, k.img("logo_cor"), 9.12, 6.79, 0.52, 0.33);
      k.falar(s, "Capa. Nunca usar o nome do cliente: só o código de cliente.");
    }

    indice(itens) {
      const k = this.k, s = k.novo();
      k.n += 1;
      const img = k.img("indice");
      if (img) k.picture(s, img, 0, 0, 5.88, 7.5, true);
      else k.rect(s, 0, 0, 5.88, 7.5, this.C.claro);
      k.rect(s, 5.88, 0.72, 0.26, 1.03, this.C.primaria);
      k.text(s, 6.55, 0.78, 5, 0.9, "ÍNDICE", { size: 40, color: this.C.primaria, anchor: "middle" });
      itens.forEach((t, i) => k.text(s, 6.74, 2.0 + i * 0.52, 5.6, 0.4, `${i + 1}.   ${t}`, { size: 17, anchor: "middle" }));
      k.canto_marca(s);
    }

    sumario() {
      const k = this.k, d = this.d;
      const conc = d.concentracao, mp = this.maior_pos();
      const perfil = this.perfil_carteira();
      const destaque = [];
      if (this.sec.C4) destaque.push("concentrada nas maiores posições");
      if (this.fxRelevante()) destaque.push("com exposição cambial sem cobertura");
      const baseMsg = this.composicao_conhecida() ? (this.sim ? `Carteira simulada ${perfil}` : `Carteira ${perfil}`) : "Carteira com composição por classe por confirmar";
      const s = k.base("Sumário Executivo", baseMsg + (destaque.length ? ", mas " + destaque.join(" e ") : ""));
      const pontos = this.composicao_conhecida()
        ? [[perfil[0].toUpperCase() + perfil.slice(1), capitalizar(this.frase_composicao()) + "."]]
        : [["Composição por confirmar", "Há posições sem classe atribuída no modelo."]];
      if (mp) pontos.push(["Concentração", `As 3 maiores posições valem ${mostrar(conc.top3.peso, (v) => pct(v, 0))}. `
        + `A maior é ${curto(mp.nome)}, com ${this.peso_maior()}.`]);
      if (this.fxRelevante()) {
        const [m, v] = this.maiorFx();
        pontos.push([Object.keys(this.exposicao_cambial()).length === 1 ? `${m} sem cobertura` : "Moeda sem cobertura", this.frase_cambial()]);
      }
      if (this.sec.C3) {
        const anos = d.derivados.prazo_residual_anos.map((p) => p.anos);
        pontos.push(["Obrigações diretas", `${anos.length} emissões, com prazos residuais entre ${nf(Math.min(...anos), 1)} e ${nf(Math.max(...anos), 1)} anos.`]);
      } else if (this.sec.C2) {
        pontos.push(["Obrigações via fundos", `${pct(d.derivados.obrig_monetario_via_fundos, 0)} da carteira em fundos e ETF de obrigações e monetário.`]);
      }
      if (conc.ranking_minimo.valor) pontos.push(["Dados por completar", `${eur(conc.valor_sem_isin.valor)} em posições sem ISIN: a concentração é um mínimo.`]);
      pontos.slice(0, 4).forEach(([t, c], i) => k.ponto(s, i + 1, 0.6, 1.8 + i * 1.12, 7.4, t, c, { bh: 0.62, fs: 12.5 }));
      const pl = d.resumo.pl_estimado, custo = d.derivados.custo_estimado;
      k.kpi(s, 8.55, 1.75, 2.1, 1.35, mil(this.total), this.sim ? "Montante simulado" : "Património total");
      if (this.sim) k.kpi(s, 10.8, 1.75, 2.1, 1.35, this.perfilSim || "—", "Perfil (indicativo)");
      else if (num(pl.valor) !== null && custo)
        k.kpi(s, 10.8, 1.75, 2.1, 1.35, spct(pl.valor / custo), `Ganhos latentes estimados (${mil(pl.valor)})`,
          pl.valor >= 0 ? this.C.positivo : this.C.negativo);
      else k.kpi(s, 10.8, 1.75, 2.1, 1.35, "Por confirmar", "Ganhos latentes estimados");
      k.kpi(s, 8.55, 3.3, 2.1, 1.35, mostrar(conc.top3.peso, (v) => pct(v, 0)), "Peso das 3 maiores posições", this.C.destaque);
      if (this.fxRelevante()) k.kpi(s, 10.8, 3.3, 2.1, 1.35, pct(soma(Object.values(this.exposicao_cambial())), 0), "Exposição cambial sem cobertura", this.C.destaque);
      else k.kpi(s, 10.8, 3.3, 2.1, 1.35, this.cl_txt("Obrigações"), "Em obrigações", this.C.destaque);
      k.rect(s, 8.55, 4.85, 4.35, 1.25, this.C.tint, true);
      const fora = this.fora();
      if (this.sim) {
        k.text(s, 8.75, 4.95, 4.0, 1.1, [[["Simulação ilustrativa", { bold: true, color: this.C.primaria }]],
          "Carteira-modelo" + (this.perfilSim ? ` do perfil ${this.perfilSim}` : "")
          + ", ajustável na reunião. Não é uma carteira existente nem uma recomendação personalizada."], { size: 11 });
      } else if (fora.length) {
        // Âmbito: ativos do relatório do banco que não estão no extrato de posições ficam fora da análise.
        const tot = (this.x.fora_da_analise || {}).total_pdf, v = soma(fora.map((f) => f.valor || 0));
        k.text(s, 8.75, 4.95, 4.0, 1.1, [[["Âmbito desta análise", { bold: true, color: this.C.primaria }]],
          `${mil(this.total)} em títulos e liquidez. Fica de fora ${juntar(fora.map((f) => f.nome))} (${mil(v)}`
          + `${tot ? `, ${pct(v / tot, 0)} do património no relatório do banco` : ""}), sem composição documentada.`], { size: 11 });
      } else {
        k.text(s, 8.75, 4.97, 4.0, 1.05, [[["Para decidir na reunião", { bold: true, color: this.C.primaria }]],
          "Se o perfil, o horizonte e as necessidades de liquidez do cliente pedem ajustes à carteira atual."], { size: 12 });
      }
      k.nota(s, this.fonte(this.sim ? "Simulação: valores = montante indicado × percentagem de cada produto; sem histórico nem custo médio."
        : "Ganhos latentes: estimativa face ao custo médio, sem rendimentos, custos ou fiscalidade."));
      k.falar(s, "Conclusões logo no início. Os pontos resumem as secções de análise.");
    }

    mercado() {
      const k = this.k, m = this.x.enquadramento_mercado;
      if (!m) {
        const s = k.base("Enquadramento de Mercado", "[Mensagem principal da visão de mercado — a preencher]");
        for (let i = 0; i < 4; i++) {
          const x = 0.6 + i * 3.05;
          k.rect(s, x, 1.75, 2.85, 2.0, this.C.claro, true);
          k.ponto(s, i + 1, x + 0.15, 1.95, 2.6, "[Tema]", "[Texto a preencher]", { hh: 0.6, bh: 1.05 });
        }
        k.nota(s, "Visão de mercado por preencher antes da reunião.");
        return;
      }
      const s = k.base("Enquadramento de Mercado", m.titulo);
      (m.pontos || []).slice(0, 4).forEach(([t, c], i) => {
        const x = 0.6 + i * 3.05;
        k.rect(s, x, 1.75, 2.85, 2.0, this.C.claro, true);
        k.ponto(s, i + 1, x + 0.15, 1.95, 2.6, t, c, { hh: 0.6, bh: 1.05, fs: 12.5 });
      });
      (m.destaques || []).slice(0, 2).forEach(([t, c], i) => {
        const x = 0.6 + i * 6.1;
        k.rect(s, x, 4.0, 5.9, 1.3, this.C.primaria, true);
        k.text(s, x + 0.25, 4.12, 5.4, 1.08, [[[t, { bold: true, size: 15 }]], [[c, { size: 12.5 }]]], { color: BRANCO, anchor: "middle" });
      });
      if (m.conclusao) k.text(s, 0.6, 5.6, 11.3, 0.5, m.conclusao, { size: 13, italic: true, color: this.C.primaria });
      const autor = (k.m.textos || {}).autor_mercado || "Visão de mercado";
      k.nota(s, `${autor}, ${m.data || "data por indicar"}. Texto comum às reuniões: atualizar antes de cada utilização.`);
    }

    visao_geral() {
      const k = this.k, d = this.d, mp = this.maior_pos();
      const msg = (this.sim ? `Carteira simulada de ${mil(this.total)} em ${this.pos.length} produtos` : `Carteira de ${mil(this.total)} em ${this.pos.length} títulos e liquidez`)
        + (mp ? `, com ${curto(mp.nome)} como maior posição (${this.peso_maior()})` : "");
      const s = k.base("Análise de Carteira | Visão Geral", msg);
      const linhas = [], cores = {};
      // Contas de liquidez com saldo zero confirmado não entram na tabela nem na contagem.
      const mostrarPos = d.posicoes.filter((p) => !(p.instrumento === "Liquidez" && num(p.valor) === 0));
      const omitidas = d.posicoes.length - mostrarPos.length;
      mostrarPos.slice(0, 12).forEach((p, i) => {
        const v = num(p.variacao_pct);
        linhas.push([curto(p.nome), p.classe || "—", p.instrumento || "—",
          num(p.valor) !== null ? nf(p.valor) : "Por confirmar",
          num(p.peso) !== null ? pct(p.peso) : "—",
          v !== null ? spct(v, 2) : "–"]);
        if (v !== null) cores[`${i},5`] = v >= 0 ? this.C.positivo : this.C.negativo;
      });
      linhas.push(["Total", "", "", nf(this.total), "100%", ""]);
      cores[`bold,${linhas.length - 1}`] = true;
      const rh = Math.min(0.42, 5.0 / (linhas.length + 1));
      if (this.sim) // sem custo médio: sem coluna de variação
        k.tabela(s, 0.6, 1.7, 8.9, ["Produto", "Classe", "Instrumento", "Valor (€)", "Peso"], linhas.map((l) => l.slice(0, 5)),
          [4.3, 1.2, 1.15, 1.25, 1.0], { alinhar: ["l", "l", "l", "r", "r"], cores, rh });
      else
        k.tabela(s, 0.6, 1.7, 8.9, ["Posição", "Classe", "Instrumento", "Valor (€)", "Peso", "Var.*"], linhas,
          [3.25, 1.2, 1.15, 1.25, 1.0, 1.05], { alinhar: ["l", "l", "l", "r", "r", "r"], cores, rh });
      k.kpi(s, 9.85, 1.7, 2.9, 1.05, mil(this.total), this.sim ? "Montante simulado" : "Património total");
      k.kpi(s, 9.85, 2.9, 2.9, 1.05, `${this.pos.length} + ${mostrarPos.length - this.pos.length}`, "Títulos + contas de liquidez");
      k.kpi(s, 9.85, 4.1, 2.9, 1.05, this.cl_txt("Ações"), "Exposição a ações (sem misto)");
      k.kpi(s, 9.85, 5.3, 2.9, 1.05, mostrar(d.resumo.liquidez_peso, (v) => pct(v, 0)), "Liquidez em conta");
      let extra = mostrarPos.length > 12 ? " Tabela limitada às 12 primeiras posições." : "";
      if (omitidas) extra += " Contas de liquidez com saldo zero não são mostradas.";
      extra += this.fora_txt();
      k.nota(s, this.fonte((this.sim ? "Simulação: valores = montante indicado × percentagem." : "* Variação face ao custo médio, em EUR, conforme o extrato.") + extra));
    }

    exposicao() {
      const k = this.k, d = this.d;
      const s = k.base("Análise de Carteira | Exposição", this.composicao_conhecida()
        ? `Carteira ${this.perfil_carteira()}: ${this.frase_composicao()}`
        : "Composição por classe por confirmar: há posições sem classe atribuída no modelo");
      const cls = Object.entries(this.classes).filter(([, v]) => v && v > 0.0005);
      const paleta = [this.C.primaria, this.C.destaque, this.C.aux2, this.C.aux1, this.C.cinza, this.C.linha];
      k.subtitulo(s, 0.6, 1.65, 4, "Classe de ativos  (% da carteira)");
      if (cls.length) {
        k.grafico_donut(s, 0.5, 2.0, 3.7, 3.7, cls.map((c) => c[0]), cls.map((c) => pyRound(c[1] * 100, 1)), paleta.slice(0, cls.length));
        k.text(s, 1.35, 3.4, 2.0, 0.85, [[[mil(this.total), { bold: true, size: 18, color: this.C.primaria }]],
          [["património", { size: 11, color: this.C.cinza }]]], { align: "center", anchor: "middle" });
        cls.slice(0, 6).forEach(([r, v], i) => {
          const x = 0.6 + (i % 2) * 1.95, y = 5.85 + Math.floor(i / 2) * 0.32;
          k.rect(s, x, y + 0.08, 0.16, 0.16, paleta[i]);
          k.text(s, x + 0.24, y, 1.7, 0.3, `${r} ${pct(v)}`, { size: 11, anchor: "middle" });
        });
      } else {
        k.text(s, 0.6, 2.2, 3.6, 1, "Composição por classe indisponível enquanto houver pendências críticas.", { size: 12, color: this.C.cinza });
      }
      const reg = d.composicao.por_regiao.filter((l) => num(l.peso)).map((l) => [l.rotulo !== "Outros" ? l.rotulo : (num(d.resumo.liquidez_peso.valor) ? "Liquidez e outros" : "Outros"), num(l.peso)]);
      k.subtitulo(s, 4.65, 1.65, 4, "Região de investimento  (% da carteira)");
      if (reg.length) k.grafico_barras(s, 4.55, 2.0, 4.1, 3.3, reg.map((r) => r[0]), reg.map((r) => pyRound(r[1] * 100, 1)),
        this.C.primaria, { maximo: Math.max(...reg.map((r) => r[1])) * 100 * 1.3 });
      k.rect(s, 9.0, 1.75, 3.85, 1.85, this.C.claro, true);
      const moedas = [...new Set(d.composicao.por_moeda_cotacao.filter((l) => num(l.peso)).map((l) => moedaCliente(l.rotulo)))];
      const txt = this.temFx()
        ? `Cotação em ${juntar(moedas)}. ${this.frase_cambial()}`
        : `Cotação em ${juntar(moedas) || "EUR"} e sem exposição cambial não coberta identificada nos fundos documentados.`;
      k.text(s, 9.2, 1.88, 3.5, 1.6, [[["Moeda: o que a cotação não mostra", { bold: true, size: 13.5, color: this.C.primaria }]], [[txt, { size: 12 }]]]);
      k.rect(s, 9.0, 3.8, 3.85, 1.85, this.C.primaria, true);
      const perfil = this.x.perfil_mifid || (this.sim && this.perfilSim ? `${this.perfilSim} (indicativo)` : null);
      k.text(s, 9.2, 3.93, 3.5, 1.6, [[[`Perfil da carteira: ${this.perfil_carteira()}`, { bold: true, size: 13.5 }]],
        [[(this.sim ? "Descrição da carteira simulada. A adequação" : "Descrição da carteira atual. A adequação") + " depende do perfil MiFID do cliente: ", { size: 12.5 }],
          [perfil || "[a preencher pelo gestor]", { size: 12.5, italic: !perfil, bold: Boolean(perfil) }]]], { color: BRANCO });
      k.nota(s, this.fonte("Classes em look-through quando há composição documentada. Exposição cambial a partir da moeda-base e cobertura dos fundos e ETF documentados."));
    }

    concentracao() {
      const k = this.k, d = this.d, conc = d.concentracao, mp = this.maior_pos(), f = this.fundos();
      const veic = mp && ["ETF", "Fundo"].includes(mp.instrumento);
      const msg = `Três posições valem ${mostrar(conc.top3.peso, (v) => pct(v, 0))} da carteira`
        + (veic ? `; a maior é ${mp.instrumento === "ETF" ? "um ETF" : "um fundo"}, diversificado por natureza` : "");
      const s = k.base("Análise de Carteira | Concentração", msg);
      const ordem = ordenarDesc(this.pos.filter((p) => num(p.peso) !== null && p.isin), (p) => p.peso).slice(0, 10);
      k.subtitulo(s, 0.6, 1.65, 6.5, "Peso de cada posição  (% da carteira, sem liquidez em conta)");
      if (ordem.length) k.grafico_barras(s, 0.5, 1.95, 6.6, 4.6, ordem.map((p) => curto(p.nome)), ordem.map((p) => pyRound(p.peso * 100, 1)),
        ordem.map((_, i) => (i < 3 ? this.C.primaria : this.C.aux2)), { maximo: ordem[0].peso * 100 * 1.25, gap: 45 });
      k.kpi(s, 7.45, 1.75, 1.7, 1.15, mostrar(conc.maior_posicao.peso, (v) => pct(v, 0)), "Maior posição", this.C.destaque);
      k.kpi(s, 9.3, 1.75, 1.7, 1.15, mostrar(conc.top3.peso, (v) => pct(v, 0)), "Top 3", this.C.destaque);
      k.kpi(s, 11.15, 1.75, 1.7, 1.15, mostrar(conc.top5.peso, (v) => pct(v, 0)), "Top 5");
      const pts = [];
      if (mp) {
        if (veic) {
          const cat = (f[mp.isin] || {}).categoria || "carteira diversificada";
          const catTxt = cat.slice(0, 2) !== cat.slice(0, 2).toUpperCase() ? cat[0].toLowerCase() + cat.slice(1) : cat;
          pts.push(["Concentração de veículo, não de empresa", `${curto(mp.nome)} investe em ${catTxt}: o risco está na estratégia e na região, não num só emitente.`]);
        } else {
          pts.push(["Concentração num emitente", `${curto(mp.nome)} pesa ${this.peso_maior()}: risco específico relevante.`]);
        }
      }
      const g = conc.principal_gestora;
      if (g.nome.valor) pts.push([`Uma gestora com ${mostrar(g.peso, (v) => pct(v, 0))}`, `${g.nome.valor} é a gestora com mais peso nos fundos e ETF. Os ativos de fundos UCITS estão segregados dos da gestora.`]);
      if (this.maior_emitente_txt()) pts.push(this.maior_emitente_txt());
      pts.slice(0, 3).forEach(([t, c], i) => k.ponto(s, i + 1, 7.45, 3.2 + i * 1.1, 5.4, t, c, { bh: 0.72 }));
      const extra = this.ranking_minimo() ? " Valores mínimos («≥»): há posições sem ISIN fora do ranking." : "";
      k.nota(s, this.fonte("Ranking por ISIN, sem liquidez em conta, com pesos sobre a carteira total." + extra));
    }

    acionista() {
      const k = this.k;
      let acc = this.pos.filter((p) => p.classe === "Ações" && num(p.valor));
      if (!acc.length) return;
      const totalAcc = soma(acc.map((p) => p.valor));
      acc = ordenarDesc(acc, (p) => p.valor);
      const top = acc[0], f = this.fundos();
      const s = k.base("Análise de Carteira | Componente Acionista",
        `Bloco acionista de ${mil(totalAcc)}, com ${curto(top.nome)} a representar ${pct(top.valor / totalAcc, 0)}`);
      k.subtitulo(s, 0.6, 1.65, 5.6, "Componente acionista por posição  (% do bloco" + (acc.length > 6 ? `, 6 maiores de ${acc.length})` : ")"));
      const seis = acc.slice(0, 6);
      k.grafico_barras(s, 0.5, 1.95, 5.9, 2.0, seis.map((p) => `${curto(p.nome)} · ${p.regiao || "—"}`),
        seis.map((p) => pyRound(p.valor / totalAcc * 100, 1)), this.C.primaria, { maximo: 100, gap: 40 });
      const regioes = {};
      for (const p of acc) regioes[p.regiao || "—"] = (regioes[p.regiao || "—"] || 0) + p.valor;
      const vr = seis.filter((p) => num(p.variacao_pct) !== null).map((p) => [curto(p.nome), p.variacao_pct]);
      if (this.sim) { // sem custo médio: distribuição por região no lugar da valorização
        k.subtitulo(s, 0.6, 4.05, 5.6, "Bloco acionista por região  (%)");
        const reg = ordenarDesc(Object.entries(regioes), (kv) => kv[1]);
        k.grafico_barras(s, 0.5, 4.35, 5.9, 2.0, reg.map(([r]) => r), reg.map(([, v]) => pyRound(v / totalAcc * 100, 1)),
          this.C.destaque, { maximo: 100, gap: 40 });
      } else k.subtitulo(s, 0.6, 4.05, 5.6, "Valorização face ao custo médio  (%)");
      if (vr.length && !this.sim) k.grafico_barras(s, 0.5, 4.35, 5.9, 2.0, vr.map((v) => v[0]), vr.map((v) => pyRound(v[1] * 100, 1)),
        vr.map((v) => (v[1] >= 0 ? this.C.positivo : this.C.negativo)), {
          fmt: '+0.0"%";−0.0"%"', maximo: Math.max(...vr.map((v) => Math.abs(v[1]))) * 100 * 1.35,
          minimo: Math.min(0, Math.min(...vr.map((v) => v[1])) * 135), rotulosEmBaixo: true, gap: 40,
        });
      const regTxt = ordenarDesc(Object.entries(regioes), (kv) => kv[1]).map(([r, v]) => `${r} ${pct(v / totalAcc, 0)}`).join(", ");
      const pts = [["Distribuição geográfica", `${regTxt}. Sem exposição dedicada às regiões ausentes desta lista.`]];
      // Ações diretas cotadas em moeda estrangeira e fundos ou ETF com moeda-base estrangeira sem cobertura.
      const naoCob = acc.filter((p) => ![null, undefined, "EUR"].includes(this.moeda_exposicao(p)));
      if (naoCob.length) pts.push(["Moeda sem cobertura", `${pct(soma(naoCob.map((p) => p.peso)), 0)} da carteira em ações expostas a moeda estrangeira sem cobertura: a valorização do euro reduz o retorno.`]);
      const ganhos = acc.filter((p) => num(p.variacao_eur) && p.variacao_eur > 0);
      if (ganhos.length) pts.push(["Ganhos latentes a considerar", `+${mil(soma(ganhos.map((p) => p.variacao_eur)))} em ações. Um rebalanceamento deve ponderar o impacto fiscal.`]);
      if (this.cl("Misto") > 0) pts.push(["Fundo misto à parte", `O fundo misto (${pct(this.cl("Misto"))}) também tem ações, sem decomposição disponível.`]);
      pts.slice(0, 4).forEach(([t, c], i) => k.ponto(s, i + 1, 6.95, 1.8 + i * 1.25, 5.9, t, c, { bh: 0.85 }));
      k.nota(s, this.fonte("Ações em sentido económico, sem fundos mistos." + (this.sim ? "" : " Variação face ao custo médio, em EUR.")));
    }

    // YTM e duration médias ponderadas pelo valor, só com os fundos que têm o dado da ficha (nunca 0 por falta).
    metricas_fundos(bf, f) {
      const media = (campo) => {
        const com = bf.map((p) => [p.valor, num((f[p.isin] || {})[campo])]).filter(([, x]) => x !== null);
        return com.length ? [soma(com.map(([v, x]) => v * x)) / soma(com.map(([v]) => v)), com.length] : [null, 0];
      };
      const [ytm, nY] = media("ytm_media"), [dur, nD] = media("duration");
      if (ytm === null && dur === null)
        return ["YTM e duration médias dos fundos por confirmar nas fichas.", "YTM e duration dos fundos só quando documentadas."];
      const partes = [...(ytm !== null ? [`YTM média ponderada de ${pct(ytm, 2)}`] : []), ...(dur !== null ? [`duration de ${nf(dur, 1)} anos`] : [])];
      const m = bf.length;
      let txt;
      if ((nY === m && (nD === 0 || nD === m)) || (nD === m && nY === 0)) txt = partes.join(" e ") + ".";
      else if (ytm === null || dur === null || nY === nD) txt = partes.join(" e ") + `, em ${Math.max(nY, nD)} de ${m} fundos com ficha (os restantes por confirmar).`;
      else txt = `${partes[0]} (${nY} de ${m} fundos) e ${partes[1]} (${nD} de ${m}); os restantes por confirmar.`;
      const datas = bf.filter((p) => num((f[p.isin] || {}).ytm_media) !== null || num((f[p.isin] || {}).duration) !== null)
        .map((p) => (f[p.isin] || {}).data_fonte).filter(Boolean).sort();
      const nota = "YTM e duration das fichas das gestoras"
        + (datas.length ? ` (ficha mais antiga de ${datas[0].split("-").reverse().join("/")})` : "")
        + ", ponderadas pelo valor: indicativas, mudam todos os meses.";
      return [txt[0].toUpperCase() + txt.slice(1), nota];
    }

    metricas_c2(bf, f) {
      // Médias dos fundos de obrigações sem os monetários; o monetário aparece à parte.
      const tipo = (p) => tipoRisco(p.classe, ((f[p.isin] || {}).categoria || "").toLowerCase());
      const ob = bf.filter((p) => tipo(p) !== "Monetário"), mon = bf.filter((p) => tipo(p) === "Monetário");
      if (!ob.length || !mon.length) return this.metricas_fundos(bf, f);
      let [txt, nota] = this.metricas_fundos(ob, f);
      txt = "Fundos de obrigações: " + (txt.startsWith("YTM") ? txt : txt[0].toLowerCase() + txt.slice(1));
      const com = mon.map((p) => [p.valor, num((f[p.isin] || {}).ytm_media)]).filter(([, x]) => x !== null);
      const peso = soma(mon.map((p) => p.valor)) / this.total;
      txt += ` Monetário à parte (${pct(peso, 0)} da carteira`
        + (com.length ? `, YTM de ${pct(soma(com.map(([v, x]) => v * x)) / soma(com.map(([v]) => v)), 2)}).` : ").");
      return [txt, nota.replace(", ponderadas pelo valor", ", ponderadas pelo valor e sem os fundos monetários")];
    }

    obrig_fundos() {
      const k = this.k, d = this.d, f = this.fundos();
      let bf = this.pos.filter((p) => ["Fundo", "ETF"].includes(p.instrumento) && ["Obrigações", "Liquidez", "Monetário"].includes(p.classe));
      if (!bf.length) return;
      bf = ordenarDesc(bf, (p) => p.valor);
      const totalBf = soma(bf.map((p) => p.valor));
      const liq = num(d.resumo.liquidez.valor) || 0;
      const s = k.base("Análise de Carteira | Obrigações e Liquidez",
        `${pct((totalBf + liq) / this.total, 0)} da carteira em obrigações via fundos e liquidez: o núcleo defensivo`);
      k.subtitulo(s, 0.6, 1.65, 6, "Núcleo defensivo  (% da carteira)");
      const rot = bf.map((p) => curto(p.nome)).concat(["Liquidez em conta"]);
      const val = bf.map((p) => pyRound(p.peso * 100, 1)).concat([pyRound(liq / this.total * 100, 1)]);
      k.grafico_barras(s, 0.5, 1.95, 6.0, 2.3, rot, val, bf.map(() => this.C.primaria).concat([this.C.aux2]),
        { maximo: Math.max(...val) * 1.3, gap: 40 });
      const linhas = [], cores = {};
      bf.slice(0, 6).forEach((p, i) => {
        const fi = f[p.isin] || {};
        const ytm = num(fi.ytm_media), dur = num(fi.duration);
        const mc = fi.moeda_base || fi.cobertura_cambial ? `${fi.moeda_base || "Por confirmar"} · ${fi.cobertura_cambial || "por confirmar"}` : "Por confirmar";
        linhas.push([curto(p.nome), fi.gestora || "Por confirmar", mc, nf(p.valor), pct(p.peso),
          ytm !== null ? pct(ytm, 2) : "Por confirmar", dur !== null ? nf(dur, dur < 0.1 ? 2 : 1) : "Por confirmar"]);
        for (const j of [1, 2, 5, 6]) if (linhas[linhas.length - 1][j] === "Por confirmar") cores[`${i},${j}`] = this.C.cinza;
      });
      k.tabela(s, 0.6, 4.45, 12.2, ["Fundo / ETF", "Gestora", "Moeda-base · cobertura", "Valor (€)", "Peso", "YTM média", "Duration"],
        linhas, [3.3, 2.5, 2.0, 1.2, 0.8, 1.2, 1.2], { alinhar: ["l", "l", "l", "r", "r", "r", "r"], fs: 10, rh: 0.3, cores });
      const tipos = {};
      for (const p of bf) {
        const cat = ((f[p.isin] || {}).categoria || "").toLowerCase();
        const t = tipoRisco(p.classe, cat);
        tipos[t] = (tipos[t] || 0) + p.valor;
      }
      const tiposTxt = ordenarDesc(Object.entries(tipos), (kv) => kv[1]).map(([t, v]) => `${t} ${pct(v / totalBf, 0)}`).join(", ");
      k.ponto(s, 1, 6.95, 1.8, 5.9, "Tipo de risco de crédito", `${tiposTxt} dos fundos de obrigações e monetário.`, { bh: 0.8 });
      const hy = tipos["High yield"] || 0;
      const [textoM, notaM] = this.metricas_c2(bf, f);
      k.ponto(s, 2, 6.95, 2.85, 5.9, "Risco e prazo",
        (hy ? `High yield com ${pct(hy / this.total, 0)} da carteira: maior rendimento e maior risco de crédito. ` : "")
        + textoM, { bh: 1.05 });
      k.nota(s, this.fonte("Categorias, moeda-base e cobertura segundo a base de fundos e ETF do modelo. " + notaM));
      k.falar(s, "Secção C2: sugerida quando monetário e obrigações via fundos ≥ 40% (≥ 15% numa simulação).");
    }

    obrig_diretas() {
      const k = this.k, d = this.d;
      const bd = this.pos.filter((p) => p.instrumento === "Obrigação");
      if (!bd.length) return;
      const ob = Object.fromEntries(d.obrigacoes.map((o) => [o.isin, o]));
      const prazos = Object.fromEntries(d.derivados.prazo_residual_anos.map((p) => [p.isin, p.anos]));
      const totOb = this.cl("Obrigações") * this.total;
      const totBd = soma(bd.map((p) => p.valor));
      const msg = totOb
        ? `Obrigações valem ${pct(this.cl("Obrigações"), 0)}: ${pct(totBd / totOb, 0)} do bloco em ${bd.length} emissões diretas`
        : `${bd.length} emissões diretas, no valor de ${mil(totBd)}; peso do bloco obrigacionista por confirmar`;
      const s = k.base("Análise de Carteira | Componente Obrigacionista", msg);
      const f = this.fundos();
      const partes = [["Obrigações diretas", totBd]].concat(this.pos.filter((p) => p.classe === "Obrigações" && p.instrumento !== "Obrigação")
        .map((p) => [(f[p.isin] || {}).categoria || curto(p.nome), p.valor]));
      if (totOb) {
        k.subtitulo(s, 0.6, 1.65, 5.5, `Bloco obrigacionista: ${mil(totOb)}  (% do bloco)`);
        k.grafico_barras(s, 0.5, 1.95, 5.4, 2.0, partes.map((p) => curto(p[0])), partes.map((p) => pyRound(p[1] / totOb * 100, 1)),
          this.C.primaria, { maximo: Math.max(...partes.map((p) => p[1])) / totOb * 130, gap: 40 });
      }
      const linhas = [];
      bd.slice(0, 6).forEach((p) => {
        const o = ob[p.isin] || {};
        const ytm = num(o.ytm), dur = num(o.duration_modificada), mat = o.maturidade;
        linhas.push([curto(p.nome), nf(p.valor), pct(p.peso),
          num(o.cupao) !== null ? pct(o.cupao, 2) + " " + (o.frequencia || "").toLowerCase() : "Por confirmar",
          mat ? dataPt(mat) : "Por confirmar",
          p.isin in prazos ? nf(prazos[p.isin], 1) + " anos" : "—",
          ytm !== null ? pct(ytm, 2) : "Por confirmar", dur !== null ? nf(dur, 2) : "Por confirmar"]);
      });
      k.tabela(s, 0.6, 4.3, 11.2, ["Obrigação direta", "Valor (€)", "Peso", "Cupão", "Maturidade", "Prazo", "YTM*", "Duration*"], linhas,
        [2.75, 1.15, 0.95, 1.75, 1.3, 1.1, 1.05, 1.15], { alinhar: ["l", "r", "r", "c", "c", "c", "c", "c"] });
      const isinsBd = new Set(bd.map((p) => p.isin));
      const pend = Object.values(ob).filter((o) => isinsBd.has(o.isin) && !["VALIDADO", ""].includes((o.estado || "").toUpperCase()));
      const anos = Object.values(prazos).sort((a, b) => a - b);
      k.ponto(s, 1, 6.35, 1.8, 6.5, "Prazos residuais", `Entre ${nf(anos[0], 1)} e ${nf(anos[anos.length - 1], 1)} anos: `
        + (anos[anos.length - 1] < 4 ? "pouca sensibilidade a taxas, mas pouco tempo a fixar as yields atuais." : "sensibilidade relevante a variações de taxas."), { bh: 0.8 });
      const porEmitente = {};
      for (const p of bd) if (p.emitente && num(p.peso) !== null) porEmitente[p.emitente] = (porEmitente[p.emitente] || 0) + p.peso;
      if (Object.keys(porEmitente).length) {
        const [em, pe] = maxPor(Object.entries(porEmitente), (kv) => kv[1]);
        k.ponto(s, 2, 6.35, 2.95, 6.5, "Crédito", `Maior emitente de obrigações: ${em}, com ${pct(pe, 0)} da carteira.`, { bh: 0.6 });
      } else {
        k.ponto(s, 2, 6.35, 2.95, 6.5, "Crédito", "Emitentes das obrigações por confirmar.", { bh: 0.6 });
      }
      if (pend.length || linhas.some((r) => r[6] === "Por confirmar")) {
        k.label_box(s, 0.6, 5.65, 2.6, 0.3, "YTM e duration indicativos", this.C.destaque, BRANCO, 10);
        k.text(s, 3.35, 5.6, 8.4, 0.45, "Valores das fontes registadas, ainda por confirmar no modelo. A agenda de cupões fica disponível após confirmar o nominal detido.", { size: 11, anchor: "middle" });
      }
      k.nota(s, this.fonte("* YTM e duration modificada das fontes registadas na base de obrigações, com data. Prazo residual à data de referência."));
      k.falar(s, "Pendências internas das obrigações: ver lista de pendências do modelo (não mostrar ao cliente).");
    }

    produtos() {
      const k = this.k, prods = this.x.produtos || [];
      const porIsin = Object.fromEntries(this.pos.filter((p) => p.isin).map((p) => [p.isin, p]));
      const dados = prods.map((pr) => {
        const pos = (pr.isins || []).filter((i) => i in porIsin).map((i) => porIsin[i]);
        return [pr, pos, soma(pos.map((p) => p.valor))];
      });
      if (!dados.length) return;
      const [pr0, pos0, at0] = dados[0];
      const inv0 = pr0.investido;
      const var0 = inv0 ? at0 / inv0 - 1 : null;
      const s = k.base("Análise de Carteira | " + (pr0.titulo || "Produto Agrupado"),
        `${pr0.nome}: ${inv0 ? mil(inv0) : "montante por confirmar"} investidos valem hoje ${mil(at0)}` + (var0 !== null ? ` (${spct(var0)})` : ""));
      k.subtitulo(s, 0.6, 1.65, 5.5, "Investido vs. valor atual  (€)");
      k.grafico_colunas_series(s, 0.5, 1.95, 5.6, 3.9, dados.map((p) => curto(p[0].nome)),
        [["Investido", dados.map((p) => p[0].investido || 0)], ["Valor atual", dados.map((p) => p[2])]],
        [this.C.aux2, this.C.primaria], "#,##0");
      const linhas = pos0.map((p) => [curto(p.nome), nf(p.valor), at0 ? pct(p.valor / at0) : "—", pct(p.peso)]);
      k.tabela(s, 6.6, 1.75, 6.2, ["Fundo no produto", "Valor (€)", "% do produto", "% da carteira"], linhas,
        [3.0, 1.1, 1.05, 1.05], { alinhar: ["l", "r", "r", "r"], fs: 10.5, rh: 0.36 });
      k.ponto(s, 1, 6.6, 4.4, 6.2, "Base de cálculo", "Montante investido vs. valor atual. Não inclui rendimentos distribuídos nem custos; não é a performance MWR.", { bh: 0.7 });
      k.nota(s, this.fonte(`Montante investido: ${pr0.fonte_investido || "listagem de operações"}.`));
      k.falar(s, "Secção C5: aparece quando há produtos agrupados nos dados externos.");
    }

    stress() {
      const k = this.k, d = this.d, st = d.stress;
      const grupos = st.grupos.filter((g) => num(g.valor));
      const s = k.base("Análise de Carteira | Cenário de Stress",
        `Num ano como ${st.ano_cenario.valor || "o cenário de referência"}, a carteira perderia cerca de `
        + `${mostrar(st.total_peso, (v) => pct(-v, 0))} (${mostrar(st.total, mil)})`);
      k.subtitulo(s, 0.6, 1.65, 5, "Impacto estimado por grupo  (€)");
      if (grupos.length) {
        const imp = grupos.map((g) => pyRound(num(g.impacto) || 0));
        const mn = Math.min(...imp);
        k.grafico_barras(s, 0.5, 1.95, 6.4, 4.4, grupos.map((g) => g.rotulo), imp, this.C.destaque,
          { fmt: "#,##0", maximo: 0, minimo: mn < 0 ? mn * 1.3 : -1, rotulosEmBaixo: true, gap: 45 });
      }
      k.kpi(s, 7.3, 1.75, 2.6, 1.15, mostrar(st.total, mil), "Impacto estimado", this.C.destaque);
      k.kpi(s, 10.1, 1.75, 2.75, 1.15, mostrar(st.total_peso, (v) => pct(v)), "Do valor da carteira", this.C.destaque);
      const choques = grupos.map((g) => [g.rotulo, num(g.choque)]);
      k.ponto(s, 1, 7.3, 3.15, 5.5, `Cenário: pior ano civil recente (${st.ano_cenario.valor || "—"})`,
        "Choques editáveis: " + choques.filter(([, c]) => c).map(([r, c]) => `${r} ${pct(c, 1)}`).join(", ") + ".", { bh: 0.8 });
      if (this.sec.C3) k.ponto(s, 2, 7.3, 4.3, 5.5, "Obrigações de prazo curto: impacto provavelmente sobrestimado",
        "O choque vem de um índice com duration superior à das obrigações diretas.", { bh: 0.75 });
      const liq = num(d.resumo.liquidez_peso.valor) || 0;
      k.ponto(s, this.sec.C3 ? 3 : 2, 7.3, this.sec.C3 ? 5.6 : 4.3, 5.5, "Liquidez como amortecedor",
        `${pct(liq, 0)} em liquidez sem impacto neste cenário, com câmbios constantes.`, { bh: 0.55 });
      k.nota(s, this.fonte("Cenário hipotético, não é uma previsão. Câmbios constantes. Choques editáveis."));
    }

    performance() {
      const k = this.k, P = this.x.performance;
      // As medidas disponíveis dependem do período escolhido ao tirar o PDF; as que faltam não aparecem.
      const tem = (v) => v !== null && v !== undefined;
      const outras = P.outras || [];
      let msg;
      if (tem(P.ytd) && tem(P.anualizado)) msg = `A carteira rende ${spct(P.ytd / 100)} no ano e ${spct(P.anualizado / 100)} ao ano desde ${P.inicio}`;
      else {
        const partes = [];
        if (tem(P.ytd)) partes.push(`${spct(P.ytd / 100)} no ano`);
        if (tem(P.ultimo_ano)) partes.push(`${spct(P.ultimo_ano / 100)} no último ano`);
        if (!partes.length && outras.length) partes.push(`${spct(outras[0].valor / 100)} (${outras[0].rotulo.toLowerCase()})`);
        msg = partes.length ? `A carteira rende ${juntar(partes)}` : "Rentabilidade do relatório de performance do banco";
      }
      const s = k.base("Performance da Carteira", msg);
      if (P.ilustrativo) k.label_box(s, 9.6, 0.4, 3.2, 0.3, "ILUSTRATIVO · DADOS FICTÍCIOS", this.C.destaque, BRANCO, 10);
      const kpis = [[P.ytd, "No ano (YTD)"], [P.ultimo_ano, "Último ano"], [P.acumulado, `Acumulado desde ${P.inicio}`], [P.anualizado, "Anualizado"],
        ...outras.map((o) => [o.valor, o.rotulo])].filter(([v]) => tem(v)).slice(0, 4);
      const G = P.graficos || {};
      const fora = this.fora();
      const nota = (G.evolucao || G.acumulada
        ? `Rentabilidades e gráficos do ${P.fonte}, pelo método ${P.metodo || "MWR"}. Não misturar com a variação face ao custo médio.`
        : `Rentabilidades pelo método ${P.metodo || "MWR"}, do extrato de rentabilidade (${P.fonte || "PDF"}). Não misturar com a variação face ao custo médio.`)
        + (fora.length ? ` As rentabilidades são da conta no relatório do banco, incluindo ${juntar(fora.map((f) => f.nome))}.` : "");
      const classes = (x, y, w, h) => {
        if (!P.classes || !Object.keys(P.classes).length) return;
        k.subtitulo(s, x + 0.1, y - 0.3, w, "Por classe de ativos  (%)");
        const cl = Object.keys(P.classes), n = P.classes[cl[0]].length;
        const nomes = P.classes_colunas && P.classes_colunas.length === n ? P.classes_colunas : ["No ano", "Último ano", "Anualizado"].slice(0, n);
        k.grafico_colunas_series(s, x, y, w, h, cl, nomes.map((nome, j) => [nome, cl.map((c) => P.classes[c][j])]),
          [this.C.primaria, this.C.aux1, this.C.aux2, this.C.destaque].slice(0, n));
      };
      const imagem = (sl, im, x, y, wmax, hmax) => {
        let w = wmax, h = (w * im.h) / im.w;
        if (h > hmax) { h = hmax; w = (h * im.w) / im.h; }
        k.picture(sl, im, x, y, w, h);
      };
      if (G.evolucao || G.acumulada) {
        // Gráficos do relatório do banco (lidos do PDF), em tamanho legível: indicadores em linha,
        // rentabilidade acumulada e classes neste diapositivo; evolução histórica no seguinte.
        const n = kpis.length, wk = (12.2 - 0.25 * (n - 1)) / Math.max(1, n);
        kpis.forEach(([v, r], i) => k.kpi(s, 0.6 + i * (wk + 0.25), 1.6, wk, 1.05, spct(v / 100), r));
        if (G.acumulada) {
          k.subtitulo(s, 0.7, 2.9, 7.2, "Rentabilidade acumulada no período" + (P.periodo_grafico ? ` (${P.periodo_grafico})` : ""));
          imagem(s, G.acumulada, 0.6, 3.2, 7.4, 3.3);
          classes(8.3, 3.2, 4.5, 3.3);
        } else classes(0.6, 3.2, 12.2, 3.3);
        k.nota(s, nota);
        if (G.evolucao) {
          const s2 = k.base("Performance da Carteira | Evolução", "Evolução do valor da carteira e da rentabilidade, segundo o relatório do banco");
          k.subtitulo(s2, 0.7, 1.65, 8, "Evolução histórica da carteira");
          imagem(s2, G.evolucao, 0.6, 1.95, 12.2, 4.6);
          k.nota(s2, nota);
        }
        return;
      }
      kpis.forEach(([v, r], i) => k.kpi(s, 0.6, 1.75 + i * 1.25, 2.0, 1.1, spct(v / 100), r));
      if (P.serie && P.serie.length) {
        k.subtitulo(s, 2.95, 1.65, 5, "Rentabilidade acumulada no ano  (%)");
        const rot = P.serie.map(([a]) => { const [, m, dd] = a.split("-").map(Number); return `${dd} ${MES[m - 1]}`; });
        k.grafico_linha(s, 2.85, 1.95, 5.4, 4.6, rot, P.serie.map(([, v]) => v), this.C.primaria);
      }
      classes(8.5, 1.95, 4.4, 4.0);
      k.nota(s, nota);
    }

    composicao_ativos() {
      // Tabela «Composição da carteira por ativo» do relatório de performance do banco, até Juros/Dividendos.
      const k = this.k, A = this.x.composicao_ativos;
      const total = A.linhas.find((l) => l.tipo === "total") || {};
      const v = (x) => (x === null || x === undefined ? null : x);
      const comMoeda = A.linhas.some((l) => v(l.vi_moeda) !== null);
      const comJc = A.linhas.some((l) => v(l.juros_corridos) !== null);
      // Somatório (A)+(B)+(C) do banco (pedido do responsável, 2026-12-11); juros corridos só se tiverem valores.
      const campos = [...(comMoeda ? ["vi_moeda"] : []), "vi_eur", "va_eur", "valia_cambial", "valia_preco", "juros_dividendos",
        ...(comJc ? ["juros_corridos"] : []), "somatorio"];
      const rotulos = { vi_moeda: "Valor inicial (moeda)", vi_eur: "Valor inicial", va_eur: "Valor atual", valia_cambial: "Valia cambial",
        valia_preco: "Valia de preço", juros_dividendos: "Juros e dividendos", juros_corridos: "Juros corridos", somatorio: "Somatório (A+B+C)" };
      const cw = campos.length <= 6 ? 1.35 : campos.length === 7 ? 1.15 : 1.05;
      const wNome = 12.2 - 0.75 - cw * campos.length, lim = wNome >= 4 ? 52 : wNome >= 3.3 ? 45 : 38;
      const cortar = (n) => (n.length <= lim ? n : n.slice(0, lim - 1) + "…");
      let msg = "Valores por ativo do relatório de performance do banco";
      if (v(total.valia_cambial) !== null && v(total.valia_preco) !== null) {
        msg = `Valias potenciais de ${eur(total.valia_cambial + total.valia_preco)}: ${eur(total.valia_preco)} de preço e ${eur(total.valia_cambial)} de câmbio`;
        if (v(total.juros_dividendos)) msg += `; ${eur(total.juros_dividendos)} em juros e dividendos recebidos`;
      }
      // Páginas de até 14 linhas; um grupo não fica sozinho no fim de uma página.
      const MAX = 14, partes = [];
      let atual = [];
      for (const l of A.linhas) {
        if (atual.length === MAX) {
          const ultimo = atual[atual.length - 1];
          if (ultimo.tipo === "grupo") { atual.pop(); partes.push(atual); atual = [ultimo]; } else { partes.push(atual); atual = []; }
        }
        atual.push(l);
      }
      if (atual.length) partes.push(atual);
      // O Total nunca fica sozinho num diapositivo: junta-se ao anterior (15 linhas).
      if (partes.length > 1 && partes[partes.length - 1].length === 1) partes[partes.length - 2].push(partes.pop()[0]);
      partes.forEach((parte, n) => {
        const s = k.base(n ? "Composição por Ativo (cont.)" : "Composição por Ativo", msg);
        const linhas = [], cores = {};
        parte.forEach((l, i) => {
          const marca = l.tipo === "ativo" && this.fora().some((f) => f.nome === l.nome) ? " †" : "";
          linhas.push([l.tipo === "total" ? "Total" : cortar(l.nome) + marca, l.moeda ? moedaCliente(l.moeda) : "",
            ...campos.map((c) => (v(l[c]) === null ? "—" : nf(l[c], 2)))]);
          if (l.tipo !== "ativo") cores[`bold,${i}`] = true;
          ["valia_cambial", "valia_preco", "somatorio"].forEach((c) => {
            if (v(l[c])) cores[`${i},${2 + campos.indexOf(c)}`] = l[c] > 0 ? this.C.positivo : this.C.negativo;
          });
        });
        const rh = Math.min(0.4, 5.0 / (parte.length + 2));
        k.tabela(s, 0.6, 1.7, 12.2, ["Ativo", "Moeda", ...campos.map((c) => rotulos[c])], linhas,
          [wNome, 0.75, ...campos.map(() => cw)], { alinhar: ["l", "l", ...campos.map(() => "r")], cores, fs: 10, rh });
        k.nota(s, `Valores em euros, do ${A.fonte}. Valia potencial (A) = valor atual − valor inicial (câmbio da liquidação de cada lote): `
          + "não está realizada. Somatório = (A) + juros e dividendos recebidos (B) + juros corridos (C), como no extrato. Não misturar com a rentabilidade MWR."
          + (parte.some((l) => l.tipo === "ativo" && this.fora().some((f) => f.nome === l.nome)) ? " † Não está no extrato de posições: fora da análise do modelo." : ""));
      });
    }

    temas() {
      const k = this.k;
      let temas = this.temas_sugeridos();
      const fora = this.fora();
      if (fora.length && !temas.some(([, t]) => t.includes(fora[0].nome))) {
        const tot = (this.x.fora_da_analise || {}).total_pdf, v = soma(fora.map((f) => f.valor || 0));
        temas = [["!", `Analisar ${juntar(fora.map((f) => f.nome))}${tot ? ` (${pct(v / tot, 0)} do património no relatório do banco)` : ""}: `
          + "fora desta análise, composição a confirmar com a ficha do produto"], ...temas];
      }
      const s = k.base("Temas para a Reunião", "Diagnóstico, mercado e perfil do cliente orientam os temas a discutir");
      const diag = [capitalizar(this.frase_composicao())];
      if (this.maior_pos()) diag.push(`Maior posição: ${this.peso_maior()} da carteira`);
      if (this.fxRelevante()) diag.push(`${pct(soma(Object.values(this.exposicao_cambial())), 0)} com exposição cambial sem cobertura`);
      const m = this.x.enquadramento_mercado || {};
      let merc = (m.destaques || []).map(([t]) => t).concat((m.pontos || []).map(([t]) => t).slice(0, 2));
      if (!merc.length) merc = ["[Pontos da visão de mercado]"];
      let perfil = this.x.perfil_mifid;
      if (this.sim && !perfil && this.perfilSim) perfil = `${this.perfilSim} (indicativo)`;
      const cli = [perfil ? `Perfil MiFID: ${perfil}` : "Perfil MiFID: [a preencher]", "Horizonte temporal: [a preencher]",
        "Necessidades de liquidez: [a preencher]", "Preferências e convicções: [a preencher]"];
      [["Diagnóstico da carteira", diag], ["Enquadramento de mercado", merc.slice(0, 4)], ["Perfil do cliente", cli]].forEach(([tit, itens], i) => {
        const x = 0.6 + i * 4.15;
        k.label_box(s, x, 1.7, 3.95, 0.42, tit, i === 2 ? this.C.destaque : this.C.primaria, BRANCO, 13);
        k.rect(s, x, 2.2, 3.95, 1.45, this.C.claro, true, 0.06);
        k.text(s, x + 0.15, 2.3, 3.65, 1.3, itens.map((t) => [["•  " + t, { italic: t.includes("[a preencher]"), color: t.includes("[") ? this.C.cinza : this.C.texto }]]),
          { size: 12, espaco: 3 });
      });
      k.text(s, 0.6, 3.95, 4, 0.32, "Temas a discutir", { size: 13.5, bold: true, color: this.C.primaria });
      k.label_box(s, 9.85, 3.95, 3.0, 0.3, "Sugestões da ferramenta · editáveis", this.C.aux1, BRANCO, 10);
      temas.slice(0, 4).forEach(([sim, txt], i) => {
        const y = 4.45 + i * 0.56;
        k.circle(s, 0.6, y, 0.38, sim, this.C.primaria, 13);
        k.text(s, 1.15, y - 0.02, 10.6, 0.42, txt, { size: 13, anchor: "middle" });
      });
      k.nota(s, "A magnitude de cada ajuste é calibrada com o cliente, em função do perfil MiFID, dos objetivos e das necessidades de liquidez. Não constitui recomendação de investimento.");
      k.falar(s, "Temas sugeridos a partir do diagnóstico. O gestor edita, apaga ou acrescenta.");
    }

    proximos() {
      const k = this.k;
      const passos = this.x.proximos_passos && this.x.proximos_passos.length ? this.x.proximos_passos : this.sim ? [
        ["Confirmar objetivos e perfil", "Horizonte temporal, necessidades de liquidez, tolerância a perdas e perfil MiFID."],
        ["Ajustar a carteira simulada", "Pesos por classe e produtos, em linha com o perfil e as preferências do cliente."],
        ["Formalizar a proposta", "Documentação de adequação, seleção final de produtos e calendário de execução."]] : [
        ["Confirmar objetivos e perfil", "Horizonte temporal, necessidades de liquidez, tolerância a perdas e perfil MiFID."],
        ["Decidir a alocação-alvo", "Peso-alvo de liquidez, obrigações e ações, em linha com o perfil definido."],
        ["Escolher a implementação", "Seleção de fundos, ETF e/ou obrigações, cobertura cambial e calendário de execução."]];
      const s = k.base("Próximos Passos", this.sim ? "Três passos para passar da simulação a uma proposta à medida do cliente"
        : "Três decisões para transformar o diagnóstico numa carteira à medida do cliente");
      passos.slice(0, 3).forEach(([t, c], i) => {
        const y = 1.85 + i * 1.5;
        k.rect(s, 0.6, y, 11.6, 1.2, this.C.claro, true);
        k.circle(s, 0.9, y + 0.3, 0.6, String(i + 1), this.C.primaria, 20);
        k.text(s, 1.8, y + 0.12, 10.1, 0.96, [[[t, { bold: true, size: 16, color: this.C.primaria }]], [[c, { size: 13 }]]], { anchor: "middle" });
      });
    }

    notas() {
      const k = this.k;
      const s = k.base("Notas Metodológicas e Fontes", "Cada indicador tem uma base e uma fonte identificadas");
      [
        ...(this.sim ? [
          ["Simulação ilustrativa", "Carteira-modelo ajustável: valores = montante indicado × percentagem. Sem histórico, custo médio nem performance."],
          ["Perfil", "Indicativo, do questionário do cliente. Não limita a escolha de produtos nem afirma adequação."],
        ] : [
          ["Variação das posições", "Face ao custo médio, em EUR, conforme o extrato de posição."],
          ["Performance", "Valores do extrato de rentabilidade (método MWR). Nunca misturados com a variação face ao custo."],
          ["Produtos agrupados", "Montante investido vs. valor atual, sem rendimentos distribuídos."],
        ]),
        ["Classes de ativos", "Classe económica, com look-through dos fundos e ETF quando a composição está documentada."],
        ["Concentração", "Ranking por ISIN, sem liquidez em conta. Posições sem ISIN ficam fora e os valores passam a mínimos («≥»)."],
        ["Obrigações", "Cupão e maturidade contratuais. YTM e duration das fontes registadas, com data; indicativos até confirmação."],
        ["Stress", "Cenário hipotético baseado no pior ano civil recente dos índices de referência, com câmbios constantes."],
        ["Dados em falta", "Informação em falta aparece como «Por confirmar» ou «n.d.», nunca como zero."],
      ].forEach(([t, c], i) => {
        const y = 1.7 + i * 0.6;
        k.text(s, 0.6, y, 2.6, 0.5, t, { size: 12.5, bold: true, color: this.C.primaria, anchor: "middle" });
        k.text(s, 3.3, y, 8.9, 0.5, c, { size: 12, anchor: "middle" });
      });
      k.nota(s, `Dados a ${this.data_pt()}. Modelo de diagnóstico v${this.d.meta.versao_modelo.valor}; contrato de dados v${this.d.meta.contrato_versao}.`);
    }

    disclaimer() {
      const k = this.k, s = k.novo();
      k.n += 1;
      const txt = k.m.textos || {};
      k.text(s, 0.9, 0.9, 6, 0.4, "DISCLAIMER", { size: 16, bold: true, color: this.C.primaria });
      k.text(s, 0.9, 1.4, 10.4, 4.2, txt.disclaimer || [], { size: 11.5, color: this.C.cinza, align: "justify", espaco: 5 });
      if (txt.assinatura) k.text(s, 0.9, 5.75, 8, 0.3, txt.assinatura, { size: 12, bold: true, color: this.C.cinza });
      k.rect(s, 0, 7.42, k.W, 0.08, this.C.primaria);
      k.canto_marca(s);
    }

    fecho() {
      const k = this.k, img = k.img("fecho");
      if (!img) return;
      const s = k.novo();
      k.n += 1;
      k.picture(s, img, 0, 0, k.W, k.H);
    }

    construir() {
      const itens = ["Sumário Executivo", "Enquadramento de Mercado", "Análise de Carteira"];
      if (this.sec.O1) itens.push("Performance da Carteira");
      else if (this.sec.O3) itens.push("Composição por Ativo");
      itens.push("Temas para a Reunião", "Próximos Passos");
      this.capa();
      this.indice(itens);
      this.sumario();
      this.mercado();
      this.visao_geral();
      this.exposicao();
      for (const [cod, fn] of [["C4", "concentracao"], ["C1", "acionista"], ["C2", "obrig_fundos"], ["C3", "obrig_diretas"], ["C5", "produtos"], ["O2", "stress"]])
        if (this.sec[cod]) this[fn]();
      if (this.sec.O1) this.performance();
      if (this.sec.O3) this.composicao_ativos();
      this.temas();
      this.proximos();
      this.notas();
      this.disclaimer();
      this.fecho();
      const p = this.k.prs;
      p.title = `${this.codigo} · ${this.sim ? "Simulação de Carteira" : "Análise de Carteira"}`;
      p.author = this.k.m.autor || "";
      p.subject = "Reunião de acompanhamento";
      p.company = "";
      return p;
    }
  }

  function construir(P, dados, marca, externos, codigo, escolhas) {
    return new Relatorio(P, dados, marca, externos, codigo, escolhas).construir();
  }

  /* Bytes do .pptx, sem as entradas de pasta que a biblioteca acrescenta ao ZIP
     (essas entradas podem impedir a abertura através do OneDrive ou do SharePoint). */
  async function ficheiro(pres, JSZip) {
    const orig = await JSZip.loadAsync(await pres.write({ outputType: "arraybuffer" }));
    // Copia só os ficheiros. (remove() numa pasta apagaria também o que está dentro dela.)
    const zip = new JSZip();
    for (const f of Object.values(orig.files)) {
      if (!f.dir) zip.file(f.name, await f.async("uint8array"), { createFolders: false });
    }
    return zip.generateAsync({
      type: "uint8array", compression: "DEFLATE", compressionOptions: { level: 6 },
      mimeType: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    });
  }

  const api = { construir, ficheiro, pyRound };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.GeradorPPTX = api;
})(typeof window !== "undefined" ? window : globalThis);
