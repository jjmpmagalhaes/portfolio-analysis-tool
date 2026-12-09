/*
 * Verificador: o extrator JavaScript tem de dar o mesmo resultado que o extrator Python.
 * Uso: node APP/tests/comparar_extrator.js
 * Requer Python com openpyxl (RELATORIO/extrair.py).
 */
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const XLSX = require("../vendor/xlsx.full.min.js");
const { extrair, lerLivro, ExcelNaoCalculado } = require("../src/extrair.js");

const RAIZ = path.resolve(__dirname, "..", "..");
const FIX = path.join(RAIZ, "TESTES", "FIXTURES");
const contrato = JSON.parse(fs.readFileSync(path.join(RAIZ, "RELATORIO", "contrato_dados_v1.json"), "utf8"));
const IGNORAR = new Set(["meta.ficheiro", "meta.ficheiro_sha256", "meta.extraido_em"]);

function python(ficheiro) {
  const codigo = "import json,sys; from RELATORIO.extrair import extrair; print(json.dumps(extrair(sys.argv[1]), ensure_ascii=False))";
  return JSON.parse(execFileSync("python3", ["-c", codigo, ficheiro], { cwd: RAIZ, maxBuffer: 64 << 20 }).toString());
}

function diferencas(a, b, caminho = "", out = []) {
  if (IGNORAR.has(caminho)) return out;
  if (typeof a === "number" && typeof b === "number") {
    if (Math.abs(a - b) > 1e-9 * Math.max(1, Math.abs(a))) out.push(`${caminho}: python=${a} js=${b}`);
  } else if (a && b && typeof a === "object" && typeof b === "object") {
    const chaves = new Set([...Object.keys(a), ...Object.keys(b)]);
    for (const k of chaves) diferencas(a[k], b[k], caminho ? `${caminho}.${k}` : k, out);
  } else if (a !== b && !(a == null && b == null)) {
    out.push(`${caminho}: python=${JSON.stringify(a)} js=${JSON.stringify(b)}`);
  }
  return out;
}

let falhas = 0;
const ficheiros = fs.readdirSync(FIX).filter((f) => f.endsWith(".xlsx")).sort();
for (const f of ficheiros) {
  const caminho = path.join(FIX, f);
  const js = extrair(lerLivro(fs.readFileSync(caminho), XLSX, contrato), contrato, XLSX);
  const dif = diferencas(python(caminho), js);
  if (dif.length) {
    falhas++;
    console.log(`FALHOU  ${f}  (${dif.length} diferenças)`);
    dif.slice(0, 15).forEach((d) => console.log("   " + d));
  } else console.log(`OK      ${f}`);
}

// O modelo vazio tem de ser recusado.
try {
  extrair(lerLivro(fs.readFileSync(path.join(RAIZ, "MODELOS", "Modelo_Diagnostico_Carteira_v11.3_RevRankingISIN.xlsx")), XLSX, contrato), contrato, XLSX);
  console.log("FALHOU  modelo por calcular não foi recusado");
  falhas++;
} catch (e) {
  console.log(e instanceof ExcelNaoCalculado ? "OK      modelo por calcular recusado" : "FALHOU  erro inesperado: " + e.message);
  if (!(e instanceof ExcelNaoCalculado)) falhas++;
}

console.log(falhas ? `\n${falhas} falha(s)` : `\nTodos iguais ao Python (${ficheiros.length} carteiras).`);
process.exit(falhas ? 1 : 0);
