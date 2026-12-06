# FreeIuris4All · servidor MCP público

Servidor **MCP remoto** (por Internet, protocolo MCP "Streamable HTTP") de FreeIuris4All, la biblioteca jurídica
española gratuita. Permite que cualquier IA (Claude, ChatGPT…) consulte la biblioteca y **cite el texto literal** de
cada resolución o artículo con su **enlace permanente**, su **fuente oficial** y la **huella SHA-256** del original.
Nunca resume ni reescribe.

- Solo lectura. Solo biblioteca estándar de Python (sin dependencias).
- No guarda las preguntas ni datos de quien lo usa (el registro solo anota método, ruta y código de respuesta).
- Límite: 60 peticiones por minuto y por IP; peticiones de 64 KB como máximo; textos de más de 120.000 caracteres se
  piden por secciones (nunca se recortan).

## Qué incluye

| Herramienta | Qué hace |
|---|---|
| `buscar_sentencias` | Busca en el texto íntegro de las sentencias (STC) o autos (ATC) del Tribunal Constitucional |
| `leer_sentencia` | Texto literal de una STC o ATC, entera o por secciones (p. ej. FJ 11) |
| `sentencias_por_articulo` | Resoluciones del TC que citan un artículo de una norma |
| `materias` / `sentencias_por_materia` | Árbol de materias del tesauro oficial del TC y sus resoluciones |
| `buscar_tjue` / `leer_tjue` | Sentencias del Tribunal de Justicia de la UE (texto en español de EUR-Lex) |
| `buscar_ley` / `estado_ley` / `leer_articulo` | Legislación consolidada del BOE, con **doble verificación en directo** |

**No incluye el CENDOJ** (Tribunal Supremo, Audiencia Nacional, TSJ, Audiencias Provinciales). Un servidor central
que consultara el CENDOJ para todos los usuarios sería una descarga masiva desde una sola IP: activaría su control
("captcha") y rompería el modelo de "biblioteca + aportaciones". El CENDOJ queda **solo en el conector local**, que
cada persona ejecuta en su ordenador.

## Contrato estable de las herramientas (para el futuro conector local)

El conector descargable reenviará al servidor público las herramientas de arriba **tal cual** y añadirá las del
CENDOJ en local. Por eso estos nombres, argumentos y formatos de salida son estables: si alguno cambia, hay que
cambiar también el conector.

| Herramienta | Argumentos (obligatorios en **negrita**) |
|---|---|
| `buscar_sentencias` | **texto** (≤300), tipo = `STC`·`ATC`·`todas` (STC), anno_desde, anno_hasta, limite (10, máx. 50) |
| `leer_sentencia` | **numero**, **anno**, tipo = `STC`·`ATC`, seccion = `preambulo`·`antecedentes`·`fundamentos`·`fallo`·`voto`, numero_seccion |
| `sentencias_por_articulo` | **articulo** (p. ej. "24.2"), norma ("Constitución"), tipo, limite (50, máx. 200) |
| `materias` | ruta ("A >> B >> C"), tipo |
| `sentencias_por_materia` | **ruta**, tipo, limite (50, máx. 200) |
| `buscar_tjue` | **texto**, anno_desde, anno_hasta, limite |
| `leer_tjue` | **referencia** (CELEX `62019CJ0229`, asunto `C-229/19` o ECLI), punto, punto_hasta |
| `buscar_ley` | **texto**, limite (10, máx. 25) |
| `estado_ley` | **ley** (nombre o `BOE-A-…`) |
| `leer_articulo` | **ley**, **articulo**, fecha (`AAAA-MM-DD`) |

Formato de salida (texto): primera línea con la referencia y la fecha; `URL:` con la dirección permanente y su ancla
(`#fj-N`, `#antecedente-N`, `#voto-N`, `#punto-N`); `Fuente:` con el enlace oficial y la huella SHA-256; y el texto
entre `=== TEXTO LITERAL ===` y `=== FIN DEL TEXTO ===`. Los resultados de búsqueda llevan `Fragmento literal:` con el
párrafo entre «». Los errores de uso vuelven con `isError: true` y el texto `Error: …`. La primera respuesta de cada
sesión empieza por el aviso de uso (`AVISO DE USO DE FREEIURIS4ALL…`); todas terminan con el aviso fijo
"Texto literal de la fuente oficial…". Un conector que reenvíe las respuestas debe mantenerlos.

## Carpetas

```
mcp/
  servidor/            el servidor (lo que va dentro de Docker)
    servidor.py        protocolo MCP por HTTP + herramientas del TC y del TJUE
    boe.py             herramientas del BOE (doble verificación)
    descargar_datos.py descarga y comprueba la base de datos al construir la imagen
  scripts/
    preparar_datos.py  crea la base de datos reducida a partir de tc.sqlite (en el ordenador del titular)
    probar.py          prueba completa con peticiones HTTP reales
  Dockerfile           imagen para el alojamiento
  DESPLEGAR.md         guía paso a paso para publicarlo
  asistente/           chat de la web: intermediario web → FreeLLMAPI + este MCP (ver asistente/CONFIGURAR.md;
                       TODO fase posterior: calendario/correo, enganche en responder() de asistente.py)
  (conector/)          reservado para el futuro conector local descargable (TC/BOE/TJUE remotos + CENDOJ local)
```

Los datos **no** van en esta carpeta (está en OneDrive): `C:\Users\danie\FreeIuris4All-datos\mcp_publico.sqlite`.

## Uso en este ordenador

```
python scripts/preparar_datos.py     # rehace la base de datos (tras cada descarga de la biblioteca)
python scripts/probar.py             # prueba todo; debe terminar en "PRUEBA SUPERADA"
python servidor/servidor.py          # servidor en http://127.0.0.1:8000/mcp (Ctrl+C para pararlo)
```

Configuración por variables de entorno: `FREEIURIS_WEB` (dirección de la web; por defecto
https://freeiurisesp-3fec0.web.app), `FREEIURIS_DATOS`, `HOST`, `PORT`, `LIMITE_MINUTO`.

Publicarlo en Internet: ver [DESPLEGAR.md](DESPLEGAR.md).
