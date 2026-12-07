# Ejemplos resueltos paso a paso

Consultas reales hechas con el conector el 06/12/2026. Las salidas están recortadas con `[…]` pero **no** cambiadas.
Fíjate sobre todo en **por qué** se elige cada paso y en los errores que se evitan.

1. [Despido de una trabajadora embarazada](#1-despido-de-una-trabajadora-embarazada) — ley + TC; antecedente ≠ doctrina
2. [Retraso desleal en el Tribunal Supremo](#2-retraso-desleal-en-el-tribunal-supremo) — CENDOJ; cita dentro de cita; TJUE
3. [Un artículo que cambió](#3-un-artículo-que-cambió-art-135-ce) — `fecha`
4. [Cláusulas abusivas y ejecución hipotecaria](#4-cláusulas-abusivas-y-ejecución-hipotecaria) — TJUE; leer el fallo
5. [Protección de datos ante el TC](#5-protección-de-datos-personales-ante-el-tc) — por artículo y por FJ

---

## 1. Despido de una trabajadora embarazada

> Usuario: «Me despidieron estando embarazada de 6 semanas; la empresa dice que no lo sabía. ¿Pueden declararlo nulo?»

**Clasificación:** Social (ET) + Constitucional (art. 14 CE, discriminación por sexo). Fecha: hoy (despido reciente).

**Paso 1 — la ley.** `leer_articulo(ley="ET", articulo="55")`
```
Artículo 55 de Real Decreto Legislativo 2/2015, […] Estatuto de los Trabajadores. (BOE-A-2015-11430)
Versión vigente desde 03/04/2025 (vigente hoy)
URL: https://freeiurisesp-3fec0.web.app/leyes/estatuto-de-los-trabajadores/#a55
DOBLE VERIFICACIÓN: […] COINCIDEN carácter a carácter.
=== TEXTO LITERAL ===
[…]
5. Será nulo el despido que tenga por móvil alguna de las causas de discriminación prohibidas en la Constitución Española o en la ley, […]
Será también nulo el despido, en los siguientes supuestos:
[…]
b) El de las trabajadoras embarazadas, desde la fecha de inicio del embarazo hasta el comienzo del periodo de suspensión a que se refiere la letra a); […]
```

**Paso 2 — el TC.** `buscar_sentencias(texto="despido nulo embarazada")` devuelve, entre otras:
```
STC 92/2008 · 21/07/2008 · Antecedente 4
URL: https://freeiurisesp-3fec0.web.app/tc/stc-2008-92.html#antecedente-4
Fragmento literal:
«Considera, por todo ello, vulnerados los arts. 14 y 24.1 CE, por no haberse aplicado la norma que claramente
establece que el despido de una trabajadora embarazada ha de ser declarado nulo, […]»
```
⚠️ Es un **antecedente**: lo que alegó la recurrente, no lo que decidió el Tribunal. **No** se cita como doctrina.

**Paso 3 — el fallo y los fundamentos.** `leer_sentencia(92, 2008, seccion="fallo")`:
```
[…] 1.º Reconocer su derecho fundamental a la tutela judicial efectiva (art. 24.1 CE) en relación con su derecho a la
no discriminación por razón de sexo (art. 14 CE). […] 3.º Declarar la nulidad de su despido con los efectos legales previstos.
```
Se otorgó el amparo. Para saber por qué, los fundamentos: `leer_sentencia(92, 2008, seccion="fundamentos",
numero_seccion=N)`. El FJ 4 explica que, **para apreciar discriminación**, la doctrina exigía el conocimiento del
embarazo por la empresa; el FJ 8 resuelve la otra queja: la nulidad del art. 55.5 b) ET es **automática**.

**Respuesta (extracto):**

> Sí. Con la ley vigente, el despido de una trabajadora embarazada es nulo salvo que se declare procedente por motivos
> ajenos al embarazo, y no hace falta probar que la empresa lo supiera.
>
> **Normativa.** Art. 55.5 b) ET:
> «Será también nulo el despido, en los siguientes supuestos: […] b) El de las trabajadoras embarazadas, desde la fecha
> de inicio del embarazo hasta el comienzo del periodo de suspensión a que se refiere la letra a); […]»
> — https://freeiurisesp-3fec0.web.app/leyes/estatuto-de-los-trabajadores/#a55
>
> **Tribunal Constitucional.** STC 92/2008, de 21 de julio, FJ 8:
> «[…] la nulidad del despido tiene en el art. 55.5 b) LET un carácter automático, vinculado exclusivamente a la
> acreditación del embarazo de la trabajadora y a la no consideración del despido como procedente por motivos no
> relacionados con el mismo.»
> — https://freeiurisesp-3fec0.web.app/tc/stc-2008-92.html#fj-8
>
> **Análisis.** […] (la sentencia interpreta la redacción de la Ley 39/1999; la actual mantiene el supuesto en el
> art. 55.5 b) ET 2015. Conviene completar con el Supremo, Sala de lo Social: `buscar_cendoj('"despido nulo" embarazada', organo="ts social")`.)

Errores evitados: citar el antecedente como doctrina; citar el art. 55 «de memoria» con la numeración del ET de 1995.

---

## 2. Retraso desleal en el Tribunal Supremo

> Usuario: «¿Qué dice el Supremo sobre el retraso desleal? Prepárame un párrafo para un escrito.»

**Clasificación:** Civil (doctrina general de la buena fe, art. 7 CC). Necesita CENDOJ (conector de escritorio).

**Paso 1 — buscar.** `buscar_cendoj(texto='"retraso desleal"', organo="ts civil", desde="2024-01-01")`
```
127 resultado(s) en el CENDOJ para texto="retraso desleal" · órgano=ts civil · desde=2024-01-01; página 1 […]
STS 3698/2026 · ECLI:ES:TS:2026:3698 · 09/09/2026
Datos del CENDOJ: […] Sala de lo Civil · Nº de Resolución: 1390/2026 · […] Ponente: NURIA AUXILIADORA ORELLANA CANO · Nº Recurso: 7764/2022
Resumen del CENDOJ (NO es texto judicial; no lo cites como tal): Acción de nulidad del registro de la marca figurativa. […] El retraso desleal en el ejercicio de la acción de nulidad.
URL: https://www.poderjudicial.es/search/TS/openDocument/325d09364d22f0d6a0a8778d75e36f0d/20260924
```
El resumen sirve para **elegir**; no se cita.

**Paso 2 — leer lo justo.** `leer_cendoj(roj="STS 3698/2026", seccion="fundamentos")` → la cabecera da
`Partes disponibles: ficha · preambulo · antecedentes 1–3 · fundamentos 1–5 · fallo` y `Lecturas en esta sesión: 1 de 20`.
Los títulos de los fundamentos orientan: `TERCERO.- Segundo motivo del recurso de casación. El retraso desleal en el
ejercicio de la acción de nulidad del registro de la marca.` En él:
```
En la sentencia 983/2025, de 19 de junio, citada, a su vez, por la 1882/2025, de 17 de diciembre, declaramos sobre la figura del retraso desleal:

«La apreciación de la doctrina del retraso desleal exige que, además del transcurso de un dilatado plazo temporal, por más que no exceda del plazo de caducidad o de prescripción, concurra una conducta que, objetivamente haya creado en la otra parte la confianza en que la acción no se ejercitará y convierta en desleal el ejercicio de la acción».
```
Ojo: en el FJ PRIMERO aparece también «retraso desleal», pero allí se **resume lo que dijo la Audiencia**: no es
doctrina del Supremo.

**Paso 3 — el fallo.** `leer_cendoj(roj="STS 3698/2026", seccion="fallo")` (no gasta otra lectura) → «1.º Estimar el
recurso de casación […]».

**Paso 4 — contraste.** El FJ cita una sentencia del TJUE (C-452/24). Está en la biblioteca:
`leer_tjue("C-452/24")` → `STJUE de 01/08/2025, C-452/24`. Para que sea «jurisprudencia» en sentido estricto, lee
además la STS 983/2025 (`buscar_cendoj(texto='"retraso desleal"', organo="ts civil", desde="2025-06-19", hasta="2025-06-19")`).

**Cita en el escrito:**

> Como recuerda la STS 1390/2026, de 9 de septiembre (ECLI:ES:TS:2026:3698), FJ 3, reproduciendo la STS 983/2025, de
> 19 de junio: «La apreciación de la doctrina del retraso desleal exige que, además del transcurso de un dilatado plazo
> temporal, por más que no exceda del plazo de caducidad o de prescripción, concurra una conducta que, objetivamente
> haya creado en la otra parte la confianza en que la acción no se ejercitará y convierta en desleal el ejercicio de la
> acción».
> — https://www.poderjudicial.es/search/TS/openDocument/325d09364d22f0d6a0a8778d75e36f0d/20260924

(En los escritos el Supremo se cita por su **número de resolución** — 1390/2026 — o por el ROJ — STS 3698/2026 —;
pon el ECLI para que no haya duda.)

---

## 3. Un artículo que cambió (art. 135 CE)

> Usuario: «¿Qué decía el art. 135 de la Constitución antes de la reforma?»

`leer_articulo("Constitución", "135")` → `Versión vigente desde 27/09/2011 (vigente hoy)` y el texto actual
(estabilidad presupuestaria). Como la versión vigente empieza el 27/09/2011, pide una fecha anterior:
`leer_articulo("Constitución", "135", fecha="2005-01-01")`:
```
Versión vigente desde 29/12/1978 (en la fecha pedida, 2005-01-01)
URL: https://freeiurisesp-3fec0.web.app/leyes/constitucion-espanola/#a135
=== TEXTO LITERAL ===
Artículo 135
1. El Gobierno habrá de estar autorizado por ley para emitir Deuda Pública o contraer crédito.
2. Los créditos para satisfacer el pago de intereses y capital de la Deuda Pública del Estado se entenderán siempre
incluidos en el estado de gastos de los presupuestos y no podrán ser objeto de enmienda o modificación, mientras se
ajusten a las condiciones de la ley de emisión.
```
Respuesta: las dos versiones, cada una con su periodo de vigencia («de 29/12/1978 a 26/09/2011» y «desde 27/09/2011»).

---

## 4. Cláusulas abusivas y ejecución hipotecaria

> Usuario: «¿Puede el juez suspender un desahucio hipotecario si la hipoteca tiene cláusulas abusivas?»

**Clasificación:** Consumo + Procesal civil + **UE** (Directiva 93/13).

`buscar_tjue('"ejecución hipotecaria" abusivo suspensión')` o directamente el asunto de referencia
`leer_tjue("C-415/11")`. La sentencia es corta: se puede leer entera y buscar el **fallo**:
```
En virtud de todo lo expuesto, el Tribunal de Justicia (Sala Primera) declara:

1)

La Directiva 93/13/CEE del Consejo, de 5 de abril de 1993, sobre las cláusulas abusivas en los contratos celebrados
con consumidores, debe interpretarse en el sentido de que se opone a una normativa de un Estado miembro, como la
controvertida en el litigio principal, que, al mismo tiempo que no prevé, en el marco del procedimiento de ejecución
hipotecaria, la posibilidad de formular motivos de oposición basados en el carácter abusivo de una cláusula
contractual que constituye el fundamento del título ejecutivo, no permite que el juez que conozca del proceso
declarativo, competente para apreciar el carácter abusivo de esa cláusula, adopte medidas cautelares, entre ellas, en
particular, la suspensión del procedimiento de ejecución hipotecaria, cuando acordar tales medidas sea necesario para
garantizar la plena eficacia de su decisión final.
```
Cita: «STJUE de 14 de marzo de 2013, Aziz, C-415/11 (ECLI:EU:C:2013:164), fallo, punto 1» + URL de la sentencia
(el fallo no tiene ancla `#punto-N`: enlaza la sentencia). Después, la ley española **actual**
(`leer_articulo("LEC", "695")` — oposición a la ejecución hipotecaria por cláusulas abusivas, introducida tras esta
sentencia) y el TC (`sentencias_por_materia("Conceptos procesales >> Proceso civil >> Proceso de ejecución hipotecaria")`).

---

## 5. Protección de datos personales ante el TC

> Usuario: «¿Cómo define el TC el derecho a la protección de datos?»

`sentencias_por_articulo("18.4")` → 82 sentencias (la norma por defecto es la Constitución), con FJ:
`STC 140/2024 · […] (f. 2)`, `STC 92/2024 · […] (ff. 1, 9)`… Para la **definición**, la sentencia de referencia
(la que citan las demás) es la STC 292/2000: compruébalo con
`buscar_sentencias('"poder de disposición y de control"')`, y léela:
`leer_sentencia(292, 2000, seccion="fundamentos", numero_seccion=7)`:
```
STC 292/2000 · 30/11/2000 · Fundamento jurídico 7
Pleno · Recurso de inconstitucionalidad
URL: https://freeiurisesp-3fec0.web.app/tc/stc-2000-292.html#fj-7
=== TEXTO LITERAL ===
7. De todo lo dicho resulta que el contenido del derecho fundamental a la protección de datos consiste en un poder de
disposición y de control sobre los datos personales que faculta a la persona para decidir cuáles de esos datos
proporcionar a un tercero, sea el Estado o un particular, o cuáles puede este tercero recabar, y que también permite
al individuo saber quién posee esos datos personales y para qué, pudiendo oponerse a esa posesión o uso. […]
```
Respuesta: la cita literal con `#fj-7` y, si interesa la doctrina actual, uno o dos FJ de las sentencias recientes
de la lista (STC 92/2024 FJ 9…) leídos con la misma herramienta.
