"""Herramientas del BOE (legislación consolidada) con DOBLE VERIFICACIÓN, para el servidor público.

Adaptado de FreeIuris4All/mcp/boe.py. Diferencia: el servidor público no guarda los 2,6 GB de XML de las leyes, solo la
HUELLA (SHA-256) de cada versión de cada artículo (tabla `bloque` de mcp_publico.sqlite). El texto que se devuelve es
siempre el del BOE en directo; la huella de la copia de FreeIuris4All se compara con él carácter a carácter.
API de datos abiertos del BOE (reutilización permitida). Como mucho UNA petición por segundo en todo el servidor.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada"
CABECERAS = {"User-Agent": "FreeIuris4All-MCP-publico/1.0"}
AVISO = ("Texto del BOE consolidado (sin valor jurídico oficial según el propio BOE); "
         "cítalo literal con su enlace y la fecha de la versión.")
_turno = threading.Lock()  # una petición al BOE cada vez, con 1 s entre ellas, para todos los usuarios
_ultima = 0.0
abrir = None  # lo pone servidor.py: función que abre mcp_publico.sqlite en solo lectura
WEB = os.environ.get("FREEIURIS_WEB", "https://freeiurisesp-3fec0.web.app").rstrip("/")
# Página de cada ley en la web de FreeIuris4All (la crea scripts/leyes_web.py). Ancla del artículo = la del BOE.
PAGINAS = json.loads(Path(__file__).with_name("leyes_web.json").read_text(encoding="utf-8"))


def enlaces(id_boe, bloque=None):
    """Enlace a FreeIuris4All primero (si la ley tiene página) y al BOE después."""
    ancla = f"#{bloque}" if bloque else ""
    boe = f"https://www.boe.es/buscar/act.php?id={id_boe}{ancla}"
    if id_boe in PAGINAS:
        return f"URL: {WEB}{PAGINAS[id_boe]}{ancla}\nBOE: {boe}"
    return f"URL: {boe} (esta ley aún no tiene página en FreeIuris4All)"


def _get(ruta, xml=True):
    global _ultima
    with _turno:
        espera = _ultima + 1.0 - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        pet = urllib.request.Request(API + ruta, headers={**CABECERAS,
                                                          "Accept": "application/xml" if xml else "application/json"})
        try:
            with urllib.request.urlopen(pet, timeout=30) as r:
                return r.read(20_000_000)
        except OSError as e:
            raise ValueError(f"No se pudo consultar el BOE ({e}).") from e
        finally:
            _ultima = time.monotonic()


# ------------------------------------------------ copiado de FreeIuris4All/ley/ley.py (mismas reglas)
PALABRAS = {
    "uno": 1, "un": 1, "una": 1, "primero": 1, "dos": 2, "segundo": 2, "tres": 3, "tercero": 3, "cuatro": 4, "cuarto": 4,
    "cinco": 5, "quinto": 5, "seis": 6, "sexto": 6, "siete": 7, "septimo": 7, "setimo": 7, "ocho": 8, "octavo": 8,
    "nueve": 9, "noveno": 9, "diez": 10, "decimo": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14,
    "quince": 15, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
    "veintiuno": 21, "veintiun": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25,
    "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30, "cuarenta": 40,
    "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100,
    "doscientos": 200, "trescientos": 300, "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600,
    "setecientos": 700, "ochocientos": 800, "novecientos": 900, "mil": 1000, "y": 0}
SUFIJOS = r"bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
RANGOS = ["ley organica", "real decreto legislativo", "real decreto ley", "real decreto", "decreto legislativo",
          "decreto ley", "decreto", "ley", "orden", "resolucion", "instrumento de ratificacion"]


def clave_articulo(texto):
    """'Artículo 24.2' -> '24'; 'Art 1902' -> '1902'; 'Artículo cuarenta y cinco' -> '45'; 'Artículo 18 bis' -> '18bis'."""
    t = unicodedata.normalize("NFKD", (texto or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    m = re.match(rf"\s*(?:articulos?|art\.?)\s+(\d+)(?:\s*({SUFIJOS})\b)?", t)
    if m:
        return f"{m[1]}{m[2] or ''}"
    m = re.match(rf"\s*articulos?\s+((?:(?:{'|'.join(PALABRAS)})\b\s*)+)(?:({SUFIJOS})\b)?", t)
    if m and set(m[1].split()) - {"y"}:
        return f"{sum(PALABRAS[w] for w in m[1].split())}{m[2] or ''}"
    return None


def _norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower().replace("-", " "))
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def clave_norma(titulo):
    t = _norm(titulo)
    rango = next((r for r in RANGOS if re.match(rf"{r}\b\s*(\d+/\d{{4}}|de \d)", t)), None)
    if not rango:
        return None
    n = re.search(r"\b(\d+)/(\d{4})\b", t[:50])
    f = re.search(rf"\bde (\d{{1,2}}) de ({'|'.join(MESES)})(?: de (\d{{4}}))?", t)
    if not f:
        return None
    return rango, n[1] if n else None, int(f[1]), MESES.index(f[2]) + 1, f[3] or (n[2] if n else None)


assert clave_articulo("Art 1902") == "1902" and clave_articulo("Artículo cuarenta y cinco") == "45"
assert clave_articulo("Artículo 18 bis") == "18bis" and clave_articulo("Disposición transitoria tercera") is None
assert clave_norma("Ley 1/2000, de 7 de enero, de Enjuiciamiento Civil.") == ("ley", "1", 7, 1, "2000")
# ------------------------------------------------


def parrafos(version):
    return [" ".join("".join(p.itertext()).split()) for p in version.iter("p") if "".join(p.itertext()).strip()]


def huella(version):
    """SHA-256 del texto de una versión de un artículo (párrafos unidos por saltos de línea). Lo usan
    scripts/preparar_datos.py (copia local) y leer_articulo (BOE en directo): misma función, misma huella."""
    return hashlib.sha256("\n".join(parrafos(version)).encode()).digest()


def _buscar(texto, limite):
    q = {"query": {"query_string": {"query": f"titulo:({texto})"}}, "sort": [{"fecha_disposicion": "desc"}]}
    datos = json.loads(_get(f"?query={urllib.parse.quote(json.dumps(q))}&limit={int(limite)}", xml=False))
    return datos.get("data") or []


def _identificar(nombre_ley):
    t = nombre_ley.strip()
    if re.fullmatch(r"BOE-[A-Z]-\d{4}-\d+", t, re.I):
        return t.upper()
    filas = abrir().execute("SELECT id_boe, nombre, titulo FROM ley").fetchall()
    buscada = _norm(t)
    for f in filas:
        if buscada in (_norm(f[1]), _norm(f[2]).rstrip(".")):
            return f[0]
    clave = clave_norma(t)
    if clave:
        for f in filas:
            if clave_norma(f[2]) == clave:
                return f[0]
    cand = [f for f in filas if buscada in _norm(f[1])]
    if len(cand) == 1:
        return cand[0][0]
    res = _buscar(re.sub(r"[^\w\s/.-]", " ", t), 1)
    if res:
        return res[0]["identificador"]
    raise ValueError(f"No encuentro la ley «{nombre_ley}» en el BOE. Usa buscar_ley y pasa su identificador BOE-A-….")


def _metadatos(id_boe):
    m = ET.fromstring(_get(f"/id/{id_boe}/metadatos")).find("data/metadatos")
    if m is None:
        raise ValueError(f"El BOE no tiene la ley consolidada {id_boe}.")
    return {k: m.findtext(k) for k in ("titulo", "fecha_actualizacion", "fecha_vigencia", "estatus_derogacion",
                                       "estatus_anulacion", "vigencia_agotada", "url_html_consolidada")}


def _version(bloque, fecha):
    limite = (fecha or "9999-12-31").replace("-", "")
    vs = [v for v in bloque.findall("version") if (v.get("fecha_vigencia") or "0") <= limite]
    return max(vs, key=lambda v: v.get("fecha_vigencia")) if vs else None


def _fecha(f):
    return f"{f[6:8]}/{f[4:6]}/{f[:4]}" if f and len(f) >= 8 else (f or "")


# ---------------------------------------------------------------- herramientas

def buscar_ley(texto, limite=10):
    texto = re.sub(r"[^\w\s/.-]", " ", texto).strip()  # sin sintaxis de consulta del buscador del BOE
    if not texto:
        raise ValueError("Indica alguna palabra del título de la ley.")
    res = _buscar(texto, max(1, min(int(limite or 10), 25)))
    if not res:
        return f"El BOE no tiene leyes consolidadas cuyo título contenga «{texto}»."
    lineas = [f"{x['identificador']} · {x.get('titulo', '')}"
              + (" · DEROGADA" if x.get("estatus_derogacion") == "S" else "")
              + (f" · {WEB}{PAGINAS[x['identificador']]}" if x["identificador"] in PAGINAS else "") for x in res]
    return f"Leyes consolidadas del BOE para «{texto}» (más recientes primero):\n" + "\n".join(lineas)


def estado_ley(ley):
    id_boe = _identificar(ley)
    m = _metadatos(id_boe)
    local = abrir().execute("SELECT fecha_actualizacion, descargado FROM ley WHERE id_boe=?", (id_boe,)).fetchone()
    return "\n".join([
        f"{id_boe} · {m['titulo']}",
        f"Vigencia desde: {_fecha(m['fecha_vigencia'])} · Derogada: {'sí' if m['estatus_derogacion'] == 'S' else 'no'}"
        f" · Anulada: {'sí' if m['estatus_anulacion'] == 'S' else 'no'}",
        f"Última actualización en el BOE: {m['fecha_actualizacion']}",
        (f"Copia de FreeIuris4All: actualización {local[0]} (descargada {local[1][:10]}) → "
         + ("AL DÍA" if local[0] == m["fecha_actualizacion"] else "DESFASADA: el BOE la ha actualizado después")
         if local else "Copia de FreeIuris4All: no guardada (se consulta en directo)."),
        enlaces(id_boe)])


def leer_articulo(ley, articulo, fecha=None):
    """Artículo vigente en 'fecha' (AAAA-MM-DD; por defecto, hoy): texto del BOE en directo + huella de la copia local."""
    articulo = str(articulo).strip()
    clave = clave_articulo(f"Artículo {articulo}")
    if not clave:
        raise ValueError("Indica el número del artículo, p. ej. '1902' o '18 bis'.")
    if fecha and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
        raise ValueError("La fecha va como AAAA-MM-DD, p. ej. 2005-06-30.")
    id_boe = _identificar(ley)
    meta = _metadatos(id_boe)
    con = abrir()
    local = con.execute("SELECT fecha_actualizacion FROM ley WHERE id_boe=?", (id_boe,)).fetchone()
    versiones = con.execute("SELECT bloque_id, fecha_vigencia, sha256 FROM bloque WHERE id_boe=? AND clave=?",
                            (id_boe, clave)).fetchall()
    bloque_id = versiones[0][0] if versiones else None
    if not bloque_id or local[0] != meta["fecha_actualizacion"]:  # el BOE puede haber movido o creado el artículo
        indice = ET.fromstring(_get(f"/id/{id_boe}/texto/indice"))
        bloque_id = next((b.findtext("id") for b in indice.iter("bloque")
                          if clave_articulo(b.findtext("titulo")) == clave), None)
        if not bloque_id:
            raise ValueError(f"El BOE no tiene el artículo {articulo} en {meta['titulo']} ({id_boe}).")
    vivo = ET.fromstring(_get(f"/id/{id_boe}/texto/bloque/{urllib.parse.quote(bloque_id)}")).find("data/bloque")
    v = _version(vivo, fecha) if vivo is not None else None
    if v is None:
        raise ValueError(f"El artículo {articulo} no estaba vigente en {fecha or 'la fecha pedida'}.")
    vivo_vig, vivo_sha = v.get("fecha_vigencia"), huella(v)

    limite = (fecha or "9999-12-31").replace("-", "")
    propias = [x for x in versiones if x[0] == bloque_id and (x[1] or "0") <= limite]
    copia = max(propias, key=lambda x: x[1]) if propias else None
    if copia is None:
        control = "No está en la copia de FreeIuris4All: texto tomado EN DIRECTO del BOE."
    elif copia[1] == vivo_vig and copia[2] == vivo_sha:
        control = "DOBLE VERIFICACIÓN: la copia de FreeIuris4All y el BOE en directo COINCIDEN carácter a carácter."
    else:
        control = (f"ATENCIÓN: la copia de FreeIuris4All (versión desde {_fecha(copia[1])}) NO coincide con el BOE en "
                   f"directo (versión desde {_fecha(vivo_vig)}): el BOE la ha actualizado. Se da el texto del BOE.")
    derogada = " · LA LEY ESTÁ DEROGADA" if meta["estatus_derogacion"] == "S" else ""
    return (f"Artículo {articulo} de {meta['titulo']} ({id_boe}){derogada}\n"
            f"Versión vigente desde {_fecha(vivo_vig)}"
            + (f" (en la fecha pedida, {fecha})" if fecha else " (vigente hoy)") + "\n"
            f"{enlaces(id_boe, bloque_id)}\n{control}\n\n"
            "=== TEXTO LITERAL ===\n" + "\n".join(parrafos(v)) + "\n=== FIN DEL TEXTO ===")
