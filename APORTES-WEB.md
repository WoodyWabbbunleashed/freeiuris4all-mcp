# Aportaciones del Supremo en la web: PROPUESTA (sin aplicar)

Estado: el servidor (`servidor/aportes.py`, `POST /aporte`) y el conector v1.1 ya están hechos y probados en local.
Falta que la web **muestre** lo que el servidor guarda en Firestore. Este documento dice exactamente qué cambiar en
`FreeIuris4All\web\` (no se ha tocado nada allí porque había una regeneración en marcha).

## Qué guarda el servidor (Firestore, proyecto freeiurisesp-3fec0)

- `ts_sentencias/{STS-1234-2025}`: la ficha (ligera, para las listas): `roj`, `ecli`, `fecha` (AAAA-MM-DD), `organo`,
  `reference`, `sha256`, `sala` (`sala-primera`…, = `ts_web.SALAS`), `especialidad` (id del Código del BOE o
  `sin-especialidad`), `especialidad_nombre`, `rama` (grupo de `ts_web.especialidades`), `materia`, `ley`, `articulo`,
  `clasificacion` («automática por las leyes citadas» / «clasificación automática (IA)» / «sin clasificar»),
  `estado` (`pendiente_confirmar` / `verificada` / `en_revision`), `confirmaciones`, `huellas_discrepantes`,
  `creada`, `actualizada`.
- `ts_textos/{STS-1234-2025}`: `roj`, `sha256`, `partes` (texto JSON `[[sección, número, párrafo]…]`, como `partes_ts`).
  Va aparte para que las listas no descarguen textos enteros.
- Nunca IP ni la consulta del usuario. Solo escribe el servidor (la cuenta de servicio se salta las reglas).

## 1. `web/firestore.rules`: añadir antes del último `}` de `match /databases/{db}/documents`

```diff
+    // Jurisprudencia aportada por el conector (09/12/2026). Solo la escribe el servidor público (cuenta de servicio,
+    // que no pasa por estas reglas). Se ve lo pendiente de confirmar y lo verificado; lo «en_revision», no.
+    function visibleTs(id) {
+      return get(/databases/$(db)/documents/ts_sentencias/$(id)).data.estado in ['pendiente_confirmar', 'verificada'];
+    }
+    match /ts_sentencias/{id} {
+      allow read: if resource.data.estado in ['pendiente_confirmar', 'verificada'];
+      allow write: if false;
+    }
+    match /ts_textos/{id} {
+      allow get: if visibleTs(id);
+      allow list, write: if false;
+    }
```

Las consultas de la web llevan siempre `where("estado", "in", [...])` (Firestore exige que la consulta «demuestre»
que cumple la regla).

## 2. Índice para «Últimas aportadas» (`FreeIuris4All-datos\firestore.indexes.json`, nuevo)

```json
{
  "indexes": [
    { "collectionGroup": "ts_sentencias", "queryScope": "COLLECTION",
      "fields": [ { "fieldPath": "estado", "order": "ASCENDING" }, { "fieldPath": "fecha", "order": "DESCENDING" } ] }
  ],
  "fieldOverrides": []
}
```

Y en `FreeIuris4All-datos\firebase.json`, dentro de `"firestore"`: `"indexes": "firestore.indexes.json",`.
Las listas por sala y especialidad no necesitan índice (tres igualdades, se ordenan en el navegador).

## 3. `web/jurisprudencia.js` (nuevo)

```js
// Jurisprudencia aportada por el conector (09/12/2026): lee Firestore al momento (reglas en web/firestore.rules).
// Tres usos según data-modo: "lista" (sala + especialidad), "ultimas" (/jurisprudencia/) y "sentencia"
// (/jurisprudencia/sentencia/?roj=STS-1234-2025). Todo el texto se pinta con textContent: nunca como HTML.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import { getFirestore, collection, query, where, orderBy, limit, getDocs, getDoc, doc }
  from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const raiz = document.getElementById("ts-vivo");
const db = getFirestore(initializeApp(JSON.parse(raiz.dataset.config), "ts"));
const VISIBLES = ["pendiente_confirmar", "verificada"];
const ESTADO = { pendiente_confirmar: "Pendiente de confirmar", verificada: "Verificada" };
const ANCLA = { antecedentes: "antecedente", fundamentos: "fj", voto: "voto" };  // = generar.py
const NOMBRE = { antecedentes: "Antecedentes de hecho", fundamentos: "Fundamentos de derecho", fallo: "Fallo",
  voto: "Voto particular" };
const fechaEs = (f) => (f || "").split("-").reverse().join("/");
const el = (tag, clase, texto) => {
  const x = document.createElement(tag);
  if (clase) x.className = clase;
  if (texto != null) x.textContent = texto;
  return x;
};

function lista(docs) {
  const ul = el("ul", "lista");
  for (const d of docs) {
    const s = d.data(), li = el("li"), a = el("a", null, s.roj);
    a.href = `/jurisprudencia/sentencia/?roj=${encodeURIComponent(d.id)}`;
    li.append(a, " ", el("span", "fecha", fechaEs(s.fecha)),
      el("p", null, [s.organo, s.especialidad_nombre, ESTADO[s.estado]].filter(Boolean).join(" · ")));
    ul.append(li);
  }
  return ul;
}

async function verLista() {
  const q = query(collection(db, "ts_sentencias"), where("estado", "in", VISIBLES),
    where("sala", "==", raiz.dataset.sala), where("especialidad", "==", raiz.dataset.especialidad), limit(500));
  const docs = (await getDocs(q)).docs.sort((a, b) => (b.data().fecha || "").localeCompare(a.data().fecha || ""));
  if (docs.length) raiz.replaceChildren(lista(docs));
}

async function verUltimas() {
  const q = query(collection(db, "ts_sentencias"), where("estado", "in", VISIBLES), orderBy("fecha", "desc"), limit(50));
  const docs = (await getDocs(q)).docs;
  if (docs.length) raiz.replaceChildren(lista(docs));
}

async function verSentencia() {
  const id = new URLSearchParams(location.search).get("roj") || "";
  if (!/^STS-\d{1,6}-\d{4}$/.test(id)) return;
  const [f, t] = await Promise.all([getDoc(doc(db, "ts_sentencias", id)), getDoc(doc(db, "ts_textos", id))]);
  if (!f.exists() || !t.exists()) return;  // queda el aviso «no está (o está en revisión)»
  const s = f.data();
  document.title = `${s.roj} · ${document.title}`;
  const ficha = el("dl", "ficha");
  for (const [k, v] of [["Fecha", fechaEs(s.fecha)], ["ECLI", s.ecli], ["Órgano", s.organo],
    ["Especialidad", s.especialidad_nombre], ["Materia", s.materia], ["Clasificación", s.clasificacion]])
    if (v) ficha.append(el("dt", null, k), el("dd", null, v));
  const art = el("article", "resolucion");
  let previa = null, previoNum = null;
  for (const [sec, num, texto] of JSON.parse(t.data().partes)) {
    if (sec !== previa && NOMBRE[sec] && sec !== "voto") {
      const h = el("h2", "titulo-seccion", NOMBRE[sec]);
      if (sec === "fallo") h.id = "fallo";
      art.append(h);
    }
    const p = el("p", null, texto);
    if (ANCLA[sec] && num && (sec !== previa || num !== previoNum)) p.id = `${ANCLA[sec]}-${num}`;
    art.append(p);
    previa = sec; previoNum = num;
  }
  const pdf = s.reference ? `https://www.poderjudicial.es/search/contenidos.action?action=accessToPDF&reference=${s.reference}` : null;
  const proc = el("aside", "procedencia");
  proc.append(el("h2", null, "Procedencia"), el("p", null, "Texto extraído del PDF oficial del CENDOJ, aportado " +
    `automáticamente por el conector (${s.confirmaciones} aportación${s.confirmaciones === 1 ? "" : "es"}). ` +
    `Huella SHA-256: ${s.sha256}. Prevalece siempre el documento oficial.`));
  if (pdf) { const a = el("a", null, "PDF oficial en el CENDOJ"); a.href = pdf; proc.append(a); }
  raiz.replaceChildren(el("h1", null, s.roj),
    el("p", `aviso estado-${s.estado}`, `${ESTADO[s.estado]}.`), ficha, art, proc);
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

({ lista: verLista, ultimas: verUltimas, sentencia: verSentencia })[raiz.dataset.modo]?.()
  .catch((e) => console.warn("Jurisprudencia aportada no disponible:", e.message));
```

## 4. `web/ts_web.py`

```diff
@@ (después de las importaciones)
 import ramas_web
+
+
+def vivo(ctx, modo, contenido, **datos):
+    """Contenedor que web/jurisprudencia.js rellena con Firestore (aportaciones al momento). Sin Firebase: lo estático."""
+    if not ctx.get("firebase"):
+        return contenido
+    e = ctx["e"]
+    extra = "".join(f' data-{k}="{e(v)}"' for k, v in datos.items())
+    return (f'<div id="ts-vivo" data-modo="{modo}" data-config="{e(json.dumps(ctx["firebase"]))}"{extra}>{contenido}</div>'
+            f'<script type="module" src="/jurisprudencia.js?v={ctx.get("version", "1")}"></script>')
@@ def generar_ts(con, ctx):  (página de cada especialidad)
-{f'<ul class="lista">{"".join(en[(sid, c)])}</ul>' if en.get((sid, c)) else vacia}"""))
+{vivo(ctx, "lista", f'<ul class="lista">{"".join(en[(sid, c)])}</ul>' if en.get((sid, c)) else vacia,
+      sala=sid, especialidad=c)}"""))
@@ (página «Sin especialidad asignada»)
-{f'<ul class="lista">{"".join(sin)}</ul>' if sin else vacia}"""))
+{vivo(ctx, "lista", f'<ul class="lista">{"".join(sin)}</ul>' if sin else vacia, sala=sid, especialidad=SIN)}"""))
@@ (índice /jurisprudencia/)
 <h2>Últimas aportadas</h2>
-{f'<ul class="lista">{"".join(lista[:50])}</ul>' if lista else '<p>Todavía no hay ninguna sentencia aportada.</p>'}"""))
+{vivo(ctx, "ultimas", f'<ul class="lista">{"".join(lista[:50])}</ul>' if lista
+      else '<p>Todavía no hay ninguna sentencia aportada.</p>')}"""))
+    # Una sola página para todas las sentencias aportadas: /jurisprudencia/sentencia/?roj=STS-1234-2025
+    escribir("/jurisprudencia/sentencia/", pagina("Sentencia del Tribunal Supremo", f"""{miga0}</nav>
+{vivo(ctx, "sentencia", '<p class="aviso">Esta sentencia no está en la biblioteca o está en revisión.</p>')}""",
+        noindex=True))
     return len(lista)
```

(Los contadores del árbol de cada sala siguen saliendo de lo estático; con Firestore son orientativos hasta la
siguiente regeneración.)

## 5. `web/generar.py`

```diff
-    ts_web.generar_ts(con, {**ctx, "texto_html": texto_html, "nombre": legal.NOMBRE})
+    ts_web.generar_ts(con, {**ctx, "texto_html": texto_html, "nombre": legal.NOMBRE, "firebase": FIREBASE_CONFIG,
+                            "version": VERSION_CSS})
@@ (donde se copian los .js, junto a foro.js)
     shutil.copy(Path(__file__).resolve().parent / "foro.js", SITIO / "foro.js")
+    shutil.copy(Path(__file__).resolve().parent / "jurisprudencia.js", SITIO / "jurisprudencia.js")
```

## 6. Subir (lo hace el usuario o Claude con su «sí»)

1. Copiar `web/firestore.rules` a `FreeIuris4All-datos`, crear `firestore.indexes.json` y la línea de `firebase.json`.
2. `firebase deploy --only firestore` (reglas + índice; el índice tarda unos minutos en crearse).
3. Regenerar (o solo `/jurisprudencia/`) y `firebase deploy --only hosting`.

## Límites conocidos

- La página de cada sentencia es una sola (`?roj=`), pintada en el navegador: Google no la indexa bien. Más adelante,
  la regeneración puede leer Firestore y escribir páginas fijas `/jurisprudencia/<roj>.html`.
- Plan gratuito de Firestore: 50.000 lecturas al día. Cada lista lee hasta 500 fichas (ligeras); cada sentencia, 2–3.
- Lo `en_revision` lo resuelve el titular en la consola de Firebase (cambiar `estado` a `verificada` y, si hace falta,
  el texto en `ts_textos`).
