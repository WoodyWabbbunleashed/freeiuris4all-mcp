// Texto de un PDF del CENDOJ con pdf.js (Mozilla, Apache-2.0), dividido en PÁRRAFOS.
// pdf.js da líneas visuales; un párrafo termina cuando la línea siguiente está más separada de lo normal, empieza más
// a la derecha (sangría) o la línea actual acaba bastante antes del margen derecho (texto justificado).
// Fidelidad: los caracteres de los párrafos son exactamente los del PDF, en el mismo orden (assert en parrafos()).
import * as pdfjsWorker from "./lib/pdf.worker.mjs";
import { getDocument } from "./lib/pdf.mjs";
// Dentro de Claude Desktop el conector corre en el Node de Electron (process.type "utility"): pdf.js cree estar en un
// navegador y exige workerSrc («No GlobalWorkerOptions.workerSrc specified»). Con el worker en el hilo principal no lo busca.
globalThis.pdfjsWorker = pdfjsWorker;

const LIGADURAS = { "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl" };  // mismo texto, otro dibujo
const sinLigaduras = (t) => t.replace(/[ﬀ-ﬄ]/g, (c) => LIGADURAS[c]);
const sinEspacios = (t) => sinLigaduras(t).replace(/\s/g, "");

// Líneas de cada página: [{texto, x0, x1, y, alto}]
export async function lineasPdf(bytes) {
  const doc = await getDocument({ data: new Uint8Array(bytes), isEvalSupported: false, disableFontFace: true,
    useSystemFonts: false, verbosity: 0 }).promise;
  const paginas = [];
  try {
    for (let n = 1; n <= doc.numPages; n++) {
      const pagina = await doc.getPage(n);
      const { items } = await pagina.getTextContent();
      const lineas = [];
      let l = null;
      for (const it of items) {
        if (it.str === undefined) continue;
        const x = it.transform[4], y = it.transform[5];
        if (!l) l = { texto: "", x0: x, x1: x, y, alto: 0 };
        if (it.str.trim()) {
          if (!l.texto.trim()) l.x0 = x;
          l.x1 = Math.max(l.x1, x + it.width);
          l.alto = Math.max(l.alto, it.height || 0);
        }
        l.texto += it.str;
        if (it.hasEOL) { lineas.push(l); l = null; }
      }
      if (l) lineas.push(l);
      paginas.push(lineas.filter((x) => x.texto.trim()).map((x) => ({ ...x, texto: x.texto.trim() })));
      pagina.cleanup();
    }
  } finally {
    await doc.destroy();
  }
  return paginas;
}

function mediana(v) {
  const s = [...v].sort((a, b) => a - b);
  return s.length ? s[Math.floor(s.length / 2)] : 0;
}

// Párrafos de la sentencia, quitando SOLO lo que añade el PDF del CENDOJ: "JURISPRUDENCIA" y el número de página.
export function parrafos(paginas) {
  const todas = paginas.flat();
  const derecha = mediana(todas.filter((l) => l.texto.length > 60).map((l) => l.x1)) || Math.max(0, ...todas.map((l) => l.x1));
  const izquierda = mediana(todas.map((l) => l.x0));
  // Margen derecho de cada columna de texto (líneas que empiezan en el mismo sitio): las citas sangradas tienen el suyo.
  const clave = (l) => Math.round(l.x0 / 4);
  const margen = {};
  for (const l of todas) if (l.texto.length > 50) margen[clave(l)] = Math.max(margen[clave(l)] || 0, l.x1);
  const tolerancia = Math.max(25, 0.06 * (derecha - izquierda));
  const quitado = [], bloques = [];  // bloques: [{lineas:[...], pagina}]
  paginas.forEach((lineas, np) => {
    lineas = lineas.filter((l) => (l.texto === "JURISPRUDENCIA" ? (quitado.push(l.texto), false) : true));
    if (lineas.length && /^\d{1,4}$/.test(lineas.at(-1).texto)) quitado.push(lineas.pop().texto);
    const saltos = lineas.slice(1).map((l, i) => lineas[i].y - l.y).filter((d) => d > 0);
    const normal = mediana(saltos) || 12;
    let actual = null;
    lineas.forEach((l, i) => {
      const prev = lineas[i - 1];
      let nuevo = !prev;
      if (prev) {
        const salto = prev.y - l.y;
        const corta = prev.x1 < (margen[clave(prev)] || derecha) - tolerancia;
        const sangria = l.x0 > izquierda + 8 && l.x0 > prev.x0 + 8;
        nuevo = salto > normal * 1.45 || salto < 0 || corta || sangria;
      }
      if (nuevo) { actual = { lineas: [], pagina: np }; bloques.push(actual); }
      actual.lineas.push(l);
    });
  });
  let salida = [];
  bloques.forEach((b, i) => {
    let texto = b.lineas.map((l) => l.texto).join(" ");
    const prev = bloques[i - 1];
    // Párrafo partido entre dos páginas: el anterior no acaba en punto y este empieza en minúscula o puntuación.
    if (prev && prev.pagina !== b.pagina && b === bloques.find((x) => x.pagina === b.pagina) && salida.length
        && !/[.:;»”")]$/.test(salida.at(-1)) && /^[a-záéíóúñü(«“,;]/.test(texto)) {
      salida[salida.length - 1] += " " + texto;
      return;
    }
    salida.push(texto);
  });
  salida = salida.map(sinLigaduras);
  // El fallo a veces va pegado al último fundamento: "…LOPJ). F A L L O Por todo lo expuesto…" (no cambia ningún carácter).
  salida = salida.flatMap((p) => p.split(/\s+(?=F A L L O\b)/));
  // Fidelidad: lo conservado = todo el texto del PDF menos lo quitado, en el mismo orden (sin contar espacios).
  const conservado = bloques.flatMap((b) => b.lineas.map((l) => l.texto)).join("");
  if (!quitado.every((q) => q === "JURISPRUDENCIA" || /^\d+$/.test(q))
      || sinEspacios(salida.join("")) !== sinEspacios(conservado)
      || sinEspacios(paginas.flat().map((l) => l.texto).join("")).length
         !== sinEspacios(conservado + quitado.join("")).length)
    throw new Error("La división en párrafos ha perdido o cambiado texto");
  return salida;
}

export async function parrafosPdf(bytes) {
  return parrafos(await lineasPdf(bytes));
}
