/*
 * Leitura do relatório de performance (PDF do banco) na página, com o pdf.js e sem internet.
 * Formato descrito em DOCS/FORMATO_PDF_PERFORMANCE.md.
 *
 * lerPerformance(bytes, pdfjsLib) -> { performance, composicao, avisos, erros }
 *   performance: { ytd, ultimo_ano, anualizado, acumulado (em %), inicio, fim, data_posicao,
 *                  metodo, classes: {classe: [ytd, último ano, anualizado]}, graficos: {evolucao, acumulada} }
 *   Os gráficos são as imagens do próprio PDF ({data: "data:image/png;base64,…", w, h}).
 *   composicao: { data_posicao, linhas: [{tipo: grupo|ativo|total, nome, moeda, vi_moeda, vi_eur, va_eur,
 *                 valia_cambial, valia_preco, juros_dividendos}] } — tabela «Composição da carteira por ativo»,
 *                 até à coluna Juros/Dividendos; células em branco ficam null (não zero). null se não for lida.
 *   O nome e o número de conta da capa NUNCA são lidos.
 */
(function (raiz) {
  "use strict";

  const TITULO_CLASSE = "RENTABILIDADE DA CARTEIRA POR CLASSE DE ATIVO E PERÍODO (%)";
  const TITULO_ATIVO = "RENTABILIDADE DA CARTEIRA POR ATIVO E PERÍODO (%)";
  const TITULO_EVOLUCAO = "EVOLUÇÃO HISTÓRICA DA CARTEIRA";
  const TITULO_ACUMULADA = "RENTABILIDADE ACUMULADA NO PERÍODO";
  const TITULO_COMPOSICAO = "COMPOSIÇÃO DA CARTEIRA POR ATIVO";
  // Colunas numéricas da composição, pela ordem dos títulos na linha de cabeçalho.
  const COLS_COMPOSICAO = [
    ["vi_moeda", /^Valor Inicial/], ["vi_eur", /^Valor Inicial/], ["va_eur", /^Valor Atual/], ["valia_cambial", /^Cambiais/],
    ["valia_preco", /^Preço/], ["juros_dividendos", /^\(B\)/], ["juros_corridos", /^\(C\)/], ["somatorio", /^Somatório/],
    ["rentabilidade", /^Rentabilidade/],
  ];
  const CAMPOS_COMPOSICAO = ["vi_moeda", "vi_eur", "va_eur", "valia_cambial", "valia_preco", "juros_dividendos"];
  const CLASSES = ["Liquidez", "Obrigações", "Ações", "Outros"];
  const NUMERO = /^-?\d{1,3}(?:[   ]\d{3})*,\d{2}%?$/;
  const DATA = /(\d{2})-(\d{2})-(\d{4})/;

  const numero = (t) => Number(t.replace(/[   %]/g, "").replace(",", "."));
  const isoDe = (t) => { const m = DATA.exec(t || ""); return m ? `${m[3]}-${m[2]}-${m[1]}` : null; };
  const ptDe = (iso) => (iso ? iso.split("-").reverse().join("/") : null);

  /* Texto de uma página em linhas, cada uma com os seus pedaços e posições. */
  async function linhas(page) {
    const tc = await page.getTextContent();
    const itens = tc.items.filter((i) => i.str && i.str.trim()).map((i) => ({
      t: i.str.trim(), x: i.transform[4], y: i.transform[5], w: i.width,
    }));
    itens.sort((a, b) => b.y - a.y || a.x - b.x);
    const out = [];
    for (const it of itens) {
      const l = out.find((o) => Math.abs(o.y - it.y) < 2.5);
      if (l) l.itens.push(it); else out.push({ y: it.y, itens: [it] });
    }
    for (const l of out) {
      l.itens.sort((a, b) => a.x - b.x);
      // Junta pedaços de um mesmo número separados pelo espaço dos milhares («1» «234,56»).
      const juntos = [];
      for (const it of l.itens) {
        const ant = juntos[juntos.length - 1];
        if (ant && /^-?\d{1,3}(?:[   ]\d{3})*$/.test(ant.t) && /^\d{3}(?:[   ]\d{3})*,\d{2}%?$/.test(it.t) && it.x - (ant.x + ant.w) < 6) {
          ant.t += " " + it.t; ant.w = it.x + it.w - ant.x;
        } else juntos.push({ ...it });
      }
      l.itens = juntos;
      l.texto = juntos.map((i) => i.t).join(" ");
    }
    return out;
  }

  /* Colunas de uma tabela: centro de cada título de coluna, por ordem. */
  function colunas(ls, titulos) {
    const cab = ls.find((l) => titulos.every((t) => l.texto.includes(t)));
    if (!cab) return null;
    const cols = [];
    for (const it of cab.itens) if (titulos.some((t) => it.t.startsWith(t))) cols.push(it.x + it.w / 2);
    return { y: cab.y, cols };
  }

  /* Valores de uma linha, atribuídos à coluna mais próxima (células vazias ficam null). */
  function valores(linha, cols) {
    const v = cols.map(() => null);
    for (const it of linha.itens) {
      if (!NUMERO.test(it.t)) continue;
      const c = it.x + it.w / 2;
      let j = 0;
      cols.forEach((x, i) => { if (Math.abs(x - c) < Math.abs(cols[j] - c)) j = i; });
      v[j] = numero(it.t);
    }
    return v;
  }

  async function imagens(page, pdfjsLib) {
    const ops = await page.getOperatorList();
    const nomes = [];
    ops.fnArray.forEach((fn, i) => { if (fn === pdfjsLib.OPS.paintImageXObject) nomes.push(ops.argsArray[i][0]); });
    const out = [];
    for (const nome of nomes) {
      const objs = nome.startsWith("g_") ? page.commonObjs : page.objs;
      const img = await new Promise((r) => objs.get(nome, r));
      if (!img || !img.width) continue;
      const cv = document.createElement("canvas");
      cv.width = img.width; cv.height = img.height;
      const ctx = cv.getContext("2d");
      if (img.bitmap) ctx.drawImage(img.bitmap, 0, 0);
      else {
        const id = ctx.createImageData(img.width, img.height), n = img.width * img.height, d = img.data;
        for (let i = 0; i < n; i++) {
          const [r, g, b, a] = img.kind === 1 ? [d[i], d[i], d[i], 255] : img.kind === 2 ? [d[3 * i], d[3 * i + 1], d[3 * i + 2], 255]
            : [d[4 * i], d[4 * i + 1], d[4 * i + 2], d[4 * i + 3]];
          id.data.set([r, g, b, a], 4 * i);
        }
        ctx.putImageData(id, 0, 0);
      }
      out.push({ data: cv.toDataURL("image/png"), w: img.width, h: img.height });
    }
    return out.sort((a, b) => b.w * b.h - a.w * a.h);
  }

  /* Tabela «Composição da carteira por ativo» (pode continuar em várias páginas com o mesmo título). */
  function lerComposicao(paginas, avisos) {
    const pags = paginas.filter((p) => p.ls.some((l) => l.texto.startsWith(TITULO_COMPOSICAO)));
    if (!pags.length) { avisos.push("Não encontrei a tabela de composição da carteira por ativo."); return null; }
    const titulo = pags[0].ls.find((l) => l.texto.startsWith(TITULO_COMPOSICAO)).texto;
    const linhasOut = [];
    let total = null;
    for (const p of pags) {
      const cab = p.ls.find((l) => l.texto.includes("Moeda") && l.texto.includes("Cambiais"));
      if (!cab) continue;
      const moedaIt = cab.itens.find((i) => i.t === "Moeda");
      const cols = [];
      let k = 0;
      for (const it of cab.itens) {
        if (k < COLS_COMPOSICAO.length && COLS_COMPOSICAO[k][1].test(it.t)) { cols.push([COLS_COMPOSICAO[k][0], it.x + it.w / 2]); k++; }
      }
      if (!moedaIt || cols.length !== COLS_COMPOSICAO.length) { avisos.push("Cabeçalho da composição por ativo diferente do esperado."); return null; }
      const xMoeda = moedaIt.x + moedaIt.w / 2;
      let ant = null;
      for (const l of p.ls) {
        if (l.y >= cab.y - 4) continue; // linhas do cabeçalho e acima
        const nums = l.itens.filter((i) => NUMERO.test(i.t));
        const moeda = l.itens.find((i) => Math.abs(i.x + i.w / 2 - xMoeda) < 25 && /^([A-Z]{3}|GBp)$/.test(i.t));
        const nome = l.itens.filter((i) => i !== moeda && !NUMERO.test(i.t) && i.t !== "--" && i.x + i.w / 2 < xMoeda - 15)
          .map((i) => i.t).join(" ");
        const largo = l.itens.some((i) => i.w > 300);
        if (largo || /^(O Valor Inicial|No Valor inicial|\*|Banco )/.test(l.texto) || /Página \d/.test(l.texto)) break;
        if (!nums.length && !moeda && !l.itens.some((i) => i.t === "--")) {
          // Linha só com texto: continuação do nome da linha anterior (célula com duas linhas) ou grupo sem valores.
          if (ant && ant.y - l.y < 12.5) { ant.linha.nome += " " + nome; continue; }
          if (!nome) continue;
        }
        const linha = { tipo: /^TOTAL$/i.test(nome) ? "total" : moeda ? "ativo" : "grupo", nome, moeda: moeda ? moeda.t : null };
        for (const c of CAMPOS_COMPOSICAO) linha[c] = null;
        for (const it of nums) {
          const c = it.x + it.w / 2;
          let j = 0;
          cols.forEach((col, i) => { if (Math.abs(col[1] - c) < Math.abs(cols[j][1] - c)) j = i; });
          if (CAMPOS_COMPOSICAO.includes(cols[j][0])) linha[cols[j][0]] = numero(it.t);
        }
        if (linha.tipo === "total") { total = linha; break; }
        linhasOut.push(linha);
        ant = { y: l.y, linha };
      }
      if (total) break;
    }
    if (!total) { avisos.push("A tabela de composição por ativo não tem a linha TOTAL: não é usada."); return null; }
    linhasOut.push(total);
    // Coerência: ativos somam o subtotal do grupo, grupos somam o TOTAL (colunas com valores).
    const difere = (rows, ref) => CAMPOS_COMPOSICAO.some((c) => {
      const vs = rows.map((r) => r[c]).filter((v) => v !== null);
      if (ref[c] === null) return vs.length > 0;
      return Math.abs(vs.reduce((a, b) => a + b, 0) - ref[c]) > 0.011 * Math.max(1, vs.length);
    });
    const grupos = linhasOut.filter((r) => r.tipo === "grupo");
    let atual = null, filhos = [];
    const maus = [];
    for (const r of linhasOut) {
      if (r.tipo === "ativo") { if (atual) filhos.push(r); continue; }
      if (atual && filhos.length && difere(filhos, atual)) maus.push(atual.nome);
      atual = r.tipo === "grupo" ? r : null; filhos = [];
    }
    if (maus.length) avisos.push(`Composição por ativo: as linhas não somam o subtotal de ${maus.join(", ")}. Confirme no extrato.`);
    const base = grupos.length ? grupos : linhasOut.filter((r) => r.tipo === "ativo");
    if (difere(base, total)) avisos.push("Composição por ativo: as linhas não somam o TOTAL. Confirme no extrato.");
    return { data_posicao: isoDe(titulo), linhas: linhasOut };
  }

  async function lerPerformance(bytes, pdfjsLib) {
    const erros = [], avisos = [];
    const doc = await pdfjsLib.getDocument({ data: bytes, isEvalSupported: false, disableFontFace: true }).promise;
    const paginas = [];
    for (let n = 1; n <= doc.numPages; n++) {
      const page = await doc.getPage(n);
      paginas.push({ page, ls: await linhas(page) });
    }
    const tem = (p, t) => p.ls.some((l) => l.texto.includes(t));
    if (!paginas.some((p) => tem(p, "RELATÓRIO DE PERFORMANCE")))
      return { performance: null, composicao: null, avisos, erros: ["Este PDF não parece um relatório de performance."] };

    // Capa: só a data de posição e o tipo de rentabilidade (o nome e a conta não são lidos).
    const capa = paginas[0].ls;
    const aSeguir = (rotulo) => { const i = capa.findIndex((l) => l.texto === rotulo); return i >= 0 && capa[i + 1] ? capa[i + 1].texto : null; };
    const data_posicao = isoDe(aSeguir("DATA DE POSIÇÃO"));
    const metodo = aSeguir("TIPO DE RENTABILIDADE") || "MWR";

    // Tabela por ativo: a linha TOTAL traz as quatro medidas.
    const pAtivo = paginas.find((p) => tem(p, TITULO_ATIVO));
    let total = null, periodo = null;
    if (pAtivo) {
      const cab = colunas(pAtivo.ls, ["Desde o início", "Último ano", "Completo*"]);
      const linha = pAtivo.ls.find((l) => cab && l.y < cab.y && /^TOTAL\b/.test(l.texto));
      if (cab && cab.cols.length === 4 && linha) total = valores(linha, cab.cols);
      periodo = pAtivo.ls.map((l) => /desde (\d{2}-\d{2}-\d{4}) a (\d{2}-\d{2}-\d{4})/.exec(l.texto)).find(Boolean);
    }
    if (!total || total.some((v) => v === null)) erros.push("Não encontrei a linha TOTAL completa na tabela de rentabilidade por ativo.");

    // Tabela por classe de ativo.
    const pClasse = paginas.find((p) => tem(p, TITULO_CLASSE));
    const classes = {};
    let totalClasse = null;
    if (pClasse) {
      const cab = colunas(pClasse.ls, ["Desde o início", "Último ano", "Completo*"]);
      for (const l of pClasse.ls) {
        if (!cab || l.y >= cab.y) continue;
        const rot = l.itens[0].t;
        if (CLASSES.includes(rot)) classes[rot] = valores(l, cab.cols).slice(0, 3);
        if (/^Total$/i.test(rot)) totalClasse = valores(l, cab.cols).slice(0, 3);
      }
    } else avisos.push("Não encontrei a tabela de rentabilidade por classe de ativo.");
    const incompletas = Object.entries(classes).filter(([, v]) => v.some((x) => x === null)).map(([k]) => k);
    for (const k of incompletas) delete classes[k];
    if (incompletas.length) avisos.push(`Classes sem os três valores, fora do gráfico: ${incompletas.join(", ")}.`);

    // Coerência entre as duas tabelas do próprio extrato.
    if (total && totalClasse) {
      const dif = (a, b) => a !== null && b !== null && Math.abs(a - b) > 0.005;
      if (dif(totalClasse[0], total[0]) || dif(totalClasse[1], total[1]))
        avisos.push("O total da tabela por classe não coincide com o da tabela por ativo no YTD ou no último ano. Confirme no extrato.");
      // Erro conhecido destes extratos (confirmado em 2026-12-10): no Total da tabela por classe, a coluna
      // «Anualizado» mostra o acumulado. Usa-se a tabela por ativo, sem aviso. Outra diferença é avisada.
      if (dif(totalClasse[2], total[2]) && dif(totalClasse[2], total[3]))
        avisos.push("O anualizado total difere entre a tabela por classe e a tabela por ativo. Usa-se a tabela por ativo. Confirme no extrato.");
    }

    // Gráficos do banco: a maior imagem de cada página.
    const graficos = {};
    for (const [chave, titulo] of [["evolucao", TITULO_EVOLUCAO], ["acumulada", TITULO_ACUMULADA]]) {
      const p = paginas.find((pp) => tem(pp, titulo));
      const im = p ? (await imagens(p.page, pdfjsLib))[0] : null;
      if (im && im.w >= 600) graficos[chave] = im;
      else avisos.push(`Não encontrei o gráfico «${titulo.toLowerCase()}».`);
    }
    await doc.destroy();
    const composicao = lerComposicao(paginas, avisos);

    if (erros.length) return { performance: null, composicao: null, avisos, erros };
    const inicio = periodo ? isoDe(periodo[1]) : null, fim = periodo ? isoDe(periodo[2]) : null;
    if (!inicio) avisos.push("Não encontrei a data de início do período completo.");
    return {
      erros, avisos, composicao,
      performance: {
        ytd: total[0], ultimo_ano: total[1], anualizado: total[2], acumulado: total[3],
        inicio: ptDe(inicio) || "início por confirmar", inicio_iso: inicio, fim_iso: fim, data_posicao,
        metodo, classes, graficos,
        fonte: `relatório de performance do banco, posição a ${ptDe(data_posicao) || "data por confirmar"}`,
      },
    };
  }

  const api = { lerPerformance };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Performance = api;
})(typeof window !== "undefined" ? window : globalThis);
