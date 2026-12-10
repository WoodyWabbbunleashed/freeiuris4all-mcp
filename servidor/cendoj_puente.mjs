// Puente entre el servidor web (Python) y el lector del CENDOJ del conector (../conector/server/cendoj.js): el mismo
// código, los mismos límites (5 s entre peticiones, se para ante el captcha) y el mismo texto que en Claude de ordenador.
// Protocolo: una línea JSON por petición en stdin {id, herramienta, args}; una línea JSON por respuesta en stdout
// {id, ok, texto}. El tope de lecturas lo fija FREEIURIS_LECTURAS_MAX; cendoj_remoto.py reinicia el puente cada día.
import "../conector/server/consola.js";  // primero: stdout es solo para las respuestas (pdf.js escribe avisos)
import { createHash } from "node:crypto";
import { createInterface } from "node:readline";
import * as cendoj from "../conector/server/cendoj.js";

const PUERTO = process.env.PORT || "8000";

// Incidencias: mismo formato que incidencias.py en el registro de Railway (solo datos técnicos).
cendoj.alAvisar((tipo, referencia, detalle) =>
  console.error("INCIDENCIA " + JSON.stringify({ tipo, referencia, detalle: `${detalle} (servidor web)`, origen: "servidor" })));

// Aportación: como el conector, solo la sentencia pública del Supremo leída, nunca la pregunta; al /aporte de este servidor.
cendoj.alAportar(({ roj, ecli, fecha, organo, reference, partes }) => {
  if (!/^STS \d+\/\d{4}$/.test(roj || "")) return null;
  const sha256 = createHash("sha256").update(partes.map((p) => p[2]).join("\n"), "utf8").digest("hex");
  return fetch(`http://127.0.0.1:${PUERTO}/aporte`, { method: "POST", signal: AbortSignal.timeout(60_000),
    body: JSON.stringify({ roj, ecli, fecha, organo, reference, partes, sha256 }),
    headers: { "Content-Type": "application/json", "User-Agent": "FreeIuris4All-servidor-web" } })
    .then((r) => r.status).catch(() => null);
});

const HERRAMIENTAS = {
  buscar_cendoj: (a) => cendoj.buscarCendoj(a),
  leer_cendoj: (a) => cendoj.leerCendoj(a),
  // el texto del artículo lo antepone cendoj_remoto.py (lo tiene el propio servidor)
  jurisprudencia_sobre_articulo: (a) => cendoj.jurisprudenciaSobreArticulo(a, async () => ""),
};

const responder = (id, ok, texto) => process.stdout.write(JSON.stringify({ id, ok, texto }) + "\n");

createInterface({ input: process.stdin }).on("line", async (linea) => {
  let m;
  try { m = JSON.parse(linea); } catch { return; }
  const fn = HERRAMIENTAS[m.herramienta];
  if (!fn) return responder(m.id, false, `Herramienta desconocida: ${m.herramienta}`);
  try {
    responder(m.id, true, await fn(m.args || {}));
  } catch (e) {
    responder(m.id, false, e.message);
  }
});
