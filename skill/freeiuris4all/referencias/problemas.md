# Problemas frecuentes y qué hacer

Los mensajes de error están pensados para ti: léelos, suelen decir el siguiente paso.

## Leyes (`leer_articulo`, `buscar_ley`, `estado_ley`)

| Mensaje | Causa | Qué hacer |
|---|---|---|
| `«X» puede ser varias normas. Vuelve a llamar con el identificador exacto (BOE-A-…)` + lista | Nombre o número ambiguo (p. ej. «Ley 6/2023»: hay leyes estatales y autonómicas con ese número) | Elige por el título y repite con el `BOE-A-…` |
| `No encuentro la ley …` | Nombre informal | `buscar_ley` con palabras del título oficial o con el número |
| `El BOE no tiene el artículo X en …` | Numeración distinta (texto refundido nuevo, artículo `bis`) o la ley no tiene ese artículo | Revisa con la `URL` de la ley; prueba la ley anterior si los hechos son antiguos |
| `Indica el artículo ('1902', '18 bis') o la disposición (…)` | Formato no reconocido | `"1902"`, `"18 bis"`, `"disposición adicional primera"`, `"DT 2ª"` |
| `El artículo X no estaba vigente en AAAA-MM-DD` | El artículo se creó después o ya se había derogado | Prueba otra fecha o la ley que regía entonces |
| `ATENCIÓN: la copia … NO coincide con el BOE en directo` | El BOE se actualizó después de la copia | Cita el texto que da la herramienta (es el del BOE); no es un error tuyo |
| `LA LEY ESTÁ DEROGADA` en la cabecera | Ley derogada | Úsala solo para hechos de su época; busca la que la sustituye |

Cuidado con `Derogada: no` en `estado_ley`: es el dato oficial del BOE, pero cuando una ley es sustituida por un
texto refundido o una ley nueva, comprueba la **disposición derogatoria** de la nueva (p. ej. la Ley Concursal de
2003 frente al texto refundido de 2020: `leer_articulo("TRLC", "disposición derogatoria única")`).

## Tribunal Constitucional

| Mensaje | Qué hacer |
|---|---|
| `No existe la STC N/AAAA en la biblioteca (o el TC aún no ha publicado su texto)` | Comprueba número y año (año de la sentencia, no del recurso). ¿Era un auto? `tipo="ATC"`. ¿Es de las últimas semanas? Puede no estar publicada aún. |
| `La STC N/AAAA no tiene Fundamento jurídico X. Partes disponibles: …` | Pide un número de la lista |
| `El texto pedido es demasiado largo … Pídelo por partes` | Pide `fundamentos` con `numero_seccion`, o `fallo` |
| `Ninguna sentencia(s) del TC contiene: …` | Menos palabras; singular/plural; sinónimo técnico; frase más corta entre comillas |
| `La búsqueda es demasiado amplia` | Añade una palabra más concreta o `anno_desde`/`anno_hasta` |
| `0 sentencia(s) del TC citan el artículo …` | En `norma`, otro trozo del nombre (`"Ley 1/2000"`, `"enjuiciamiento civil"`); o busca por palabras `"artículo 394" costas` |
| `No hay ninguna materia «…»` | Copia la `ruta` exacta de `materias`, nivel a nivel |

Hay unas pocas sentencias muy antiguas cuyo texto en el BOE no separa los fundamentos: `leer_sentencia` las da
enteras sin `#fj-N`. Cita la sentencia con el enlace general.

## TJUE

| Mensaje | Qué hacer |
|---|---|
| `No encuentro «C-xxx/yy»` | Asuntos acumulados: prueba el **primer** número del grupo (C-224/19 y no C-259/19). Sentencias del Tribunal General, autos o conclusiones del Abogado General **no** están. También puede no existir versión en español. |
| Sin `#punto-N` | Sentencia antigua sin puntos numerados: enlaza la sentencia |

## CENDOJ (conector de escritorio)

| Situación | Qué hacer |
|---|---|
| Aviso de **control de descargas / captcha** | Para. No reintentes. Da al usuario los `URL:` que ya tengas para abrirlos en su navegador. Sigue con TC, TJUE y BOE. |
| `Tope de 20 sentencias leídas por sesión alcanzado` | No leas más sentencias nuevas; usa las ya leídas (sus secciones siguen disponibles) y da enlaces del resto. |
| `0 resultado(s)` / ninguno | Quita comillas o palabras; revisa `organo` y fechas; busca el concepto con otras palabras del tribunal. |
| `No se pudo conectar con el CENDOJ` | Sin internet o el CENDOJ caído: dilo y sigue con lo demás. |
| `Órgano no admitido` | Usa uno de la lista que da el propio mensaje. |
| Demasiados resultados | Añade `organo`, `desde`, una palabra técnica más, o la frase exacta. |
| Texto con palabras pegadas o columnas mezcladas | Viene del PDF. Cita con prudencia, enlaza el `PDF oficial:`, y `informar_incidencia(tipo="error_texto", referencia="STS …", detalle=…)`. |
| `El CENDOJ no tiene ninguna resolución con ROJ …` | Comprueba el formato (`STS 3698/2026`, `SAP M 1234/2024`) o usa el ECLI. |

## El servidor no responde

`Error: la biblioteca FreeIuris4All no responde ahora (…)`: el servidor gratuito se duerme cuando nadie lo usa y
tarda unos segundos en despertar; el conector ya reintenta solo. Si aun así falla, espera un minuto y repite **una**
vez. Si sigue, díselo al usuario y ofrécele la web: https://freeiurisesp-3fec0.web.app (buscador en `/buscar/`).

## Sin herramientas

Si la lista de herramientas no tiene ninguna de FreeIuris4All, no hagas como si las tuvieras. Sigue la sección
«Si no tienes las herramientas» de `SKILL.md`: pasos exactos según la app (escritorio `.mcpb`, o conector
personalizado `https://freeiuris4all-mcp-production.up.railway.app/mcp` en claude.ai), activarlo en «+» → «Conectores»,
y como respaldo solo lo que leas de verdad en las páginas públicas, marcado como no comprobado con el conector.
