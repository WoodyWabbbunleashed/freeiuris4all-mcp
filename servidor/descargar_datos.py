"""Descarga mcp_publico.sqlite.gz (al construir la imagen de Docker), comprueba su SHA-256 y lo descomprime.

Uso: python descargar_datos.py URL SHA256 DESTINO
Si la huella no coincide, se para: nunca se sirve una base de datos distinta de la que preparó el titular.
"""
import gzip
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

url, esperado, destino = sys.argv[1], sys.argv[2].strip().lower(), Path(sys.argv[3])
if not url.startswith("https://"):
    sys.exit("DATOS_URL debe empezar por https://")
gz = destino.with_name(destino.name + ".gz")
h = hashlib.sha256()
with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "FreeIuris4All-MCP"}), timeout=600) as r, \
        open(gz, "wb") as f:
    for trozo in iter(lambda: r.read(1 << 20), b""):
        h.update(trozo)
        f.write(trozo)
if h.hexdigest() != esperado:
    sys.exit(f"La huella SHA-256 no coincide: descargada {h.hexdigest()}, esperada {esperado}")
with gzip.open(gz, "rb") as g, open(destino, "wb") as f:
    shutil.copyfileobj(g, f, 1 << 20)
gz.unlink()
print(f"Datos listos: {destino} ({destino.stat().st_size / 1e6:.0f} MB)")
