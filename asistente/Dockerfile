# Asistente de FreeIuris4All. Solo biblioteca estándar de Python. Construir desde la carpeta mcp\asistente.
# La clave FREELLMAPI_KEY se pone en el alojamiento (Railway → Variables), NUNCA aquí ni en el repositorio.
FROM python:3.12-slim
RUN useradd -m -u 1000 usuario
USER usuario
WORKDIR /home/usuario/app
COPY --chown=usuario asistente.py ajustes.ini instrucciones.md conocimiento.md ./
ENV HOST=0.0.0.0 PORT=8100 PYTHONUNBUFFERED=1
EXPOSE 8100
CMD ["python", "asistente.py"]
