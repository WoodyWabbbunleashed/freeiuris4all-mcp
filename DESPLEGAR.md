# Cómo publicar el servidor MCP en Internet (guía para el titular)

Lo haces tú, a mano. Claude no crea cuentas ni sube nada. Tiempo aproximado: 30–45 minutos la primera vez.

Los nombres de botones y menús se comprobaron el **06/12/2026** en la documentación oficial (enlace en cada paso).
Las webs cambian sus menús a menudo: si un nombre no coincide, busca uno parecido o pregunta a Claude.

## Dónde se aloja y por qué

**Railway, plan Free** (https://docs.railway.com/pricing/free-trial y https://docs.railway.com/pricing/plans):

- **Sin tarjeta**: su documentación dice que el plan Free no necesita tarjeta ni suscripción.
  Si aun así te la pide, **no la pongas**: para y usa el plan B (Render) o avisa a Claude.
- **5 $ de uso gratis al mes** (no se acumulan). Cubren memoria, procesador y tráfico de salida (0,05 $ por GB).
  Si se gastan, el servicio **se para hasta el mes siguiente**; no cobra nada.
- Por servicio: hasta 0,5 GB de memoria, 1 procesador (vCPU), imagen de hasta 4 GB (la nuestra ronda 1,2 GB).
- **Modo reposo ("Serverless")**: si nadie lo usa durante 5–10 minutos, se duerme y deja de gastar crédito. La
  primera consulta lo despierta, pero **puede fallar una vez** (error 502): por eso la web dice a la gente
  "si no conecta, espera 1 minuto y repite" (https://docs.railway.com/reference/app-sleeping).

La base de datos (`mcp_publico.sqlite.gz`) se guarda como archivo de un **"release" de GitHub**: gratis, hasta 2 GiB por
archivo y sin límite de descargas (https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).
Se descarga **dentro de la imagen** al construirla, así que no hace falta disco aparte.

Tamaño medido el 05/12/2026: `mcp_publico.sqlite` 1.091 MB; comprimido (`.gz`) 756 MB.
Las búsquedas de palabras muy comunes ("derecho") pueden tardar varios segundos; si pasan de 8 s, el servidor pide
palabras más concretas en vez de bloquearse.

Descartados: Hugging Face Spaces (los Spaces Docker exigen plan de pago), Fly.io, Google Cloud Run, Oracle y Azure
(piden tarjeta), Koyeb (sin instancia gratuita). Plan B: Render (al final).

## Paso 1 · Preparar los datos (en tu ordenador)

En una terminal, dentro de la carpeta `Documentos\mcp`:

```
python scripts/preparar_datos.py
python scripts/probar.py
```

La primera crea `C:\Users\danie\FreeIuris4All-datos\mcp_publico.sqlite.gz` y escribe al final una línea
`SHA-256 del .gz: …` (64 letras y números). **Cópiala**: es la huella que comprobará el servidor.
La segunda debe terminar en `PRUEBA SUPERADA`.

## Paso 2 · Subir el código a GitHub

1. Entra en https://github.com con tu cuenta → botón **New** (repositorio nuevo).
2. Nombre: `freeiuris4all-mcp`. Público. Sin README ni licencia (la licencia la eliges tú más adelante). **Create**.
3. En el repositorio vacío: **uploading an existing file**. Arrastra desde `Documentos\mcp`:
   la carpeta `servidor`, la carpeta `scripts`, `Dockerfile`, `.dockerignore`, `.gitignore`, `README.md` y este
   `DESPLEGAR.md`. **Nunca** subas archivos `.sqlite` ni `.gz` aquí. **Commit changes**.

## Paso 3 · Subir los datos como "release"

1. En el repositorio: columna derecha → **Releases** → **Create a new release**.
2. **Choose a tag** → escribe `datos-2026-12-06` (la fecha del día) → **Create new tag**.
3. Título: `Datos 2026-12-06`. Arrastra `C:\Users\danie\FreeIuris4All-datos\mcp_publico.sqlite.gz` a la caja de
   archivos y espera a que termine de subir. **Publish release**.
4. En el release publicado, clic derecho sobre `mcp_publico.sqlite.gz` → **Copiar dirección del enlace**. Será algo así:
   `https://github.com/WoodyWabbbunleashed/freeiuris4all-mcp/releases/download/datos-2026-12-06/mcp_publico.sqlite.gz`

## Paso 4 · Crear el servicio en Railway

Documentación: https://docs.railway.com/quick-start

1. https://railway.com → **Login** → entra **con tu cuenta de GitHub** (así Railway puede leer el repositorio).
2. En el panel: **New Project** → **GitHub repo** (en algunas pantallas: "Deploy from GitHub repo") → busca y
   elige `freeiuris4all-mcp`. Si Railway pide permiso para ver tus repositorios de GitHub, dáselo **solo** para ese
   repositorio.
3. Cuando ofrezca **Deploy Now** o **Add variables**, elige **Add variables**. (Si ya empezó a construir, no pasa
   nada: fallará por falta de datos y lo arreglas en el punto siguiente.)
4. En el servicio → pestaña **Variables** → **New Variable** (una por una), o **RAW Editor** y pegas estas tres líneas
   con tus valores:
   ```
   DATOS_URL=la dirección copiada en el paso 3
   DATOS_SHA256=la huella copiada en el paso 1
   PORT=10000
   ```
   Railway usa las variables también al construir porque el `Dockerfile` ya las declara con `ARG`
   (https://docs.railway.com/builds/dockerfiles). `PORT` le dice en qué puerto escucha el servidor
   (https://docs.railway.com/deployments/healthchecks).
   Los cambios de variables quedan "pendientes": pulsa **Deploy** (arriba) para aplicarlos
   (https://docs.railway.com/variables).
5. Pestaña **Settings** del servicio:
   - **Networking → Public Networking → Generate Domain**. Si pregunta el puerto, pon `10000`. Te dará una dirección
     como `https://freeiuris4all-mcp-production.up.railway.app`
     (https://docs.railway.com/networking/domains/working-with-domains).
   - **Deploy → Serverless → "Enable Serverless"** (activado). Es el modo reposo: ahorra crédito
     (https://docs.railway.com/pricing/cost-control). Solo surte efecto en la siguiente construcción.
   - **Healthcheck Path** (en **Settings**, apartado Deploy): `/salud`
     (https://docs.railway.com/deployments/healthchecks).
6. Pulsa **Deploy** si hay cambios pendientes. La primera construcción tarda varios minutos (descarga la base de
   datos). Al final verás en el registro del despliegue la línea
   `FreeIuris4All MCP público en http://0.0.0.0:10000/mcp`.
7. Comprueba: abre `https://TU-DIRECCIÓN.up.railway.app/` en el navegador. Debe decir
   "FreeIuris4All · servidor MCP público".

Si la construcción falla con `La huella SHA-256 no coincide`, la huella o el archivo no son los del paso 1: revísalos.

**Último paso, en la web:** copia la dirección **terminada en `/mcp`** (p. ej.
`https://freeiuris4all-mcp-production.up.railway.app/mcp`) en la constante `MCP_URL` del archivo
`FreeIuris4All\web\conecta_web.py`, regenera la web y súbela. Así la página "Conecta tu IA" deja de decir
"Próximamente".

## Paso 5 · Cómo se conecta la gente

La dirección que se pega en la IA es **`https://TU-DIRECCIÓN.up.railway.app/mcp`** (sin contraseña).
Las instrucciones para el público están en la página `/conecta-tu-ia/` de la web. Resumen:

- **Claude (web o móvil)**: Personalizar → Conectores → **+** → Añadir conector personalizado → pegar → Añadir.
  El plan gratuito admite 1 conector personalizado.
- **Le Chat (Mistral)**: gratis; añadir un conector personalizado con la misma dirección.
- **Claude Code**: `claude mcp add --transport http freeiuris4all https://TU-DIRECCIÓN.up.railway.app/mcp`

## Actualizar los datos (cuando la biblioteca crezca)

1. `python scripts/preparar_datos.py` y `python scripts/probar.py`. Copia la nueva huella.
2. Nuevo release en GitHub con otra etiqueta (p. ej. `datos-2027-01-15`) y el nuevo `.gz`. Copia su dirección.
3. Railway → tu servicio → **Variables** → cambia `DATOS_URL` y `DATOS_SHA256` → **Deploy**. Railway reconstruye la
   imagen con los datos nuevos.
4. Comprueba la dirección en el navegador. Cuando funcione, puedes borrar el release viejo en GitHub (opcional).

Para cambiar el código: sube los archivos cambiados al repositorio de GitHub; Railway lo reconstruye solo.

## Cuando compres un dominio

**a) Que los enlaces de las respuestas apunten a tu dominio** (no hay que rehacer los datos):
Railway → tu servicio → **Variables** → **New Variable** `FREEIURIS_WEB` = `https://tu-dominio.es` (sin barra
final) → **Deploy**.

**b) Que el propio servidor tenga una dirección tuya** (p. ej. `mcp.tu-dominio.es`):
Railway → **Settings** → **Public Networking** → **+ Custom Domain** → escribe `mcp.tu-dominio.es`. Railway te da
**dos** registros (CNAME y TXT): créalos **los dos** tal cual en el panel DNS de quien te vende el dominio. Espera a que
salga una marca verde (puede tardar hasta 72 h). Después la dirección para conectar será
`https://mcp.tu-dominio.es/mcp`: cámbiala en `MCP_URL` de `web/conecta_web.py` y regenera la web.
(https://docs.railway.com/networking/domains/working-with-domains)

## Plan B · Render (si Railway pide tarjeta o falla)

**Aviso importante:** el plan gratuito de Render solo incluye **5 GB al mes de tráfico de salida**
(https://render.com/pricing). Si se gastan y no hay tarjeta, Render **suspende el servicio hasta el mes siguiente**
(https://render.com/docs/free). Con muchos usuarios, 5 GB se acaban pronto. Además se duerme tras 15 minutos sin uso
y tarda ~1 minuto en despertar. Si te pide tarjeta, **no la pongas**.

1. https://render.com → **Get Started** → entra con tu cuenta de GitHub.
2. **New +** → **Web Service** → elige el repositorio `freeiuris4all-mcp`.
3. Rellena: **Name** `freeiuris4all`; **Language** **Docker**; **Instance Type** **Free**;
   **Environment Variables** → `DATOS_URL` y `DATOS_SHA256` (los mismos valores); (Avanzado) **Health Check Path**
   `/salud`.
4. **Create Web Service**. Comprueba `https://freeiuris4all.onrender.com/` (o la dirección que te dé).
5. Para actualizar datos o poner `FREEIURIS_WEB`: tu servicio → **Environment** → cambia →
   **Save, rebuild and deploy**. Dominio propio: **Settings** → **Custom Domains**.

Otra opción sin coste: ejecutar el servidor en tu ordenador (`python servidor/servidor.py`) con un túnel gratuito
(solo funciona con el ordenador encendido). Pídeselo a Claude.

## Seguridad

- El servidor no necesita ninguna clave ni contraseña. No pongas tokens en Railway, Render ni GitHub.
- Para quitarlo de Internet en Railway: tu servicio → **Settings** → quita el dominio en **Public Networking**, o borra
  el servicio (opción de borrar al final de **Settings**).
