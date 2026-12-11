/*
 * Dados das factsheets dos fundos (YTM, duration, moeda-base, cobertura, acumulação).
 *
 * A IA que edita o Excel pode não pesquisar na internet. Por isso as factsheets pedem-se à parte,
 * numa conversa com pesquisa (prompt gerado aqui com a lista dos fundos), e a tabela devolvida é
 * colada na página. Este módulo:
 *   - gera esse prompt (promptFichas);
 *   - lê a tabela colada, em Markdown (|) ou separada por tabulações (lerTabela);
 *   - escreve os valores na Base Fundos ETF do modelo, só nas colunas de dados (aplicarNoModelo);
 *   - aplica os mesmos valores ao livro já lido, para o relatório se atualizar logo (aplicarNoLivro).
 *
 * Regras (DOCS/INSTRUCOES_IA_PREENCHER_MODELO.md): nada de memória; YTM, duration e rating só com
 * data da factsheet; valores fora de intervalos plausíveis são rejeitados com aviso; uma célula
 * vazia na tabela nunca apaga o que o modelo já tem.
 */
(function (raiz) {
  "use strict";
  const P = raiz.Posicoes || (typeof require !== "undefined" ? require("./posicoes.js") : null);

  // Colunas da Base Fundos ETF (cabeçalhos da tabela tblBaseFundosETF) escritas por este módulo.
  const COLUNAS = {
    moeda_base: "Moeda-base", cobertura: "Cobertura cambial", distribuicao: "Acumulação/distribuição",
    ytm: "YTM média", duration: "Duration", tipo_duration: "Tipo de duration", rating: "Rating médio",
    data: "Data da fonte", fonte: "Fonte",
  };
  const ORDEM = ["isin", "moeda_base", "cobertura", "distribuicao", "ytm", "duration", "tipo_duration", "rating", "data", "link"];

  const semAcentos = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "");
  const norm = (s) => semAcentos(s).toLowerCase().trim();
  const vazio = (s) => !s || /^(-+|—|–|n\/?a|nd|n\.d\.|nao encontrado|não encontrado|vazio|\s*)$/i.test(String(s).trim());

  function promptFichas(fundos) {
    return "Para cada fundo da lista abaixo, abre a factsheet mensal mais recente no site da gestora (usa a classe do ISIN indicado) "
      + "e devolve só uma tabela, uma linha por ISIN, com estas colunas por esta ordem: ISIN | Moeda-base do fundo | "
      + "Cobertura cambial da classe (Coberta para EUR, Não coberta ou Não aplicável) | Acumulação ou Distribuição | "
      + "YTM média em % (ou yield to worst; escreve «YTM» ou «YTW» ao lado do número) | Duration em anos | Tipo de duration (Efetiva ou Modificada) | "
      + "Rating médio | Data da factsheet (dd/mm/aaaa) | Link da factsheet (endereço completo, começado por https). Nos fundos de ações deixa YTM, duration e rating vazios. "
      + "Se não encontrares a factsheet ou um valor, deixa a célula vazia e escreve «não encontrado» no link: nunca uses valores "
      + "de memória nem de outra classe para moeda e cobertura. No fim, diz em que fundos tiveste dúvidas.\n\nFundos:\n"
      + fundos.map((f) => `${f.isin} — ${f.nome}`).join("\n");
  }

  // Coluna de cada cabeçalho da tabela colada (por palavras), ou a ordem do prompt se não houver cabeçalho.
  function colunasDoCabecalho(cab) {
    const idx = {};
    cab.forEach((h, i) => {
      const t = norm(h);
      if (/isin/.test(t)) idx.isin ??= i;
      else if (/moeda/.test(t)) idx.moeda_base ??= i;
      else if (/cobert|hedg/.test(t)) idx.cobertura ??= i;
      else if (/acumul|distrib/.test(t)) idx.distribuicao ??= i;
      else if (/ytm|yield|rendib|taxa/.test(t)) { idx.ytm ??= i; if (/worst|ytw/.test(t) && !/\bou\b|\bor\b/.test(t)) idx.ytw = true; }
      else if (/tipo/.test(t)) idx.tipo_duration ??= i;
      else if (/duration|duracao/.test(t)) idx.duration ??= i;
      else if (/rating/.test(t)) idx.rating ??= i;
      else if (/data/.test(t)) idx.data ??= i;
      else if (/link|url|fonte/.test(t)) idx.link ??= i;
    });
    return idx;
  }

  function dataISO(s) {
    const t = String(s || "").trim();
    let m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(t);
    if (m) return `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`;
    m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t);
    return m ? t : null;
  }

  // Primeiro número do texto: «5,90%», «5.90 % (YTW)», «1,9 anos» (vírgula ou ponto decimal).
  function numero(s) {
    const m = /-?\d+(?:[.,]\d+)?/.exec(String(s || ""));
    return m ? Number(m[0].replace(",", ".")) : null;
  }

  function cobertura(s) {
    const t = norm(s);
    if (/nao aplic|not applic|n\/a/.test(t)) return "Não aplicável";
    if (/nao cobert|sem cobert|unhedg|nao hedg|not hedg/.test(t)) return "Não coberta";
    if (/cobert|hedg/.test(t)) return /usd/.test(t) ? "Coberta para USD" : "Coberta para EUR";
    return null;
  }

  /* Lê a tabela colada. Devolve { registos: [{isin, valores, avisos}], avisos }. */
  function lerTabela(texto) {
    const avisos = [];
    const linhas = String(texto || "").split(/\r?\n/).map((l) => l.trim()).filter(Boolean)
      .filter((l) => !/^\|?\s*:?-{2,}/.test(l)); // separador do Markdown
    const celulas = (l) => (l.includes("|") ? l.replace(/^\|/, "").replace(/\|$/, "").split("|") : l.split("\t")).map((c) => c.trim());
    const tabela = linhas.map(celulas).filter((c) => c.length >= 3);
    if (!tabela.length) return { registos: [], avisos: ["Não encontrei uma tabela. Cole a tabela devolvida pela IA, com as colunas separadas por «|» ou por tabulações."] };
    let idx = colunasDoCabecalho(tabela[0]), corpo = tabela.slice(1);
    if (idx.isin === undefined) { idx = Object.fromEntries(ORDEM.map((k, i) => [k, i])); corpo = tabela; }
    const registos = [];
    for (const c of corpo) {
      const v = (k) => (idx[k] === undefined ? "" : c[idx[k]] ?? "");
      const isin = String(v("isin")).toUpperCase().replace(/[^A-Z0-9]/g, "");
      if (!isin) continue;
      const r = { isin, valores: {}, avisos: [] };
      if (!P.isinValido(isin)) { avisos.push(`${isin}: ISIN inválido, linha ignorada.`); continue; }
      const moeda = String(v("moeda_base")).toUpperCase().match(/\b[A-Z]{3}\b/);
      if (moeda && !vazio(v("moeda_base"))) r.valores.moeda_base = moeda[0];
      if (!vazio(v("cobertura"))) {
        const cb = cobertura(v("cobertura"));
        if (cb) r.valores.cobertura = cb; else r.avisos.push(`cobertura «${v("cobertura")}» não reconhecida`);
      }
      if (!vazio(v("distribuicao"))) {
        const t = norm(v("distribuicao"));
        if (/acum|acc|capital|thes/.test(t)) r.valores.distribuicao = "Acumulação";
        else if (/distr|inc|dis\b|div/.test(t)) r.valores.distribuicao = "Distribuição";
        else r.avisos.push(`acumulação/distribuição «${v("distribuicao")}» não reconhecida`);
      }
      const data = dataISO(v("data"));
      const link = /https?:\/\/[^\s<>()[\]|]+/i.exec(String(v("link")));
      // O tipo de yield vem da célula; o cabeçalho só decide se for só «yield to worst».
      const celY = String(v("ytm") || "");
      const ytw = /worst|ytw/i.test(celY) ? true : /\bytm\b|maturity|maturidade/i.test(celY) ? false : idx.ytw ? true : null;
      const metricas = {};
      if (!vazio(v("ytm"))) {
        const y = numero(v("ytm"));
        if (y === null || y <= 0 || y > 25) r.avisos.push(`YTM «${v("ytm")}» fora do intervalo plausível (0–25%)`);
        else metricas.ytm = Math.round(y * 100) / 1e4; // 5,90% → 0,059
      }
      if (!vazio(v("duration"))) {
        const d = numero(v("duration"));
        if (d === null || d < 0 || d > 30) r.avisos.push(`duration «${v("duration")}» fora do intervalo plausível (0–30 anos)`);
        else metricas.duration = d;
      }
      if (!vazio(v("tipo_duration"))) {
        const t = norm(v("tipo_duration"));
        if (/efet|effect/.test(t)) metricas.tipo_duration = "Efetiva";
        else if (/modif/.test(t)) metricas.tipo_duration = "Modificada";
      }
      if (!vazio(v("rating"))) metricas.rating = String(v("rating")).slice(0, 12);
      // Métricas do fundo só com a data da factsheet: sem data, não se sabe de quando são.
      if (Object.keys(metricas).length) {
        if (!data) r.avisos.push("YTM, duration e rating ignorados: falta a data da factsheet");
        else Object.assign(r.valores, metricas);
      }
      if (Object.keys(r.valores).length && (data || link)) {
        if (data) r.valores.data = data;
        const dd = data ? data.split("-").reverse().join("/") : "data por indicar";
        r.valores.fonte = `Factsheet de ${dd}${link ? ": " + link[0] : " (sem link)"}${r.valores.ytm === undefined ? "" : ytw === true ? "; YTM = yield to worst" : ytw === null ? "; tipo de yield não indicado" : ""}`
          + "; tabela colada na página";
      } else if (Object.keys(r.valores).length) r.avisos.push("sem data nem link da factsheet: confirmar antes de usar com o cliente");
      else if (!r.avisos.length) r.avisos.push("sem valores");
      registos.push(r);
    }
    if (!registos.length && !avisos.length) avisos.push("A tabela não tem linhas com ISIN.");
    return { registos, avisos };
  }

  /* ---------- escrever no modelo (XML do Excel) ---------- */
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const desesc = (t) => t.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
  const numCol = (l) => [...l].reduce((a, c) => a * 26 + c.charCodeAt(0) - 64, 0) - 1;
  const letra = (n) => { let t = ""; for (n += 1; n > 0; n = Math.floor((n - 1) / 26)) t = String.fromCharCode(65 + ((n - 1) % 26)) + t; return t; };
  const serial = (iso) => Math.round((Date.UTC(...iso.split("-").map((x, i) => Number(x) - (i === 1 ? 1 : 0))) - Date.UTC(1899, 11, 30)) / 864e5);

  function celula(ref, estilo, v) {
    const s = estilo ? ` s="${estilo}"` : "";
    if (typeof v === "number") return `<c r="${ref}"${s}><v>${v}</v></c>`;
    return `<c r="${ref}"${s} t="inlineStr"><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
  }

  // Escreve numa célula de dados, existente ou não (insere na ordem das colunas). Nunca numa fórmula.
  function definir(xml, ref, v) {
    const linha = Number(/\d+$/.exec(ref)[0]);
    const m = new RegExp(`<c r="${ref}"(?: s="(\\d+)")?[^>]*?(?:/>|>([\\s\\S]*?)</c>)`).exec(xml);
    if (m) {
      if (m[2] && m[2].includes("<f")) throw new Error(`A célula ${ref} da Base Fundos ETF tem uma fórmula.`);
      return xml.slice(0, m.index) + celula(ref, m[1], v) + xml.slice(m.index + m[0].length);
    }
    const row = new RegExp(`<row r="${linha}"[^>]*?(?:/>|>([\\s\\S]*?)</row>)`).exec(xml);
    if (!row) throw new Error(`A linha ${linha} da Base Fundos ETF não existe.`);
    const col = numCol(ref.replace(/\d+$/, ""));
    let corpo = row[1] || "", pos = corpo.length;
    for (const c of corpo.matchAll(/<c r="([A-Z]+)\d+"/g)) if (numCol(c[1]) > col) { pos = c.index; break; }
    corpo = corpo.slice(0, pos) + celula(ref, null, v) + corpo.slice(pos);
    const abre = /^<row [^>]*?(?=\/?>)/.exec(row[0])[0];
    return xml.slice(0, row.index) + `${abre}>${corpo}</row>` + xml.slice(row.index + row[0].length);
  }

  async function aplicarNoModelo(bytes, registos, JSZip) {
    const zip = await JSZip.loadAsync(bytes);
    const wb = await zip.file("xl/workbook.xml").async("string");
    const rid = /<sheet [^>]*name="Base Fundos ETF"[^>]*r:id="(rId\d+)"/.exec(wb);
    if (!rid) throw new Error("O ficheiro não tem a folha «Base Fundos ETF». Use o modelo de diagnóstico v11.3.");
    const rels = await zip.file("xl/_rels/workbook.xml.rels").async("string");
    const alvo = new RegExp(`<Relationship [^>]*Id="${rid[1]}"[^>]*Target="([^"]+)"`).exec(rels)
      || new RegExp(`<Relationship [^>]*Target="([^"]+)"[^>]*Id="${rid[1]}"`).exec(rels);
    const pFolha = "xl/" + alvo[1].replace(/^\/?xl\//, "");
    const pRels = pFolha.replace(/([^/]+)$/, "_rels/$1.rels");
    const relsFolha = await zip.file(pRels).async("string");
    const t = /Type="[^"]*\/table"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Type="[^"]*\/table"/.exec(relsFolha);
    const tab = await zip.file("xl/" + (t[1] || t[2]).replace(/^\.\.\//, "").replace(/^\/?xl\//, "")).async("string");
    const ref = /<table\b[^>]*\bref="([A-Z]+)(\d+):([A-Z]+)(\d+)"/.exec(tab);
    const c0 = numCol(ref[1]), r0 = Number(ref[2]), r1 = Number(ref[4]);
    const nomes = [...tab.matchAll(/<tableColumn\b([^>]*?)(?:\/>|>([\s\S]*?)<\/tableColumn>)/g)].map((m) => ({
      nome: desesc(/\bname="([^"]*)"/.exec(m[1])[1]), formula: Boolean(m[2] && /calculatedColumnFormula/.test(m[2])) }));
    const colDe = {};
    for (const [campo, cab] of Object.entries(COLUNAS)) {
      const i = nomes.findIndex((n) => n.nome === cab);
      if (i < 0 || nomes[i].formula) throw new Error(`A Base Fundos ETF não tem a coluna de dados «${cab}».`);
      colDe[campo] = letra(c0 + i);
    }
    // Linha de cada ISIN na coluna A da tabela (texto partilhado ou em linha).
    const sst = zip.file("xl/sharedStrings.xml") ? await zip.file("xl/sharedStrings.xml").async("string") : "";
    const partilhados = [...sst.matchAll(/<si>([\s\S]*?)<\/si>/g)].map((m) => desesc([...m[1].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map((x) => x[1]).join("")));
    let xml = await zip.file(pFolha).async("string");
    const colA = letra(c0), linhaDe = {};
    for (const m of xml.matchAll(new RegExp(`<c r="${colA}(\\d+)"([^>]*?)(?:/>|>([\\s\\S]*?)</c>)`, "g"))) {
      const r = Number(m[1]);
      if (r <= r0 || r > r1 || !m[3]) continue;
      const v = /<v>([\s\S]*?)<\/v>/.exec(m[3]), tx = /<t[^>]*>([\s\S]*?)<\/t>/.exec(m[3]);
      const isin = (/t="s"/.test(m[2]) && v ? partilhados[Number(v[1])] : tx ? desesc(tx[1]) : "").trim().toUpperCase();
      if (isin) linhaDe[isin] ??= r;
    }
    const escritos = [], semLinha = [];
    for (const reg of registos) {
      const r = linhaDe[reg.isin];
      if (!r) { semLinha.push(reg.isin); continue; }
      for (const [campo, v] of Object.entries(reg.valores)) xml = definir(xml, `${colDe[campo]}${r}`, campo === "data" ? serial(v) : v);
      escritos.push(reg.isin);
    }
    zip.file(pFolha, xml);
    const saida = new JSZip();
    for (const f of Object.values(zip.files)) if (!f.dir) saida.file(f.name, await f.async("uint8array"), { createFolders: false });
    return { bytes: await saida.generateAsync({ type: "uint8array", compression: "DEFLATE", compressionOptions: { level: 6 } }), escritos, semLinha };
  }

  /* Os mesmos valores no livro já lido (SheetJS), para o relatório se atualizar sem reabrir o Excel. */
  function aplicarNoLivro(livro, registos, XLSX) {
    const ws = livro.Sheets["Base Fundos ETF"];
    if (!ws) return;
    const cab = {};
    const fim = XLSX.utils.decode_range(ws["!ref"]);
    for (let c = 0; c <= fim.e.c; c++) { const x = ws[XLSX.utils.encode_cell({ r: 0, c })]; if (x) cab[x.v] = c; }
    const linhaDe = {};
    for (let r = 1; r <= fim.e.r; r++) { const x = ws[XLSX.utils.encode_cell({ r, c: 0 })]; if (x && x.v) linhaDe[String(x.v).trim().toUpperCase()] ??= r; }
    for (const reg of registos) {
      const r = linhaDe[reg.isin];
      if (r === undefined) continue;
      for (const [campo, v] of Object.entries(reg.valores)) {
        const c = cab[COLUNAS[campo]];
        if (c === undefined) continue;
        ws[XLSX.utils.encode_cell({ r, c })] = campo === "data" ? { t: "n", v: serial(v), z: "dd/mm/yyyy" }
          : typeof v === "number" ? { t: "n", v } : { t: "s", v };
      }
    }
  }

  // Fundos e ETF da carteira e o que lhes falta (para o prompt e para o aviso na página).
  function emFalta(dados) {
    const fundos = Object.fromEntries((dados.fundos || []).map((f) => [f.isin, f]));
    return dados.posicoes.filter((p) => ["Fundo", "ETF"].includes(p.instrumento) && p.isin).map((p) => {
      const f = fundos[p.isin] || {};
      const obrig = ["Obrigações", "Liquidez", "Monetário"].includes(p.classe);
      const falta = [];
      if (!f.moeda_base) falta.push("moeda-base");
      if (!f.cobertura_cambial) falta.push("cobertura");
      if (obrig && typeof f.ytm_media !== "number") falta.push("YTM");
      if (obrig && typeof f.duration !== "number") falta.push("duration");
      return { isin: p.isin, nome: p.nome, obrig, falta };
    });
  }

  const api = { promptFichas, lerTabela, aplicarNoModelo, aplicarNoLivro, emFalta, COLUNAS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Fichas = api;
})(typeof window !== "undefined" ? window : globalThis);
