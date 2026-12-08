# Configurar el asistente de FreeIuris4All (sin programar)

El asistente, **Capri**, es el botón de chat que aparece en todas las páginas de la web. Funciona así:

```
navegador del visitante  →  este servidor (asistente.py)  →  la IA (hoy Groq)
                                     ↓
                     servidor MCP público (textos literales + enlaces)
```

La web **nunca** ve la clave de la IA: solo la conoce este servidor.

## Qué archivo tocar

| Quiero cambiar… | Archivo | Apartado |
|---|---|---|
| Quién es: nombre, personalidad, tono, reglas, saludo, preguntas de ejemplo | `instrucciones.md` y `ajustes.ini` | **CEREBRO** |
| Qué sabe hacer: buscar en el TC, autos, TJUE, leyes del BOE, (CENDOJ más adelante), orientar | `ajustes.ini` | **CONOCIMIENTO** |
| Cuántos mensajes, de qué largo, de qué temas, desde qué webs | `ajustes.ini` | **LÍMITES** |
| Qué recuerda de cada visitante | `ajustes.ini` | **MEMORIA** |
| Modelo de IA, temperatura, largo de las respuestas | `ajustes.ini` | **MOTOR** (técnico) |
| La clave de FreeLLMAPI | **Railway → Variables** (nunca en un archivo) | — |

En `ajustes.ini` cada línea es `nombre = valor`. Lo que empieza por `#` es una explicación. "Sí" se escribe `si`.

### 1. CEREBRO — quién es
- `conocimiento.md`: lo que sabe de la propia web (mapa de secciones con enlaces, cómo conectar una IA, cómo descargar, preguntas frecuentes). Escríbelo en español normal; si añades una sección o una descarga a la web, añádela aquí. Lo que no esté, dirá que no lo sabe. Se envía entero en cada pregunta: que no pase de ~5.000 caracteres.
- `instrucciones.md`: su forma de ser y sus reglas, en español normal. Lo que va entre `<!--` y `-->` son notas tuyas: la IA no lo ve. Las reglas "Nunca inventes…" y "cita el texto LITERAL" protegen la fidelidad de la biblioteca: no las quites.
- `nombre` (hoy «Capri»), `bienvenida`, `preguntas_sugeridas` (separadas por `|`), `aviso_final` (se añade si una respuesta no dice que no es asesoramiento jurídico).

### 2. CONOCIMIENTO — qué sabe hacer
Cada función tiene un interruptor (`si`/`no`) y una instrucción corta (`…_instrucciones`):
- `tc_sentencias`, `tc_autos`, `tjue`, `leyes_boe`: en qué parte de la biblioteca puede buscar y leer.
- `cendoj`: Tribunal Supremo y demás tribunales. **Aún no existe** en el servidor público: déjalo en `no`.
- `orientar`: explicar qué normas y sentencias tratan un tema y cómo seguir buscando, siempre separado del texto
  citado y con el aviso de que no es asesoramiento jurídico. Con `no`, solo busca y cita.
- Citar el texto literal con su enlace **no se puede apagar**.
- `resultados_por_busqueda`, `consultas_por_pregunta`, `texto_por_consulta`: cuánto trae de la biblioteca.

### 3. LÍMITES
- `mensajes_por_minuto` y `mensajes_por_dia`: por visitante. `mensajes_por_dia_total`: entre todos (protege la cuota gratuita).
- `longitud_mensaje`: caracteres de una pregunta. `longitud_conversacion`: mensajes máximos que acepta de una vez.
- `temas_permitidos`: de qué puede hablar.
- `origenes_permitidos`: qué webs pueden usarlo. **Si cambias de dirección web (dominio propio), añádela aquí.**

### 4. MEMORIA — de cada visitante, solo en su navegador
- Se guarda **solo en el navegador de cada visitante** (localStorage). El servidor no guarda nada de nadie y nunca se
  mezclan visitantes. En el chat hay un aviso y un botón **"Borrar mi memoria"**.
- `activa` (si/no; con `no`, la conversación se olvida al cerrar la pestaña), `mensajes_guardados`,
  `mensajes_recordados` (los que tiene en cuenta al contestar), `dias_caducidad`.
- Una memoria **en el servidor o entre dispositivos** exigiría cuentas de usuario y una revisión de privacidad (RGPD):
  responsable identificado, base legal, plazo de conservación y derecho de borrado. No está hecha.

### MOTOR (técnico)
`modelo` (p. ej. `auto:smart`), `modelo_reserva` (si el principal falla), `temperatura` (0–1; bajo = más fiel),
`longitud_respuesta`, `espera_maxima`, `proveedor_url`.

## Cómo se ponen en marcha los cambios
1. Abre el archivo en GitHub (en el repositorio donde esté esta carpeta) → icono del lápiz → cambia → **Commit changes**.
2. Railway lo detecta y **vuelve a desplegar solo** en uno o dos minutos. El asistente lee los archivos al arrancar.
3. Prueba el chat en la web.

## La clave (y las direcciones) en Railway
Railway → tu servicio del asistente → **Variables**:
- `FREELLMAPI_KEY` = tu clave unificada de FreeLLMAPI (empieza por `freellmapi-`). **Nunca** en un archivo, en GitHub,
  en un chat ni por WhatsApp. Si se filtra: créala de nuevo en FreeLLMAPI y cámbiala aquí.
- `FREELLMAPI_URL` (opcional): dirección de FreeLLMAPI si no es la de `ajustes.ini` (p. ej. la red privada de Railway).
- `MCP_URL` (opcional): dirección del servidor MCP público (termina en `/mcp`).
- Railway pone solo `PORT`. El servidor responde en `/salud` (comprobación de que está vivo), `/config` y `/chat`.

Sin `FREELLMAPI_KEY` el chat dice "El asistente estará disponible próximamente". En la web, el asistente se activa
poniendo la dirección pública de este servidor en `ASISTENTE_URL` de `web\generar.py` y regenerando.

## Avisos importantes sobre FreeLLMAPI
- FreeLLMAPI **no es un servicio**: es un programa que se instala uno mismo y reparte las preguntas entre las claves
  gratuitas de varios proveedores. Su autor lo presenta para **uso personal** y pide **no exponerlo en público**.
  Aquí no se expone (solo lo ve este servidor), pero sí sirve a los visitantes de la web: es una decisión tuya.
- **Cada proveedor tiene sus condiciones** y siguen valiendo a través de FreeLLMAPI. **No añadas claves gratuitas de
  Google Gemini**: sus condiciones solo permiten servicios de pago cuando la app se ofrece a usuarios del Espacio
  Económico Europeo. Revisa las de cada proveedor antes de añadirlo.
- Las cuotas gratuitas cambian o desaparecen sin aviso: si se agotan, el chat dirá que no puede responder.

## Más adelante (no hecho)
Calendario, correo al titular cuando un visitante pida más información, etc.: el punto donde engancharlo está marcado
con `TODO` en `asistente.py` (función `responder`). Requiere decidirlo antes (y revisar privacidad).

## Comprobar que todo funciona (en este ordenador)
`python asistente/probar.py` (desde la carpeta `mcp`): usa una IA simulada, sin clave real. Debe terminar en
"PRUEBA SUPERADA".
