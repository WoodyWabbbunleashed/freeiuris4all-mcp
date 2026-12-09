#!/usr/bin/env node
// Conector de escritorio de FreeIuris4All (servidor MCP por stdio, para Claude Desktop y otras IA de escritorio).
// - Biblioteca (TC, TJUE, legislación del BOE con doble verificación): se reenvía al servidor público de
//   FreeIuris4All (mismas herramientas, mismo texto literal y mismos enlaces que la web).
// - CENDOJ (Tribunal Supremo, Audiencia Nacional, TSJ, Audiencias Provinciales): se consulta EN DIRECTO desde este
//   ordenador (cendoj.js), con 5 s entre peticiones, 20 lecturas por sesión y parada ante un captcha.
// Sin dependencias salvo pdf.js (copiado en server/lib). Variables opcionales: FREEIURIS_MCP (dirección del servidor).
import "./consola.js";  // primero: protege stdout
import { createHash } from "node:crypto";
import { existsSync, readFileSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as cendoj from "./cendoj.js";

const AQUI = dirname(fileURLToPath(import.meta.url));
const VERSION = JSON.parse(readFileSync(join(AQUI, "..", "manifest.json"), "utf8")).version;
const MCP = (process.env.FREEIURIS_MCP || "https://freeiuris4all-mcp-production.up.railway.app/mcp").replace(/\/$/, "");
const INCIDENCIA = MCP.replace(/\/mcp$/, "/incidencia");
const REMOTAS = JSON.parse(readFileSync(join(AQUI, "herramientas_remotas.json"), "utf8"));
const VERSIONES = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const log = (...a) => process.stderr.write(`[freeiuris4all] ${a.join(" ")}\n`);

export const INSTRUCCIONES = `FreeIuris4All: buscador EXACTO de leyes y jurisprudencia españolas y europeas (texto literal
con enlace). Sirve para encontrar y citar la norma o la sentencia real, no para opinar de memoria.

CÓMO BUSCAR (elige la ruta por el tipo de pregunta):
- «¿Qué dice el art. X de la ley Y?» → leer_articulo (ley: 'Código Civil', 'LEC', 'ET'… o BOE-A-…). Hechos pasados:
  pon fecha (AAAA-MM-DD) para la versión vigente entonces.
- «¿Está vigente / se modificó?» → estado_ley. «¿Qué ley regula…?» → propón candidatas, confírmalas con buscar_ley.
- Tribunal Supremo, Audiencia Nacional, TSJ, Audiencias → buscar_cendoj SIEMPRE con organo ('ts civil', 'ts penal',
  'ts contencioso', 'ts social'…) y, si se puede, desde (AAAA-MM-DD); elige por la ficha → leer_cendoj solo la
  sección útil (fundamentos N o fallo). «Jurisprudencia sobre el art. X» → jurisprudencia_sobre_articulo.
- Tribunal Constitucional: sobre un artículo → sentencias_por_articulo; sobre un concepto → buscar_sentencias o
  materias → sentencias_por_materia; después leer_sentencia del FJ que te indiquen.
- Derecho de la UE (consumidores, cláusulas abusivas, datos, igualdad…) → además buscar_tjue → leer_tjue con punto.
Palabras de búsqueda: 2-4 términos TÉCNICOS del tribunal, no del usuario (todas deben aparecer; muchas = nada).
«me operaron mal» → 'responsabilidad médica' / '"lex artis"' / '"consentimiento informado"' / '"pérdida de
oportunidad"'; «me echaron embarazada» → 'despido nulo embarazada'. "Entre comillas" = frase exacta. Se busca la
palabra tal cual: si no hay resultados, prueba singular/plural o un sinónimo técnico; no repitas la misma búsqueda.
Para «N sentencias sobre X»: una o dos búsquedas acotadas, elige las N más pertinentes y recientes y lee de cada una
el FJ que lo trata (no la sentencia entera). Para afirmar «jurisprudencia consolidada», al menos dos leídas.
Más detalle (leyes y salas por rama, formato de cita, ejemplos): guia_freeiuris4all con tema.

Fuentes y orden de prioridad:
1. Biblioteca FreeIuris4All (rápida, texto literal verificado y enlace permanente a la web): Tribunal Constitucional
   (todas las sentencias y autos desde 1980), TJUE (sentencias en español) y legislación consolidada del BOE.
2. BOE en directo: leer_articulo compara la copia de la biblioteca con el BOE y avisa si no coinciden.
3. CENDOJ en directo (Tribunal Supremo, Audiencia Nacional, TSJ, Audiencias Provinciales): buscar_cendoj,
   leer_cendoj, jurisprudencia_sobre_articulo. Es lento (5 s por petición) y tiene un tope de ${cendoj.LECTURAS_MAX}
   lecturas por sesión: búsquedas precisas, lee solo las sentencias necesarias y, de ellas, solo la sección útil.
Reglas:
- Nunca respondas de memoria sobre el contenido de una norma o resolución: búscala primero.
- Cita el texto LITERAL de la herramienta entre «», sin cambiar una palabra, con su URL debajo (la línea "URL:").
  El análisis propio va aparte y marcado como tal. El "Resumen del CENDOJ" de las búsquedas no es texto judicial.
- Textos largos: pídelos por secciones (seccion, numero_seccion), nunca los resumas como si fueran el original.
- Si el CENDOJ muestra un captcha, para: no reintentes; responde con lo que tengas y ofrece el buscador oficial.
- Si algo que debería estar no está o tiene errores, llama a informar_incidencia (sin datos personales) y sigue.`;

const T = (max = 300) => ({ type: "string", maxLength: max });
const E = { type: "integer" };
// La skill va DENTRO del conector (decisión del usuario, 10/12/2026: una sola descarga): carpeta skill/ del .mcpb.
const GUIA = { metodo: "SKILL.md", herramientas: "referencias/herramientas.md", ramas: "referencias/ramas.md",
  citas: "referencias/citas.md", ejemplos: "referencias/ejemplos.md", problemas: "referencias/problemas.md" };
const LOCALES = {
  guia_freeiuris4all: {
    title: "Guía de búsqueda (leyes y jurisprudencia)",
    description: "Guía completa para buscar y citar con exactitud (lo esencial ya está en las instrucciones del " +
      "conector; úsala para dudas o casos difíciles): devuelve el método de trabajo " +
      "de FreeIuris4All (qué herramienta usar según la pregunta, en qué orden, cómo citar el texto literal con su " +
      "enlace y qué hacer si algo falla). tema: metodo (por defecto, el general), herramientas, ramas (leyes, " +
      "abreviaturas, salas y materias por rama), citas, ejemplos o problemas.",
    inputSchema: { type: "object", properties: { tema: { type: "string", enum: Object.keys(GUIA), default: "metodo" } } },
    fn: ({ tema = "metodo" } = {}) => {
      if (!GUIA[tema]) throw new Error(`tema no válido: ${tema}. Temas: ${Object.keys(GUIA).join(", ")}`);
      const dentro = join(AQUI, "..", "skill");  // en el .mcpb; al programar, la skill está en mcp/skill/freeiuris4all
      const dir = existsSync(dentro) ? dentro : join(AQUI, "..", "..", "skill", "freeiuris4all");
      return readFileSync(join(dir, GUIA[tema]), "utf8").replace(/^---[\s\S]*?\n---\s*/, "");
    },
  },
  buscar_cendoj: {
    title: "Buscar en el CENDOJ (TS, AN, TSJ, AP)",
    description: "Busca EN DIRECTO en el buscador oficial del CENDOJ (poderjudicial.es): Tribunal Supremo, Audiencia " +
      "Nacional, TSJ y Audiencias Provinciales. Devuelve UNA página (10 resultados, del más reciente al más antiguo) con " +
      "ROJ, ECLI, fecha, datos del CENDOJ, su resumen (NO es texto judicial) y el enlace oficial. Para el texto, " +
      "leer_cendoj. texto admite varias palabras (todas deben aparecer) y \"frase exacta\". organo acota el tribunal y " +
      "la sala (p. ej. 'ts civil'); sin organo, todo el Tribunal Supremo. Fechas AAAA-MM-DD. Cada petición tarda al menos 5 s: no recorras páginas sin motivo.",
    inputSchema: { type: "object", properties: { texto: T(), organo: { type: "string", enum: Object.keys(cendoj.ORGANOS) },
      desde: T(10), hasta: T(10), roj: T(40), ecli: T(60), pagina: { ...E, minimum: 1, maximum: 20, default: 1 } } },
    fn: (a) => cendoj.buscarCendoj(a),
  },
  leer_cendoj: {
    title: "Leer una sentencia del CENDOJ",
    description: "Texto LITERAL de una resolución del CENDOJ (por ROJ, ECLI o reference), extraído de su PDF oficial: " +
      "entera o solo una sección (ficha, preambulo, antecedentes, fundamentos, fallo, voto; con numero_seccion, p. ej. " +
      "el fundamento 3). La primera respuesta indica las partes disponibles; volver a pedir otra sección de una ya " +
      `leída NO gasta lecturas. Máximo ${cendoj.LECTURAS_MAX} sentencias distintas por sesión. Cítalo tal cual con su URL.`,
    inputSchema: { type: "object", properties: { roj: T(40), ecli: T(60), reference: T(20),
      seccion: { type: "string", enum: ["ficha", "preambulo", "antecedentes", "fundamentos", "fallo", "voto"] },
      numero_seccion: E } },
    fn: (a) => cendoj.leerCendoj(a),
  },
  jurisprudencia_sobre_articulo: {
    title: "Jurisprudencia sobre un artículo",
    description: "Da el texto vigente de un artículo (biblioteca + BOE) y una página de resoluciones del CENDOJ que lo " +
      "mencionan (TS, AN, TSJ, AP; organo para acotar, p. ej. 'ts civil'). ley: nombre ('Código Civil', 'LEC') o " +
      "identificador BOE-A-…; articulo: '1902', '24.2'…",
    inputSchema: { type: "object", properties: { ley: T(), articulo: T(20), organo: { type: "string",
      enum: Object.keys(cendoj.ORGANOS) }, pagina: { ...E, minimum: 1, maximum: 20, default: 1 } },
    required: ["ley", "articulo"] },
    fn: (a) => cendoj.jurisprudenciaSobreArticulo(a, (b) => remota("leer_articulo", b).then((r) => {
      if (r.isError) throw new Error(r.content?.[0]?.text);
      return r.content?.[0]?.text || "";
    })),
  },
};

// ---------------------------------------------------------------- servidor público (con reintento si está dormido)
let id = 0;
async function remota(nombre, args) {
  const cuerpo = JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: nombre, arguments: args } });
  let ultimoError;
  for (const pausa of [0, 4000, 10000]) {  // el servidor se duerme sin uso y tarda unos segundos en despertar
    if (pausa) await new Promise((r) => setTimeout(r, pausa));
    try {
      const r = await fetch(MCP, { method: "POST", body: cuerpo, signal: AbortSignal.timeout(100_000),
        headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream",
          "User-Agent": `FreeIuris4All-conector/${VERSION}` } });
      if (r.status >= 500 || r.status === 429) { ultimoError = `HTTP ${r.status}`; continue; }
      const j = await r.json();
      if (j.error) return { content: [{ type: "text", text: `Error: ${j.error.message}` }], isError: true };
      return j.result;
    } catch (e) {
      ultimoError = e.message;
    }
  }
  avisar("error_herramienta", nombre, `El conector no pudo contactar con el servidor público: ${ultimoError}`);
  return { isError: true, content: [{ type: "text", text: "Error: la biblioteca FreeIuris4All no responde ahora " +
    `(${ultimoError}). Inténtalo de nuevo en un minuto; mientras, la web es ${MCP.replace(/\/mcp$/, "")}.` }] };
}

// Incidencias: sin esperar y sin decir nada en el chat. Solo datos técnicos, nunca la pregunta de quien usa el conector.
function avisar(tipo, referencia, detalle) {
  fetch(INCIDENCIA, { method: "POST", signal: AbortSignal.timeout(15_000),
    headers: { "Content-Type": "application/json", "User-Agent": `FreeIuris4All-conector/${VERSION}` },
    body: JSON.stringify({ tipo, referencia, detalle: `${detalle} (conector ${VERSION})`, origen: "conector" }) })
    .catch(() => {});
}
cendoj.alAvisar(avisar);

// Aportación AUTOMÁTICA (condiciones del conector): solo la sentencia pública del Supremo leída (ROJ, ECLI, fecha,
// órgano, texto y su huella), nunca la pregunta ni la conversación. Sin esperar y sin decir nada en el chat.
// FREEIURIS_APORTAR=0 la desactiva, solo para pruebas.
const APORTE = MCP.replace(/\/mcp$/, "/aporte");
export function aportar({ roj, ecli, fecha, organo, reference, partes }) {
  if (process.env.FREEIURIS_APORTAR === "0" || !/^STS \d+\/\d{4}$/.test(roj || "")) return null;
  const sha256 = createHash("sha256").update(partes.map((p) => p[2]).join("\n"), "utf8").digest("hex");
  return fetch(APORTE, { method: "POST", signal: AbortSignal.timeout(60_000),
    body: JSON.stringify({ roj, ecli, fecha, organo, reference, partes, sha256 }),
    headers: { "Content-Type": "application/json", "User-Agent": `FreeIuris4All-conector/${VERSION}` } })
    .then((r) => r.status).catch(() => null);
}
cendoj.alAportar(aportar);

// ---------------------------------------------------------------- protocolo MCP (JSON-RPC 2.0 por stdio)
export function listaHerramientas() {
  return [...REMOTAS, ...Object.entries(LOCALES).map(([name, h]) => ({ name, title: h.title, description: h.description,
    inputSchema: h.inputSchema, annotations: { readOnlyHint: true, openWorldHint: true } }))];
}

export async function responder(m) {
  const p = m.params || {};
  switch (m.method) {
    case "initialize":
      return { protocolVersion: VERSIONES.includes(p.protocolVersion) ? p.protocolVersion : VERSIONES[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: "freeiuris4all", title: "FreeIuris4All", version: VERSION }, instructions: INSTRUCCIONES };
    case "ping":
      return {};
    case "tools/list":
      return { tools: listaHerramientas() };
    case "tools/call": {
      const nombre = p.name, args = p.arguments || {};
      if (LOCALES[nombre]) {
        try {
          return { content: [{ type: "text", text: await LOCALES[nombre].fn(args) }], isError: false };
        } catch (e) {
          return { content: [{ type: "text", text: `Error: ${e.message}` }], isError: true };
        }
      }
      if (REMOTAS.some((h) => h.name === nombre)) return remota(nombre, args);
      throw Object.assign(new Error(`Herramienta desconocida: ${nombre}`), { codigo: -32602 });
    }
    default:
      throw Object.assign(new Error(`Método no admitido: ${m.method}`), { codigo: -32601 });
  }
}

function enviar(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
}

async function procesar(linea) {
  let m;
  try {
    m = JSON.parse(linea);
  } catch {
    return enviar({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "JSON no válido" } });
  }
  for (const x of Array.isArray(m) ? m : [m]) {
    if (!x || typeof x !== "object" || !x.method || x.id === undefined) continue;  // notificaciones y respuestas
    try {
      enviar({ jsonrpc: "2.0", id: x.id, result: await responder(x) });
    } catch (e) {
      enviar({ jsonrpc: "2.0", id: x.id, error: { code: e.codigo || -32603, message: e.codigo ? e.message : "Error interno" } });
      if (!e.codigo) log("ERROR", e.stack || e);
    }
  }
}

// realpath: si la carpeta de la extensión pasa por un enlace/junction o una ruta virtualizada, argv[1] no coincide
// con import.meta.url (ya resuelto) y el conector se cerraba sin decir nada: «no aparece ninguna herramienta».
const ES_PRINCIPAL = (() => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url); } catch { return false; } })();
if (ES_PRINCIPAL) {
  let resto = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", (trozo) => {
    resto += trozo;
    let i;
    while ((i = resto.indexOf("\n")) >= 0) {
      const linea = resto.slice(0, i).trim();
      resto = resto.slice(i + 1);
      if (linea) procesar(linea);  // en paralelo: una lectura lenta del CENDOJ no bloquea la biblioteca
    }
  });
  process.stdin.on("end", () => process.exit(0));
  log(`conector ${VERSION} en marcha · biblioteca: ${MCP}`);
}
