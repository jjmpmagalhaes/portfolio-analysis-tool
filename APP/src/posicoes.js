/*
 * Posições coladas da plataforma: leitura, verificações e preenchimento do modelo Excel.
 *
 * 1. lerColagem(texto ou html) -> { linhas, total, avisos }
 *    Aceita a tabela copiada da plataforma (colunas separadas por tabulação, ou tabela HTML).
 *    Retira ligações e endereços (podem conter identificadores internos do cliente).
 * 2. Cada linha leva verificações: ISIN (dígito de controlo), quantidade × cotação = valor,
 *    variação = cotação / custo − 1; e no fim, soma dos valores = Total.
 * 3. preencherModelo(bytes, colagem, extras, JSZip) -> bytes de uma cópia do modelo com a folha
 *    Importação preenchida (A:J, W, R6) e a data e referência nas Instruções. Edita o XML
 *    diretamente, para preservar gráficos e fórmulas; o Excel recalcula ao abrir.
 */
(function (raiz) {
  "use strict";

  // ---------- texto ----------
  const semAcentos = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "");
  const chave = (s) => semAcentos(String(s || "")).toLowerCase().replace(/€/g, "eur").replace(/[^a-z0-9]/g, "");
  const limpar = (s) => String(s ?? "")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")   // [Nome](ligação) -> Nome
    .replace(/https?:\/\/\S+/g, "")             // qualquer endereço restante
    .replace(/\s+/g, " ").trim();

  const COLUNAS = {
    nome: ["nome"], praca: ["pra", "praca"], isin: ["isin"], ticker: ["ticker"], quantidade: ["qnt", "quantidade"],
    qnt_liquidar: ["qntliquidar"], moeda: ["moeda"], custo: ["customedio"], variacao: ["variacao"],
    cotacao: ["ultimacotacao"], data_hora: ["datahora"], valor_original: ["valormoedaoriginal"],
    valor_eur: ["valoreur", "valor"], variacao_dia: ["variacaointraday"], ativo: ["ativo"],
  };

  // ---------- números ----------
  /* Formato pt-PT: 1.309,63 / 30,00 / -1,50% / 36.114,36€. Vazio -> null. */
  function numPt(s) {
    const t = String(s ?? "").replace(/[€%\s]/g, "");
    if (!t) return null;
    const n = Number(t.replace(/\./g, "").replace(",", "."));
    return Number.isFinite(n) ? n : NaN;
  }
  /* O custo médio vem com ponto decimal (690.1). Se trouxer vírgula, segue o formato pt-PT. */
  function numCusto(s) {
    const t = String(s ?? "").replace(/[€\s]/g, "");
    if (!t) return null;
    if (t.includes(",")) return numPt(t);
    const n = Number(t);
    return Number.isFinite(n) ? n : NaN;
  }
  const pct = (s) => { const n = numPt(s); return n === null || Number.isNaN(n) ? n : n / 100; };

  // ---------- ISIN ----------
  function isinValido(isin) {
    if (!/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(isin || "")) return false;
    const digitos = isin.split("").map((c) => (/[0-9]/.test(c) ? c : String(c.charCodeAt(0) - 55))).join("");
    let soma = 0;
    for (let i = 0; i < digitos.length; i++) {
      let d = Number(digitos[digitos.length - 1 - i]);
      if (i % 2 === 1) { d *= 2; if (d > 9) d -= 9; }
      soma += d;
    }
    return soma % 10 === 0;
  }

  // ---------- leitura ----------
  function tabelaDeHtml(html) {
    const doc = new DOMParser().parseFromString(html, "text/html");
    const t = doc.querySelector("table");
    if (!t) return null;
    return Array.from(t.querySelectorAll("tr")).map((tr) => Array.from(tr.querySelectorAll("th,td")).map((c) => c.textContent));
  }

  function lerColagem(entrada, html) {
    let celulas = html && typeof DOMParser !== "undefined" ? tabelaDeHtml(html) : null;
    if (!celulas) celulas = String(entrada || "").split(/\r?\n/).filter((l) => l.trim()).map((l) => l.split("\t"));
    celulas = celulas.map((l) => l.map(limpar));

    const iCab = celulas.findIndex((l) => l.map(chave).includes("isin"));
    if (iCab < 0) throw new Error("Não encontrei o cabeçalho da tabela (a linha com «ISIN»). Copie a tabela inteira, incluindo os títulos das colunas.");
    const cab = celulas[iCab].map(chave);
    const col = {};
    for (const [campo, nomes] of Object.entries(COLUNAS)) {
      const j = cab.findIndex((c) => nomes.includes(c));
      if (j >= 0) col[campo] = j;
    }
    for (const obrig of ["nome", "isin", "quantidade", "moeda", "valor_eur"])
      if (!(obrig in col)) throw new Error(`Falta a coluna «${obrig}» na tabela colada.`);

    const linhas = [];
    let total = null, ignoradas = 0;
    for (const l of celulas.slice(iCab + 1)) {
      // A linha «Total» pode ter a palavra em qualquer coluna (na plataforma está mais à direita,
      // com células vazias ou fundidas antes); o valor é a primeira célula numérica a seguir.
      const iTotal = l.findIndex((c) => /^total$/i.test(c));
      if (iTotal >= 0) {
        const n = l.slice(iTotal + 1).map(numPt).find((x) => Number.isFinite(x));
        total = n ?? null;
        continue;
      }
      const v = (campo) => (campo in col ? l[col[campo]] ?? "" : "");
      if (!l.some((c) => c)) continue;
      if (!v("nome")) { ignoradas++; continue; } // linha sem nome: não é uma posição
      linhas.push(verificar({
        nome: v("nome"), praca: v("praca"), isin_apresentado: v("isin").toUpperCase(), ticker: v("ticker"),
        quantidade: numPt(v("quantidade")), qnt_liquidar: numPt(v("qnt_liquidar")), moeda: v("moeda").toUpperCase(),
        custo: numCusto(v("custo")), variacao: pct(v("variacao")), cotacao: numPt(v("cotacao")), data_hora: v("data_hora"),
        valor_original: numPt(v("valor_original")), valor_eur: numPt(v("valor_eur")), ativo: v("ativo"),
      }));
    }

    const avisos = [];
    const soma = linhas.reduce((a, x) => a + (Number.isFinite(x.valor_eur) ? x.valor_eur : 0), 0);
    if (!linhas.length) avisos.push("Não foram encontradas posições na tabela colada.");
    if (ignoradas) avisos.push(`${ignoradas} linha(s) sem nome ignorada(s): confirme se faltam posições.`);
    if (total === null) avisos.push("A tabela não traz a linha «Total»: não foi possível confirmar a soma.");
    else if (Math.abs(soma - total) > 0.02) avisos.push(`A soma das posições (${fmt(soma)} €) não coincide com o Total da tabela (${fmt(total)} €).`);
    return { linhas, total, soma, avisos, data_referencia: dataMaisRecente(linhas) };
  }

  const fmt = (n) => n.toLocaleString("pt-PT", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).replace(/ | /g, ".");
  const proximo = (a, b, rel = 0.0005, abs = 0.02) => Math.abs(a - b) <= Math.max(abs, Math.abs(b) * rel);

  function verificar(p) {
    const notas = [];
    p.isin = isinValido(p.isin_apresentado) ? p.isin_apresentado : "";
    if (!p.isin) notas.push(p.isin_apresentado ? `ISIN apresentado inválido (${p.isin_apresentado}): confirmar.` : "ISIN em falta.");
    for (const [campo, nome] of [["quantidade", "Quantidade"], ["valor_eur", "Valor €"], ["custo", "Custo médio"], ["variacao", "Variação"]])
      if (p[campo] === null) notas.push(`${nome} em falta.`);
      else if (Number.isNaN(p[campo])) { notas.push(`${nome} ilegível.`); p[campo] = null; }
    const q = p.quantidade, c = p.cotacao;
    if (Number.isFinite(q) && Number.isFinite(c)) {
      if (Number.isFinite(p.valor_original)) {
        if (!proximo(q * c, p.valor_original)) notas.push(`Quantidade × cotação (${fmt(q * c)}) não coincide com o valor em ${p.moeda} (${fmt(p.valor_original)}).`);
      } else if (p.moeda === "EUR" && Number.isFinite(p.valor_eur)) {
        if (!proximo(q * c, p.valor_eur)) notas.push(`Quantidade × cotação (${fmt(q * c)}) não coincide com o valor em € (${fmt(p.valor_eur)}).`);
      }
    }
    if (Number.isFinite(p.custo) && p.custo > 0 && Number.isFinite(c) && Number.isFinite(p.variacao)
      && Math.abs(c / p.custo - 1 - p.variacao) > 0.0002)
      notas.push(`Variação (${fmt(p.variacao * 100)}%) não coincide com cotação / custo médio.`);
    if (p.moeda === "GBX") notas.push("Cotação e custo em pence (GBX).");
    p.notas = notas;
    p.ok = !notas.some((n) => !n.startsWith("Cotação e custo em pence"));
    return p;
  }

  function dataMaisRecente(linhas) {
    const datas = linhas.map((l) => /(\d{2})\/(\d{2})\/(\d{4})/.exec(l.data_hora)).filter(Boolean).map((m) => `${m[3]}-${m[2]}-${m[1]}`);
    return datas.sort().pop() || null;
  }

  // ---------- preenchimento do modelo ----------
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const serial = (iso) => Math.round((Date.UTC(...iso.split("-").map((x, i) => Number(x) - (i === 1 ? 1 : 0))) - Date.UTC(1899, 11, 30)) / 864e5);

  function celula(ref, estilo, v) {
    const s = estilo ? ` s="${estilo}"` : "";
    if (typeof v === "number") return `<c r="${ref}"${s}><v>${v}</v></c>`;
    return `<c r="${ref}"${s} t="inlineStr"><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
  }

  /* Escreve valores numa folha. Só aceita células de entrada vazias (sem fórmula). */
  function escrever(xml, valores, folha) {
    for (const [ref, v] of Object.entries(valores)) {
      if (v === null || v === undefined || v === "") continue;
      const re = new RegExp(`<c r="${ref}"(?: s="(\\d+)")?(?: t="\\w+")?\\s*(?:/>|>([\\s\\S]*?)</c>)`);
      const m = re.exec(xml);
      if (!m) throw new Error(`O modelo não tem a célula ${folha}!${ref}. Use o modelo v11.3 limpo.`);
      if (m[2] && m[2].includes("<f")) throw new Error(`${folha}!${ref} tem uma fórmula: o ficheiro não é o modelo esperado.`);
      xml = xml.slice(0, m.index) + celula(ref, m[1], v) + xml.slice(m.index + m[0].length);
    }
    return xml;
  }

  async function caminhoDaFolha(zip, nome) {
    const wb = await zip.file("xl/workbook.xml").async("string");
    const m = new RegExp(`<sheet [^>]*name="${nome}"[^>]*r:id="(rId\\d+)"`).exec(wb);
    if (!m) throw new Error(`O ficheiro não tem a folha «${nome}». Use o modelo de diagnóstico v11.3.`);
    const rels = await zip.file("xl/_rels/workbook.xml.rels").async("string");
    const alvo = new RegExp(`<Relationship [^>]*Id="${m[1]}"[^>]*Target="([^"]+)"`).exec(rels)
      || new RegExp(`<Relationship [^>]*Target="([^"]+)"[^>]*Id="${m[1]}"`).exec(rels);
    return "xl/" + alvo[1].replace(/^\/?xl\//, "");
  }

  const MAX_LINHAS = 250; // Importação, linhas 2 a 251

  /* ---------- acrescentar instrumentos às bases (tabelas do Excel) ----------
     Usado pela simulação: as linhas das carteiras-modelo já revistas vêm da configuração do banco.
     Escreve só as colunas de dados; as colunas calculadas da tabela recebem a fórmula da própria
     tabela (calculatedColumnFormula) com a linha certa. A tabela é alargada para incluir as linhas
     novas (linhas abaixo do fim da tabela não seriam vistas pelo modelo). ISIN já na base: não mexe. */
  const desesc = (t) => t.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
  const letra = (n) => { let t = ""; for (n += 1; n > 0; n = Math.floor((n - 1) / 26)) t = String.fromCharCode(65 + ((n - 1) % 26)) + t; return t; };
  const numCol = (l) => [...l].reduce((a, c) => a * 26 + c.charCodeAt(0) - 64, 0) - 1;
  // Fórmula escrita para a linha 2 → mesma fórmula na linha r (referências relativas da própria linha).
  const formulaNaLinha = (f, r) => f.replace(/(^|[^A-Za-z0-9_\[\]$.])(\$?[A-Z]{1,3})2(?![0-9(])/g, `$1$2${r}`);

  async function textosPartilhados(zip) {
    const f = zip.file("xl/sharedStrings.xml");
    if (!f) return [];
    const xml = await f.async("string");
    return [...xml.matchAll(/<si>([\s\S]*?)<\/si>/g)].map((m) => desesc([...m[1].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map((t) => t[1]).join("")));
  }

  // Devolve { acrescentados: [ISIN], existentes: Set de ISIN já na tabela antes de acrescentar }.
  async function acrescentarTabela(zip, folha, linhas, partilhados) {
    const pFolha = await caminhoDaFolha(zip, folha);
    const pRels = pFolha.replace(/([^/]+)$/, "_rels/$1.rels");
    const rels = zip.file(pRels) ? await zip.file(pRels).async("string") : "";
    const alvo = /Type="[^"]*\/table"[^>]*Target="([^"]+)"|Target="([^"]+)"[^>]*Type="[^"]*\/table"/.exec(rels);
    if (!alvo) throw new Error(`A folha «${folha}» não tem a tabela esperada. Use o modelo v11.3 limpo.`);
    const pTab = "xl/" + (alvo[1] || alvo[2]).replace(/^\.\.\//, "").replace(/^\/?xl\//, "");
    let tab = await zip.file(pTab).async("string");
    const ref = /<table\b[^>]*\bref="([A-Z]+)(\d+):([A-Z]+)(\d+)"/.exec(tab);
    const [c0, r0, c1, r1] = [numCol(ref[1]), Number(ref[2]), numCol(ref[3]), Number(ref[4])];
    const colunas = [...tab.matchAll(/<tableColumn\b([^>]*?)(?:\/>|>([\s\S]*?)<\/tableColumn>)/g)].map((m) => ({
      nome: desesc(/\bname="([^"]*)"/.exec(m[1])[1]),
      formula: m[2] ? (/<calculatedColumnFormula>([\s\S]*?)<\/calculatedColumnFormula>/.exec(m[2]) || [])[1] || null : null,
    }));
    if (colunas.length !== c1 - c0 + 1) throw new Error(`Tabela da folha «${folha}» com colunas inesperadas.`);
    let xml = await zip.file(pFolha).async("string");

    // ISIN já existentes na coluna da tabela chamada «ISIN».
    const iIsin = colunas.findIndex((c) => c.nome === "ISIN");
    const L = letra(c0 + iIsin), existentes = new Set();
    for (const m of xml.matchAll(new RegExp(`<c r="${L}(\\d+)"([^>]*?)(?:/>|>([\\s\\S]*?)</c>)`, "g"))) {
      const r = Number(m[1]);
      if (r <= r0 || r > r1 || !m[3]) continue;
      const v = /<v>([\s\S]*?)<\/v>/.exec(m[3]), t = /<t[^>]*>([\s\S]*?)<\/t>/.exec(m[3]);
      const txt = /t="s"/.test(m[2]) && v ? partilhados[Number(v[1])] : t ? desesc(t[1]) : v ? desesc(v[1]) : "";
      if (txt) existentes.add(String(txt).trim().toUpperCase());
    }
    const novas = linhas.filter((l) => l.ISIN && !existentes.has(String(l.ISIN).trim().toUpperCase()));
    if (!novas.length) return { acrescentados: [], existentes };
    for (const l of novas) for (const k of Object.keys(l)) {
      const c = colunas.find((x) => x.nome === k);
      if (!c) throw new Error(`Base «${folha}»: a coluna «${k}» não existe no modelo.`);
      if (c.formula) throw new Error(`Base «${folha}»: a coluna «${k}» é calculada pelo modelo e não pode ser escrita.`);
    }

    const ultima = new RegExp(`<row r="${r1}"([^>]*)>([\\s\\S]*?)</row>`).exec(xml);
    if (!ultima) throw new Error(`Base «${folha}»: última linha da tabela não encontrada.`);
    const atrib = ultima[1];
    const estilo = (col) => (new RegExp(`<c r="${col}${r1}"(?: s="(\\d+)")?`).exec(ultima[2]) || [])[1];
    const novasXml = novas.map((l, i) => {
      const r = r1 + 1 + i;
      const cels = colunas.map((c, j) => {
        const col = letra(c0 + j), s = estilo(col), sAttr = s ? ` s="${s}"` : "";
        if (c.formula) return `<c r="${col}${r}"${sAttr} t="str"><f>${formulaNaLinha(c.formula, r)}</f></c>`;
        let v = l[c.nome];
        if (v === undefined || v === null || v === "") return `<c r="${col}${r}"${sAttr}/>`;
        if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v)) v = serial(v);
        return celula(`${col}${r}`, s, v);
      }).join("");
      return `<row r="${r}"${atrib}>${cels}</row>`;
    }).join("");
    const fim = ultima.index + ultima[0].length;
    xml = xml.slice(0, fim) + novasXml + xml.slice(fim);
    const nova = r1 + novas.length;
    xml = xml.replace(/<dimension ref="([A-Z]+\d+):([A-Z]+)(\d+)"\/>/, (m0, a, b, n) => `<dimension ref="${a}:${b}${Math.max(Number(n), nova)}"/>`);
    const novaRef = `${ref[1]}${r0}:${ref[3]}${nova}`;
    tab = tab.replace(/(<table\b[^>]*\bref=")[^"]+"/, `$1${novaRef}"`).replace(/(<autoFilter\b[^>]*\bref=")[^"]+"/, `$1${novaRef}"`);
    zip.file(pFolha, xml);
    zip.file(pTab, tab);
    return { acrescentados: novas.map((l) => l.ISIN), existentes };
  }

  async function preencherModelo(bytes, colagem, extras, JSZip) {
    const { linhas, total, data_referencia } = colagem;
    if (linhas.length > MAX_LINHAS) throw new Error(`O modelo aceita até ${MAX_LINHAS} posições.`);
    const zip = await JSZip.loadAsync(bytes);
    const pImp = await caminhoDaFolha(zip, "Importação");
    const pIns = await caminhoDaFolha(zip, "Instruções");
    const pLiq = await caminhoDaFolha(zip, "Liquidez");

    let imp = await zip.file(pImp).async("string");
    // O modelo tem de vir vazio: não misturar posições de duas carteiras.
    const a2 = /<c r="A2"(?: s="\d+")?(?: t="\w+")?\s*(\/>|>[\s\S]*?<\/c>)/.exec(imp);
    if (a2 && a2[1] !== "/>") throw new Error("O modelo já tem posições na folha Importação. Use o modelo limpo.");

    const data = extras.data_referencia || data_referencia;
    const valores = {};
    linhas.forEach((p, i) => {
      const r = i + 2;
      const nota = p.notas.join(" ");
      Object.assign(valores, {
        [`A${r}`]: p.nome, [`B${r}`]: p.isin, [`C${r}`]: p.moeda, [`D${r}`]: p.quantidade, [`E${r}`]: p.custo,
        [`F${r}`]: p.valor_eur, [`G${r}`]: p.variacao, [`H${r}`]: p.ticker || p.isin_apresentado,
        [`J${r}`]: nota,
        [`W${r}`]: p.origem_txt || `Colado da plataforma. Praça ${p.praca || "—"}; tipo ${p.ativo || "—"}; cotação ${p.cotacao ?? "—"} ${p.moeda} em ${p.data_hora || "data por confirmar"}`
          + (p.qnt_liquidar ? `; quantidade a liquidar ${p.qnt_liquidar}` : "") + ".",
      });
    });
    if (total !== null) valores.R6 = total;
    imp = escrever(imp, valores, "Importação");
    zip.file(pImp, imp);

    let ins = await zip.file(pIns).async("string");
    // A referência diz de onde vêm as posições; «simulação ilustrativa» marca uma carteira simulada.
    const vIns = { D5: (extras.codigo || "CÓDIGO_CLIENTE") + (extras.origem === "simulacao" ? " · simulação ilustrativa" + (extras.perfil ? ` · perfil ${extras.perfil}` : "") : " · posições coladas da plataforma") };
    if (data) Object.assign(vIns, { J5: serial(data), D7: serial(data) });
    if (Number.isFinite(extras.liquidez)) {
      Object.assign(vIns, { D8: "Saldos fornecidos", D9: extras.liquidez });
      if (total !== null) vIns.J8 = Math.round((total + extras.liquidez) * 100) / 100;
    }
    // D8 já tem «Por confirmar»: substituir só quando há saldo indicado.
    ins = escrever(ins.replace(/<c r="D8"( s="\d+")? t="inlineStr"><is><t xml:space="preserve">Por confirmar<\/t><\/is><\/c>/,
      (m0, s) => (vIns.D8 ? `<c r="D8"${s || ""}/>` : m0)), vIns, "Instruções");
    zip.file(pIns, ins);

    // Também com saldo 0: o modelo só confirma a liquidez (D8 «Saldos fornecidos») com uma linha na folha.
    if (Number.isFinite(extras.liquidez)) {
      let liq = await zip.file(pLiq).async("string");
      liq = escrever(liq, {
        A7: extras.origem === "simulacao" ? "Liquidez (simulação)" : "Liquidez em conta (indicada pelo gestor)", B7: "EUR", C7: extras.liquidez,
        E7: data ? serial(data) : null, F7: extras.origem === "simulacao" ? "Simulação na página" : "Indicado na página de preparação", I7: extras.liquidez,
      }, "Liquidez");
      zip.file(pLiq, liq);
    }

    // Bases dos instrumentos (simulação: linhas revistas das carteiras-modelo, da configuração do banco).
    // Devolve em extras.bases_resultado o que foi acrescentado e os ISIN que continuam fora da Base ativos.
    if ("bases" in extras) {
      const partilhados = await textosPartilhados(zip);
      const isins = linhas.map((p) => String(p.isin).trim().toUpperCase());
      const so = (lista) => ((extras.bases && lista) || []).filter((l) => isins.includes(String(l.ISIN).trim().toUpperCase()));
      const a = await acrescentarTabela(zip, "Base ativos", so(extras.bases && extras.bases.ativos), partilhados);
      const f = await acrescentarTabela(zip, "Base Fundos ETF", so(extras.bases && extras.bases.fundos), partilhados);
      const naBase = new Set([...a.existentes, ...a.acrescentados]);
      extras.bases_resultado = {
        ativos: a.acrescentados, fundos: f.acrescentados,
        fora: linhas.filter((p) => !naBase.has(String(p.isin).trim().toUpperCase())).map((p) => p.nome || p.isin),
      };
    }

    // Sem entradas de pasta no ZIP (podem impedir a abertura através do OneDrive ou do SharePoint).
    const saida = new JSZip();
    for (const f of Object.values(zip.files)) if (!f.dir) saida.file(f.name, await f.async("uint8array"), { createFolders: false });
    return saida.generateAsync({ type: "uint8array", compression: "DEFLATE", compressionOptions: { level: 6 } });
  }

  function nomeModelo(codigo, data = new Date()) {
    const dd = (n) => String(n).padStart(2, "0");
    return `${codigo || "CÓDIGO_CLIENTE"}_Modelo_${dd(data.getDate())}${dd(data.getMonth() + 1)}${data.getFullYear()}.xlsx`;
  }

  const api = { lerColagem, preencherModelo, isinValido, numPt, numCusto, nomeModelo };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Posicoes = api;
})(typeof window !== "undefined" ? window : globalThis);
