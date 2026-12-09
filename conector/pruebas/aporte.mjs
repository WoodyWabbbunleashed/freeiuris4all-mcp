// Prueba SIN red de la aportación del conector: un servidor local recoge el envío y el servidor público (Python,
// servidor/aportes.py comprobar) lo da por bueno: misma huella SHA-256 en Node y en Python, ROJ/ECLI coherentes.
// Uso (carpeta conector):  node pruebas/aporte.mjs
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";

const recibidos = [];
const http = createServer((req, res) => {
  let b = "";
  req.on("data", (t) => (b += t));
  req.on("end", () => { recibidos.push({ url: req.url, cuerpo: b }); res.writeHead(200).end("{}"); });
}).listen(0, "127.0.0.1");
await new Promise((ok) => http.on("listening", ok));
process.env.FREEIURIS_MCP = `http://127.0.0.1:${http.address().port}/mcp`;
const { aportar } = await import("../server/index.js");

const partes = [["ficha", null, "Roj: STS 1234/2025 - ECLI:ES:TS:2025:1234"],
  ["ficha", null, "Órgano: Tribunal Supremo. Sala de lo Civil Sede: Madrid"],
  ["fundamentos", 1, "PRIMERO.- Según el artículo 1902 del Código Civil, «quien causa daño» repara. ".repeat(30)],
  ["fallo", null, "FALLAMOS: Desestimar el recurso. ñ € — “comillas”"]];
const d = { roj: "STS 1234/2025", ecli: "ECLI:ES:TS:2025:1234", fecha: "03/02/2025",
  organo: "Tribunal Supremo. Sala de lo Civil Sede: Madrid", reference: "11223344", partes };

assert.equal(await aportar(d), 200);
assert.equal(recibidos.length, 1);
assert.equal(recibidos[0].url, "/aporte");
const enviado = JSON.parse(recibidos[0].cuerpo);
assert.deepEqual(Object.keys(enviado).sort(), ["ecli", "fecha", "organo", "partes", "reference", "roj", "sha256"]);

// Solo sentencias del Supremo; FREEIURIS_APORTAR=0 lo desactiva
assert.equal(aportar({ ...d, roj: "SAP 1234/2025" }), null);
process.env.FREEIURIS_APORTAR = "0";
assert.equal(aportar(d), null);
assert.equal(recibidos.length, 1);
http.close();

// El servidor público lo acepta (misma huella calculada en Python)
const py = execFileSync("python", ["-c", "import sys, json; sys.path.insert(0, 'servidor'); import aportes; " +
  "a = aportes.comprobar(json.loads(sys.stdin.read())); print(a['id'], a['fecha'])"],
  { cwd: new URL("../..", import.meta.url), input: recibidos[0].cuerpo, encoding: "utf8" });
assert.equal(py.trim(), "STS-1234-2025 2025-02-03");
console.log("PRUEBA SUPERADA (aportación del conector aceptada por el servidor)");
