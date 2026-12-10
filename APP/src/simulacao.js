/*
 * Simulação de carteira para clientes novos (v1.5). Ver DOCS/SIMULACAO.md.
 *
 * A configuração (perfis de risco e carteiras-modelo) é do banco e fica FORA do repositório; é embutida
 * na página BiG ao montar. O repositório só tem um exemplo fictício (TESTES/FIXTURES/SIMULACAO_config_ficticia.json).
 *
 * Os cálculos continuam a ser os do Excel validado: esta parte só monta a carteira simulada
 * (montante total + percentagens), verifica-a e prepara as linhas para preencher o modelo limpo.
 */
(function (raiz) {
  "use strict";

  const CLASSES = ["Ações", "Obrigações", "Liquidez", "Misto", "Alternativos", "Imobiliário", "Outros"];
  const isinValido = (raiz.Posicoes || (typeof require !== "undefined" ? require("./posicoes.js") : {})).isinValido;
  const r2 = (v) => Math.round(v * 100) / 100;
  const pctTxt = (v) => `${(Math.round(v * 1000) / 10).toLocaleString("pt-PT", { minimumFractionDigits: 0, maximumFractionDigits: 1 })}%`;

  /* Carteira-modelo de um perfil. Pode ser uma lista de produtos ou uma mistura de outras carteiras-modelo:
     { mistura: [["conservador", 0.5], ["equilibrado", 0.5]] }. Na mistura, o mesmo produto (mesmo ISIN, ou
     mesmo nome se não houver ISIN) soma os pesos. Devolve [{nome, isin, moeda, classe, peso, fonte}] ou null. */
  function carteiraModelo(cfg, id, _visto = new Set()) {
    const def = (cfg.carteiras_modelo || {})[id];
    if (!def) return null;
    if (Array.isArray(def)) return def.map((l) => ({ ...l }));
    if (_visto.has(id)) throw new Error(`Mistura circular na carteira-modelo ${id}.`);
    _visto.add(id);
    const out = [];
    for (const [base, frac] of def.mistura || []) {
      for (const l of carteiraModelo(cfg, base, _visto) || []) {
        const chave = l.isin || l.nome;
        const ja = out.find((x) => (x.isin || x.nome) === chave);
        const peso = Math.round(l.peso * frac * 1e6) / 1e6;
        if (ja) { ja.peso = Math.round((ja.peso + peso) * 1e6) / 1e6; if (l.fonte && !ja.fonte.includes(l.fonte)) ja.fonte += " + " + l.fonte; }
        else out.push({ ...l, peso, fonte: l.fonte || "" });
      }
    }
    return out;
  }

  /* Confirma a estrutura da configuração. Devolve a lista de problemas (vazia se estiver bem). */
  function validarConfig(cfg) {
    const p = [];
    if (!cfg || !Array.isArray(cfg.perfis) || !cfg.perfis.length) return ["A configuração não tem perfis."];
    if (!cfg.fonte || !cfg.data) p.push("A configuração tem de indicar a fonte e a data.");
    const ids = new Set();
    for (const pf of cfg.perfis) {
      if (!pf.id || !pf.nome) p.push("Há um perfil sem id ou sem nome.");
      if (ids.has(pf.id)) p.push(`Perfil repetido: ${pf.id}.`);
      ids.add(pf.id);
      for (const [cl, lim] of Object.entries(pf.limites || {})) {
        if (!CLASSES.includes(cl)) p.push(`${pf.nome}: classe desconhecida nos limites («${cl}»).`);
        if (!Array.isArray(lim) || lim.length !== 2 || !(lim[0] <= lim[1])) p.push(`${pf.nome}: limite de ${cl} inválido.`);
      }
      const modelo = carteiraModelo(cfg, pf.id);
      if (modelo) {
        const v = verificar({ total: 100000, linhas: modelo }, pf);
        for (const e of v.erros) p.push(`Carteira-modelo ${pf.nome}: ${e}`);
      }
    }
    return p;
  }

  /* Verifica uma carteira simulada contra o perfil.
     sim = { total, linhas: [{ nome, isin, moeda, classe, peso }] }  (peso em fração; liquidez: classe «Liquidez», sem ISIN)
     -> { erros, avisos, por_classe } ; erros impedem preencher o modelo. */
  function verificar(sim, perfil) {
    const erros = [], avisos = [];
    if (!(Number(sim.total) > 0)) erros.push("Indique o montante total.");
    const linhas = sim.linhas || [];
    if (!linhas.length) erros.push("A carteira não tem produtos.");
    const soma = linhas.reduce((a, l) => a + (Number(l.peso) || 0), 0);
    if (Math.abs(soma - 1) > 0.0001) erros.push(`As percentagens somam ${pctTxt(soma)}; têm de somar 100%.`);
    const vistos = new Set();
    linhas.forEach((l, i) => {
      const n = l.nome || `linha ${i + 1}`;
      if (!(Number(l.peso) > 0)) erros.push(`${n}: percentagem em falta ou nula.`);
      if (!CLASSES.includes(l.classe)) erros.push(`${n}: classe de ativos em falta.`);
      if (l.classe === "Liquidez" && !l.isin) return;
      if (!l.isin || !isinValido(String(l.isin).trim().toUpperCase())) erros.push(`${n}: ISIN inválido ou em falta.`);
      else if (vistos.has(l.isin)) erros.push(`${n}: ISIN repetido.`);
      vistos.add(l.isin);
      if (!l.moeda) erros.push(`${n}: moeda em falta.`);
    });
    const por_classe = {};
    for (const l of linhas) if (CLASSES.includes(l.classe)) por_classe[l.classe] = (por_classe[l.classe] || 0) + (Number(l.peso) || 0);
    if (perfil && perfil.limites) {
      for (const [cl, [min, max]] of Object.entries(perfil.limites)) {
        const v = por_classe[cl] || 0;
        if (v < min - 1e-9) avisos.push(`${cl}: ${pctTxt(v)}, abaixo do mínimo do perfil ${perfil.nome} (${pctTxt(min)}).`);
        if (v > max + 1e-9) avisos.push(`${cl}: ${pctTxt(v)}, acima do máximo do perfil ${perfil.nome} (${pctTxt(max)}).`);
      }
    }
    return { erros, avisos, por_classe };
  }

  /* Linhas para Posicoes.preencherModelo: valor = total × percentagem, em cêntimos; o arredondamento
     vai para a maior linha, para os valores somarem exatamente o total. A liquidez vai à parte. */
  function paraModelo(sim, perfil) {
    const total = Number(sim.total);
    const comValor = sim.linhas.map((l) => ({ ...l, valor: r2(total * l.peso) }));
    const dif = r2(total - comValor.reduce((a, l) => a + l.valor, 0));
    if (dif) comValor.reduce((a, b) => (b.valor > a.valor ? b : a)).valor = r2(comValor.reduce((a, b) => (b.valor > a.valor ? b : a)).valor + dif);
    const titulos = comValor.filter((l) => !(l.classe === "Liquidez" && !l.isin));
    const liquidez = r2(comValor.filter((l) => l.classe === "Liquidez" && !l.isin).reduce((a, l) => a + l.valor, 0));
    return {
      linhas: titulos.map((l) => ({
        nome: l.nome, isin: String(l.isin).trim().toUpperCase(), moeda: l.moeda, quantidade: null, custo: null,
        valor_eur: l.valor, variacao: null, ticker: null,
        notas: ["Simulação ilustrativa: sem quantidade, custo nem variação."],
        origem_txt: `Simulação: ${pctTxt(l.peso)} de ${total.toLocaleString("pt-PT")} €`
          + (perfil ? `; perfil ${perfil.nome}` : "") + (l.fonte ? `; ${l.fonte}` : "") + ".",
      })),
      liquidez: liquidez || null,
      total: r2(titulos.reduce((a, l) => a + l.valor, 0)),
    };
  }

  const api = { CLASSES, carteiraModelo, validarConfig, verificar, paraModelo };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Simulacao = api;
})(typeof window !== "undefined" ? window : globalThis);
