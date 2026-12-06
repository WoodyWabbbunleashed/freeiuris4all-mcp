"""Buzón de incidencias de FreeIuris4All.

Llegan por tres caminos:
  1. Automáticas del propio servidor: una herramienta no encuentra una resolución o un artículo pedido por su referencia
     (nunca se guardan las palabras de una búsqueda libre: podrían contener datos de quien pregunta).
  2. De la IA conectada, con la herramienta informar_incidencia (sentencia que falta, texto con errores, enlace roto…),
     y del conector de escritorio (errores del CENDOJ), por POST /incidencia.
  3. Del formulario de la página /incidencias/ de la web (quejas e incidencias), por POST /incidencia.
Solo datos técnicos o lo que la persona escribe en el formulario: ni IP, ni preguntas, ni conversaciones.

Destino: si el alojamiento tiene las variables INCIDENCIAS_TOKEN (token de GitHub con permiso Issues: lectura y
escritura, SOLO para ese repositorio) e INCIDENCIAS_REPO ("usuario/repositorio", mejor PRIVADO), cada incidencia
nueva se abre como "issue" (GitHub avisa por correo). Si no, se escribe en el registro del servidor (Railway → Logs)
con la marca INCIDENCIA. Las repetidas el mismo día se cuentan, no se duplican.
"""
import json
import os
import queue
import sys
import threading
import time
import urllib.request

TOKEN = os.environ.get("INCIDENCIAS_TOKEN", "")
REPO = os.environ.get("INCIDENCIAS_REPO", "")
MAX_DIA = 200            # incidencias nuevas al día como mucho (protege el buzón de abusos)
TIPOS = {"queja": "Queja", "incidencia": "Incidencia", "errata": "Errata en un texto",
         "no_encontrada": "Resolución o norma que no está", "error_texto": "Error en un texto",
         "enlace_roto": "Enlace roto", "error_herramienta": "Error de una herramienta", "cendoj": "Error del CENDOJ",
         "otra": "Otra"}
ORIGENES = {"web": "Formulario de la web", "ia": "IA conectada (informar_incidencia)", "servidor": "Automática del servidor",
            "conector": "Conector de escritorio"}

_vistas = {}             # (día, clave) -> veces
_cerrojo = threading.Lock()
_cola = queue.Queue(maxsize=500)


def _limpio(t, n):
    return " ".join(str(t or "").split())[:n]


def registrar(tipo, referencia="", detalle="", origen="servidor"):
    """Apunta una incidencia (sin esperar a GitHub). Devuelve True si es nueva hoy."""
    tipo = tipo if tipo in TIPOS else "otra"
    origen = origen if origen in ORIGENES else "servidor"
    referencia, detalle = _limpio(referencia, 200), _limpio(detalle, 2000)
    dia = time.strftime("%Y-%m-%d")
    clave = (dia, tipo, referencia.lower(), "" if origen != "web" else detalle)
    with _cerrojo:
        if len(_vistas) > 20_000 or any(k[0] != dia for k in list(_vistas)[:1]):
            _vistas.clear()
        _vistas[clave] = _vistas.get(clave, 0) + 1
        if _vistas[clave] > 1 or len(_vistas) > MAX_DIA:
            return False
    datos = {"tipo": tipo, "referencia": referencia, "detalle": detalle, "origen": origen,
             "fecha": time.strftime("%Y-%m-%d %H:%M:%S")}
    print("INCIDENCIA " + json.dumps(datos, ensure_ascii=False), file=sys.stderr, flush=True)
    if TOKEN and REPO:
        try:
            _cola.put_nowait(datos)
        except queue.Full:
            pass
    return True


def _enviar_a_github():
    while True:
        d = _cola.get()
        titulo = f"[{TIPOS[d['tipo']]}] {d['referencia'] or d['detalle'][:80] or 'sin referencia'}"
        cuerpo = (f"**Tipo:** {TIPOS[d['tipo']]}\n**Origen:** {ORIGENES[d['origen']]}\n**Fecha:** {d['fecha']}\n"
                  f"**Referencia:** {d['referencia'] or '—'}\n\n{d['detalle'] or ''}")
        pet = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/issues", method="POST",
            data=json.dumps({"title": titulo[:250], "body": cuerpo, "labels": [d["origen"], d["tipo"]]}).encode(),
            headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
                     "User-Agent": "FreeIuris4All-incidencias/1.0", "Content-Type": "application/json"})
        try:
            urllib.request.urlopen(pet, timeout=30).close()
        except Exception as e:  # noqa: BLE001  el registro conserva la incidencia aunque GitHub falle
            print(f"INCIDENCIA no enviada a GitHub: {type(e).__name__} {getattr(e, 'code', '')}", file=sys.stderr,
                  flush=True)
        time.sleep(2)


if TOKEN and REPO:
    threading.Thread(target=_enviar_a_github, daemon=True).start()
