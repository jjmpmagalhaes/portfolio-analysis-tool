/*
 * Monta a aplicação num único ficheiro HTML, sem dependências externas.
 *
 *   node APP/build.js
 *       -> APP/dist/Relatorio_Carteira.html, com a marca neutra (vai para o repositório).
 *   node APP/build.js --marca <pasta_da_marca> --saida <ficheiro.html> [--simulacao <config.json>]
 *       -> página com a marca de uma instituição. A saída tem de ficar FORA do repositório.
 *          --simulacao junta os perfis e as carteiras-modelo do banco (ficheiro fora do repositório).
 *
 * O contrato de dados vem de RELATORIO/contrato_dados_v1.json e a marca neutra de
 * RELATORIO/marcas/neutra (fontes únicas, partilhadas com o Python).
 */
const fs = require("fs");
const path = require("path");

const SRC = path.join(__dirname, "src");
const RAIZ = path.resolve(__dirname, "..");

function argumento(nome) {
  const i = process.argv.indexOf(nome);
  return i > 0 ? process.argv[i + 1] : null;
}
const pastaMarca = path.resolve(argumento("--marca") || path.join(RAIZ, "RELATORIO", "marcas", "neutra"));
let saida = argumento("--saida");
if (argumento("--marca") || argumento("--simulacao")) {
  if (!saida) throw new Error("Com --marca ou --simulacao, indique --saida <ficheiro.html> fora do repositório.");
  saida = path.resolve(saida);
  if (!path.relative(RAIZ, saida).startsWith("..")) throw new Error("A página com marca ou configuração do banco não pode ficar dentro do repositório.");
} else {
  saida = path.join(__dirname, "dist", "Relatorio_Carteira.html");
}

// Tamanho real de uma imagem PNG ou JPEG, para recortar sem deformar.
function dimensoes(buf) {
  if (buf.readUInt32BE(0) === 0x89504e47) return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
  let i = 2;
  while (i < buf.length) {
    const marca = buf[i + 1], tam = buf.readUInt16BE(i + 2);
    if (marca >= 0xc0 && marca <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marca)) return { w: buf.readUInt16BE(i + 7), h: buf.readUInt16BE(i + 5) };
    i += 2 + tam;
  }
  throw new Error("Formato de imagem não suportado (use PNG ou JPEG).");
}

const marca = JSON.parse(fs.readFileSync(path.join(pastaMarca, "marca.json"), "utf8"));
for (const [nome, rel] of Object.entries(marca.imagens || {})) {
  const buf = fs.readFileSync(path.join(pastaMarca, rel));
  const tipo = /\.png$/i.test(rel) ? "image/png" : "image/jpeg";
  marca.imagens[nome] = { data: `data:${tipo};base64,${buf.toString("base64")}`, ...dimensoes(buf) };
}

// Impede que um "</script" dentro do código feche a etiqueta antes do tempo.
const seguro = (js) => js.replace(/<\/script/gi, "<\\/script");
const contrato = JSON.parse(fs.readFileSync(path.join(RAIZ, "RELATORIO", "contrato_dados_v1.json"), "utf8"));

let html = fs.readFileSync(path.join(SRC, "index.html"), "utf8");
html = html.replace(/<!-- INLINE:(.+?) -->/g, (_, ficheiro) =>
  `<script>\n${seguro(fs.readFileSync(path.join(SRC, ficheiro), "utf8"))}\n</script>`);
html = html.replace("<!-- CONTRATO -->", `<script>window.CONTRATO = ${seguro(JSON.stringify(contrato))};</script>`);
html = html.replace("<!-- MARCA -->", `<script>window.MARCA = ${seguro(JSON.stringify(marca))};</script>`);
// Perfis e carteiras-modelo para a simulação: do banco (fora do repositório) ou nenhum na página neutra.
const cfgSim = argumento("--simulacao") ? JSON.parse(fs.readFileSync(path.resolve(argumento("--simulacao")), "utf8")) : null;
html = html.replace("<!-- SIMULACAO -->", `<script>window.SIMULACAO = ${seguro(JSON.stringify(cfgSim))};</script>`);

if (/<!-- (INLINE|CONTRATO|MARCA|SIMULACAO)/.test(html)) throw new Error("Ficou uma marca por substituir.");
fs.mkdirSync(path.dirname(saida), { recursive: true });
fs.writeFileSync(saida, html);
console.log(`Gravado ${saida} (marca: ${marca.nome}, ${(Buffer.byteLength(html) / 1024).toFixed(0)} KB)`);
