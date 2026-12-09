/*
 * Monta a aplicação num único ficheiro HTML, sem dependências externas.
 * Uso: node APP/build.js   ->  APP/dist/Relatorio_Carteira.html
 * O contrato de dados vem de RELATORIO/contrato_dados_v1.json (fonte única).
 */
const fs = require("fs");
const path = require("path");

const SRC = path.join(__dirname, "src");
const RAIZ = path.resolve(__dirname, "..");
const SAIDA = path.join(__dirname, "dist", "Relatorio_Carteira.html");

// Impede que um "</script" dentro do código feche a etiqueta antes do tempo.
const seguro = (js) => js.replace(/<\/script/gi, "<\\/script");

let html = fs.readFileSync(path.join(SRC, "index.html"), "utf8");
html = html.replace(/<!-- INLINE:(.+?) -->/g, (_, ficheiro) =>
  `<script>\n${seguro(fs.readFileSync(path.join(SRC, ficheiro), "utf8"))}\n</script>`);
const contrato = fs.readFileSync(path.join(RAIZ, "RELATORIO", "contrato_dados_v1.json"), "utf8");
html = html.replace("<!-- CONTRATO -->", `<script>window.CONTRATO = ${seguro(JSON.stringify(JSON.parse(contrato)))};</script>`);

if (/<!-- (INLINE|CONTRATO)/.test(html)) throw new Error("Ficou uma marca por substituir.");
fs.mkdirSync(path.dirname(SAIDA), { recursive: true });
fs.writeFileSync(SAIDA, html);
console.log(`Gravado ${path.relative(RAIZ, SAIDA)} (${(html.length / 1024).toFixed(0)} KB)`);
