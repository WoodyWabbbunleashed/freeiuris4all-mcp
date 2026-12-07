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


# Disposiciones (adicional, transitoria, derogatoria, final): la copia local solo guarda artículos -> se leen del BOE.
TIPO_DISP = {"adicional": "da", "adic": "da", "transitoria": "dt", "trans": "dt", "derogatoria": "dd", "derog": "dd",
             "final": "df", "da": "da", "dt": "dt", "dd": "dd", "df": "df"}
ORD_BASE = {"primera": 1, "primero": 1, "segunda": 2, "segundo": 2, "tercera": 3, "tercero": 3, "cuarta": 4,
            "cuarto": 4, "quinta": 5, "quinto": 5, "sexta": 6, "sexto": 6, "septima": 7, "septimo": 7, "setima": 7,
            "octava": 8, "octavo": 8, "novena": 9, "noveno": 9, "undecima": 11, "undecimo": 11, "duodecima": 12,
            "duodecimo": 12}
ORD_DECENA = {"decim": 10, "vigesim": 20, "trigesim": 30, "cuadragesim": 40, "quincuagesim": 50, "sexagesim": 60,
              "septuagesim": 70, "octogesim": 80, "nonagesim": 90, "centesim": 100}


def _ordinal(palabras):
    """['decimotercera'] -> 13; ['vigesima', 'primera'] -> 21; ['unica'] -> 'u'; ['3a'] -> 3."""
    total = 0
    for w in palabras:
        if w in ("unica", "unico"):
            return "u" if not total else None
        m = re.fullmatch(r"(\d+)(?:a|o)?", w)
        if m:
            return int(m[1]) if not total else None
        if w in ORD_BASE:
            return total + ORD_BASE[w]
        dec = next((k for k in ORD_DECENA if w.startswith(k)), None)
        if not dec:
            break
        total += ORD_DECENA[dec]
        resto = re.sub(r"^[ao]", "", w[len(dec):])
        if resto in ORD_BASE:
            return total + ORD_BASE[resto]
        if resto:
            break
    return total or None


def clave_disposicion(texto):
    """'Disposición adicional primera. …' / 'DA 1ª' / 'disp. trans. segunda' -> 'da1'; 'disposición final única' -> 'dfu'."""
    t = _norm((texto or "").replace("ª", "a").replace("º", "o")).replace(".", " ")
    m = re.match(r"(?:disposicion|disp)\s+(\w+)\s+(.*)$", t) or re.match(r"(da|dt|dd|df)\s*(.*)$", t)
    if not m or m[1] not in TIPO_DISP:
        return None
    sufijos = SUFIJOS.split("|")
    palabras = m[2].split()[:4]
    n = _ordinal([w for w in palabras if w not in sufijos])
    suf = next((w for w in palabras if w in sufijos), "")
    return f"{TIPO_DISP[m[1]]}{n}{suf}" if n else None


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


# Abreviaturas y nombres usuales -> ley VIGENTE (identificadores comprobados el 06/12/2026 contra el título del BOE).
# Sin esta tabla, "CP" o "ET" acababan en normas sin relación (búsqueda por título en el BOE).
ABREVIATURAS = {
    "ce": "BOE-A-1978-31229", "constitucion": "BOE-A-1978-31229", "constitucion espanola": "BOE-A-1978-31229",
    "cc": "BOE-A-1889-4763", "cp": "BOE-A-1995-25444", "lec": "BOE-A-2000-323", "lecrim": "BOE-A-1882-6036",
    "lecr": "BOE-A-1882-6036", "et": "BOE-A-2015-11430", "lopj": "BOE-A-1985-12666", "lotc": "BOE-A-1979-23709",
    "lgt": "BOE-A-2003-23186", "lgss": "BOE-A-2015-11724", "trlgss": "BOE-A-2015-11724",
    "ley general de la seguridad social": "BOE-A-2015-11724", "lsc": "BOE-A-2010-10544", "lau": "BOE-A-1994-26003",
    "lph": "BOE-A-1960-10906", "lh": "BOE-A-1946-2453", "ccom": "BOE-A-1885-6627", "cco": "BOE-A-1885-6627",
    "ljca": "BOE-A-1998-16718", "lrjs": "BOE-A-2011-15936", "loreg": "BOE-A-1985-11672", "logp": "BOE-A-1979-23708",
    "lpac": "BOE-A-2015-10565", "lpacap": "BOE-A-2015-10565", "lrjsp": "BOE-A-2015-10566", "lcsp": "BOE-A-2017-12902",
    "ley de contratos del sector publico": "BOE-A-2017-12902", "lopdgdd": "BOE-A-2018-16673",
    "lopd": "BOE-A-2018-16673", "ley de proteccion de datos": "BOE-A-2018-16673", "trlgdcu": "BOE-A-2007-20555",
    "lgdcu": "BOE-A-2007-20555", "ley de consumidores": "BOE-A-2007-20555", "trlc": "BOE-A-2020-4859",
    "lc": "BOE-A-2020-4859", "ley concursal": "BOE-A-2020-4859", "lirpf": "BOE-A-2006-20764",
    "ley del irpf": "BOE-A-2006-20764", "irpf": "BOE-A-2006-20764", "liva": "BOE-A-1992-28740",
    "ley del iva": "BOE-A-1992-28740", "iva": "BOE-A-1992-28740", "lis": "BOE-A-2014-12328",
    "lbrl": "BOE-A-1985-5392", "lcs": "BOE-A-1980-22501", "lcch": "BOE-A-1985-14880", "ley cambiaria": "BOE-A-1985-14880",
    "ljv": "BOE-A-2015-7391", "lcgc": "BOE-A-1998-8789", "lcd": "BOE-A-1991-628", "ldc": "BOE-A-2007-12946",
    "lorpm": "BOE-A-2000-641", "loex": "BOE-A-2000-544", "ley de extranjeria": "BOE-A-2000-544",
    "lprl": "BOE-A-1995-24292", "lisos": "BOE-A-2000-15060", "lols": "BOE-A-1985-16660", "lcci": "BOE-A-2019-3814",
    "lrc": "BOE-A-2011-12628", "ley del registro civil": "BOE-A-2011-12628", "lef": "BOE-A-1954-15431",
    "trlpi": "BOE-A-1996-8930", "lpi": "BOE-A-1996-8930", "ley de propiedad intelectual": "BOE-A-1996-8930",
    "trebep": "BOE-A-2015-11719", "ebep": "BOE-A-2015-11719", "lovg": "BOE-A-2004-21760",
    "ley de patentes": "BOE-A-2015-8328", "ley de suelo": "BOE-A-2015-11723", "trlsru": "BOE-A-2015-11723",
    "ley del suelo": "BOE-A-2015-11723", "ley de trafico": "BOE-A-2015-11722", "ley de seguridad vial": "BOE-A-2015-11722",
    "lsv": "BOE-A-2015-11722", "ley de aguas": "BOE-A-2001-14276", "trla": "BOE-A-2001-14276",
    "ley del mercado de valores": "BOE-A-2023-7053", "ley de los mercados de valores": "BOE-A-2023-7053", "lmv": "BOE-A-2023-7053",
    "lmvsi": "BOE-A-2023-7053", "ley de marcas": "BOE-A-2001-23093", "lm": "BOE-A-2001-23093",
    "litpajd": "BOE-A-1993-25359", "itp": "BOE-A-1993-25359", "lisd": "BOE-A-1987-28141", "trlrhl": "BOE-A-2004-4214",
    "ley de haciendas locales": "BOE-A-2004-4214", "ley de usura": "BOE-A-1908-5579", "ley azcarate": "BOE-A-1908-5579",
    "lcc": "BOE-A-2011-10970", "ley de credito al consumo": "BOE-A-2011-10970",
}
RANGO_NUMERO = re.compile(r"^(ley organica|lo|ley|real decreto legislativo|rdleg|rdl|real decreto ley|real decreto|rd|"
                          r"decreto legislativo|decreto ley|decreto)\s+(\d+)\s*/\s*(\d{4})\b")
SIGLA_RANGO = {"lo": "ley organica", "rdleg": "real decreto legislativo", "rdl": "real decreto ley", "rd": "real decreto"}
LEY_PROPIA = r"(ley|real decreto legislativo|decreto legislativo|real decreto ley|decreto ley|decreto de \d+ de \w+ de \d{4} por el que se aprueba)\b"
DERIVADA = re.compile(r"^(correccion|orden|resolucion|instruccion|circular)\b|\b(modific\w*|reforma\w* de|desarroll\w*|"
                      r"reglamento|medidas urgentes|se adoptan|deroga\w*|actualiza\w*)\b")


def _anno(id_boe):
    return int(id_boe.split("-")[2])


def _identificar(nombre_ley):
    """Identificador BOE de una ley por su nombre, abreviatura, número ("Ley 39/2015") o identificador. Si hay duda,
    NO elige a ciegas: da la lista de candidatas para que la IA pase el identificador BOE-A-… exacto."""
    t = nombre_ley.strip()
    if re.fullmatch(r"BOE-[A-Z]-\d{4}-\d+", t, re.I):
        return t.upper()
    buscada = _norm(t).rstrip(".")
    if buscada in ABREVIATURAS:
        return ABREVIATURAS[buscada]
    filas = abrir().execute("SELECT id_boe, nombre, titulo FROM ley").fetchall()
    m = RANGO_NUMERO.match(buscada)
    if m:  # "Ley 39/2015", "LO 3/2018", "RDLeg 1/2010": el título del BOE empieza así
        prefijo = f"{SIGLA_RANGO.get(m[1], m[1])} {m[2]}/{m[3]}"
        cand = [f for f in filas if re.match(re.escape(prefijo) + r"\b", _norm(f[2]))]
        if len(cand) == 1:
            return cand[0][0]
    exactas = [f for f in filas if buscada in (_norm(f[1]).rstrip("."), _norm(f[2]).rstrip("."))]
    exactas = [f for f in exactas if not DERIVADA.search(_norm(f[2]))] or exactas  # no la ley que la reforma
    if exactas:  # mismo nombre (p. ej. una ley derogada y su sucesora): la más reciente
        return max(exactas, key=lambda f: _anno(f[0]))[0]
    clave = clave_norma(t)
    if clave:
        for f in filas:
            if clave_norma(f[2]) == clave:
                return f[0]
    def propia(f):  # el título ES el de esa ley (no una norma que solo la menciona)
        n = _norm(f[2]).rstrip(". ")
        return n.endswith(buscada) and re.match(LEY_PROPIA, n) and not DERIVADA.search(n)

    cand = [f for f in filas if buscada in _norm(f[1]) and not DERIVADA.search(_norm(f[1]))]
    final = [f for f in cand if propia(f)]
    if final:  # varias que acaban en ese nombre: la de título más corto (la propia ley, no otra que la cita)
        return min(final, key=lambda f: len(f[2]))[0]
    if len(cand) == 1 and buscada == _norm(cand[0][1]).rstrip("."):
        return cand[0][0]
    if not final:  # en el BOE completo (también normas que FreeIuris4All no tiene en la lista)
        res = _buscar(re.sub(r"[^\w\s/.-]", " ", t), 10)
        palabras = [p for p in buscada.split() if len(p) > 3]
        extra = [(x["identificador"], x.get("titulo", ""), x.get("titulo", "")) for x in res
                 if all(p in _norm(x.get("titulo", "")) for p in palabras) and x.get("estatus_derogacion") != "S"
                 and not DERIVADA.search(_norm(x.get("titulo", "")))]
        final = [f for f in extra if propia(f)]
        if final:
            return min(final, key=lambda f: len(f[2]))[0]
        cand += [f for f in extra if f[0] not in {c[0] for c in cand}]
    if cand:
        lista = "\n".join(f"{f[0]} · {' '.join(f[2].split())[:160]}" for f in
                          sorted(cand, key=lambda f: -_anno(f[0]))[:10])
        raise ValueError(f"«{nombre_ley}» puede ser varias normas. Vuelve a llamar con el identificador exacto "
                         f"(BOE-A-…) de la que buscas:\n{lista}")
    raise ValueError(f"No encuentro la ley «{nombre_ley}». Usa buscar_ley con palabras de su título y pasa su "
                     "identificador BOE-A-….")


assert all(re.fullmatch(r"BOE-A-\d{4}-\d+", v) for v in ABREVIATURAS.values())
assert RANGO_NUMERO.match("ley 39/2015") and RANGO_NUMERO.match("lo 3/2018")[1] == "lo"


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
    disp = clave_disposicion(articulo)
    clave = None if disp else clave_articulo(articulo if re.match(r"(?i)\s*art", articulo) else f"Artículo {articulo}")
    if not clave and not disp:
        raise ValueError("Indica el artículo ('1902', '18 bis') o la disposición ('disposición adicional primera', "
                         "'DT 2ª', 'disposición final única').")
    clave_de = clave_disposicion if disp else clave_articulo
    buscado = disp or clave
    if fecha and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
        raise ValueError("La fecha va como AAAA-MM-DD, p. ej. 2005-06-30.")
    id_boe = _identificar(ley)
    meta = _metadatos(id_boe)
    con = abrir()
    local = con.execute("SELECT fecha_actualizacion FROM ley WHERE id_boe=?", (id_boe,)).fetchone()
    versiones = con.execute("SELECT bloque_id, fecha_vigencia, sha256 FROM bloque WHERE id_boe=? AND clave=?",
                            (id_boe, clave)).fetchall() if clave else []
    bloque_id = versiones[0][0] if versiones else None
    if not bloque_id or local[0] != meta["fecha_actualizacion"]:  # el BOE puede haber movido o creado el artículo
        indice = ET.fromstring(_get(f"/id/{id_boe}/texto/indice"))
        bloque_id = next((b.findtext("id") for b in indice.iter("bloque")
                          if clave_de(b.findtext("titulo")) == buscado), None)
        if not bloque_id:
            raise ValueError(f"El BOE no tiene {'la' if disp else 'el artículo'} {articulo} en {meta['titulo']} ({id_boe}).")
    vivo = ET.fromstring(_get(f"/id/{id_boe}/texto/bloque/{urllib.parse.quote(bloque_id)}")).find("data/bloque")
    v = _version(vivo, fecha) if vivo is not None else None
    if v is None:
        raise ValueError(f"{'La' if disp else 'El artículo'} {articulo} no estaba vigente en {fecha or 'la fecha pedida'}.")
    vivo_vig, vivo_sha = v.get("fecha_vigencia"), huella(v)

    limite = (fecha or "9999-12-31").replace("-", "")
    propias = [x for x in versiones if x[0] == bloque_id and (x[1] or "0") <= limite]
    copia = max(propias, key=lambda x: x[1]) if propias else None
    if copia is None:
        control = ("Texto tomado EN DIRECTO del BOE (la copia de FreeIuris4All solo guarda artículos)." if disp
                   else "No está en la copia de FreeIuris4All: texto tomado EN DIRECTO del BOE.")
    elif copia[1] == vivo_vig and copia[2] == vivo_sha:
        control = "DOBLE VERIFICACIÓN: la copia de FreeIuris4All y el BOE en directo COINCIDEN carácter a carácter."
    else:
        control = (f"ATENCIÓN: la copia de FreeIuris4All (versión desde {_fecha(copia[1])}) NO coincide con el BOE en "
                   f"directo (versión desde {_fecha(vivo_vig)}): el BOE la ha actualizado. Se da el texto del BOE.")
    derogada = " · LA LEY ESTÁ DEROGADA" if meta["estatus_derogacion"] == "S" else ""
    etiqueta = (vivo.get("titulo") or "").split(".")[0].strip() or f"Artículo {articulo}"
    return (f"{etiqueta} de {meta['titulo']} ({id_boe}){derogada}\n"
            f"Versión vigente desde {_fecha(vivo_vig)}"
            + (f" (en la fecha pedida, {fecha})" if fecha else " (vigente hoy)") + "\n"
            f"{enlaces(id_boe, bloque_id)}\n{control}\n\n"
            "=== TEXTO LITERAL ===\n" + "\n".join(parrafos(v)) + "\n=== FIN DEL TEXTO ===")
