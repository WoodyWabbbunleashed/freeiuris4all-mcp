# Herramientas de FreeIuris4All: referencia completa

Las salidas de ejemplo son **reales** (consultas hechas el 06/12/2026), recortadas con `[…]`.
Todas las herramientas devuelven texto; si algo va mal, el texto empieza por `Error:` y explica qué hacer.

Índice: [leer_articulo](#leer_articulo) · [buscar_ley](#buscar_ley) · [estado_ley](#estado_ley) ·
[sentencias_por_articulo](#sentencias_por_articulo) · [buscar_sentencias](#buscar_sentencias) ·
[materias y sentencias_por_materia](#materias-y-sentencias_por_materia) · [leer_sentencia](#leer_sentencia) ·
[buscar_tjue y leer_tjue](#buscar_tjue-y-leer_tjue) · [buscar_cendoj](#buscar_cendoj) · [leer_cendoj](#leer_cendoj) ·
[jurisprudencia_sobre_articulo](#jurisprudencia_sobre_articulo) · [informar_incidencia](#informar_incidencia)

---

## leer_articulo

`leer_articulo(ley, articulo, fecha?)`

- `ley`: nombre, abreviatura o identificador. Funciona con: `"Código Civil"`, `"CC"`, `"LEC"`, `"Constitución"`,
  `"Ley 39/2015"`, `"LO 3/2018"`, `"BOE-A-1994-26003"`… (tabla de abreviaturas comprobadas en `ramas.md`). Si el
  nombre es ambiguo, devuelve un error con **candidatas**: elige y repite con el `BOE-A-…`.
- `articulo`: `"1902"`, `"24"`, `"135"`, `"18 bis"`. Si pides `"24.2"`, devuelve el artículo 24 **entero**: el
  apartado lo localizas tú en el texto. También disposiciones: `"disposición transitoria segunda"`, `"DA 1ª"`,
  `"disposición final decimosexta"`, `"disposición derogatoria única"` (se leen en directo del BOE; la cabecera dice
  «Texto tomado EN DIRECTO del BOE»).
- `fecha`: `AAAA-MM-DD`. La versión vigente ese día. **Úsala siempre que los hechos sean pasados.**

Salida real (`ley="Constitución", articulo="135", fecha="2005-01-01"`):
```
Artículo 135 de Constitución Española. (BOE-A-1978-31229)
Versión vigente desde 29/12/1978 (en la fecha pedida, 2005-01-01)
URL: https://freeiurisesp-3fec0.web.app/leyes/constitucion-espanola/#a135
BOE: https://www.boe.es/buscar/act.php?id=BOE-A-1978-31229#a135
DOBLE VERIFICACIÓN: la copia de FreeIuris4All y el BOE en directo COINCIDEN carácter a carácter.

=== TEXTO LITERAL ===
Artículo 135
1. El Gobierno habrá de estar autorizado por ley para emitir Deuda Pública o contraer crédito.
2. Los créditos para satisfacer el pago de intereses y capital de la Deuda Pública del Estado se entenderán siempre
incluidos en el estado de gastos de los presupuestos y no podrán ser objeto de enmienda o modificación, mientras se
ajusten a las condiciones de la ley de emisión.
=== FIN DEL TEXTO ===
```
(Hoy el art. 135 CE tiene otra redacción, la de la reforma de 2011: por eso importa `fecha`.)

Cómo leerla:
- `Versión vigente desde …` → desde cuándo rige esa redacción. Si te preguntan «desde cuándo», es este dato.
- `DOBLE VERIFICACIÓN: … COINCIDEN` → cita con confianza. Si avisa de que **no coinciden**, el BOE se ha actualizado
  después de la copia: la herramienta te da el texto del BOE; cita ese.
- `URL:` → página del artículo en FreeIuris4All (ancla = identificador del bloque en el BOE: `#a135`, `#art1902`…).
  Si la ley no tiene página propia, solo aparece `BOE:`.
- Vale para **cualquier** ley consolidada del BOE (estatal o autonómica), aunque no esté en la biblioteca: entonces
  se lee directamente del BOE.

Trampas:
- La cabecera usa el título oficial del BOE: en el Código Civil sale `Art 1902` (así lo titula el BOE).
- `El BOE no tiene el artículo X` → comprueba la numeración (artículos `bis`, leyes renumeradas por un texto
  refundido: el ET de 2015 no numera igual que el de 1995).
- Comparar versiones: dos llamadas con fechas distintas (antes y después de la reforma) y cita ambas con su fecha.

## buscar_ley

`buscar_ley(texto, limite?)` — busca en **todo** el BOE consolidado por título.

Salida real (`texto="arrendamientos urbanos"`):
```
Leyes consolidadas del BOE para «arrendamientos urbanos» (más recientes primero):
BOE-A-1996-5930 · Real Decreto 297/1996, de 23 de febrero, sobre inscripción en el Registro de la Propiedad de los Contratos de Arrendamientos Urbanos. · https://freeiurisesp-3fec0.web.app/leyes/boe-a-1996-5930/
BOE-A-1994-26003 · Ley 29/1994, de 24 de noviembre, de Arrendamientos Urbanos. · https://freeiurisesp-3fec0.web.app/leyes/ley-de-arrendamientos-urbanos/
```
- Ordena por fecha, no por importancia: lee los títulos y elige la ley principal (no el reglamento, la orden o la
  ley que «modifica»).
- Indica si está derogada.
- Busca también por número: `"Ley 1/2000"`, `"Real Decreto 1435/1985"`.

## estado_ley

`estado_ley(ley)` — vigencia en directo.

Salida real (`ley="LAU"`):
```
BOE-A-1994-26003 · Ley 29/1994, de 24 de noviembre, de Arrendamientos Urbanos.
Vigencia desde: 01/01/1995 · Derogada: no · Anulada: no
Última actualización en el BOE: 20261113T084105Z
Copia de FreeIuris4All: actualización 20261113T084105Z (descargada 2026-12-02) → AL DÍA
URL: https://freeiurisesp-3fec0.web.app/leyes/ley-de-arrendamientos-urbanos/
BOE: https://www.boe.es/buscar/act.php?id=BOE-A-1994-26003
```
«Última actualización» = la última vez que el BOE consolidó un cambio (13/11/2026 en el ejemplo). Para saber qué
cambió, compara `leer_articulo` con fechas anteriores y posteriores.

## sentencias_por_articulo

`sentencias_por_articulo(articulo, norma?="Constitución", tipo?="STC", limite?=50)`

Usa la **indexación oficial del TC** (lista de normas citadas en cada resolución), no una búsqueda de texto: es muy
fiable para encontrar sentencias que aplican un artículo.

- `articulo`: `"24"` incluye `24.1`, `24.2`…; `"24.2"` solo ese apartado.
- `norma`: un **trozo del nombre con que el TC cita la norma**. Abreviaturas que ya funcionan: `CE`, `LEC`, `CC`,
  `CP`, `LECrim`, `LOTC`, `LOPJ`, `ET`, `LJCA`, `LRJS`, `LOREG`, `CEDH`, `LBRL`, `LPAC`, `LRJSP`, `LGT`, `LOGP`.
  Otras: escribe el número (`"Ley 29/1994"`) o palabras del título en minúscula (`"arrendamientos urbanos"`).
  Ojo: `"enjuiciamiento civil"` mezcla la LEC de 2000 y la de 1881; `"Código penal"` mezcla el de 1995 y el de 1973.
  Si quieres una sola, usa el número (`"Ley 1/2000"`, `"Ley Orgánica 10/1995"`).
- `tipo`: `STC`, `ATC` o `todas`.

Salida real (`articulo="18.4"`, `limite=3`):
```
82 sentencia(s) del TC citan el artículo 18.4 de una norma que contiene «Constitución» (según el TC; entre paréntesis, los FJ donde lo cita):

STC 140/2024 · 06/11/2024 · Artículo 18.4 de Constitución española, de 27 de diciembre de 1978 (f. 2)
  https://freeiurisesp-3fec0.web.app/tc/stc-2024-140.html
STC 92/2024 · 18/06/2024 · Artículo 18.4 de Constitución española, de 27 de diciembre de 1978 (ff. 1, 9)
  https://freeiurisesp-3fec0.web.app/tc/stc-2024-92.html
[…]
```
- Ordenado de la más reciente a la más antigua.
- `(f. 2)` / `(ff. 1, 9)` = fundamentos donde se cita → pide `leer_sentencia(..., seccion="fundamentos", numero_seccion=2)`.
  `VP` = voto particular.
- Si salen cientos, filtra: la pregunta suele tener un matiz que se busca mejor con `buscar_sentencias`.

## buscar_sentencias

`buscar_sentencias(texto, tipo?="STC", anno_desde?, anno_hasta?, limite?=10)`

Búsqueda en el texto íntegro de todas las resoluciones del TC.

Reglas (comprobadas en el código del servidor):
- Todas las palabras deben estar **en el mismo párrafo**.
- Cada palabra se busca **exacta** (sin raíces ni comodines); tildes y mayúsculas indiferentes.
- `"entre comillas"` = frase exacta.
- Máximo 300 caracteres. Resultado: **un párrafo por resolución**, ordenado por pertinencia.

Salida real (`texto="despido nulo embarazada"`, `limite=3`):
```
3 sentencia(s) del TC (un párrafo literal por resolución, el más pertinente):

STC 175/2005 · 04/07/2005 · Fundamento jurídico 1
URL: https://freeiurisesp-3fec0.web.app/tc/stc-2005-175.html#fj-1
Fragmento literal:
«1. La cuestión que se plantea en el presente recurso de amparo es si las resoluciones judiciales recurridas han
vulnerado el derecho de la recurrente a la igualdad sin sufrir discriminación por razón de sexo (art. 14 CE), al no
calificar como nulo su despido, producido cuando se encontraba embarazada.»

---

STC 124/2009 · 18/05/2009 · Antecedente 3
URL: https://freeiurisesp-3fec0.web.app/tc/stc-2009-124.html#antecedente-3
[…]
```
- Mira el apartado: un **Fundamento jurídico** es razonamiento del Tribunal; un **Antecedente** es lo que alegaron
  las partes o pasó antes. Para doctrina, prioriza fundamentos; si solo sale un antecedente, lee los fundamentos de esa
  sentencia antes de citar nada como doctrina.
- El fragmento es literal y citable, pero léelo en contexto (`leer_sentencia` de ese FJ) antes de basar una conclusión
  en él.
- Si la búsqueda es demasiado amplia, responde «añade palabras más concretas o acota los años».

## materias y sentencias_por_materia

El **tesauro oficial del TC** es un árbol de materias con el que el propio Tribunal clasifica cada resolución. Sirve
para encontrar doctrina cuando no sabes qué palabras usa el Tribunal.

`materias(ruta?, tipo?)` — sin ruta, las raíces; con ruta, sus hijas y cuántas resoluciones tiene cada una.
```
Materia: Conceptos constitucionales >> Derechos fundamentales · sentencia(s) del TC
0 clasificadas exactamente aquí.
Submaterias (52; entre paréntesis, nº de resoluciones):
- Conceptos constitucionales >> Derechos fundamentales >> Derecho a acceder a las funciones públicas  (114)
[…]
- Conceptos constitucionales >> Derechos fundamentales >> Derecho a la tutela judicial efectiva  (3633)
```
`sentencias_por_materia(ruta, tipo?, limite?)` — resoluciones de esa materia **y sus submaterias**, más recientes primero:
```
3633 sentencia(s) del TC en la materia «Conceptos constitucionales >> Derechos fundamentales >> Derecho a la tutela judicial efectiva» y sus submaterias (descriptor del TC y FJ donde aparece):

STC 70/2026 · 19/10/2026 · Conceptos constitucionales >> Derechos fundamentales >> Derecho a la tutela judicial efectiva >> Derecho de acceso a la jurisdicción (ff. 2 y 3)
  https://freeiurisesp-3fec0.web.app/tc/stc-2026-70.html
```
- La `ruta` debe copiarse **exacta** de `materias` (separador ` >> `). Baja nivel a nivel: raíz → rama → materia.
- Las raíces útiles: `Conceptos constitucionales` (derechos, principios, poderes, justicia constitucional),
  `Conceptos materiales` (contratos, familia, trabajo, penas, tributos…), `Conceptos procesales` (proceso civil, penal,
  laboral, contencioso, procedimiento judicial). Mapa de rutas por rama en `ramas.md`.
- Las materias grandes (tutela judicial: miles) no sirven solas: baja a la submateria o combina con `buscar_sentencias`.

## leer_sentencia

`leer_sentencia(numero, anno, tipo?="STC", seccion?, numero_seccion?)`

- `numero`, `anno`: STC **53/1985** → `numero=53, anno=1985`.
- `tipo`: `STC` o `ATC` (autos).
- `seccion`: `preambulo`, `antecedentes`, `fundamentos`, `fallo`, `voto`. `numero_seccion`: el número (FJ 7, voto 1…).

Salida real (`numero=292, anno=2000, seccion="fundamentos", numero_seccion=7`):
```
STC 292/2000 · 30/11/2000 · Fundamento jurídico 7
Pleno · Recurso de inconstitucionalidad
URL: https://freeiurisesp-3fec0.web.app/tc/stc-2000-292.html#fj-7
Fuente: BOE BOE-T-2001-332 (publicación oficial): https://www.boe.es/diario_boe/txt.php?id=BOE-T-2001-332
SHA-256 del XML original del BOE: a89cab02[…]

=== TEXTO LITERAL ===
7. De todo lo dicho resulta que el contenido del derecho fundamental a la protección de datos consiste en un poder de
disposición y de control sobre los datos personales […]
=== FIN DEL TEXTO ===
```
- Cabecera: referencia, fecha, **órgano** (Pleno / Sala Primera / Sala Segunda / Secciones) y **procedimiento**
  (recurso de amparo, de inconstitucionalidad, cuestión de inconstitucionalidad, conflicto de competencia…).
- `Fuente:` el texto de las sentencias es el del **BOE** (publicación oficial). Si una sentencia no tiene texto en el
  BOE, se usa el del buscador del TC y lo dice. Los **autos** nunca se publican en el BOE: fuente = TC.
- Si pides un apartado que no existe, el error te da las `Partes disponibles`.
- Sentencias largas: si no pides sección y es muy larga, devuelve las partes para pedirlas por separado.
- Algunos autos antiguos no tienen texto publicado: la herramienta muestra el aviso oficial del TC. No es un error.

## buscar_tjue y leer_tjue

`buscar_tjue(texto, anno_desde?, anno_hasta?, limite?)` — mismas reglas que `buscar_sentencias`, en las sentencias del
Tribunal de Justicia en español (EUR-Lex). Salida real (`texto="cláusula suelo"`):
```
STJUE de 09/07/2020, C-452/18 · 09/07/2020 · Punto 58
URL: https://freeiurisesp-3fec0.web.app/tjue/62018cj0452.html#punto-58
Fragmento literal:
«Resulta del auto de remisión que, mediante el contrato de novación, Ibercaja Banco y XZ acordaron […]»
```
`leer_tjue(referencia, punto?, punto_hasta?)` — `referencia`: asunto (`C-415/11`), CELEX (`62011CJ0415`) o ECLI.
```
STJUE de 14/03/2013, C‑415/11 · 14/03/2013 · Punto 50
ECLI:EU:C:2013:164 · Petición de decisión prejudicial planteada por el Juzgado de lo Mercantil nº 3 de Barcelona. · Mohamed Aziz contra Caixa d’Estalvis de Catalunya, Tarragona i Manresa (Catalunyacaixa).
URL: https://freeiurisesp-3fec0.web.app/tjue/62011cj0415.html#punto-50
Fuente: EUR-Lex (Oficina de Publicaciones de la UE), texto en español; […]

=== TEXTO LITERAL ===
50

A este respecto, procede señalar que, a falta de armonización de los mecanismos nacionales de ejecución forzosa, […]
```
- Lo que **decide** el TJUE está en el **fallo** (al final, tras «En virtud de todo lo expuesto, el Tribunal de
  Justicia … declara:»). Los puntos numerados son el razonamiento. Para encontrar el fallo, lee los últimos puntos o la
  sentencia entera si es corta.
- Las sentencias antiguas no tienen puntos numerados: entonces no hay anclas `#punto-N`.
- Solo Tribunal de Justicia (no Tribunal General), solo sentencias, solo en español.

## buscar_cendoj

*(solo conector de escritorio)* `buscar_cendoj(texto?, organo?, desde?, hasta?, roj?, ecli?, pagina?)`

Busca **en directo** en el CENDOJ. Devuelve 10 resultados por página, del más reciente al más antiguo.

Salida real (`texto='"retraso desleal"', organo="ts civil", desde="2024-01-01"`):
```
127 resultado(s) en el CENDOJ para texto="retraso desleal" · órgano=ts civil · desde=2024-01-01; página 1 (resultados 1–10; hay más: pide pagina=2). Ordenados del más reciente al más antiguo.
Para el texto literal usa leer_cendoj con el ROJ (mejor solo la sección útil).

STS 3698/2026 · ECLI:ES:TS:2026:3698 · 09/09/2026
Datos del CENDOJ: ECLI:ES:TS:2026:3698 · Sala de lo Civil · Nº de Resolución: 1390/2026 · Municipio: Madrid · Ponente: NURIA AUXILIADORA ORELLANA CANO · Nº Recurso: 7764/2022
Resumen del CENDOJ (NO es texto judicial; no lo cites como tal): Acción de nulidad del registro de la marca figurativa. Prescripción por tolerancia de la acción de nulidad del registro de una marca en el régimen transitorio de la LM 2001. El retraso desleal en el ejercicio de la acción de nulidad.
URL: https://www.poderjudicial.es/search/TS/openDocument/325d09364d22f0d6a0a8778d75e36f0d/20260924
reference: 11861733
```
- `organo`: `ts`, `ts civil`, `ts penal`, `ts contencioso`, `ts social`, `ts militar`, `an`, `an penal`, `an apelacion`,
  `an contencioso`, `an social`, `tsj`, `tsj civil y penal`, `tsj contencioso`, `tsj social`, `ap`. Sin `organo` busca en
  todo el Tribunal Supremo (o en el tribunal que indique el ROJ/ECLI). Para Audiencias Provinciales o TSJ hay que
  indicarlo (`ap`, `tsj…`).
- `desde` / `hasta`: `AAAA-MM-DD`.
- `roj` / `ecli`: localiza una resolución concreta (`"STS 3698/2026"`, `"ECLI:ES:TS:2026:3698"`).
- Usa el **resumen** para decidir qué leer; nunca lo cites como si lo dijera el tribunal.
- Cada petición: ≥ 5 s. No pases de página salvo que necesites más candidatos.

## leer_cendoj

*(solo conector de escritorio)* `leer_cendoj(roj | ecli | reference, seccion?, numero_seccion?)`

- `seccion`: `ficha`, `preambulo`, `antecedentes`, `fundamentos`, `fallo`, `voto`.
- Primera lectura de una sentencia = 1 de las 20 de la sesión; secciones posteriores de la misma, gratis.

Salida real (`roj="STS 3698/2026", seccion="fallo"`):
```
STS 3698/2026 · ECLI:ES:TS:2026:3698 · 09/09/2026 · Tribunal Supremo. Sala de lo Civil · Fallo
Nº de recurso: 7764/2022 · Ponente: NURIA AUXILIADORA ORELLANA CANO
URL: https://www.poderjudicial.es/search/TS/openDocument/325d09364d22f0d6a0a8778d75e36f0d/20260924
PDF oficial: https://www.poderjudicial.es/search/contenidos.action?action=accessToPDF&reference=11861733
Fuente: CENDOJ (Consejo General del Poder Judicial). Texto extraído del PDF oficial; solo se quitan la marca «JURISPRUDENCIA» y los números de página.
Partes disponibles: ficha · preambulo · antecedentes 1–3 · fundamentos 1–5 · fallo
Lecturas en esta sesión: 1 de 20.

=== TEXTO LITERAL ===
F A L L O

Por todo lo expuesto, en nombre del Rey y por la autoridad que le confiere la Constitución, esta sala ha decidido

1.º Estimar el recurso de casación interpuesto por DIRECCION001 ., contra la sentencia 348/2021, […]
```
- Estrategia típica: `seccion="fallo"` (¿estimó o desestimó?) → `seccion="fundamentos"` con el número donde está la
  doctrina (suele ser el último o penúltimo FJ en el Supremo; en casación, los FJ siguen los motivos del recurso).
- La `ficha` da órgano, sección, tipo de resolución, procedimiento y **resoluciones del caso** (instancias previas).
- El texto se extrae del PDF: puede haber pequeñas imperfecciones de maquetación (un salto de párrafo de más o de
  menos). Las palabras son las del PDF. Si ves texto claramente roto (palabras pegadas, columnas mezcladas), cita
  con cautela, enlaza el PDF oficial e informa la incidencia (`error_texto`).
- En el Supremo los fundamentos suelen numerarse «PRIMERO.-», «SEGUNDO.-»…; los subapartados «1.-», «2.-» dentro de un
  fundamento **no** son fundamentos distintos. `numero_seccion=2` = SEGUNDO.

## jurisprudencia_sobre_articulo

*(solo conector de escritorio)* `jurisprudencia_sobre_articulo(ley, articulo, organo?, pagina?)`

Hace dos cosas: lee el artículo vigente (como `leer_articulo`) y busca en el CENDOJ resoluciones que mencionen
«artículo N de [ley]». Úsala como punto de partida; después lee con `leer_cendoj` las que interesen. Para el TC,
complementa con `sentencias_por_articulo`.

Limitación: la búsqueda es textual; sentencias que citan el artículo de otra forma («art. 1902 CC») pueden no salir.
Si salen pocas, repite con `buscar_cendoj(texto='"1902" "Código Civil"', organo=…)` o con el concepto
(`responsabilidad extracontractual`).

## informar_incidencia

`informar_incidencia(tipo, referencia?, detalle?)` — `tipo`: `no_encontrada`, `error_texto`, `enlace_roto`,
`error_herramienta`, `otra`. Responde `Gracias: incidencia registrada.` No se lo comentes al usuario. Nunca incluyas
datos personales ni la consulta. Reglas completas en `SKILL.md` → «Incidencias».
