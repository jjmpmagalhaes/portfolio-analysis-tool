/*
 * Ecrã da ferramenta: abre o Excel gravado, mostra o resumo e prepara as escolhas do relatório.
 * Nada é guardado: tudo vive na memória desta página e desaparece ao fechá-la.
 */
(function () {
  "use strict";
  const R = window.Regras;
  const $ = (id) => document.getElementById(id);

  let dados = null;      // resultado do extrator
  let escolhas = null;   // secções escolhidas
  let temas = [];        // [sinal, texto]
  let integridade = null; // resultado do controlo do ficheiro
  let perf = null;       // leitura do PDF de performance (opcional)
  let atual = null;      // { bytes, livro, nome } do Excel aberto (para escrever os dados das factsheets)
  let fichasLidas = [];  // registos da tabela das factsheets colada

  // ---------- abrir ficheiro ----------

  $("abrir").addEventListener("click", () => $("escolher").click());
  $("trocar").addEventListener("click", () => $("escolher").click());
  $("escolher").addEventListener("change", (e) => {
    if (e.target.files[0]) abrir(e.target.files[0]);
    e.target.value = "";
  });

  // A página inteira aceita o que for arrastado. Aceitar sempre (e não só quando o browser
  // anuncia um ficheiro) garante uma mensagem clara quando o que chega não é um ficheiro,
  // como um anexo arrastado diretamente do Outlook.
  let profundidade = 0;
  window.addEventListener("dragenter", (e) => {
    e.preventDefault();
    profundidade++;
    document.body.classList.add("a-arrastar");
  });
  window.addEventListener("dragover", (e) => {
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
  });
  window.addEventListener("dragleave", () => {
    profundidade = Math.max(0, profundidade - 1);
    if (!profundidade) document.body.classList.remove("a-arrastar");
  });
  window.addEventListener("drop", (e) => {
    e.preventDefault();
    profundidade = 0;
    document.body.classList.remove("a-arrastar");
    const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f && /\.pdf$/i.test(f.name)) abrirPdf(f);
    else if (f) abrir(f);
    else aviso("O browser não recebeu um ficheiro. Grave primeiro o Excel numa pasta (por exemplo, no ambiente de trabalho) "
      + "e arraste-o daí, ou use «Escolher ficheiro». Anexos do Outlook e ficheiros dentro de um .zip não podem ser arrastados diretamente.");
  });

  function aviso(texto) {
    if (!dados) return mostrarErro("Não foi possível abrir o que foi arrastado.", texto);
    const a = $("aviso");
    a.textContent = texto;
    a.hidden = false;
    setTimeout(() => { a.hidden = true; }, 12000);
  }

  async function abrir(ficheiro) {
    esconderErro();
    $("aviso").hidden = true;
    if (!/\.xlsx$/i.test(ficheiro.name)) {
      return mostrarErro("Este ficheiro não é um Excel .xlsx.", "Abra o modelo de diagnóstico gravado no Excel.");
    }
    document.body.classList.add("a-ler");
    // Dá tempo ao browser para mostrar o aviso antes da leitura, que bloqueia a página uns segundos.
    await new Promise((r) => setTimeout(r, 50));
    try {
      const bytes = new Uint8Array(await ficheiro.arrayBuffer());
      // Antes de confiar nos números: o ficheiro tem as fórmulas, folhas e gráficos do modelo?
      integridade = await Integridade.verificarFicheiro(bytes, JSZip);
      if (integridade.erros.length) {
        return mostrarErro("O ficheiro não está íntegro: os números não são fiáveis.",
          integridade.erros.join(" ") + " Volte a preencher a partir do modelo limpo.");
      }
      const livro = Extrator.lerLivro(bytes, XLSX, window.CONTRATO);
      integridade.ia = Integridade.classificacoesIA(livro, XLSX);
      integridade.avisos = [...Integridade.verificarPreenchimento(livro, XLSX), ...integridade.avisos];
      const d = Extrator.extrair(livro, window.CONTRATO, XLSX);
      d.meta.ficheiro = ficheiro.name;
      d.meta.ficheiro_sha256 = await sha256(bytes);
      d.meta.extraido_em = new Date().toISOString().slice(0, 19);
      dados = d;
      perf = null;
      atual = { bytes, livro, nome: ficheiro.name };
      // Código de cliente a partir da referência do modelo (ex.: «DG706262 · …»), só se o campo estiver vazio.
      const codRef = String(d.meta.referencia.valor || "").split("·")[0].trim().toUpperCase();
      if (!$("codigo").value && /^[A-Z]{1,4}\d{3,}[A-Z0-9*]*$/.test(codRef)) { $("codigo").value = codRef; $("codigo").dispatchEvent(new Event("input")); }
      escolhas = R.seccoesSugeridas(dados, externosBase());
      temas = R.temasSugeridos(dados, escolhas);
      mostrarCarteira(ficheiro.name);
    } catch (err) {
      if (err instanceof Extrator.ExcelNaoCalculado)
        mostrarErro("O ficheiro ainda não tem os cálculos guardados.", "Abra-o no Excel, espere que termine de calcular, grave e volte a abri-lo aqui.");
      else if (err instanceof Extrator.CarteiraVazia)
        mostrarErro("O modelo não tem posições preenchidas.", "Preencha as posições no Excel, grave e volte a abri-lo aqui.");
      else if (/Folha em falta/.test(err.message))
        mostrarErro("Este ficheiro não é o modelo de diagnóstico.", err.message.replace("Folha em falta", "Falta a folha") + ".");
      else {
        mostrarErro("Não foi possível ler o ficheiro.", err.message);
        console.error(err);
      }
    } finally {
      document.body.classList.remove("a-ler");
    }
  }

  async function sha256(bytes) {
    if (!(window.crypto && crypto.subtle)) return null;
    const h = await crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(h), (b) => b.toString(16).padStart(2, "0")).join("");
  }

  function mostrarErro(titulo, detalhe) {
    dados = null;
    $("area").hidden = true;
    $("acoes-topo").hidden = true;
    $("info-ficheiro").textContent = "";
    $("vazio").hidden = false;
    const e = $("erro");
    e.innerHTML = "";
    const t = document.createElement("strong");
    t.textContent = titulo;
    e.append(t, document.createTextNode(detalhe));
    e.hidden = false;
  }
  const esconderErro = () => { $("erro").hidden = true; };

  // ---------- carteira ----------

  function el(tag, attrs = {}, ...filhos) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") n.className = v;
      else if (k === "text") n.textContent = v;
      else n.setAttribute(k, v);
    }
    n.append(...filhos);
    return n;
  }

  function valor(campo, fmt) {
    const m = R.mostrar(campo, fmt);
    return el("span", { class: m.estado === "ok" ? "" : m.estado, text: m.texto });
  }

  function dataPt(iso) {
    return /^\d{4}-\d{2}-\d{2}$/.test(iso || "") ? iso.split("-").reverse().join("/") : null;
  }

  function mostrarCarteira(nome) {
    const d = dados;
    $("vazio").hidden = true;
    $("area").hidden = false;
    $("acoes-topo").hidden = false;
    const data = dataPt(d.meta.data_referencia.valor);
    $("info-ficheiro").textContent = `${nome}, posição a ${data || "data por confirmar"}`;

    $("total").replaceChildren(valor(d.resumo.valor_total, R.eur));
    const frase = $("frase");
    if (R.composicaoConhecida(d)) frase.textContent = `Carteira ${R.perfilCarteira(d)}: ${R.fraseComposicao(d)}.`;
    else frase.replaceChildren(el("span", { class: "pendente", text: "Composição por classe por confirmar" }),
      ": há posições sem classe atribuída no modelo.");

    const c = d.concentracao;
    const nums = [
      ["Posições", valor(d.resumo.numero_posicoes, (v) => R.nf(v))],
      ["Liquidez", valor(d.resumo.liquidez_peso, (v) => R.pct(v)), valor(d.resumo.liquidez, R.eur)],
      ["Maior posição", valor(c.maior_posicao.peso, (v) => R.pct(v)), valor(c.maior_posicao.nome, R.curto)],
      ["Top 3", valor(c.top3.peso, (v) => R.pct(v)), valor(c.top3.valor, R.eur)],
      ["Mais/menos-valia estimada", valor(d.resumo.pl_estimado, R.mil)],
      ["Stress, impacto total", valor(d.stress.total, R.mil), valor(d.stress.total_peso, (v) => R.pct(v))],
    ];
    $("numeros").replaceChildren(...nums.map(([rotulo, principal, extra]) => el("div", {},
      el("dt", { text: rotulo }),
      el("dd", {}, principal, ...(extra ? [el("small", {}, extra)] : [])),
    )));

    const linhas = d.composicao.por_classe.filter((l) => l.estado !== "ok" || (l.peso || 0) > 0.0005);
    const maximo = Math.max(...linhas.map((l) => l.peso || 0), 0.0001);
    $("barras").replaceChildren(...linhas.flatMap((l) => [
      el("span", { text: l.rotulo }),
      el("div", { class: "barra", style: `width:${((l.peso || 0) / maximo) * 100}%`, "aria-hidden": "true" }),
      el("span", { class: "valor" }, valor({ valor: l.peso, estado: l.estado === "ok" ? "ok" : l.estado }, (v) => R.pct(v))),
    ]));

    desenharFichas();
    $("resumo-pend").replaceChildren(valor(d.pendencias.resumo, (v) => v));
    const lista = d.pendencias.lista;
    $("pendencias").replaceChildren(...(lista.length ? lista.map((p) => el("li", {},
      el("span", { class: "quem", text: p.instrumento || p.isin || "Posição sem nome" }),
      el("span", { class: "prio" + (/crítica/i.test(p.prioridade || "") ? " critica" : ""), text: p.prioridade || "" }),
      el("p", { text: p.campo || "" }),
    )) : [el("li", { text: "Sem pendências registadas no modelo." })]));

    desenharIntegridade();
    desenharPerformance();
    desenharSeccoes();
    desenharTemas();
    atualizarNome();
    avisoCodigo();
  }

  function desenharIntegridade() {
    const avisos = (integridade && integridade.avisos) || [], ia = (integridade && integridade.ia) || [];
    $("bloco-integridade").hidden = !avisos.length && !ia.length;
    $("avisos-integridade").replaceChildren(...avisos.map((t) => el("p", {}, el("span", { class: "pendente", text: t }))));
    $("lista-ia").hidden = !ia.length;
    // Numa simulação, os fundos das carteiras-modelo vêm da configuração do banco (já revista), não da IA.
    const sim = Boolean(dados && dados.derivados && dados.derivados.simulacao && dados.derivados.simulacao.ativa);
    $("lista-ia-texto").textContent = sim
      ? "Simulação: instrumentos classificados a partir da configuração das carteiras-modelo do banco."
      : "Instrumentos classificados por IA, a confirmar antes da reunião:";
    $("linhas-ia").replaceChildren(...ia.map((l) => el("tr", {},
      el("td", { text: l.nome || l.isin }), el("td", { text: l.tipo || "—" }), el("td", { text: l.classe || "—" }),
      el("td", { text: l.setor || "—" }), el("td", { text: l.regiao || "—" }), el("td", { text: l.pais || "—" }),
      el("td", {}, el("span", { class: l.problemas.length ? "pendente" : "bem", text: l.problemas.length ? l.problemas.join("; ") : sim ? "Configuração" : "Rever" })),
    )));
  }

  // ---------- PDF de performance ----------

  $("abrir-pdf").addEventListener("click", () => $("escolher-pdf").click());
  $("escolher-pdf").addEventListener("change", (e) => {
    if (e.target.files[0]) abrirPdf(e.target.files[0]);
    e.target.value = "";
  });
  $("retirar-pdf").addEventListener("click", () => {
    perf = null;
    escolhas.O1 = false;
    escolhas.O3 = false;
    desenharPerformance();
    desenharSeccoes();
  });

  async function abrirPdf(ficheiro) {
    if (!dados) return mostrarErro("Abra primeiro o Excel do modelo.", "O PDF de performance junta-se depois, na página da carteira.");
    document.body.classList.add("a-ler");
    await new Promise((r) => setTimeout(r, 50));
    try {
      const r = await Performance.lerPerformance(new Uint8Array(await ficheiro.arrayBuffer()), pdfjsLib);
      if (!r.performance) return aviso("PDF não usado: " + r.erros.join(" "));
      const ref = dados.meta.data_referencia.valor, pos = r.performance.data_posicao;
      if (ref && pos && ref !== pos)
        r.avisos.unshift(`O PDF é de ${dataPt(pos)} e o Excel de ${dataPt(ref)}. Confirme que são da mesma data.`);
      r.rec = Performance.reconciliar(r.composicao, dados);
      perf = r;
      escolhas.O1 = true;
      escolhas.O3 = Boolean(r.composicao);
      desenharPerformance();
      desenharSeccoes();
    } catch (err) {
      console.error(err);
      aviso("Não foi possível ler o PDF: " + err.message);
    } finally {
      document.body.classList.remove("a-ler");
    }
  }

  function desenharPerformance() {
    $("perf-lido").hidden = !perf;
    $("perf-ajuda").hidden = Boolean(perf);
    if (!perf) return;
    const P = perf.performance, p = (v) => (v > 0 ? "+" : "") + R.pct(v / 100);
    const medidas = [["No ano (YTD)", P.ytd], ["Último ano", P.ultimo_ano], ["Anualizado", P.anualizado],
      [`Acumulado desde ${P.inicio}`, P.acumulado], ...(P.outras || []).map((o) => [o.rotulo, o.valor])]
      .filter(([, v]) => v !== null && v !== undefined);
    $("perf-numeros").replaceChildren(...medidas.map(([rot, v]) => el("div", {}, el("dt", { text: rot }), el("dd", { text: p(v) }))));
    const rec = perf.rec, avisos = [...perf.avisos];
    if (rec && rec.fora.length) {
      const soma = rec.fora.reduce((a, f) => a + (f.valor || 0), 0);
      const peso = rec.total_pdf ? ` (${R.pct(soma / rec.total_pdf)} do total do PDF)` : "";
      avisos.unshift(`No PDF e não no Excel: ${rec.fora.map((f) => `${f.nome} (${f.grupo}, ${R.nf(f.valor || 0, 2)} €)`).join("; ")}${peso}. `
        + "Fica fora dos cálculos do modelo (pesos, concentração, stress); o relatório assinala-o.");
    }
    if (rec && rec.so_no_excel.length)
      avisos.push(`No Excel e não encontrado no PDF pelo nome: ${rec.so_no_excel.join("; ")}. Confirme.`);
    $("perf-avisos").replaceChildren(...avisos.map((t) => el("p", {}, el("span", { class: "pendente", text: t }))));
    const g = P.graficos, figs = [["evolucao", "Evolução histórica da carteira"], ["acumulada", "Rentabilidade acumulada no período"]];
    $("perf-graficos").replaceChildren(...figs.filter(([k]) => g[k]).map(([k, t]) =>
      el("figure", {}, el("figcaption", { text: t }), el("img", { src: g[k].data, alt: t }))));
    const comp = perf.composicao;
    const ativos = comp ? comp.linhas.filter((l) => l.tipo === "ativo").length : 0;
    const tot = comp ? comp.linhas.find((l) => l.tipo === "total") : null;
    $("perf-composicao").textContent = comp
      ? `Composição por ativo: ${ativos} ativos, valor atual de ${tot && tot.va_eur !== null ? R.nf(tot.va_eur, 2) + " €" : "valor por confirmar"}. Disponível como secção do relatório.`
      : "";
    $("perf-origem").textContent = `Lido do ${P.fonte}. Método: ${P.metodo}. O nome e a conta do PDF não são lidos.`;
  }

  // ---------- folha do relatório ----------

  function desenharSeccoes() {
    const ext = externosBase();
    const sug = R.seccoesSugeridas(dados, ext);
    $("seccoes").replaceChildren(...R.SECCOES.map((s) => {
      const bloqueada = s.externo && !ext[s.externo];
      const id = "sec-" + s.cod;
      const caixa = el("input", { type: "checkbox", id });
      caixa.checked = Boolean(escolhas[s.cod]);
      caixa.disabled = Boolean(bloqueada);
      caixa.addEventListener("change", () => { escolhas[s.cod] = caixa.checked; });
      const regra = el("span", { class: "regra" }, s.regra + ". ");
      if (!bloqueada) regra.append(el("span", { class: sug[s.cod] ? "sim" : "", text: sug[s.cod] ? "Sugerida para esta carteira." : "Não sugerida para esta carteira." }));
      else regra.append(s.externo === "performance" ? "Disponível depois de juntar o PDF de performance." : "Ainda não disponível nesta página.");
      return el("li", { class: bloqueada ? "bloqueada" : "" }, caixa, el("label", { for: id, text: s.nome }), regra);
    }));
    $("fixas").textContent = "Incluídas sempre: " + R.FIXAS.join(", ").toLowerCase().replace(/^./, (x) => x.toUpperCase()) + ".";
  }

  function desenharTemas() {
    $("temas").replaceChildren(...temas.map((t, i) => {
      const area = el("textarea", { rows: "2", "aria-label": `Tema ${i + 1}` });
      area.value = t[1];
      area.addEventListener("input", () => { temas[i][1] = area.value; });
      const tirar = el("button", { class: "tirar", type: "button", "aria-label": `Retirar tema ${i + 1}`, text: "✕" });
      tirar.addEventListener("click", () => { temas.splice(i, 1); desenharTemas(); });
      return el("li", {}, el("span", { class: "sinal", "aria-hidden": "true", text: t[0] }), area, tirar);
    }));
    $("mais-tema").disabled = temas.length >= 6;
  }

  $("mais-tema").addEventListener("click", () => {
    temas.push(["?", ""]);
    desenharTemas();
    const areas = $("temas").querySelectorAll("textarea");
    areas[areas.length - 1].focus();
  });
  $("repor-temas").addEventListener("click", () => {
    temas = R.temasSugeridos(dados, escolhas);
    desenharTemas();
  });

  // Código de cliente: só letras, números, _ e -; em maiúsculas.
  function codigoLimpo() {
    return $("codigo").value.trim().toUpperCase().replace(/[^A-Z0-9_*-]/g, "");
  }
  function atualizarNome() {
    $("nome-ficheiro").textContent = R.nomeFicheiro(codigoLimpo() || null);
  }
  $("codigo").addEventListener("input", atualizarNome);

  // ---------- colar posições da plataforma ----------

  let colagem = null;
  const fmtEur = (v) => (Number.isFinite(v) ? R.nf(v, 2) : "—");

  $("colar").addEventListener("paste", (e) => {
    e.preventDefault(); // o texto colado não fica na caixa: só a tabela lida, já sem ligações
    const cd = e.clipboardData;
    try {
      colagem = Posicoes.lerColagem(cd.getData("text/plain"), cd.getData("text/html"));
      mostrarColagem();
    } catch (err) {
      colagem = null;
      ["passo-rever", "passo-modelo", "passo-final"].forEach((id) => { $(id).hidden = true; });
      mostrarErro("Não foi possível ler a tabela colada.", err.message);
    }
  });

  function mostrarColagem() {
    esconderErro();
    const c = colagem;
    const problemas = c.linhas.filter((l) => !l.ok).length;
    const partes = [`${c.linhas.length} posições, ${fmtEur(c.soma)} €.`];
    if (!c.avisos.length) partes.push("A soma coincide com o Total da tabela.");
    $("resumo-colagem").replaceChildren(...partes.map((t) => t + " "),
      ...c.avisos.map((t) => el("span", { class: "pendente", text: t + " " })),
      ...(problemas ? [el("span", { class: "pendente", text: `${problemas} linha(s) por confirmar: ficam assinaladas no Excel (coluna J).` })] : []));
    $("linhas-colagem").replaceChildren(...c.linhas.map((l) => el("tr", {},
      el("td", { text: l.nome }), el("td", { text: l.isin || l.isin_apresentado || "—" }),
      el("td", { class: "num", text: fmtEur(l.valor_eur) }),
      el("td", {}, l.notas.length ? el("span", { class: l.ok ? "bem" : "pendente", text: l.notas.join(" ") }) : el("span", { class: "bem", text: "Confere" })),
    )));
    if (c.data_referencia) $("data-colar").value = c.data_referencia;
    if (!$("codigo-colar").value && $("codigo").value) $("codigo-colar").value = $("codigo").value;
    $("passo-rever").hidden = false;
    $("passo-modelo").hidden = false;
    $("passo-final").hidden = true;
    $("colar").placeholder = `Tabela lida (${c.linhas.length} posições). Para trocar, cole de novo aqui.`;
  }

  $("criar-modelo").addEventListener("click", () => $("modelo-colar").click());
  $("modelo-colar").addEventListener("change", async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f || !colagem) return;
    const liqTxt = $("liquidez-colar").value.trim();
    const liquidez = liqTxt ? Posicoes.numPt(liqTxt) : null;
    if (liqTxt && !Number.isFinite(liquidez)) { $("estado-modelo").textContent = "A liquidez não é um número (ex.: 16.802,00)."; return; }
    const codigo = $("codigo-colar").value.trim().toUpperCase().replace(/[^A-Z0-9_*-]/g, "") || null;
    $("estado-modelo").textContent = "A preencher o modelo…";
    $("criar-modelo").disabled = true;
    await new Promise((r) => setTimeout(r, 50));
    try {
      const bytes = await Posicoes.preencherModelo(new Uint8Array(await f.arrayBuffer()), colagem,
        { codigo, liquidez, data_referencia: $("data-colar").value || null }, JSZip);
      const nome = Posicoes.nomeModelo(codigo);
      descarregar(new Blob([bytes], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }), nome);
      $("estado-modelo").textContent = `Excel criado: ${nome}. Veja as transferências do browser.`;
      $("passo-final").hidden = false;
      if (codigo) $("codigo").value = codigo;
    } catch (err) {
      console.error(err);
      $("estado-modelo").textContent = "Não foi possível criar o Excel: " + err.message;
    } finally {
      $("criar-modelo").disabled = false;
    }
  });

  // ---------- simular carteira (cliente novo) ----------
  // Perfis e carteiras-modelo vêm da configuração do banco embutida na página (window.SIMULACAO);
  // a página neutra não tem nenhuma e começa com a tabela vazia. Ver DOCS/SIMULACAO.md.

  const CFG = window.SIMULACAO || null;
  const MOEDAS = ["EUR", "USD", "GBP", "CHF", "JPY"];
  let simLinhas = [], simMistura = {};
  const numPct = (t) => { const v = Posicoes.numPt(String(t).replace("%", "")); return Number.isFinite(v) ? v / 100 : NaN; };
  const txtPct = (f) => (Number.isFinite(f) ? R.nf(f * 100, 2).replace(/,?0+$/, "") : "");

  function perfilSim() { return CFG ? CFG.perfis.find((p) => p.id === $("sim-perfil").value) || null : null; }
  function cfgComMistura() {
    if (!CFG) return null;
    const cm = { ...CFG.carteiras_modelo };
    for (const [id, frs] of Object.entries(simMistura)) cm[id] = { mistura: Object.entries(frs) };
    return { ...CFG, carteiras_modelo: cm };
  }

  function iniciarSimulacao() {
    const sel = $("sim-perfil");
    if (!CFG) {
      sel.replaceChildren(el("option", { value: "", text: "Sem perfis nesta página" }));
      sel.disabled = true;
      $("sim-origem").textContent = "Esta página não tem carteiras-modelo: acrescente os produtos à mão.";
    } else {
      sel.replaceChildren(el("option", { value: "", text: "Escolha o perfil" }),
        ...CFG.perfis.map((p) => el("option", { value: p.id, text: p.nome + (p.subtitulo ? ` (${p.subtitulo})` : "") })));
    }
    $("sim-data").value = new Date().toISOString().slice(0, 10);
    desenharSimulacao();
  }

  function carregarPerfil() {
    const pf = perfilSim();
    $("sim-perfil-desc").textContent = pf ? `${pf.descricao || ""}${pf.pontuacao ? ` Pontuação do questionário: ${pf.pontuacao[0]} a ${pf.pontuacao[1]}.` : ""}` : "";
    const def = pf && CFG.carteiras_modelo[pf.id];
    // Mistura de carteiras-modelo: proporções editáveis (ex.: Moderado = Conservador + Equilibrado).
    if (def && def.mistura && !simMistura[pf.id]) simMistura[pf.id] = Object.fromEntries(def.mistura);
    const mx = $("sim-mistura");
    mx.hidden = !(def && def.mistura);
    if (def && def.mistura) {
      const nome = (id) => (CFG.perfis.find((p) => p.id === id) || { nome: id }).nome;
      mx.replaceChildren(el("span", { text: "Mistura:" }), ...Object.entries(simMistura[pf.id]).map(([base, f]) => {
        const inp = el("input", { value: txtPct(f), inputmode: "decimal", "aria-label": `Peso de ${nome(base)} na mistura` });
        inp.addEventListener("change", () => {
          const v = numPct(inp.value);
          if (!(v >= 0 && v <= 1)) { inp.value = txtPct(simMistura[pf.id][base]); return; }
          const outras = Object.keys(simMistura[pf.id]).filter((b) => b !== base);
          simMistura[pf.id][base] = v;
          if (outras.length === 1) simMistura[pf.id][outras[0]] = Math.round((1 - v) * 1e6) / 1e6;
          carregarPerfil();
        });
        return el("label", {}, inp, ` % ${nome(base)}`);
      }));
    }
    simLinhas = pf ? (Simulacao.carteiraModelo(cfgComMistura(), pf.id) || []) : [];
    let origem = "";
    if (pf && CFG) {
      const fontes = [...new Set(simLinhas.map((l) => l.fonte).filter(Boolean).flatMap((f) => f.split(" + ")))];
      origem = `Carteira-modelo: ${fontes.join(" + ") || CFG.fonte}.`;
      if (CFG.carteiras_modelo_data) {
        const dias = (Date.now() - new Date(CFG.carteiras_modelo_data + (CFG.carteiras_modelo_data.length === 7 ? "-01" : ""))) / 864e5;
        if (dias > 120) origem += ` Atenção: as carteiras-modelo têm mais de 120 dias (${CFG.carteiras_modelo_data}); confirme se ainda estão em vigor.`;
      }
      if (simLinhas.some((l) => l.isin_estado)) origem += " Os ISIN são candidatos: confirme a classe na plataforma.";
    }
    $("sim-origem").textContent = origem;
    desenharSimulacao();
  }

  // Redesenha a tabela (perfil novo, linha acrescentada ou retirada). As edições numa célula só
  // atualizam valores e resumo (atualizarSimulacao), para o cursor não saltar ao mudar de campo.
  let simValores = [];
  function desenharSimulacao() {
    const campo = (l, k, attrs = {}) => {
      const inp = el("input", { value: k === "peso" ? txtPct(l.peso) : l[k] || "", ...attrs });
      inp.addEventListener("change", () => {
        if (k === "peso") l.peso = numPct(inp.value);
        else l[k] = k === "isin" ? inp.value.trim().toUpperCase() : inp.value.trim();
        atualizarSimulacao();
      });
      return inp;
    };
    const escolha = (l, k, opcoes) => {
      const s = el("select", { "aria-label": k }, ...opcoes.map((o) => el("option", { value: o, text: o })));
      s.value = l[k] || "";
      s.addEventListener("change", () => { l[k] = s.value; atualizarSimulacao(); });
      return s;
    };
    simValores = [];
    $("sim-linhas").replaceChildren(...simLinhas.map((l, i) => {
      const tirar = el("button", { class: "ligacao", type: "button", text: "×", "aria-label": `Retirar ${l.nome || "linha"}` });
      tirar.addEventListener("click", () => { simLinhas.splice(i, 1); desenharSimulacao(); });
      return el("tr", {},
        el("td", {}, campo(l, "nome", { "aria-label": "Produto", title: l.nome || "" })),
        el("td", {}, l.classe === "Liquidez" && !l.isin ? el("span", { class: "bem", text: "—" }) : campo(l, "isin", { "aria-label": "ISIN", spellcheck: "false" })),
        el("td", {}, escolha(l, "moeda", MOEDAS)),
        el("td", {}, escolha(l, "classe", Simulacao.CLASSES)),
        el("td", { class: "num" }, campo(l, "peso", { inputmode: "decimal", "aria-label": "Percentagem" })),
        (simValores[i] = el("td", { class: "num", text: "—" })),
        el("td", {}, tirar));
    }));
    return atualizarSimulacao();
  }

  function atualizarSimulacao() {
    const total = Posicoes.numPt($("sim-total").value);
    simLinhas.forEach((l, i) => {
      if (simValores[i]) simValores[i].textContent = Number.isFinite(total) && Number.isFinite(l.peso) ? R.nf(total * l.peso, 2) : "—";
    });
    const v = Simulacao.verificar({ total, linhas: simLinhas }, perfilSim());
    const soma = simLinhas.reduce((a, l) => a + (Number(l.peso) || 0), 0);
    const cls = Object.entries(v.por_classe).sort((a, b) => b[1] - a[1]).map(([c, f]) => `${c} ${txtPct(f)}%`).join(", ");
    $("sim-resumo").textContent = simLinhas.length ? `${simLinhas.length} linhas, ${txtPct(soma)}% no total. ${cls ? cls + "." : ""}` : "Sem produtos.";
    $("sim-problemas").replaceChildren(...[...v.erros, ...v.avisos].map((t) => el("p", {}, el("span", { class: "pendente", text: t }))));
    $("sim-criar").disabled = Boolean(v.erros.length);
    return v;
  }

  $("sim-perfil").addEventListener("change", carregarPerfil);
  $("sim-total").addEventListener("change", atualizarSimulacao);
  $("sim-mais").addEventListener("click", () => { simLinhas.push({ nome: "", isin: "", moeda: "EUR", classe: "Ações", peso: NaN }); desenharSimulacao(); });
  $("sim-liquidez").addEventListener("click", () => { simLinhas.push({ nome: "Liquidez", isin: null, moeda: "EUR", classe: "Liquidez", peso: NaN }); desenharSimulacao(); });
  $("sim-criar").addEventListener("click", () => $("sim-modelo").click());
  $("sim-modelo").addEventListener("change", async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    const total = Posicoes.numPt($("sim-total").value), pf = perfilSim();
    const v = atualizarSimulacao();
    if (v.erros.length) return;
    const codigo = $("sim-codigo").value.trim().toUpperCase().replace(/[^A-Z0-9_*-]/g, "") || null;
    $("sim-estado").textContent = "A preencher o modelo…";
    $("sim-criar").disabled = true;
    await new Promise((r) => setTimeout(r, 50));
    try {
      const m = Simulacao.paraModelo({ total, linhas: simLinhas }, pf);
      const data = $("sim-data").value || null;
      const extras = { codigo, liquidez: m.liquidez ?? 0, data_referencia: data, origem: "simulacao", bases: CFG && CFG.bases,
        perfil: pf ? pf.nome : null };
      const bytes = await Posicoes.preencherModelo(new Uint8Array(await f.arrayBuffer()),
        { linhas: m.linhas, total: m.total, data_referencia: data }, extras, JSZip);
      const nome = Posicoes.nomeModelo(codigo).replace("_Modelo_", "_Simulacao_");
      descarregar(new Blob([bytes], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }), nome);
      // Fundos que continuam fora da Base ativos (nem no modelo, nem na configuração): a IA tem de os classificar.
      const res = extras.bases_resultado, porClassificar = res.fora;
      $("sim-estado").textContent = `Excel criado: ${nome}. Veja as transferências do browser.`
        + (res.ativos.length ? ` ${res.ativos.length} fundo(s) das carteiras-modelo acrescentado(s) às bases do modelo.` : "");
      $("sim-ia").hidden = !porClassificar.length;
      $("sim-ia-lista").textContent = porClassificar.join(", ");
      $("sim-final").hidden = false;
      if (codigo) $("codigo").value = codigo;
    } catch (err) {
      console.error(err);
      $("sim-estado").textContent = "Não foi possível criar o Excel: " + err.message;
    } finally {
      $("sim-criar").disabled = false;
    }
  });
  iniciarSimulacao();

  // ---------- dados das factsheets dos fundos (YTM, duration, moeda-base, cobertura) ----------
  // A IA que edita o Excel pode não pesquisar na internet: o pedido vai para uma conversa com
  // pesquisa e a tabela devolvida é escrita aqui no modelo e no relatório. Ver APP/src/fichas.js.

  function desenharFichas() {
    const f = Fichas.emFalta(dados);
    const faltam = f.filter((x) => x.falta.length);
    $("bloco-fichas").hidden = !f.length;
    if (!f.length) return;
    const obr = f.filter((x) => x.obrig), comMetricas = obr.filter((x) => !x.falta.includes("YTM") && !x.falta.includes("duration"));
    $("fichas-estado").textContent = faltam.length
      ? `${faltam.length} de ${f.length} fundos e ETF com dados por completar`
        + (obr.length ? ` (YTM e duration em ${comMetricas.length} de ${obr.length} de obrigações e monetário)` : "") + ": "
        + faltam.map((x) => `${R.curto(x.nome)} (${x.falta.join(", ")})`).join("; ") + "."
      : `Os ${f.length} fundos e ETF têm moeda-base e cobertura` + (obr.length ? ", e os de obrigações têm YTM e duration." : ".");
    $("fichas-prompt").value = Fichas.promptFichas((faltam.length ? faltam : f).map((x) => ({ isin: x.isin, nome: x.nome })));
  }

  $("fichas-copiar").addEventListener("click", async () => {
    const t = $("fichas-prompt");
    try {
      // Alguns browsers ficam à espera de autorização sem responder: ao fim de 1,5 s, mostrar o texto.
      await Promise.race([navigator.clipboard.writeText(t.value),
        new Promise((_, nao) => setTimeout(() => nao(new Error("sem resposta")), 1500))]);
      $("fichas-copiado").textContent = "Copiado. Cole na conversa do Copilot.";
    } catch {
      // Sem acesso à área de transferência (ficheiro local em alguns browsers): mostrar para copiar à mão.
      t.hidden = false; t.select();
      $("fichas-copiado").textContent = "Selecionado: prima Ctrl+C.";
    }
  });

  $("fichas-tabela").addEventListener("input", () => {
    const { registos, avisos } = Fichas.lerTabela($("fichas-tabela").value);
    const naCarteira = new Set(dados.posicoes.map((p) => p.isin));
    fichasLidas = registos.filter((r) => naCarteira.has(r.isin) && Object.keys(r.valores).length);
    const fora = registos.filter((r) => !naCarteira.has(r.isin)).map((r) => r.isin);
    const rotulos = { moeda_base: "moeda-base", cobertura: "cobertura", distribuicao: "acumulação", ytm: "YTM",
      duration: "duration", tipo_duration: "tipo", rating: "rating", data: "data" };
    const mostrar = (k, v) => (k === "ytm" ? R.pct(v, 2) : k === "duration" ? R.nf(v, 1) + " anos" : k === "data" ? v.split("-").reverse().join("/") : v);
    $("fichas-previa").replaceChildren(
      ...(registos.length ? [el("table", { class: "verificacoes" },
        el("thead", {}, el("tr", {}, el("th", { text: "ISIN" }), el("th", { text: "O que vai ser escrito" }), el("th", { text: "Verificação" }))),
        el("tbody", {}, ...registos.map((r) => el("tr", {},
          el("td", { text: r.isin }),
          el("td", { text: Object.entries(r.valores).filter(([k]) => k !== "fonte").map(([k, v]) => `${rotulos[k]} ${mostrar(k, v)}`).join(" · ") || "—" }),
          el("td", {}, ...(naCarteira.has(r.isin) ? [] : [el("span", { class: "pendente", text: "não está na carteira " }) ]),
            ...r.avisos.map((a) => el("span", { class: "pendente", text: a + " " })),
            ...(naCarteira.has(r.isin) && !r.avisos.length ? [el("span", { class: "bem", text: "ok" })] : []))))))] : []),
      ...avisos.map((a) => el("p", {}, el("span", { class: "pendente", text: a }))),
      ...(fora.length ? [el("p", { class: "ajuda", text: `Ignorados por não estarem na carteira: ${fora.join(", ")}.` })] : []));
    $("fichas-aplicar").hidden = !fichasLidas.length;
    $("fichas-final").textContent = "";
  });

  $("fichas-aplicar").addEventListener("click", async () => {
    if (!atual || !fichasLidas.length) return;
    $("fichas-aplicar").disabled = true;
    $("fichas-final").textContent = "A escrever no modelo…";
    try {
      const res = await Fichas.aplicarNoModelo(atual.bytes, fichasLidas, JSZip);
      const nome = Posicoes.nomeModelo(codigoLimpo() || null);
      descarregar(new Blob([res.bytes], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }), nome);
      // O relatório usa já os valores novos: mesmos dados no livro lido e nova extração.
      Fichas.aplicarNoLivro(atual.livro, fichasLidas, XLSX);
      const d = Extrator.extrair(atual.livro, window.CONTRATO, XLSX);
      Object.assign(d.meta, { ficheiro: dados.meta.ficheiro, ficheiro_sha256: await sha256(res.bytes), extraido_em: new Date().toISOString().slice(0, 19) });
      dados = d;
      atual.bytes = res.bytes;
      mostrarCarteira(atual.nome);
      $("fichas-tabela").value = "";
      $("fichas-previa").replaceChildren();
      $("fichas-aplicar").hidden = true;
      $("fichas-final").textContent = `Escrito para ${res.escritos.length} fundo(s)`
        + (res.semLinha.length ? `; sem linha na Base Fundos ETF: ${res.semLinha.join(", ")}` : "")
        + `. O relatório já usa estes dados. Excel descarregado (${nome}): abra-o, deixe calcular e grave, para os guardar.`;
    } catch (err) {
      console.error(err);
      $("fichas-final").textContent = "Não foi possível escrever no modelo: " + err.message;
    } finally {
      $("fichas-aplicar").disabled = false;
    }
  });

  // ---------- gerar e guardar ----------

  function externosBase() {
    if (!perf) return { ...dados.externos };
    const ext = { ...dados.externos, performance: perf.performance };
    if (perf.composicao) ext.composicao_ativos = { ...perf.composicao, fonte: perf.performance.fonte };
    if (perf.rec && perf.rec.fora.length) ext.fora_da_analise = { linhas: perf.rec.fora, total_pdf: perf.rec.total_pdf };
    return ext;
  }

  function externosAtuais() {
    const perfil = $("perfil").value.trim();
    return {
      ...externosBase(),
      perfil_mifid: perfil || null,
      temas_reuniao: temas.filter((t) => t[1].trim()).map((t) => [t[0], t[1].trim()]),
    };
  }

  function avisoCodigo() {
    $("estado-gerar").textContent = codigoLimpo()
      ? ""
      : "Sem código de cliente: o ficheiro fica com CÓDIGO_CLIENTE. Preencha o código antes de gerar.";
  }
  $("codigo").addEventListener("input", avisoCodigo);

  $("gerar").addEventListener("click", async () => {
    if (!dados) return;
    const botao = $("gerar");
    botao.disabled = true;
    $("estado-gerar").textContent = "A gerar o PowerPoint…";
    await new Promise((r) => setTimeout(r, 50));
    try {
      const codigo = codigoLimpo() || null;
      const pres = GeradorPPTX.construir(PptxGenJS, dados, window.MARCA, externosAtuais(), codigo, escolhas);
      const nome = R.nomeFicheiro(codigo);
      const bytes = await GeradorPPTX.ficheiro(pres, JSZip);
      descarregar(new Blob([bytes], { type: "application/vnd.openxmlformats-officedocument.presentationml.presentation" }), nome);
      $("estado-gerar").textContent = `PowerPoint gerado: ${nome}. Veja as transferências do browser.`;
    } catch (err) {
      console.error(err);
      $("estado-gerar").textContent = "Não foi possível gerar o PowerPoint: " + err.message;
    } finally {
      botao.disabled = false;
    }
  });

  $("guardar-dados").addEventListener("click", () => {
    if (!dados) return;
    const saida = {
      ...dados,
      externos: externosAtuais(),
      escolhas: { codigo: codigoLimpo() || null, seccoes: { ...escolhas } },
    };
    const nome = R.nomeFicheiro(codigoLimpo() || null).replace(/\.pptx$/, "_dados.json");
    descarregar(new Blob([JSON.stringify(saida, null, 1)], { type: "application/json" }), nome);
  });

  function descarregar(blob, nome) {
    const url = URL.createObjectURL(blob);
    const a = el("a", { href: url, download: nome });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }
})();
