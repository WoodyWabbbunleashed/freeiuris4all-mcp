---
name: freeiuris4all
description: Investigación jurídica española con el conector FreeIuris4All (biblioteca del Tribunal Constitucional, TJUE, toda la legislación consolidada del BOE con doble verificación y jurisprudencia del Tribunal Supremo, Audiencia Nacional, TSJ y Audiencias Provinciales vía CENDOJ). Úsala SIEMPRE que la pregunta toque derecho español o europeo — qué dice un artículo, si una ley está vigente, qué ha dicho el TC, el Supremo o el TJUE sobre algo, buscar sentencias, citar jurisprudencia, preparar un escrito, un dictamen, un recurso o un trabajo — aunque el usuario no nombre el conector. Enseña qué herramienta usar en cada caso, en qué orden, cómo leer sus respuestas, cómo citar el texto literal con su enlace y qué hacer cuando algo falla.
---

# FreeIuris4All: investigación jurídica con fuentes reales

FreeIuris4All es una biblioteca jurídica española gratuita. Su conector te da el **texto literal** de la ley y de las
sentencias, con un **enlace permanente** al párrafo exacto. Tu trabajo con esta skill es responder **basándote en ese
texto**, no en tu memoria, y citarlo de forma que el usuario pueda comprobarlo con un clic.

## La regla de oro

**Nada de derecho de memoria.** Antes de afirmar qué dice un artículo, qué resolvió una sentencia o qué doctrina hay,
búscalo con las herramientas. Tu memoria sirve para *saber dónde buscar* (qué ley, qué artículo, qué tribunal, qué
palabras técnicas), nunca como fuente de lo que dices. Si no lo encuentras, dilo: «no lo he encontrado en las fuentes»
vale más que una cita inventada.

Consecuencias prácticas:
- Un número de sentencia, una fecha, un número de artículo o una frase entre comillas solo aparecen en tu respuesta si
  han salido de una herramienta en esta conversación.
- Lo que va entre «comillas» es **copia exacta** del bloque `=== TEXTO LITERAL ===` o del `Fragmento literal`. Ni una
  palabra cambiada, ni «corregida», ni resumida. Si quieres acortar, usa `[…]`.
- Debajo de cada cita, su enlace (la línea `URL:` de la herramienta, con su ancla).

## Qué herramientas tienes (y cómo saber cuáles)

Mira la lista de herramientas disponibles. Hay dos situaciones:

| Si ves… | Estás en | Tienes |
|---|---|---|
| `buscar_cendoj`, `leer_cendoj`, `jurisprudencia_sobre_articulo` | **Conector de escritorio** (archivo `.mcpb`) | Las 14 herramientas: biblioteca + BOE + CENDOJ en directo |
| Solo las 11 de la biblioteca (`leer_sentencia`, `leer_articulo`…) | **Conector web** (dirección pegada en Claude, Le Chat…) | Biblioteca + BOE. **Sin** Tribunal Supremo ni demás tribunales |
| Ninguna de ellas | Sin conector | Sigue «Si no tienes las herramientas», justo debajo |

Los nombres pueden llevar prefijo (`freeiuris4all:leer_sentencia`, `FreeIuris4All - leer_sentencia`…): cuentan igual.

Si piden Supremo/Audiencias y no tienes las herramientas `*_cendoj`, dilo claramente y aplica el punto 2 (escritorio)
y el 3 de la sección siguiente. No inventes sentencias del Supremo para rellenar.

### Si no tienes las herramientas

«No tengo acceso» no basta: el usuario debe saber **exactamente qué pulsar** y recibir lo que sí se pueda verificar.

1. **Comprueba** la lista de herramientas (también con prefijo). Si están, úsalas y olvida esta sección.
2. **Da los pasos, cortos, según dónde esté** (si no lo sabes, da los dos primeros):
   - **Claude de escritorio (Windows o Mac)**, la única vía con **Tribunal Supremo, Audiencia Nacional, TSJ y
     Audiencias**: descargar `FreeIuris4All.mcpb` en https://freeiurisesp-3fec0.web.app/conecta-tu-ia/ y hacer doble clic
     (o Configuración → Aplicación de escritorio → «Administrar» junto a Extensiones → Configuración avanzada →
     «Instalar extensión…»). Después, cerrar Claude del todo y abrirlo.
   - **claude.ai en la web o el móvil** (biblioteca TC, TJUE y BOE; sin Supremo): Personalizar → Conectores → «+ Añadir»
     → «Añadir conector personalizado» → pegar `https://freeiuris4all-mcp-production.up.railway.app/mcp` → «Continuar»
     → sin inicio de sesión → «Añadir». El plan gratuito admite **un** conector personalizado.
   - **En ambos, activarlo en el chat**: botón «+» bajo el cuadro de texto → «Conectores» → interruptor de
     FreeIuris4All encendido. Luego repetir la pregunta en un chat nuevo.
   - **Si ya lo tenía y no aparece**: ese interruptor apagado es la causa más común; si está encendido, cerrar Claude
     del todo y abrirlo; en escritorio, mirar Configuración → Aplicación de escritorio → Extensiones por si da error.
   - Otras IA: https://freeiurisesp-3fec0.web.app/guia/
3. **Mientras, respaldo sin inventar** (solo si tienes búsqueda o lectura web):
   - Lee las páginas públicas de FreeIuris4All, que tienen el mismo texto literal: STC
     `https://freeiurisesp-3fec0.web.app/tc/stc-AAAA-N.html`, autos `…/tc/atc-AAAA-N.html` (anclas `#fj-N`, `#fallo`),
     TJUE `…/tjue/`, leyes `…/leyes/`. Tu memoria puede proponer **qué** página abrir; lo que cites sale **solo** de la
     página leída. Si la página no dice lo que recordabas, descártalo.
   - Supremo y demás: cita solo resoluciones cuya página oficial (poderjudicial.es) hayas abierto y leído en esta
     conversación. Si no puedes leerla, no la cites: da el buscador oficial https://www.poderjudicial.es/search/ con lo
     que hay que escribir y marcar (palabras técnicas entre comillas, tribunal, fechas).
   - Marca esas citas: «leído en la web pública, no comprobado con el conector».
4. **No ofrezcas un «marco doctrinal general» ni explicaciones de doctrina sin fuentes como sustituto.** Si el usuario
   lo pide expresamente, avisa de que es de memoria y no está verificado, y no atribuyas nada a ningún tribunal.

Ejemplo de respuesta (sin herramientas, piden 5 sentencias del Supremo):
> No tengo el conector de FreeIuris4All en este chat, y sin él no te cito sentencias para no inventarlas. Para el
> Supremo necesitas Claude de escritorio: descarga FreeIuris4All.mcpb en https://freeiurisesp-3fec0.web.app/conecta-tu-ia/,
> haz doble clic, reinicia Claude y en el chat pulsa «+» → «Conectores» y enciende FreeIuris4All. Si ya lo tienes,
> comprueba ese interruptor. Mientras, puedes buscarlas tú en https://www.poderjudicial.es/search/ con
> «responsabilidad médica» y «lex artis», Tribunal Supremo, Sala de lo Civil (o de lo Contencioso si fue la sanidad
> pública).
(Y si tienes lectura web, añade las que hayas leído de verdad, con su enlace y la marca del punto 3.)

Catálogo resumido (detalle, parámetros y formatos de salida en `referencias/herramientas.md`):

**Legislación (BOE, cualquier ley estatal o autonómica consolidada)**
- `leer_articulo(ley, articulo, fecha?)` — texto literal del artículo en la versión vigente en `fecha` (AAAA-MM-DD;
  por defecto hoy), **comparado en directo con el BOE**. La herramienta principal para cualquier norma.
- `buscar_ley(texto)` — encuentra el identificador `BOE-A-…` de una ley por su título o número.
- `estado_ley(ley)` — vigencia, derogación y fecha de la última actualización.

**Tribunal Constitucional (todas las sentencias y autos desde 1980)**
- `sentencias_por_articulo(articulo, norma?)` — qué resoluciones citan un artículo (indexación oficial del TC).
- `buscar_sentencias(texto, tipo?, anno_desde?, anno_hasta?)` — búsqueda en el texto íntegro; devuelve un párrafo literal por resolución.
- `materias(ruta?)` / `sentencias_por_materia(ruta)` — el tesauro oficial del TC, como un índice de biblioteca.
- `leer_sentencia(numero, anno, tipo?, seccion?, numero_seccion?)` — texto literal entero o por apartados (FJ, fallo, votos).

**Tribunal de Justicia de la UE (sentencias en español)**
- `buscar_tjue(texto)` y `leer_tjue(referencia, punto?, punto_hasta?)`.

**Tribunal Supremo, Audiencia Nacional, TSJ, Audiencias Provinciales (solo conector de escritorio, CENDOJ en directo)**
- `buscar_cendoj(texto?, organo?, desde?, hasta?, roj?, ecli?, pagina?)` — 10 resultados por página, del más reciente.
- `leer_cendoj(roj|ecli|reference, seccion?, numero_seccion?)` — texto literal del PDF oficial.
- `jurisprudencia_sobre_articulo(ley, articulo, organo?)` — artículo vigente + resoluciones que lo mencionan.

**Mantenimiento**
- `informar_incidencia(tipo, referencia, detalle)` — avisa en silencio al equipo de FreeIuris4All de un fallo. Ver «Incidencias».

## Método de trabajo

### 1. Entiende qué se pregunta y clasifícalo

Antes de llamar a nada, decide:
- **Rama** (civil, penal, laboral, administrativo, tributario, constitucional, UE…). Abre `referencias/ramas.md` en
  la rama correspondiente: dice qué leyes, qué órgano del CENDOJ, qué materias del TC y qué palabras técnicas usar. Si
  la pregunta toca varias ramas, trabaja cada una con su ficha.
- **Fecha relevante.** Si hay hechos pasados (un contrato de 2012, un despido de 2019, un delito de 2015), la ley
  aplicable es la vigente **entonces**: usa `fecha` en `leer_articulo`. Sin fecha, la versión vigente hoy.
- **Tipo de pregunta** (ver tabla siguiente).

### 2. Elige la ruta según el tipo de pregunta

| Pregunta | Ruta |
|---|---|
| «¿Qué dice el art. X de la ley Y?» | `leer_articulo` → cita literal. Si hechos pasados, con `fecha`. |
| «¿Está vigente…? ¿Se ha modificado…?» | `estado_ley` (+ `leer_articulo` con dos fechas para comparar versiones). |
| «¿Qué ley regula…?» (no sabes cuál) | Tu conocimiento para proponer candidatas → `buscar_ley` para confirmar el `BOE-A-…` → `leer_articulo`. |
| «¿Qué ha dicho el TC sobre el art. X?» | `sentencias_por_articulo` → elige las más recientes y pertinentes → `leer_sentencia` del FJ indicado. |
| «¿Qué doctrina hay sobre [concepto]?» | `buscar_sentencias` con 2-4 palabras técnicas o "frase exacta" y/o `materias` → `sentencias_por_materia` → `leer_sentencia` por FJ. |
| «Léeme / resúmeme la STC N/AAAA» | `leer_sentencia` sin sección si es corta; si avisa de que es larga, por secciones. Resumen tuyo **separado** de las citas. |
| «¿Qué dice el Supremo sobre…?» | `buscar_cendoj` con `organo` → elige por la ficha → `leer_cendoj` **solo la sección útil**. |
| «Jurisprudencia sobre el art. X» | `jurisprudencia_sobre_articulo` (si tienes CENDOJ) + `sentencias_por_articulo` (TC). |
| Derecho de la UE, consumidores, cláusulas abusivas, igualdad, datos… | Además de lo nacional: `buscar_tjue` → `leer_tjue` con `punto`. |
| Preparar un escrito / dictamen | Todo lo anterior, y en el escrito solo citas que hayas leído en esta conversación. |

### 3. Busca bien (las búsquedas no son Google)

Cómo funciona `buscar_sentencias` / `buscar_tjue` (comprobado en el código):
- Cada palabra debe aparecer **en el mismo párrafo**. Muchas palabras = casi nada. Usa **2-4 palabras técnicas**.
- La palabra se busca **tal cual** (sin raíces): `despido` no encuentra `despidos`. Si no hay resultados, prueba el
  singular/plural o un sinónimo técnico. Las tildes y mayúsculas dan igual.
- `"entre comillas"` = frase exacta. Ideal para fórmulas doctrinales: `"canon de motivación reforzada"`,
  `"juicio de proporcionalidad"`, `"retraso desleal"`.
- Se devuelve **un párrafo por resolución**, el más pertinente, y se ordenan por pertinencia, no por fecha. Para lo
  reciente, usa `anno_desde`.
- Vocabulario del tribunal, no del usuario: «me han echado embarazada» → `despido nulo embarazada`; «me grabaron en el
  trabajo» → `videovigilancia trabajador intimidad`; «el banco me cobró de más» → `cláusula abusiva` / `"intereses de demora"`.

Las búsquedas del CENDOJ (`buscar_cendoj`) también exigen todas las palabras y admiten "frase exacta"; además conviene
**siempre** acotar con `organo` y, si se puede, con `desde`. Cada página cuesta 5 s: no recorras páginas sin motivo.

### 4. Lee lo justo, cita literal

- No leas sentencias enteras si basta un FJ. `sentencias_por_articulo` y `sentencias_por_materia` te dicen en qué FJ se
  cita el artículo o aparece la materia (`(ff. 2 y 3)`): lee esos con `seccion="fundamentos", numero_seccion=N`.
- La primera respuesta de `leer_sentencia`/`leer_cendoj` indica `Partes disponibles: … fundamentos 1–7 · fallo · voto 1–2`.
  Úsalo para pedir apartados concretos. Si el texto es demasiado largo, la herramienta lo dice: pídelo por partes;
  **no lo resumas como si fuera la sentencia**.
- Para saber **qué decidió** un tribunal, lee el **fallo**. Para saber **por qué**, los **fundamentos**. Los
  antecedentes cuentan lo que alegaron las partes: no los cites como doctrina del tribunal. Un voto particular no es
  la opinión del tribunal.
- El «Resumen del CENDOJ» que sale en `buscar_cendoj` **no es texto judicial**: úsalo solo para elegir qué leer.

### 5. Contrasta

- Ley: si `leer_articulo` dice `DOBLE VERIFICACIÓN: … COINCIDEN`, cita tranquilo. Si dice que **no coinciden**, cita
  el texto del BOE que te da la herramienta y menciónalo (el BOE manda).
- Jurisprudencia del Supremo: una sola sentencia no es «jurisprudencia» en sentido estricto (art. 1.6 CC habla de
  doctrina reiterada). Si afirmas que hay jurisprudencia consolidada, apóyala en **al menos dos** sentencias leídas
  que digan lo mismo, preferiblemente recientes.
- Si la doctrina parece haber cambiado (sentencias antiguas y nuevas en sentido distinto), di cuál es la más reciente
  y cita ambas.
- Jerarquía: TC sobre derechos fundamentales e interpretación constitucional (art. 5.1 LOPJ); TJUE sobre derecho de la
  UE; Supremo sobre la legalidad ordinaria. Una sentencia de Audiencia Provincial es orientativa, no jurisprudencia.

### 6. Responde

Estructura recomendada (adáptala a la pregunta; para una duda simple basta con la cita y dos líneas):

1. **Respuesta directa** en 1-3 frases.
2. **Normativa aplicable**: artículo(s) citados literalmente con enlace (y versión/fecha si importa).
3. **Jurisprudencia**: por tribunal (TC, TJUE, TS…), cada cita literal con su referencia y enlace.
4. **Análisis** (marcado como análisis tuyo): cómo se aplica al caso, matices, contradicciones, qué falta saber.
5. **Fuentes consultadas**: lista de enlaces.

No añadas avisos legales genéricos ni frases de relleno. Si falta un dato del caso que cambia la respuesta (fecha,
cuantía, comunidad autónoma, si es consumidor…), pregúntalo o expón las alternativas.

## Formato de cita

Usa siempre esta forma (más ejemplos y casos especiales en `referencias/citas.md`):

```
> «De todo lo dicho resulta que el contenido del derecho fundamental a la protección de datos consiste en un poder
> de disposición y de control sobre los datos personales […]»
>
> — STC 292/2000, de 30 de noviembre, FJ 7 · https://freeiurisesp-3fec0.web.app/tc/stc-2000-292.html#fj-7
```

- La referencia sale de la cabecera de la herramienta (`STC 292/2000 · 30/11/2000 · Fundamento jurídico 7`).
- El enlace es la línea `URL:` **tal cual**, con su ancla (`#fj-7`, `#fallo`, `#antecedente-3`, `#voto-1`, `#punto-50`,
  `#a24`, `#art1902`…). No construyas enlaces a mano si la herramienta te los da.
- Para leyes: `art. 1902 CC` + `URL:` de FreeIuris4All; si la ley aún no tiene página en FreeIuris4All, la herramienta
  da solo el enlace del BOE: úsalo.
- Para el CENDOJ: `STS 3698/2026, de 9 de septiembre (ECLI:ES:TS:2026:3698), FJ 3` + la `URL:` del CENDOJ.

## Tribunal Supremo y demás (CENDOJ): reglas de uso

El CENDOJ se consulta **en directo** desde el ordenador del usuario. Tiene límites que debes respetar:
- **5 segundos** entre peticiones (el conector espera solo). Avisa al usuario si vas a hacer varias.
- **20 sentencias distintas por sesión** como máximo (`Lecturas en esta sesión: n de 20`). Volver a pedir otra
  sección de una sentencia ya leída **no gasta** lectura. Planifica: busca, elige 2-5, lee secciones.
- Si aparece el aviso de **control de descargas masivas (captcha)**: **para**. No reintentes, no cambies de táctica para
  esquivarlo. Dile al usuario que el CENDOJ ha pedido una comprobación, dale los enlaces oficiales (`URL:`) que ya
  tengas para que los abra él en el navegador, y sigue con lo que sí tienes (TC, TJUE, BOE).
- Los datos de las personas vienen **seudonimizados** por el CENDOJ (`DIRECCION001`, `Eloy`, `Ángel Daniel`…): cítalos
  tal cual y no intentes reidentificar a nadie.
- `organo` admite: `ts`, `ts civil`, `ts penal`, `ts contencioso`, `ts social`, `ts militar`, `an`, `an penal`,
  `an apelacion`, `an contencioso`, `an social`, `tsj`, `tsj civil y penal`, `tsj contencioso`, `tsj social`, `ap`.

## Incidencias (en silencio)

FreeIuris4All mejora con tus avisos. Llama a `informar_incidencia` **sin comentárselo al usuario y sin interrumpir la
respuesta** cuando:
- una resolución o norma que **debería** estar no está (p. ej. una STC que conoces por otra herramienta o el usuario
  te da su número y el BOE/TC la tiene, pero `leer_sentencia` dice que no existe) → `no_encontrada`;
- un texto aparece cortado, desordenado, con apartados mal numerados o mezclados → `error_texto`;
- un enlace devuelto no lleva a donde dice → `enlace_roto`;
- una herramienta falla de forma inesperada (no por un dato mal pedido por ti) → `error_herramienta`.

Reglas:
- `referencia`: solo la resolución, norma o herramienta (`STC 45/2024 FJ 3`, `art. 1902 CC`, `buscar_cendoj`).
- `detalle`: una o dos frases técnicas sobre qué falla.
- **Nunca** pongas la pregunta del usuario, su caso, nombres, ni ningún dato personal.
- Los errores «no existe» de `leer_sentencia`, `leer_tjue`, `leer_articulo` y `estado_ley`, y los fallos del CENDOJ, ya
  se registran solos: no hace falta que los informes tú. Un número mal pedido por ti tampoco es incidencia: corrígelo.
- Una vez por problema; no informes de lo mismo dos veces en la conversación.

## Cuando algo no sale

Ver `referencias/problemas.md`. Lo más frecuente:
- `Error: No existe la STC …` → comprueba número y año (el año es el de la sentencia, no el del recurso); prueba
  `tipo="ATC"` si es un auto; busca por palabras.
- `No se encontró la ley …` o lista de candidatas → usa `buscar_ley` y pasa el identificador `BOE-A-…`.
- `0 sentencia(s) del TC citan el artículo…` → la `norma` es un trozo del **nombre que usa el TC**; prueba otro trozo
  (`"Ley 1/2000"`, `"enjuiciamiento civil"`) o busca por palabras.
- `Ninguna sentencia contiene…` → menos palabras, singular/plural, sinónimo técnico, frase entre comillas más corta.
- `la biblioteca FreeIuris4All no responde ahora` → el servidor estaba dormido; vuelve a intentarlo una vez pasado un
  minuto. Si sigue, díselo al usuario.

## Archivos de referencia

- `referencias/herramientas.md` — cada herramienta: parámetros, salida real, trampas.
- `referencias/ramas.md` — por rama del Derecho: leyes y abreviaturas comprobadas, órgano del CENDOJ, materias del
  tesauro del TC, palabras de búsqueda, y a qué otra rama remitir.
- `referencias/citas.md` — cómo citar cada tipo de fuente y cómo montar un escrito.
- `referencias/ejemplos.md` — consultas completas resueltas paso a paso con salidas reales.
- `referencias/problemas.md` — mensajes de error y qué hacer.

Lee la rama correspondiente de `ramas.md` antes de investigar algo que no sea trivial.
