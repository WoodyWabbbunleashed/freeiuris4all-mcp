// Estructura (apartados) de los PDF de una carpeta, para compararla con la de FreeIuris4All/ts/ts.py.
// Uso: node pruebas/estructura.mjs CARPETA > salida.json
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { parrafosPdf } from "../server/pdf.js";
import { partesTs } from "../server/ts.js";

const resumen = (partes) => {
  const r = { antecedentes: [], fundamentos: [], fallo: 0, voto: 0, preambulo: 0, parrafos: partes.length };
  for (const [s, n] of partes) {
    if ((s === "antecedentes" || s === "fundamentos") && n && !r[s].includes(n)) r[s].push(n);
    if (s === "fallo" || s === "preambulo") r[s]++;
    if (s === "voto" && n > r.voto) r.voto = n;
  }
  return r;
};
const salida = {};
for (const anno of readdirSync(process.argv[2])) {
  for (const f of readdirSync(join(process.argv[2], anno))) {
    try {
      salida[f.replace(".pdf", "")] = resumen(partesTs(await parrafosPdf(readFileSync(join(process.argv[2], anno, f)))));
    } catch (e) {
      salida[f.replace(".pdf", "")] = { error: String(e) };
    }
  }
}
console.log(JSON.stringify(salida));
