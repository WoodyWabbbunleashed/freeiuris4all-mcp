// Prueba: párrafos de un PDF del CENDOJ (uso: node pruebas/extraer.mjs archivo.pdf)
import { readFileSync } from "node:fs";
import { parrafosPdf } from "../server/pdf.js";

for (const p of await parrafosPdf(readFileSync(process.argv[2]))) console.log(p + "\n");
