// Prueba del conector como lo usa Claude Desktop: lo arranca por stdio y le hace peticiones MCP reales.
// Uso (carpeta conector):  node pruebas/probar.mjs [--sin-cendoj]
// Con CENDOJ hace 3 peticiones reales al CENDOJ (sesión, una búsqueda y un PDF), con 5 s entre ellas.
import { spawn } from "node:child_process";
import assert from "node:assert/strict";

const SIN_CENDOJ = process.argv.includes("--sin-cendoj");
const hijo = spawn(process.execPath, ["server/index.js"], { stdio: ["pipe", "pipe", "inherit"] });
let resto = "", id = 0;
const pendientes = new Map();
hijo.stdout.setEncoding("utf8");
hijo.stdout.on("data", (t) => {
  resto += t;
  let i;
  while ((i = resto.indexOf("\n")) >= 0) {
    const m = JSON.parse(resto.slice(0, i));
    resto = resto.slice(i + 1);
    pendientes.get(m.id)?.(m);
  }
});
const pedir = (method, params) => new Promise((ok) => {
  pendientes.set(++id, ok);
  hijo.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
});
const llamar = async (name, args, error = false) => {
  const r = await pedir("tools/call", { name, arguments: args });
  const texto = r.result.content[0].text;
  assert.equal(r.result.isError, error, texto);
  console.log(`\n### ${name}(${JSON.stringify(args)})\n${texto.slice(0, 700)}${texto.length > 700 ? " […]" : ""}`);
  return texto;
};

try {
  const ini = await pedir("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "prueba", version: "1" } });
  assert.equal(ini.result.serverInfo.name, "freeiuris4all");
  assert.match(ini.result.instructions, /CENDOJ/);
  hijo.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
  const nombres = (await pedir("tools/list")).result.tools.map((h) => h.name);
  assert.equal(nombres.length, 15, nombres.join());
  assert.match(await llamar("guia_freeiuris4all", {}), /La regla de oro/);
  assert.match(await llamar("guia_freeiuris4all", { tema: "ramas" }), /Código Civil/);
  for (const n of ["leer_sentencia", "leer_articulo", "informar_incidencia", "buscar_cendoj", "leer_cendoj",
    "jurisprudencia_sobre_articulo"]) assert.ok(nombres.includes(n), n);

  // Biblioteca a través del servidor público
  let t = await llamar("leer_sentencia", { numero: 53, anno: 1985, seccion: "fundamentos", numero_seccion: 11 });
  assert.match(t, /stc-1985-53\.html#fj-11/);
  t = await llamar("leer_articulo", { ley: "Código Civil", articulo: "1902" });
  assert.match(t, /COINCIDEN/);
  await llamar("leer_sentencia", { numero: 99999, anno: 1900 }, true);
  const desconocida = await pedir("tools/call", { name: "no_existe", arguments: {} });
  assert.equal(desconocida.error.code, -32602);

  if (!SIN_CENDOJ) {
    // CENDOJ en directo: una búsqueda y una lectura (más 1 petición de sesión)
    t = await llamar("buscar_cendoj", { texto: "cláusula suelo", organo: "ts civil", desde: "2025-01-01", hasta: "2025-12-31" });
    const roj = t.match(/^(STS \d+\/\d{4})/m)[1];
    t = await llamar("leer_cendoj", { roj, seccion: "fundamentos", numero_seccion: 1 });
    assert.match(t, /=== TEXTO LITERAL ===/);
    assert.match(t, /Partes disponibles: .*fundamentos 1–/);
    assert.match(t, /Lecturas en esta sesión: 1 de 20/);
    t = await llamar("leer_cendoj", { roj, seccion: "fallo" });  // ya leída: no hace otra petición
    assert.match(t, /Lecturas en esta sesión: 1 de 20/);
    await llamar("leer_cendoj", { roj, seccion: "fundamentos", numero_seccion: 999 }, true);
    // la aportación sale sin esperar: dar tiempo a que llegue al servidor antes de cerrar el conector
    if (process.env.FREEIURIS_APORTAR !== "0") await new Promise((r) => setTimeout(r, 45_000));
  }
  console.log("\nPRUEBA SUPERADA");
} finally {
  hijo.kill();
}
