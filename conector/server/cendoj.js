// Consulta EN DIRECTO del buscador oficial del CENDOJ (poderjudicial.es), desde el ordenador de quien usa el conector:
// Tribunal Supremo, Audiencia Nacional, Tribunales Superiores de Justicia y Audiencias Provinciales.
// Traducción a JavaScript de FreeIuris4All/mcp/cendoj.py, con los mismos límites (no se pueden quitar con argumentos):
// - 5 s como mínimo entre dos peticiones (robots.txt del CENDOJ: Crawl-delay 5).
// - Como mucho LECTURAS_MAX sentencias leídas por sesión; cada llamada, UNA búsqueda (una página) o UNA lectura.
// - Si el CENDOJ muestra su captcha ("Control · Descargas masivas"), se PARA y no pide nada más en esta sesión.
//   Nunca se resuelve ni se esquiva un captcha.
// - Nada se guarda en disco: lo leído se recuerda solo en memoria mientras el conector está abierto.
import { parrafosPdf } from "./pdf.js";
import { partesTs } from "./ts.js";

const S = "https://www.poderjudicial.es/search/";
const PAUSA = 5000;
// 20 en el conector de cada usuario; el servidor web (servidor/cendoj_puente.mjs) fija su propio tope diario compartido.
export const LECTURAS_MAX = parseInt(process.env.FREEIURIS_LECTURAS_MAX || "20", 10) || 20;
const POR_PAGINA = 10;
const MAX_TEXTO = 100_000;  // caracteres por respuesta; si no cabe, se pide por secciones
const CABECERAS = { "User-Agent": "FreeIuris4All-conector/1.0 (+https://freeiurisesp-3fec0.web.app)",
  "Referer": S + "indexAN.jsp", "Accept-Language": "es-ES,es;q=0.9" };
export const AVISO_CAPTCHA = "El CENDOJ ha mostrado su control de descargas (captcha). El conector se ha parado y no " +
  "hará más peticiones al CENDOJ en esta sesión. La sentencia se puede consultar directamente en el buscador oficial: " +
  "https://www.poderjudicial.es/search/indexAN.jsp";

// Órgano -> [base del CENDOJ, códigos TIPOORGANOPUB] (= cendoj.py)
export const ORGANOS = {
  "ts": ["TS", "11|12|13|14|15|16"], "ts civil": ["TS", "11"], "ts penal": ["TS", "12"],
  "ts contencioso": ["TS", "13"], "ts social": ["TS", "14"], "ts militar": ["TS", "15"],
  "an": ["AN", "22|2264|23|24|25|26|27|28|29"], "an penal": ["AN", "22"], "an apelacion": ["AN", "2264"],
  "an contencioso": ["AN", "23"], "an social": ["AN", "24"],
  "tsj": ["AN", "31|31201202|33|34"], "tsj civil y penal": ["AN", "31"], "tsj contencioso": ["AN", "33"],
  "tsj social": ["AN", "34"], "ap": ["AN", "37|38"],
};

let ultima = 0, sesion = false, parado = false;
const cookies = new Map();
const leidas = new Map();  // reference -> {partes, roj, ecli, fecha, organo}
const refs = new Map();    // ROJ / ECLI en mayúsculas -> {reference, enlace}
export let avisar = () => {};  // index.js la cambia: informa de incidencias (sin datos de quien pregunta)
export function alAvisar(f) { avisar = f; }
export let aportar = () => {};  // index.js la cambia: aporta a la web la sentencia pública leída (nunca la consulta)
export function alAportar(f) { aportar = f; }
export const estado = () => ({ leidas: leidas.size, parado });

const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const norm = (t) => (t || "").toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "").split(/\s+/).filter(Boolean).join(" ");
// Entidades HTML que usa el CENDOJ (las con nombre: letras acentuadas, º, comillas…; &amp; la última)
const ENTIDADES = { quot: '"', apos: "'", lt: "<", gt: ">", nbsp: " ", ordm: "º", ordf: "ª", deg: "°", middot: "·",
  laquo: "«", raquo: "»", ldquo: "“", rdquo: "”", lsquo: "‘", rsquo: "’", hellip: "…", ndash: "–", mdash: "—",
  iexcl: "¡", iquest: "¿", euro: "€", sect: "§", copy: "©", uuml: "ü", Uuml: "Ü", ntilde: "ñ", Ntilde: "Ñ",
  ccedil: "ç", Ccedil: "Ç" };
for (const v of "aeiou") {
  for (const [s, m] of [["acute", "́"], ["grave", "̀"], ["uml", "̈"], ["circ", "̂"]]) {
    ENTIDADES[v + s] ??= (v + m).normalize("NFC");
    ENTIDADES[v.toUpperCase() + s] ??= (v.toUpperCase() + m).normalize("NFC");
  }
}
const desHtml = (t) => t.replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
  .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
  .replace(/&([a-zA-Z]+);/g, (x, n) => (n === "amp" ? x : ENTIDADES[n] ?? x)).replace(/&amp;/g, "&");
const limpio = (f) => desHtml(f.replace(/<[^>]+>/g, " ")).split(/\s+/).filter(Boolean).join(" ");

// Una petición cada vez (las llamadas de la IA pueden llegar a la vez): cola de promesas.
let cola = Promise.resolve();
function pedir(url, datos) {
  const p = cola.then(() => pedirAhora(url, datos));
  cola = p.catch(() => {});
  return p;
}

async function pedirAhora(url, datos) {
  if (parado) throw new Error(AVISO_CAPTCHA);
  if (!sesion) { sesion = true; await pedirAhora(S + "indexAN.jsp"); }  // la primera vez, la cookie de sesión
  const falta = ultima + PAUSA - Date.now();
  if (falta > 0) await espera(falta);
  let cuerpo;
  try {
    const r = await fetch(url, {
      method: datos ? "POST" : "GET",
      headers: { ...CABECERAS, ...(cookies.size ? { Cookie: [...cookies].map(([k, v]) => `${k}=${v}`).join("; ") } : {}),
        ...(datos ? { "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8" } : {}) },
      body: datos ? new URLSearchParams(datos).toString() : undefined,
      signal: AbortSignal.timeout(120_000), redirect: "follow",
    });
    for (const c of r.headers.getSetCookie?.() ?? []) {
      const [par] = c.split(";");
      const i = par.indexOf("=");
      if (i > 0) cookies.set(par.slice(0, i).trim(), par.slice(i + 1).trim());
    }
    cuerpo = Buffer.from(await r.arrayBuffer());
    if (!r.ok && !cuerpo.length) throw new Error(`HTTP ${r.status}`);
  } catch (e) {
    throw new Error(`No se pudo conectar con el CENDOJ (${e.message}). Comprueba la conexión a internet.`);
  } finally {
    ultima = Date.now();
  }
  // La página normal del buscador carga "captcha.css": se buscan las marcas de la página del captcha en sí
  if (cuerpo.subarray(0, 4).toString() !== "%PDF"
      && /captchacontent|frmauthenticatecaptcha|Descargas masivas/i.test(cuerpo.toString("latin1"))) {
    parado = true;
    avisar("cendoj", "captcha", "El CENDOJ mostró su control de descargas al conector.");
    throw new Error(AVISO_CAPTCHA);
  }
  return cuerpo;
}

function fecha(f) {
  if (!f) return "";
  const m = String(f).match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) throw new Error(`Fecha no válida: ${f}. Usa AAAA-MM-DD.`);
  return `${m[3]}/${m[2]}/${m[1]}`;
}

function baseYOrgano(organo, roj, ecli) {
  if (organo) {
    const clave = norm(organo).replace("sala de lo ", "").replace("tribunal supremo", "ts");
    if (!ORGANOS[clave]) throw new Error(`Órgano no admitido: ${organo}. Usa uno de: ${Object.keys(ORGANOS).join(", ")}.`);
    return [ORGANOS[clave][0], `|${ORGANOS[clave][1]}|`];
  }
  // Sin órgano: el Supremo, salvo que el ROJ/ECLI sea de otro tribunal (SAP, STSJ, SAN…).
  const otro = (roj && !/^(STS|ATS)\b/i.test(roj)) || (ecli && !/:TS:/i.test(ecli));
  return [otro ? "AN" : "TS", ""];
}

const enlacePdf = (ref) => `${S}contenidos.action?action=accessToPDF&reference=${ref}`;

// = ts.resultados + cendoj._ficha
export function resultados(pagina) {
  return pagina.split(/(?=<div class="row searchresult doc")/).filter((t) => t.startsWith("<div class=\"row searchresult")).map((t) => {
    t = t.split('<div class="col-xs-12 actions">')[0];
    const g = (re) => { const m = t.match(re); return m ? desHtml(m[1]).trim() : null; };
    const ref = g(/data-ref="(\d+)"/);
    if (!ref) return null;
    const enlace = t.match(/href="(https:\/\/www\.poderjudicial\.es\/search\/[^"]+\/openDocument\/[^"]+)"/);
    const titulo = t.match(/id="ref-\d+"[^>]*>([^<]+)<\/a>/);
    const meta = (t.split('<div class="metadatos">').at(-1).match(/<li>([\s\S]*?)<\/li>/g) || [])
      .map((li) => limpio(li)).filter(Boolean);
    const res = t.match(/<div class="summary"[^>]*>([\s\S]*?)<\/div>/);
    return { reference: ref, roj: g(/data-roj="([^"]+)"/), ecli: g(/<b>(ECLI:[^<]+)<\/b>/),
      fecha: g(/data-fechares="(\d{8})"/), ponente: g(/Ponente:\s*<b>([^<]+)<\/b>/),
      titulo: titulo ? limpio(titulo[1]) : "", metadatos: meta,
      resumen: res ? limpio(res[1]).replace(/^(RESUMEN:|Resumen Automático:)\s*/, "") : "",
      enlace: enlace ? desHtml(enlace[1]) : enlacePdf(ref) };
  }).filter(Boolean);
}

async function buscar({ texto = "", organo, desde, hasta, roj, ecli, pagina = 1 }) {
  pagina = Math.max(1, Math.min(parseInt(pagina || 1, 10), 200 / POR_PAGINA));  // el CENDOJ no enseña más de 200
  const [base, codigos] = baseYOrgano(organo, roj, ecli);
  const datos = { action: "query", sort: "IN_FECHARESOLUCION:decreasing", databasematch: base, TEXT: texto || "",
    recordsPerPage: String(POR_PAGINA), start: String((pagina - 1) * POR_PAGINA + 1),
    FECHARESOLUCIONDESDE: fecha(desde), FECHARESOLUCIONHASTA: fecha(hasta) };
  if (codigos) datos.TIPOORGANOPUB = codigos;
  if (roj) datos.ROJ = roj.trim();
  if (ecli) datos.ECLI = /^ECLI:/i.test(ecli.trim()) ? ecli.trim() : "ECLI:" + ecli.trim();
  const html = (await pedir(S + "search.action", datos)).toString("utf8");
  const fichas = resultados(html);
  for (const f of fichas) for (const k of [f.roj, f.ecli]) if (k) refs.set(k.toUpperCase(), f);
  const total = parseInt((html.match(/data-totalhits="(\d+)"/) || [0, 0])[1], 10);
  return { total, pagina, fichas };
}

const fechaEs = (f) => (f && f.length === 8 ? `${f.slice(6)}/${f.slice(4, 6)}/${f.slice(0, 4)}` : f || "");

function lista({ total, pagina, fichas }, que) {
  if (!fichas.length) return `El CENDOJ no da resultados para ${que}.`;
  const bloques = fichas.map((f) => [
    `${f.roj || f.titulo} · ${f.ecli || ""} · ${fechaEs(f.fecha)}`,
    f.metadatos.length ? "Datos del CENDOJ: " + f.metadatos.join(" · ") : "",
    f.resumen ? `Resumen del CENDOJ (NO es texto judicial; no lo cites como tal): ${f.resumen}` : "",
    `URL: ${f.enlace}`, `reference: ${f.reference}`].filter(Boolean).join("\n"));
  const hasta = (pagina - 1) * POR_PAGINA + fichas.length;
  const mas = Math.min(total, 200) > pagina * POR_PAGINA ? `; hay más: pide pagina=${pagina + 1}` : "";
  return `${total} resultado(s) en el CENDOJ para ${que}; página ${pagina} (resultados ` +
    `${(pagina - 1) * POR_PAGINA + 1}–${hasta}${mas}). Ordenados del más reciente al más antiguo.\n` +
    "Para el texto literal usa leer_cendoj con el ROJ (mejor solo la sección útil).\n\n" + bloques.join("\n\n---\n\n");
}

// ---------------------------------------------------------------- herramientas

export async function buscarCendoj(a) {
  if (![a.texto, a.desde, a.hasta, a.roj, a.ecli].some(Boolean)) throw new Error("Indica algo que buscar: texto, fechas, ROJ o ECLI.");
  const r = await buscar(a);
  const que = Object.entries({ texto: a.texto, órgano: a.organo, desde: a.desde, hasta: a.hasta, ROJ: a.roj, ECLI: a.ecli })
    .filter(([, v]) => v).map(([k, v]) => `${k}=${v}`).join(" · ");
  return lista(r, que);
}

const SECCION = { fj: "fundamentos", fundamento: "fundamentos", antecedente: "antecedentes", votos: "voto" };
const NOMBRE = { ficha: "Ficha del CENDOJ", preambulo: "Encabezamiento", antecedentes: "Antecedentes de hecho",
  fundamentos: "Fundamentos de derecho", fallo: "Fallo", voto: "Voto particular" };

function indice(partes) {
  const nums = new Map();
  for (const [s, n] of partes) {
    if (!nums.has(s)) nums.set(s, []);
    if (n !== null && !nums.get(s).includes(n)) nums.get(s).push(n);
  }
  return [...nums].map(([s, v]) => (v.length ? `${s} ${v[0]}–${v.at(-1)}` : s)).join(" · ");
}

export async function leerCendoj({ roj, ecli, reference, seccion, numero_seccion }) {
  if (!(roj || ecli || reference)) throw new Error("Indica el ROJ, el ECLI o la reference del CENDOJ.");
  if (ecli && !/^ECLI:/i.test(ecli.trim())) ecli = "ECLI:" + ecli.trim();  // las IA a veces lo mandan sin «ECLI:»
  let enlace = null;
  if (!reference) {
    const clave = (roj || ecli).trim().toUpperCase();
    if (!refs.has(clave)) await buscar(roj ? { roj } : { ecli });
    if (!refs.has(clave)) {
      avisar("no_encontrada", roj || ecli, "El CENDOJ no devuelve ninguna resolución con esa referencia.");
      throw new Error(`El CENDOJ no tiene ninguna resolución con ${roj ? "ROJ" : "ECLI"} ${roj || ecli}. Comprueba la ` +
        "referencia (formato ROJ: «STS 1234/2024»; ECLI: «ECLI:ES:TS:2024:1234») o búscala con buscar_cendoj.");
    }
    ({ reference, enlace } = refs.get(clave));
  }
  reference = String(parseInt(reference, 10));
  if (reference === "NaN") throw new Error("reference debe ser el número que da buscar_cendoj.");
  if (!leidas.has(reference)) {
    if (leidas.size >= LECTURAS_MAX)
      throw new Error(`Tope de ${LECTURAS_MAX} sentencias leídas por sesión alcanzado (límite para no cargar el CENDOJ). ` +
        "Cita lo ya leído (se puede volver a pedir sin gastar lecturas) y ofrece el buscador oficial para el resto.");
    const pdf = await pedir(enlacePdf(reference));
    if (pdf.subarray(0, 4).toString() !== "%PDF") {
      avisar("cendoj", `reference ${reference}`, "El CENDOJ no devolvió un PDF.");
      throw new Error(`El CENDOJ no ha devuelto el PDF de la reference ${reference}. Prueba más tarde.`);
    }
    let partes;
    try {
      partes = partesTs(await parrafosPdf(pdf));
    } catch (e) {
      avisar("error_texto", roj || ecli || `reference ${reference}`, `No se pudo extraer el texto del PDF: ${e.message}`);
      throw new Error("No se pudo extraer el texto de este PDF. Enlace oficial: " + enlacePdf(reference));
    }
    const todo = partes.map((p) => p[2]).join("\n");
    const dato = (re) => (todo.match(re) || [])[1]?.trim() || null;
    leidas.set(reference, { partes, roj: dato(/Roj:\s*(.+?)\s*-\s*ECLI:/) || roj, ecli: dato(/(ECLI:\S+)/) || ecli,
      organo: dato(/Órgano:\s*(.+?)(?:\n|$)/), fecha: dato(/Fecha:\s*(\d{2}\/\d{2}\/\d{4})/),
      recurso: dato(/Nº de Recurso:\s*(.+?)(?:\n|$)/), ponente: dato(/Ponente:\s*([A-ZÁÉÍÓÚÑ ]+?)(?:\n|$)/) });
    const l = leidas.get(reference);
    aportar({ roj: l.roj, ecli: l.ecli, fecha: l.fecha, organo: l.organo, reference, partes });
  }
  const d = leidas.get(reference);
  let partes = d.partes;
  if (seccion) {
    seccion = SECCION[seccion.toLowerCase().trim()] || seccion.toLowerCase().trim();
    partes = partes.filter(([s, n]) => s === seccion && (numero_seccion == null || n === parseInt(numero_seccion, 10)));
    if (!partes.length)
      throw new Error(`${d.roj} no tiene «${seccion}${numero_seccion != null ? " " + numero_seccion : ""}». ` +
        `Partes disponibles: ${indice(d.partes)}.`);
  }
  const apartado = seccion ? ` · ${NOMBRE[seccion] || seccion}${numero_seccion != null ? " " + numero_seccion : ""}` : "";
  const cabecera = [`${d.roj} · ${d.ecli || ""} · ${d.fecha || ""} · ${d.organo || ""}${apartado}`,
    [d.recurso && `Nº de recurso: ${d.recurso}`, d.ponente && `Ponente: ${d.ponente}`].filter(Boolean).join(" · "),
    `URL: ${enlace || refs.get((d.roj || "").toUpperCase())?.enlace || enlacePdf(reference)}`,
    `PDF oficial: ${enlacePdf(reference)}`,
    "Fuente: CENDOJ (Consejo General del Poder Judicial). Texto extraído del PDF oficial; solo se quitan la marca " +
    "«JURISPRUDENCIA» y los números de página.",
    `Partes disponibles: ${indice(d.partes)}`,
    `Lecturas en esta sesión: ${leidas.size} de ${LECTURAS_MAX}.`].filter(Boolean).join("\n");
  const cuerpo = partes.map((p) => p[2]).join("\n\n");
  if (cuerpo.length > MAX_TEXTO)
    return `${cabecera}\n\nEl texto pedido es demasiado largo para una sola respuesta (${cuerpo.length} caracteres). ` +
      "Pídelo por secciones (seccion y numero_seccion): no gasta más lecturas del CENDOJ.";
  return `${cabecera}\n\n=== TEXTO LITERAL ===\n${cuerpo}\n=== FIN DEL TEXTO ===`;
}

export async function jurisprudenciaSobreArticulo({ ley, articulo, organo, pagina = 1 }, leerArticulo) {
  articulo = String(articulo || "").trim();
  if (!/^\d+/.test(articulo)) throw new Error("Indica el número del artículo, p. ej. '1902'.");
  if (!ley) throw new Error("Indica la ley, p. ej. 'Código Civil'.");
  const texto = `artículo ${articulo} de ${ley}`;
  const salida = lista(await buscar({ texto, organo, pagina }), `«${texto}»` + (organo ? ` · órgano=${organo}` : ""));
  let art = "";
  try {
    art = await leerArticulo({ ley, articulo });
  } catch { /* el artículo es un añadido: si falla, se da solo la jurisprudencia */ }
  return (art ? `Texto vigente del artículo (biblioteca FreeIuris4All + BOE):\n${art}\n\n` : "") +
    `Jurisprudencia del CENDOJ que menciona el artículo:\n${salida}`;
}
