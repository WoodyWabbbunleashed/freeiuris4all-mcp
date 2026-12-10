"""Tribunal Supremo, Audiencia Nacional, TSJ y Audiencias por la DIRECCIÓN WEB del servidor (para Gemini, ChatGPT y
las IA que solo admiten una URL, no el conector descargable). Pedido del usuario, 10/12/2026.

Usa el mismo lector que el conector de Claude de ordenador (conector/server/cendoj.js) a través de cendoj_puente.mjs,
con estos límites, porque aquí todas las consultas salen de UNA sola dirección (la del servidor):
- 5 s entre peticiones al CENDOJ (lo hace cendoj.js) y una sola cola para todos.
- LECTURAS_DIA sentencias distintas leídas al día entre todos los usuarios (el CENDOJ muestra su captcha
  «Descargas masivas» hacia las 50 descargas seguidas desde una misma dirección).
- Si aparece el captcha, se para hasta el día siguiente (UTC). Nunca se resuelve ni se esquiva.
"""
import itertools
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

LECTURAS_DIA = int(os.environ.get("CENDOJ_LECTURAS_DIA", "40"))
ESPERA_MAX = 300  # s: la cola de 5 s por petición puede hacer esperar a varias consultas seguidas
PUENTE = Path(__file__).resolve().parent / "cendoj_puente.mjs"

_cerrojo = threading.Lock()
_proceso = None
_dia = None
_pendientes = {}   # id -> Queue con la respuesta
_ids = itertools.count(1)


def _hoy():
    return datetime.now(timezone.utc).date()


def _leer_respuestas(proceso):
    for linea in proceso.stdout:
        try:
            m = json.loads(linea)
        except ValueError:
            continue
        cola = _pendientes.pop(m.get("id"), None)
        if cola:
            cola.put(m)
    for cola in list(_pendientes.values()):  # el puente se ha cerrado: nadie se queda esperando
        cola.put({"ok": False, "texto": "El lector del CENDOJ se ha reiniciado; vuelve a intentarlo."})


def _puente():
    """El proceso del puente; uno nuevo cada día (vuelve a contar las lecturas y levanta una parada por captcha)."""
    global _proceso, _dia
    with _cerrojo:
        if _proceso and _proceso.poll() is None and _dia == _hoy():
            return _proceso
        if _proceso and _proceso.poll() is None:
            _proceso.terminate()
        node = shutil.which("node")
        if not node:
            raise ValueError("El servidor no tiene Node.js: el Supremo solo está en el conector descargable.")
        entorno = {**os.environ, "FREEIURIS_LECTURAS_MAX": str(LECTURAS_DIA)}
        _proceso = subprocess.Popen([node, str(PUENTE)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=sys.stderr, text=True, encoding="utf-8", bufsize=1, env=entorno)
        _dia = _hoy()
        threading.Thread(target=_leer_respuestas, args=(_proceso,), daemon=True).start()
        return _proceso


def llamar(herramienta, **args):
    proceso = _puente()
    n, cola = next(_ids), queue.Queue(1)
    _pendientes[n] = cola
    try:
        with _cerrojo:
            proceso.stdin.write(json.dumps({"id": n, "herramienta": herramienta, "args": args}, ensure_ascii=False) + "\n")
            proceso.stdin.flush()
        m = cola.get(timeout=ESPERA_MAX)
    except queue.Empty:
        raise ValueError("El CENDOJ está tardando mucho (hay más consultas en cola). Inténtalo en unos minutos.")
    except OSError as e:
        raise ValueError(f"El lector del CENDOJ no responde ({e}). Inténtalo de nuevo.")
    finally:
        _pendientes.pop(n, None)
    texto = m.get("texto") or ""
    if not m.get("ok"):
        texto = texto.replace("por sesión", "al día (compartidas por todos los usuarios de la dirección web)") \
                     .replace("en esta sesión", "hoy")
        raise ValueError(texto)
    return texto.replace("Lecturas en esta sesión:", "Lecturas de hoy (todos los usuarios):")
