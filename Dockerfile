# Servidor MCP público de FreeIuris4All. Solo biblioteca estándar de Python: no se instala nada más.
# La base de datos NO va en el repositorio: se descarga al construir la imagen desde DATOS_URL (p. ej. un "release"
# de GitHub) y se comprueba con su huella DATOS_SHA256. Las dos se configuran en el alojamiento (ver DESPLEGAR.md).
FROM python:3.12-slim

ARG DATOS_URL
ARG DATOS_SHA256

# Node.js solo para leer el CENDOJ con el mismo código que el conector (servidor/cendoj_puente.mjs)
COPY --from=node:22-slim /usr/local/bin/node /usr/local/bin/node
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 && rm -rf /var/lib/apt/lists/* && node --version
RUN useradd -m -u 1000 usuario
USER usuario
WORKDIR /home/usuario/app
# Primero los datos (capa que solo se rehace si cambian DATOS_URL o DATOS_SHA256), después el programa.
COPY --chown=usuario servidor/descargar_datos.py ./servidor/
RUN test -n "$DATOS_URL" && test -n "$DATOS_SHA256" \
 && python servidor/descargar_datos.py "$DATOS_URL" "$DATOS_SHA256" /home/usuario/app/mcp_publico.sqlite
COPY --chown=usuario servidor/ ./servidor/
COPY --chown=usuario conector/server/ ./conector/server/

ENV FREEIURIS_DATOS=/home/usuario/app/mcp_publico.sqlite \
    HOST=0.0.0.0 \
    PORT=10000 \
    PYTHONUNBUFFERED=1
EXPOSE 10000
CMD ["python", "servidor/servidor.py"]
