// División de una resolución del CENDOJ en apartados: ficha, preambulo, antecedentes N, fundamentos N, fallo, voto N.
// Traducción a JavaScript de FreeIuris4All: tc/tc.py (titulo_seccion, numero_apartado, VOTO) y ts/ts.py (partes_ts).
// Mismas reglas, mismas comprobaciones (asserts al cargar el módulo).
import assert from "node:assert/strict";

const TITULOS = { "antecedentes": "antecedentes", "antecedentes de hecho": "antecedentes", "fundamentos": "fundamentos",
  "fundamentos juridicos": "fundamentos", "fundamentos de derecho": "fundamentos", "fallo": "fallo",
  "antecentes": "antecedentes", "fundamentes juridicos": "fundamentos" };
export const ORDEN = { preambulo: 0, antecedentes: 1, fundamentos: 2, fallo: 3, voto: 4 };

const sinTildes = (s) => s.normalize("NFKD").replace(/\p{M}/gu, "");

export function tituloSeccion(s) {
  let t = sinTildes(s.toLowerCase());
  t = t.replace(/^\s*\[\w+\]/, "").trim().replace(/[\s.:;,]+$/, "");
  t = t.replace(/^(?:i{1,3}|l{1,2}|il|li)\b\s*\.*\s*/, "");
  if (/^(?:\w )+\w$/.test(t)) t = t.replaceAll(" ", "");  // "f a l l o"
  if (/^fundament\w*(?:\s+(?:jur\w*(?:\s\w+)?|de derecho))?$/.test(t)) return "fundamentos";
  return TITULOS[t] ?? null;
}

assert.equal(tituloSeccion("II. FUNDAMENTOS JURIDICOS"), "fundamentos");
assert.equal(tituloSeccion("FUNDAMENTOS DE DERECHO"), "fundamentos");
assert.equal(tituloSeccion("ANTECEDENTES DE HECHO"), "antecedentes");
assert.equal(tituloSeccion("F A L L O"), "fallo");
assert.equal(tituloSeccion("FALLAMOS"), null);
assert.equal(tituloSeccion("Fundamenta su demanda"), null);

export const VOTO = /^votos?[^\p{L}\p{N}_]+(?:particular|concurrente|disidente|discrepante|del\s+magistrad|formulado)/iu;
assert.ok(VOTO.test("VOTO. PARTICULAR DE DON FRANCISCO") && VOTO.test("Voto concurrente que formula el"));
assert.ok(!VOTO.test("Voto:"));

const ORDINALES = Object.fromEntries(("Primero Segundo Tercero Cuarto Quinto Sexto Séptimo Octavo Noveno Décimo Undécimo " +
  "Duodécimo Decimotercero Decimocuarto Decimoquinto Decimosexto Decimoséptimo Decimoctavo Decimonoveno Vigésimo")
  .split(" ").map((o, i) => [o.toLowerCase(), i + 1]));
const ROMANOS = { I: 1, V: 5, X: 10, L: 50, C: 100 };
const romano = (r) => [...r].reduce((s, a, i) => s + (ROMANOS[a] < (ROMANOS[r[i + 1]] || 0) ? -ROMANOS[a] : ROMANOS[a]), 0);

// Estilo de la numeración ("PRIMERO." = palabra, "III." = romano, "1.-" = arábigo). El TS numera los apartados con
// palabras y, dentro de cada uno, los puntos con "1.-", "2.-": solo cuenta el estilo del primer apartado de la sección.
export function estiloNumero(s) {
  return /^\d|^l/.test(s) ? "arabigo" : /^[IVXLC]+\./.test(s) ? "romano" : "palabra";
}

export function numeroApartado(s) {
  const fin = String.raw`(?:\s*[-–—‒]|(?=[\s"«¿A-ZÁÉÍÓÚÑ]|$))`;
  let m = s.match(new RegExp(String.raw`^(\d+|l)\s*(?:\.\s*[º°o]?\.?|[º°]\.?)` + fin, "u"));
  if (m) return m[1] === "l" ? 1 : parseInt(m[1], 10);
  m = s.match(new RegExp(String.raw`^([IVXLC]+)\.` + fin, "u"));
  if (m) return romano(m[1]);
  m = s.match(new RegExp(String.raw`^([A-Za-zÁÉÍÓÚáéíóú]+)(?:\s*(?:\.` + fin + String.raw`|[-–—‒:])| )`, "u"));  //   = espacio largo ("Quinto El" en el BOE)
  return m ? (ORDINALES[m[1].toLowerCase()] ?? null) : null;
}

for (const [s, n] of Object.entries({ "1. El": 1, "1.º Por": 1, "2.° La": 2, "3º Lo": 3, "Primero. La": 1,
  "PRIMERO.- Se": 1, "Segundo.": 2, "Segundo, el": null, "2. b) que": 2, "En el caso": null, "Primero.‒Hacia": 1,
  "III. El": 3, "IV. Lo": 4, "XIV. Por": 14, "Igualmente. Se": null, "4.‒Por": 4, "1.La": 1, "Primero.En": 1,
  "l. Aduce": 1, "la siguiente": null, "Quinto El": 5, "Segundo Martínez": null, "1.- La": 1 }))
  assert.equal(numeroApartado(s), n, s);

// [[sección, número, párrafo]] a partir de los párrafos del PDF (pdf.js → parrafos()).
export function partesTs(parrafos) {
  let seccion = "ficha", numero = null, estilo = null;
  const salida = [];
  for (const p of parrafos) {
    const s = p.split(/\s+/).join(" ");
    if (seccion === "ficha" && salida.length && /^(Resoluciones del caso|Tipo de Resolución)/.test(salida.at(-1)[2])
        && !s.startsWith("Resoluciones del caso")) seccion = "preambulo";
    let nueva = s.length < 40 ? tituloSeccion(s) : null;
    const pegado = s.match(/^(ANTECEDENTES DE HECHO|FUNDAMENTOS DE DERECHO|F A L L O|FALLO|FALLAMOS)\b/);
    if (!nueva && pegado) {
      nueva = tituloSeccion(pegado[1]) || "fallo";
      if (ORDEN[nueva] > (ORDEN[seccion] ?? 0)) {
        seccion = nueva;
        const resto = s.slice(pegado[0].length).trim();
        numero = nueva !== "fallo" ? numeroApartado(resto) : null;
        estilo = numero ? estiloNumero(resto) : null;
        salida.push([seccion, numero, p]);
        continue;
      }
    }
    if (nueva && ORDEN[nueva] > (ORDEN[seccion] ?? 0)) {
      seccion = nueva; numero = null; estilo = null;
    } else if ((ORDEN[seccion] ?? 0) >= ORDEN.fallo && s.length < 1000 && VOTO.test(s)) {
      numero = seccion === "voto" ? numero + 1 : 1;
      seccion = "voto";
    } else if (seccion === "antecedentes" || seccion === "fundamentos") {
      const n = numeroApartado(s);
      if (n && (!estilo || estiloNumero(s) === estilo) && n - (numero || 0) > 0 && n - (numero || 0) <= 2) {
        numero = n;
        estilo ??= estiloNumero(s);
      }
    }
    salida.push([seccion, numero, p]);
  }
  return salida;
}
