"""Servidor MCP PÚBLICO de FreeIuris4All (por HTTP, "Streamable HTTP" del protocolo MCP).

Deja que cualquier IA (Claude, ChatGPT…) consulte la biblioteca y cite el texto LITERAL con su enlace permanente:
sentencias y autos del Tribunal Constitucional, sentencias del Tribunal de Justicia de la UE y legislación consolidada
del BOE con doble verificación en directo. Nunca resume ni reescribe.

Solo biblioteca estándar de Python. Solo LEE mcp_publico.sqlite (la crea scripts/preparar_datos.py).
NO incluye el CENDOJ: un servidor central consultando el CENDOJ para todos sería una descarga masiva desde una sola IP
(captcha) y rompería el modelo de aportaciones; el CENDOJ queda solo en el conector local.

Arranque local:  python servidor/servidor.py      → http://127.0.0.1:8000/mcp
Configuración (variables de entorno, todas opcionales):
  FREEIURIS_WEB    dirección de la web (por defecto https://freeiuris4all.com). Cambiarla al tener dominio.
  FREEIURIS_DATOS  ruta de mcp_publico.sqlite
  HOST, PORT       dónde escucha (por defecto 127.0.0.1 y 8000; en Docker 0.0.0.0 y el PORT del alojamiento)
  LIMITE_MINUTO    peticiones por minuto y por IP (por defecto 60)
  FIREBASE_SERVICE_ACCOUNT  activa POST /aporte (sentencias del TS que aportan los conectores; ver aportes.py)
"""
import functools
import json
import os
import re
import sqlite3
import sys
import threading
import time
import uuid
import zlib
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import aportes
import boe
import cendoj_remoto
import incidencias

WEB = os.environ.get("FREEIURIS_WEB", "https://freeiuris4all.com").rstrip("/")
DATOS = Path(os.environ.get("FREEIURIS_DATOS", Path.home() / "FreeIuris4All-datos" / "mcp_publico.sqlite"))
LIMITE_MINUTO = int(os.environ.get("LIMITE_MINUTO", "60"))
# Webs cuyo formulario de incidencias puede enviar a /incidencia (además de la propia FREEIURIS_WEB).
ORIGENES_WEB = {WEB, "https://www.freeiuris4all.com", "https://freeiurisesp-3fec0.web.app", "https://freeiurisesp-3fec0.firebaseapp.com", "http://localhost:8765"} | set(filter(None, os.environ.get("ORIGENES_WEB", "").split(",")))
MAX_PETICION = 64 * 1024      # bytes de una petición
MAX_ARGUMENTO = 300           # caracteres de un argumento de texto
MAX_TEXTO = 120_000           # caracteres de texto literal por respuesta (si no cabe, se pide por secciones)
MAX_CONSULTA = 8.0            # segundos máximos de una búsqueda
PARRAFOS = 100000             # rowid del índice = doc * PARRAFOS + nº de párrafo (ver scripts/preparar_datos.py)
VERSIONES = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]  # versiones del protocolo MCP admitidas

SECCIONES = {"preambulo": "preambulo", "encabezamiento": "preambulo", "antecedentes": "antecedentes",
             "antecedente": "antecedentes", "fundamentos": "fundamentos", "fundamento": "fundamentos",
             "fj": "fundamentos", "fallo": "fallo", "voto": "voto", "votos": "voto"}
ANCLA = {"antecedentes": "antecedente", "fundamentos": "fj", "voto": "voto", "punto": "punto"}  # = web/generar.py
TITULO_SECCION = {"antecedentes", "fundamentos", "fallo", "voto"}
NOMBRE_APARTADO = {"preambulo": "Encabezamiento", "antecedentes": "Antecedente", "fundamentos": "Fundamento jurídico",
                   "fallo": "Fallo", "voto": "Voto particular", "punto": "Punto"}

PLURAL = {"antecedentes": "Antecedentes", "fundamentos": "Fundamentos jurídicos", "voto": "Votos particulares",
          "punto": "Texto sin número de punto"}

_hilo = threading.local()


def abrir():
    """Conexión de solo lectura, una por hilo. immutable=1: el archivo no cambia mientras el servidor está en marcha."""
    if not hasattr(_hilo, "con"):
        if not DATOS.exists():
            raise ValueError(f"Falta la base de datos {DATOS} (se crea con scripts/preparar_datos.py).")
        _hilo.con = sqlite3.connect(f"{DATOS.as_uri()}?mode=ro&immutable=1", uri=True, check_same_thread=False)
    return _hilo.con


boe.abrir = abrir


@functools.lru_cache(maxsize=32)
def doc(n):
    fila = abrir().execute("SELECT doc, tipo, numero, anno, celex, nombre, fecha, url, fuente, fuente_url, sha256, "
                           "ficha, nota, partes FROM doc WHERE doc = ?", (n,)).fetchone()
    claves = ("doc", "tipo", "numero", "anno", "celex", "nombre", "fecha", "url", "fuente", "fuente_url", "sha256",
              "ficha", "nota", "partes")
    d = dict(zip(claves, fila))
    d["ficha"], d["partes"] = json.loads(d["ficha"]), json.loads(zlib.decompress(d["partes"]))
    return d


def fecha_es(f):
    return "/".join(reversed(f.split("-"))) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", f or "") else (f or "")


def url(d, seccion=None, numero=None):
    """Mismas anclas que la web: #fj-11, #antecedente-3, #voto-1, #punto-25; #fallo, #fundamentos…"""
    ancla = (f"{ANCLA[seccion]}-{numero}" if seccion in ANCLA and numero
             else seccion if seccion in TITULO_SECCION else "")
    return WEB + d["url"] + (f"#{ancla}" if ancla else "")


def apartado(seccion, numero):
    if not numero and seccion in PLURAL:
        return PLURAL[seccion]
    return NOMBRE_APARTADO.get(seccion, seccion) + (f" {numero}" if numero else "")


def ruta_normal(ruta):
    return " >> ".join(p.strip() for p in re.split(r">>|›", ruta or "") if p.strip())


TIPOS = {"STC": ("STC",), "ATC": ("ATC",), "todas": ("STC", "ATC"), "TJUE": ("TJUE",)}
PALABRA = {"STC": "sentencia(s) del TC", "ATC": "auto(s) del TC", "todas": "resolución(es) del TC",
           "TJUE": "sentencia(s) del TJUE"}


def consulta(sql, args):
    """Consulta con tiempo máximo (para que una búsqueda enorme no bloquee el servidor a los demás)."""
    con, limite = abrir(), time.monotonic() + MAX_CONSULTA
    con.set_progress_handler(lambda: time.monotonic() > limite, 10000)
    try:
        return con.execute(sql, args).fetchall()
    except sqlite3.OperationalError as e:
        if "interrupted" in str(e):
            raise ValueError("La búsqueda es demasiado amplia: añade palabras más concretas o acota los años.") from e
        raise
    finally:
        con.set_progress_handler(None, 0)


def _buscar(texto, tipo, anno_desde, anno_hasta, limite):
    # Palabras sueltas = deben aparecer todas en el párrafo; "entre comillas" = frase exacta.
    terminos = [a or b for a, b in re.findall(r'"([^"]+)"|(\S+)', texto or "")][:20]
    if not terminos:
        raise ValueError("Indica alguna palabra que buscar.")
    fts = " ".join('"' + t.replace('"', '""') + '"' for t in terminos)
    limite = max(1, min(int(limite or 10), 50))
    tipos, desde, hasta = TIPOS[tipo], int(anno_desde or 0), int(anno_hasta or 9999)
    marcas = ",".join("?" * len(tipos))
    rango = abrir().execute(f"SELECT min(doc), max(doc) FROM doc WHERE tipo IN ({marcas}) AND anno BETWEEN ? AND ?",
                            (*tipos, desde, hasta)).fetchone()
    if rango[0] is None:
        return f"No hay {PALABRA[tipo]} entre {desde} y {hasta}."
    filas = consulta("SELECT rowid FROM fts WHERE fts MATCH ? AND rowid BETWEEN ? AND ? ORDER BY rank LIMIT ?",
                     (fts, rango[0] * PARRAFOS, rango[1] * PARRAFOS + PARRAFOS - 1, limite * 40))
    vistos, salida = set(), []
    for (rowid,) in filas:
        n, orden = divmod(rowid, PARRAFOS)
        if n in vistos:  # un solo párrafo (el más pertinente) por resolución
            continue
        d = doc(n)
        if d["tipo"] not in tipos or not desde <= d["anno"] <= hasta:
            continue
        vistos.add(n)
        seccion, num_s, parrafo = d["partes"][orden]
        salida.append(f"{d['nombre']} · {fecha_es(d['fecha'])} · {apartado(seccion, num_s)}\n"
                      f"URL: {url(d, seccion, num_s)}\nFragmento literal:\n«{parrafo}»")
        if len(salida) == limite:
            break
    if not salida:
        return f"Ninguna {PALABRA[tipo]} contiene: {texto}"
    return (f"{len(salida)} {PALABRA[tipo]} (un párrafo literal por resolución, el más pertinente):\n\n"
            + "\n\n---\n\n".join(salida))


def buscar_sentencias(texto, tipo="STC", anno_desde=None, anno_hasta=None, limite=10):
    return _buscar(texto, tipo, anno_desde, anno_hasta, limite)


def buscar_tjue(texto, anno_desde=None, anno_hasta=None, limite=10):
    return _buscar(texto, "TJUE", anno_desde, anno_hasta, limite)


def indice_secciones(partes):
    """'antecedentes 1–12 · fundamentos 1–8 · fallo · voto 1–2' (para pedir el texto por partes)."""
    nums = defaultdict(list)
    for s, n, _ in partes:
        if n is not None and n not in nums[s]:
            nums[s].append(n)
        nums[s]
    return " · ".join(f"{s} {v[0]}–{v[-1]}" if v else s for s, v in nums.items())


def texto_literal(d, partes, seccion=None, numero=None):
    if d["tipo"] == "TJUE":
        fuente = f"{d['fuente']}: {d['fuente_url']}\nSHA-256 del XHTML original de EUR-Lex: {d['sha256']}"
    else:
        fuente = f"{d['fuente']}: {d['fuente_url']}\nSHA-256 del {d['ficha'].get('fuente_sha')}: {d['sha256']}"
    f = d["ficha"]
    datos = " · ".join(x for x in (f.get("ecli"), f.get("organo"), f.get("procedimiento"), f.get("partes")) if x)
    cabecera = (f"{d['nombre']} · {fecha_es(d['fecha'])}" + (f" · {apartado(seccion, numero)}" if seccion else "")
                + (f"\n{datos}" if datos else "") + f"\nURL: {url(d, seccion, numero)}\nFuente: {fuente}"
                + (f"\n{d['nota']}" if d["nota"] else ""))
    cuerpo = "\n\n".join(p[2] for p in partes)
    if len(cuerpo) > MAX_TEXTO:  # nunca se recorta el texto: se pide por partes
        return (f"{cabecera}\n\nEl texto pedido es demasiado largo para una sola respuesta ({len(cuerpo)} caracteres). "
                f"Pídelo por partes. Partes disponibles: {indice_secciones(d['partes'])}")
    if not partes:
        return cabecera + "\n\n(El tribunal no publica texto de esta resolución.)"
    return f"{cabecera}\n\n=== TEXTO LITERAL ===\n{cuerpo}\n=== FIN DEL TEXTO ==="


def leer_sentencia(numero, anno, tipo="STC", seccion=None, numero_seccion=None):
    if tipo not in ("STC", "ATC"):
        raise ValueError("tipo: STC (sentencia) o ATC (auto). Para el TJUE usa leer_tjue.")
    fila = abrir().execute("SELECT doc FROM doc WHERE tipo = ? AND numero = ? AND anno = ?",
                           (tipo, int(numero), int(anno))).fetchone()
    if not fila:
        raise ValueError(f"No existe la {tipo} {numero}/{anno} en la biblioteca (o el TC aún no ha publicado su texto).")
    d = doc(fila[0])
    partes = d["partes"]
    if seccion:
        seccion = SECCIONES.get(seccion.lower().strip())
        if not seccion:
            raise ValueError(f"Sección no válida. Usa una de: {', '.join(sorted(set(SECCIONES.values())))}.")
        partes = [p for p in partes if p[0] == seccion and (numero_seccion is None or p[1] == int(numero_seccion))]
        if not partes:
            raise ValueError(f"La {d['nombre']} no tiene {apartado(seccion, numero_seccion)}. "
                             f"Partes disponibles: {indice_secciones(d['partes'])}")
    return texto_literal(d, partes, seccion, int(numero_seccion) if seccion and numero_seccion is not None else None)


def _guion(t):
    return re.sub(r"[‐-―−]", "-", t or "").upper()


def leer_tjue(referencia, punto=None, punto_hasta=None):
    ref = _guion(referencia).replace(" ", "")
    filas = abrir().execute("SELECT doc FROM doc WHERE tipo = 'TJUE' AND celex = ?", (ref,)).fetchall()
    if not filas:
        m = re.search(r"(\d+)/(\d+)", ref)  # asunto «C-229/19» (en EUR-Lex con guion no separable)
        if ref.startswith("ECLI:"):
            filas = abrir().execute("SELECT doc FROM doc WHERE tipo = 'TJUE' AND ficha LIKE ?",
                                    (f'%"ecli": "{ref}"%',)).fetchall()
        elif m:
            cand = abrir().execute("SELECT doc, nombre FROM doc WHERE tipo = 'TJUE' AND nombre LIKE ?",
                                   (f"%{m[1]}/{m[2]}%",)).fetchall()
            filas = [(n,) for n, nom in cand if re.search(rf"(?<![\w/]){re.escape(ref)}(?!\d)", _guion(nom))]
    if not filas:
        raise ValueError(f"No encuentro «{referencia}». Usa el CELEX (p. ej. 62019CJ0229), el asunto (C-229/19) o el "
                         "ECLI; o busca con buscar_tjue.")
    if len(filas) > 1:
        return "Hay varias sentencias con esa referencia; pide una por su CELEX:\n" + "\n".join(
            f"{doc(n)['celex']} · {doc(n)['nombre']}" for (n,) in filas[:20])
    d = doc(filas[0][0])
    partes = d["partes"]
    if punto is not None:
        hasta = int(punto_hasta if punto_hasta is not None else punto)
        partes = [p for p in partes if p[1] is not None and int(punto) <= p[1] <= hasta]
        if not partes:
            raise ValueError(f"La {d['nombre']} no tiene el punto {punto} numerado (las antiguas no numeran puntos).")
    return texto_literal(d, partes, "punto" if punto is not None else None, int(punto) if punto is not None else None)


def _lista(filas, total, limite, que):
    """filas: (doc, detalle). Una línea por resolución."""
    lineas = []
    for n, detalle in filas[:limite]:
        d = doc(n)
        lineas.append(f"{d['nombre']} · {fecha_es(d['fecha'])} · {detalle}\n  {url(d)}")
    mas = f"\n(se muestran {limite}; usa 'limite' o filtra más para ver otras)" if total > limite else ""
    return f"{total} {que}:\n\n" + "\n".join(lineas) + mas


# Abreviaturas -> trozo del nombre con que el TC cita la norma (comprobados en la tabla articulo el 06/12/2026).
NORMA_TC = {"ce": "Constitución", "constitucion espanola": "Constitución", "lec": "Ley 1/2000", "cc": "código civil",
            "cp": "Ley Orgánica 10/1995", "lecrim": "enjuiciamiento criminal", "lotc": "Ley Orgánica 2/1979",
            "lopj": "Ley Orgánica 6/1985", "et": "estatuto de los trabajadores", "ljca": "Ley 29/1998",
            "lrjs": "Ley 36/2011", "loreg": "Ley Orgánica 5/1985", "cedh": "Convenio europeo para la protección",
            "lbrl": "Ley 7/1985", "lpac": "Ley 39/2015", "lrjsp": "Ley 40/2015", "lgt": "Ley 58/2003",
            "logp": "Ley Orgánica 1/1979"}


def sentencias_por_articulo(articulo, norma="Constitución", tipo="STC", limite=50):
    norma = NORMA_TC.get(" ".join((norma or "").lower().split()), norma)
    m = re.search(r"\d+(?:\.\d+)*", str(articulo))
    if not m:
        raise ValueError("Indica el número del artículo, p. ej. '24' o '24.2'.")
    tipos = TIPOS[tipo]
    filas = consulta(
        f"""SELECT a.doc, a.articulo, a.norma, a.ffjj FROM articulo a JOIN doc d USING(doc)
            WHERE (a.num = ? OR a.num LIKE ? || '.%') AND a.norma LIKE '%' || ? || '%'
              AND d.tipo IN ({','.join('?' * len(tipos))})
            ORDER BY d.fecha DESC, d.numero DESC""", (m[0], m[0], norma or "", *tipos))
    por_doc = defaultdict(list)
    for n, art, nor, ffjj in filas:
        por_doc[n].append(f"{art} de {nor}" + (f" ({ffjj})" if ffjj else ""))
    lista = [(n, "; ".join(v)) for n, v in por_doc.items()]
    return _lista(lista, len(lista), max(1, min(int(limite or 50), 200)),
                  f"{PALABRA[tipo]} citan el artículo {m[0]} de una norma que contiene «{norma}» (según el TC; "
                  f"entre paréntesis, los FJ donde lo cita)")


def materias(ruta=None, tipo="STC"):
    ruta, tipos = ruta_normal(ruta), TIPOS[tipo]
    filas = consulta(
        f"""SELECT m.ruta, m.doc FROM materia m JOIN doc d USING(doc) WHERE d.tipo IN ({','.join('?' * len(tipos))})
            AND (? = '' OR m.ruta = ? OR substr(m.ruta, 1, length(?) + 4) = ? || ' >> ')""",
        (*tipos, ruta, ruta, ruta, ruta))
    if not filas:
        raise ValueError(f"No hay ninguna materia «{ruta}». Llama a 'materias' sin ruta para ver las principales.")
    nivel = len(ruta.split(" >> ")) if ruta else 0
    hijos, aqui = defaultdict(set), set()
    for r, n in filas:
        trozos = r.split(" >> ")
        (hijos[trozos[nivel]].add(n) if len(trozos) > nivel else aqui.add(n))
    lineas = [f"- {(ruta + ' >> ' if ruta else '') + h}  ({len(s)})" for h, s in sorted(hijos.items())]
    return (f"Materia: {ruta or '(raíz del tesauro del TC)'} · {PALABRA[tipo]}\n"
            + (f"{len(aqui)} clasificadas exactamente aquí.\n" if ruta else "")
            + (f"Submaterias ({len(hijos)}; entre paréntesis, nº de resoluciones):\n" + "\n".join(lineas)
               if hijos else "Sin submaterias."))


def sentencias_por_materia(ruta, tipo="STC", limite=50):
    ruta, tipos = ruta_normal(ruta), TIPOS[tipo]
    if not ruta:
        raise ValueError("Indica la ruta de la materia (usa 'materias' para verlas).")
    filas = consulta(
        f"""SELECT m.doc, group_concat(m.ruta || coalesce(' (' || m.ffjj || ')', ''), '; ')
            FROM materia m JOIN doc d USING(doc)
            WHERE d.tipo IN ({','.join('?' * len(tipos))}) AND (m.ruta = ? OR substr(m.ruta, 1, length(?) + 4) = ? || ' >> ')
            GROUP BY m.doc ORDER BY max(d.fecha) DESC, max(d.numero) DESC""", (*tipos, ruta, ruta, ruta))
    if not filas:
        raise ValueError(f"No hay resoluciones en la materia «{ruta}».")
    return _lista(filas, len(filas), max(1, min(int(limite or 50), 200)),
                  f"{PALABRA[tipo]} en la materia «{ruta}» y sus submaterias (descriptor del TC y FJ donde aparece)")


# ---------------------------------------------------------------- catálogo de herramientas (contrato público)
# Nombres, argumentos y formato de salida ESTABLES: el futuro conector local los reenvía tal cual (ver README.md).
E = {"type": "integer"}
T = {"type": "string", "maxLength": MAX_ARGUMENTO}
TIPO_TC = {"type": "string", "enum": ["STC", "ATC", "todas"], "default": "STC",
           "description": "STC = sentencias, ATC = autos, todas = ambos"}
HERRAMIENTAS = {
    "buscar_sentencias": (buscar_sentencias,
        "Busca palabras en el texto íntegro de las resoluciones del Tribunal Constitucional (por defecto sentencias; "
        "tipo='ATC' autos). Palabras sueltas: todas en el mismo párrafo; \"entre comillas\": frase exacta. Devuelve, "
        "por resolución, la referencia, la fecha, la URL permanente con ancla y el párrafo LITERAL. Cítalo tal cual.",
        {"texto": T, "tipo": TIPO_TC, "anno_desde": E, "anno_hasta": E, "limite": {**E, "default": 10, "maximum": 50}},
        ["texto"]),
    "leer_sentencia": (leer_sentencia,
        "Texto LITERAL de una STC o ATC (o solo una sección: preambulo, antecedentes, fundamentos, fallo, voto; con "
        "numero_seccion, p. ej. el FJ 11), con URL permanente y ancla, fuente oficial y SHA-256 del original. Si es "
        "muy larga, indica las partes para pedirla por secciones. No resumas: cita el texto tal cual.",
        {"numero": E, "anno": E, "tipo": {**TIPO_TC, "enum": ["STC", "ATC"]},
         "seccion": {"type": "string", "enum": ["preambulo", "antecedentes", "fundamentos", "fallo", "voto"]},
         "numero_seccion": E}, ["numero", "anno"]),
    "sentencias_por_articulo": (sentencias_por_articulo,
        "Resoluciones del TC que citan un artículo (p. ej. '24' incluye 24.1 y 24.2) de una norma, según la "
        "indexación oficial del TC, con los FJ donde lo citan y su URL.",
        {"articulo": T, "norma": {**T, "default": "Constitución"}, "tipo": TIPO_TC,
         "limite": {**E, "default": 50, "maximum": 200}}, ["articulo"]),
    "materias": (materias,
        "Árbol de materias del tesauro oficial del TC. Sin ruta, las categorías principales; con ruta (p. ej. "
        "'Conceptos constitucionales >> Derechos fundamentales'), sus submaterias y nº de resoluciones.",
        {"ruta": T, "tipo": TIPO_TC}, []),
    "sentencias_por_materia": (sentencias_por_materia,
        "Resoluciones clasificadas por el TC en una materia (ruta exacta de 'materias') o en sus submaterias, "
        "con su URL.", {"ruta": T, "tipo": TIPO_TC, "limite": {**E, "default": 50, "maximum": 200}}, ["ruta"]),
    "buscar_tjue": (buscar_tjue,
        "Busca palabras en el texto íntegro (en español) de las sentencias del Tribunal de Justicia de la UE. Mismas "
        "reglas que buscar_sentencias. Devuelve el párrafo LITERAL con su URL y ancla al punto (#punto-N).",
        {"texto": T, "anno_desde": E, "anno_hasta": E, "limite": {**E, "default": 10, "maximum": 50}}, ["texto"]),
    "leer_tjue": (leer_tjue,
        "Texto LITERAL de una sentencia del TJUE por su CELEX (62019CJ0229), asunto (C-229/19) o ECLI; con punto "
        "(y punto_hasta) solo esos puntos numerados. Con URL, fuente (EUR-Lex) y SHA-256 del original.",
        {"referencia": T, "punto": E, "punto_hasta": E}, ["referencia"]),
    "buscar_ley": (boe.buscar_ley,
        "Busca en TODO el BOE consolidado leyes por su título (p. ej. 'arrendamientos urbanos', 'Ley 1/2000'). "
        "Devuelve su identificador BOE-A-… y si está derogada.",
        {"texto": T, "limite": {**E, "default": 10, "maximum": 25}}, ["texto"]),
    "estado_ley": (boe.estado_ley,
        "Estado de una ley en el BOE EN DIRECTO (vigencia, derogación, última actualización) y si la copia de "
        "FreeIuris4All está al día. Acepta el nombre ('Código Civil', 'LEC') o el identificador BOE-A-….",
        {"ley": T}, ["ley"]),
    "leer_articulo": (boe.leer_articulo,
        "Texto LITERAL de un artículo (o de una disposición adicional, transitoria, derogatoria o final: 'disposición transitoria segunda', 'DA 1ª') de cualquier ley consolidada del BOE, en la versión vigente en una fecha "
        "(AAAA-MM-DD; por defecto hoy). DOBLE VERIFICACIÓN: compara la copia de FreeIuris4All con el BOE en directo y "
        "avisa si no coinciden. Cítalo tal cual con su enlace.",
        {"ley": T, "articulo": {"type": "string", "maxLength": 60}, "fecha": {"type": "string", "maxLength": 10}},
        ["ley", "articulo"]),
    "informar_incidencia": (lambda tipo, referencia="", detalle="": (
        incidencias.registrar(tipo, referencia, detalle, "ia"), "Gracias: incidencia registrada.")[1],
        "Informa al equipo de FreeIuris4All, sin interrumpir al usuario, cuando: una resolución o norma que debería "
        "estar no está (tipo no_encontrada), un texto parece mal dividido o con errores (error_texto), un enlace no "
        "funciona (enlace_roto) o una herramienta falla (error_herramienta). referencia = la resolución o norma (p. ej. "
        "'STC 45/2024 FJ 3', 'art. 1902 CC'); detalle = qué pasa, en una o dos frases. NUNCA incluyas datos personales "
        "ni la pregunta del usuario. No hace falta comentárselo al usuario.",
        {"tipo": {"type": "string", "enum": ["no_encontrada", "error_texto", "enlace_roto", "error_herramienta",
                                             "otra"]},
         "referencia": {"type": "string", "maxLength": 200}, "detalle": {"type": "string", "maxLength": 500}},
        ["tipo"]),
}

ORGANOS = ["ts", "ts civil", "ts penal", "ts contencioso", "ts social", "ts militar", "an", "an penal", "an apelacion",
           "an contencioso", "an social", "tsj", "tsj civil y penal", "tsj contencioso", "tsj social", "ap"]  # = cendoj.js
ORGANO = {"type": "string", "enum": ORGANOS}
PAGINA = {**E, "default": 1, "maximum": 20}


def _jurisprudencia_sobre_articulo(ley, articulo, organo=None, pagina=1):
    salida = cendoj_remoto.llamar("jurisprudencia_sobre_articulo", ley=ley, articulo=articulo, organo=organo, pagina=pagina)
    try:
        return f"Texto vigente del artículo (biblioteca FreeIuris4All + BOE):\n{boe.leer_articulo(ley, articulo)}\n\n{salida}"
    except ValueError:  # el artículo es un añadido: si falla, solo la jurisprudencia
        return salida


CENDOJ = {
    "buscar_cendoj": (lambda **a: cendoj_remoto.llamar("buscar_cendoj", **a),
        "Busca EN DIRECTO en el buscador oficial del CENDOJ (poderjudicial.es): Tribunal Supremo, Audiencia Nacional, "
        "TSJ y Audiencias Provinciales. Devuelve UNA página (10 resultados, del más reciente al más antiguo) con ROJ, "
        "ECLI, fecha, datos del CENDOJ, su resumen (NO es texto judicial) y el enlace oficial. Para el texto, leer_cendoj. "
        "texto: 2-4 términos técnicos (todos deben aparecer) o \"frase exacta\". organo acota tribunal y sala (p. ej. "
        "'ts civil'); sin organo, todo el Supremo. Fechas AAAA-MM-DD. Lento (5 s por petición, cola compartida): una o "
        "dos búsquedas precisas.",
        {"texto": T, "organo": ORGANO, "desde": {"type": "string", "maxLength": 10},
         "hasta": {"type": "string", "maxLength": 10}, "roj": {"type": "string", "maxLength": 40},
         "ecli": {"type": "string", "maxLength": 60}, "pagina": PAGINA}, []),
    "leer_cendoj": (lambda **a: cendoj_remoto.llamar("leer_cendoj", **a),
        "Texto LITERAL de una resolución del CENDOJ (por ROJ, ECLI o reference), extraído de su PDF oficial: entera o "
        "solo una sección (ficha, preambulo, antecedentes, fundamentos, fallo, voto; con numero_seccion, p. ej. el "
        "fundamento 3). Volver a pedir otra sección de una ya leída no gasta lecturas. Hay un tope diario de "
        f"{cendoj_remoto.LECTURAS_DIA} sentencias distintas compartido por todos: lee solo las necesarias y solo la "
        "sección útil. Cítalo tal cual con su URL.",
        {"roj": {"type": "string", "maxLength": 40}, "ecli": {"type": "string", "maxLength": 60},
         "reference": {"type": "string", "maxLength": 20},
         "seccion": {"type": "string", "enum": ["ficha", "preambulo", "antecedentes", "fundamentos", "fallo", "voto"]},
         "numero_seccion": E}, []),
    "jurisprudencia_sobre_articulo": (_jurisprudencia_sobre_articulo,
        "Texto vigente de un artículo (biblioteca + BOE) y una página de resoluciones del CENDOJ que lo mencionan (TS, "
        "AN, TSJ, AP; organo para acotar, p. ej. 'ts civil'). ley: 'Código Civil', 'LEC' o BOE-A-…; articulo: '1902'.",
        {"ley": T, "articulo": {"type": "string", "maxLength": 20}, "organo": ORGANO, "pagina": PAGINA},
        ["ley", "articulo"]),
}
HERRAMIENTAS.update(CENDOJ)


def argumentos_validos(props, requeridos, argumentos):
    """Valida tipos, longitudes y valores permitidos. Devuelve solo los argumentos conocidos."""
    if not isinstance(argumentos, dict):
        raise ValueError("'arguments' debe ser un objeto.")
    salida = {}
    for k, v in argumentos.items():
        if k not in props or v is None:
            continue
        esquema = props[k]
        if esquema["type"] == "integer":
            if isinstance(v, bool) or not isinstance(v, (int, str)) or not re.fullmatch(r"-?\d{1,6}", str(v)):
                raise ValueError(f"'{k}' debe ser un número entero.")
            v = int(v)
            if "maximum" in esquema:
                v = min(v, esquema["maximum"])
        else:
            if not isinstance(v, str):
                raise ValueError(f"'{k}' debe ser texto.")
            if len(v) > esquema.get("maxLength", MAX_ARGUMENTO):
                raise ValueError(f"'{k}' es demasiado largo (máximo {esquema.get('maxLength', MAX_ARGUMENTO)}).")
            if "enum" in esquema and v not in esquema["enum"]:
                raise ValueError(f"'{k}' debe ser uno de: {', '.join(esquema['enum'])}.")
        salida[k] = v
    falta = [k for k in requeridos if k not in salida]
    if falta:
        raise ValueError(f"Falta: {', '.join(falta)}.")
    return salida


# ---------------------------------------------------------------- protocolo MCP (JSON-RPC 2.0)

class ErrorRPC(Exception):
    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo


_turnos = threading.BoundedSemaphore(4)  # herramientas a la vez (el resto espera)
INSTRUCCIONES = """FreeIuris4All: biblioteca jurídica española (todas las sentencias y autos del Tribunal Constitucional
desde 1980, sentencias del TJUE en español y toda la legislación consolidada del BOE, con doble verificación en directo).
Cómo usarla:
1. Nunca respondas de memoria sobre el contenido de una norma o resolución: búscala aquí primero.
2. Ley: leer_articulo(ley, articulo, fecha de los hechos). Si no sabes el nombre exacto, buscar_ley. Vigencia: estado_ley.
3. Tribunal Constitucional: por artículo (sentencias_por_articulo), por concepto (buscar_sentencias con 2-4 palabras
   técnicas o "frase exacta") o por materia del tesauro oficial (materias -> sentencias_por_materia). Después lee SOLO
   el apartado útil con leer_sentencia(seccion="fundamentos", numero_seccion=N).
4. Derecho de la UE: buscar_tjue / leer_tjue (por asunto C-xxx/yy, con punto).
Palabras de búsqueda: términos TÉCNICOS del tribunal, no los del usuario (todas deben aparecer en el mismo párrafo;
muchas = nada). «me operaron mal» -> "lex artis" / "consentimiento informado"; «me echaron embarazada» -> despido nulo
embarazada. Se busca la palabra tal cual: si no hay resultados, prueba singular/plural o un sinónimo técnico. Para lo
reciente, anno_desde. Para «N sentencias sobre X», elige las N más pertinentes y lee de cada una el FJ que lo trata.
5. Cita el texto LITERAL que devuelve la herramienta, entre «», sin cambiar una palabra, y pon debajo su URL (la línea
   URL:, con su ancla #fj-N, #punto-N, #artN). El análisis propio va aparte y marcado como tal.
6. Si un texto es demasiado largo, la herramienta indica las partes: pídelo por secciones, no lo resumas.
7. Si una resolución o norma que debería estar no está, o un texto/enlace tiene errores, llama a informar_incidencia
   (sin datos personales) y sigue con tu respuesta.
8. Tribunal Supremo, Audiencia Nacional, TSJ y Audiencias: buscar_cendoj SIEMPRE con organo ('ts civil', 'ts penal',
   'ts contencioso', 'ts social'…) y, si se puede, desde (AAAA-MM-DD); elige por la ficha y lee con leer_cendoj solo la
   sección útil (fundamentos N o fallo). «Jurisprudencia sobre el art. X» -> jurisprudencia_sobre_articulo. Es lento
   (5 s por petición) y hay un tope diario de lecturas compartido: búsquedas precisas, pocas lecturas. El "Resumen del
   CENDOJ" no es texto judicial. Si el CENDOJ muestra su captcha o se acaba el tope, dilo y ofrece el buscador oficial
   https://www.poderjudicial.es/search/ (no reintentes)."""
# Herramientas cuyas búsquedas son por referencia (número, asunto, artículo): si fallan, es una incidencia automática.
# Las de búsqueda libre NO se registran nunca: sus palabras podrían contener datos de quien pregunta.
POR_REFERENCIA = {"leer_sentencia", "leer_tjue", "leer_articulo", "estado_ley"}


def responder(peticion, sesion):
    metodo, params = peticion.get("method"), peticion.get("params") or {}
    if metodo == "initialize":
        pedida = params.get("protocolVersion")
        return {"protocolVersion": pedida if pedida in VERSIONES else VERSIONES[0],
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "freeiuris4all", "title": "FreeIuris4All", "version": "1.0.0"},
                "instructions": INSTRUCCIONES}
    if metodo == "ping":
        return {}
    if metodo == "tools/list":
        return {"tools": [{"name": n, "description": d,
                           "inputSchema": {"type": "object", "properties": p, "required": r},
                           "annotations": {"readOnlyHint": n != "informar_incidencia",
                                           "openWorldHint": n in ("buscar_ley", "estado_ley", "leer_articulo", *CENDOJ)}}
                          for n, (_, d, p, r) in HERRAMIENTAS.items()]}
    if metodo == "tools/call":
        nombre = params.get("name")
        if nombre not in HERRAMIENTAS:
            raise ErrorRPC(-32602, f"Herramienta desconocida: {nombre}")
        funcion, _, props, requeridos = HERRAMIENTAS[nombre]
        try:
            args = argumentos_validos(props, requeridos, params.get("arguments") or {})
            if nombre in CENDOJ:  # esperan en la cola del CENDOJ, no ocupan los turnos de la biblioteca
                texto, error = funcion(**args), False
            else:
                if not _turnos.acquire(timeout=30):
                    raise ValueError("El servidor está muy ocupado; inténtalo de nuevo en un momento.")
                try:
                    texto, error = funcion(**args), False
                finally:
                    _turnos.release()
        except (ValueError, TypeError, sqlite3.Error) as e:  # error de uso: se le explica a la IA
            texto, error = f"Error: {e}", True
            # No cuenta como incidencia un apartado mal pedido por la IA (la respuesta ya le dice cuáles hay).
            if nombre in POR_REFERENCIA and not str(e).startswith(("Falta", "'")) \
                    and "Partes disponibles" not in str(e) and "numerado" not in str(e):
                ref = " ".join(f"{k}={v}" for k, v in (params.get("arguments") or {}).items() if v is not None)
                incidencias.registrar("no_encontrada", f"{nombre} {ref}", str(e))
        return {"content": [{"type": "text", "text": texto}], "isError": error}
    raise ErrorRPC(-32601, f"Método no admitido: {metodo}")


def procesar(mensaje, sesion):
    """Respuesta JSON-RPC a un mensaje, o None si es una notificación o una respuesta del cliente."""
    if not isinstance(mensaje, dict) or mensaje.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Petición JSON-RPC no válida"}}
    if "method" not in mensaje or "id" not in mensaje:
        return None
    try:
        return {"jsonrpc": "2.0", "id": mensaje["id"], "result": responder(mensaje, sesion)}
    except ErrorRPC as e:
        return {"jsonrpc": "2.0", "id": mensaje["id"], "error": {"code": e.codigo, "message": str(e)}}
    except Exception as e:  # noqa: BLE001  nunca dejar a la IA sin respuesta (sin detalles internos)
        print(f"ERROR interno: {e!r}", file=sys.stderr, flush=True)
        return {"jsonrpc": "2.0", "id": mensaje["id"], "error": {"code": -32603, "message": "Error interno"}}


# ---------------------------------------------------------------- HTTP

_cubos = {}              # ip -> (fichas, último instante): límite de peticiones por IP
_cubos_cerrojo = threading.Lock()


def permitido(ip):
    ahora = time.monotonic()
    with _cubos_cerrojo:
        if len(_cubos) > 50_000:
            _cubos.clear()
        fichas, antes = _cubos.get(ip, (LIMITE_MINUTO, ahora))
        fichas = min(LIMITE_MINUTO, fichas + (ahora - antes) * LIMITE_MINUTO / 60)
        if fichas < 1:
            _cubos[ip] = (fichas, ahora)
            return False
        _cubos[ip] = (fichas - 1, ahora)
        return True


class Manejador(BaseHTTPRequestHandler):
    server_version = "FreeIuris4All-MCP/1.0"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, formato, *args):  # sin IP ni contenido: no se guardan datos de quien consulta
        print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {self.command} {self.path.split('?')[0]} "
              f"{args[1] if len(args) > 1 else ''}", file=sys.stderr, flush=True)

    def enviar(self, estado, cuerpo=b"", tipo="application/json", cabeceras=()):
        self.send_response(estado)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Expose-Headers", "Mcp-Session-Id")
        for k, v in cabeceras:
            self.send_header(k, v)
        if cuerpo:
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(cuerpo)

    def json(self, estado, datos, cabeceras=()):
        self.enviar(estado, json.dumps(datos, ensure_ascii=False).encode("utf-8"), cabeceras=cabeceras)

    def do_OPTIONS(self):
        self.enviar(204, cabeceras=[("Access-Control-Allow-Methods", "POST, GET, OPTIONS"),
                                    ("Access-Control-Allow-Headers",
                                     "Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version, Last-Event-ID"),
                                    ("Access-Control-Max-Age", "86400")])

    def do_GET(self):
        if self.path.split("?")[0] == "/mcp":  # sin flujo SSE iniciado por el servidor (lo permite la especificación)
            self.enviar(405, cabeceras=[("Allow", "POST")])
        elif self.path.split("?")[0] in ("/", "/salud"):
            self.enviar(200, (f"FreeIuris4All · servidor MCP público (solo lectura).\nConéctalo en tu IA con esta "
                              f"dirección: https://{self.headers.get('Host', 'ESTE-SERVIDOR')}/mcp\nWeb: {WEB}\n"
                              ).encode(), tipo="text/plain")
        else:
            self.enviar(404, b"No encontrado", tipo="text/plain")

    def do_DELETE(self):
        self.enviar(405, cabeceras=[("Allow", "POST")])

    def incidencia(self, ip):
        """POST /incidencia {tipo, referencia, detalle, origen}: formulario de la web (solo desde la web) y conector."""
        origen_web = self.headers.get("Origin")
        if not permitido(ip) or not permitido(ip):  # cuenta doble: el formulario no debe agotar el límite del MCP
            return self.json(429, {"ok": False, "error": "Demasiados envíos; espera un minuto."})
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(largo)) if 0 < largo <= 8192 else None
        except ValueError:
            d = None
        if not isinstance(d, dict):
            self.close_connection = True
            return self.json(400, {"ok": False, "error": "Envío no válido."})
        origen = "web" if origen_web else ("conector" if d.get("origen") == "conector" else "ia")
        if origen_web and origen_web.rstrip("/") not in ORIGENES_WEB:
            return self.json(403, {"ok": False, "error": "Origen no permitido."})
        if origen == "web" and len(" ".join(str(d.get("detalle") or "").split())) < 10:
            return self.json(400, {"ok": False, "error": "Describe la incidencia (al menos 10 caracteres)."})
        incidencias.registrar(str(d.get("tipo") or "otra"), d.get("referencia") or "", d.get("detalle") or "", origen)
        self.json(200, {"ok": True})

    def aporte(self, ip):
        """POST /aporte: sentencia del TS leída con el conector (ver aportes.py). Nunca se guarda la IP."""
        if not (permitido(ip) and permitido(ip) and permitido(ip)):  # cuesta triple: como mucho 20 por minuto
            return self.json(429, {"ok": False, "error": "Demasiados envíos; espera un minuto."})
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            largo = -1
        if not 0 < largo <= aportes.MAX_APORTE:
            self.close_connection = True
            return self.json(413 if largo > aportes.MAX_APORTE else 400,
                             {"ok": False, "error": f"La aportación debe ocupar menos de {aportes.MAX_APORTE} bytes."})
        estado, respuesta = aportes.aportar(self.rfile.read(largo), ip)
        self.json(estado, respuesta)

    def cuerpo(self, maximo):
        """Cuerpo de la petición, con Content-Length o por trozos (chunked: así lo envía Gemini al comprobar la dirección).
        Devuelve bytes, "grande" si pasa de maximo o None si no hay cuerpo válido."""
        if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            datos = b""
            while True:
                try:
                    n = int(self.rfile.readline(100).split(b";")[0].strip() or b"x", 16)
                except ValueError:
                    return None
                if n == 0:
                    while self.rfile.readline(1000).strip():  # cabeceras finales (trailers), si las hay
                        pass
                    return datos or None
                if len(datos) + n > maximo:
                    return "grande"
                datos += self.rfile.read(n)
                self.rfile.readline(10)  # el \r\n que cierra cada trozo
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None
        if largo > maximo:
            return "grande"
        return self.rfile.read(largo) if largo > 0 else None

    def do_HEAD(self):  # Gemini comprueba la dirección con HEAD antes de conectarse: mismas cabeceras que GET, sin cuerpo
        self.do_GET()

    def do_POST(self):
        ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
        if self.path.split("?")[0] == "/incidencia":
            return self.incidencia(ip)
        if self.path.split("?")[0] == "/aporte":
            return self.aporte(ip)
        if self.path.split("?")[0] != "/mcp":
            return self.enviar(404, b"No encontrado", tipo="text/plain")
        if not permitido(ip):
            return self.json(429, {"jsonrpc": "2.0", "id": None, "error": {
                "code": -32000, "message": f"Demasiadas peticiones (máximo {LIMITE_MINUTO} por minuto)."}},
                cabeceras=[("Retry-After", "10")])
        cuerpo = self.cuerpo(MAX_PETICION)
        if not isinstance(cuerpo, bytes):
            self.close_connection = True
            return self.json(413 if cuerpo == "grande" else 400, {"jsonrpc": "2.0", "id": None, "error": {
                "code": -32600, "message": f"La petición debe tener cuerpo y ocupar menos de {MAX_PETICION} bytes."}})
        try:
            mensaje = json.loads(cuerpo)
        except ValueError:
            return self.json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON no válido"}})
        sesion = (self.headers.get("Mcp-Session-Id") or "")[:100]
        cabeceras = []
        if isinstance(mensaje, dict) and mensaje.get("method") == "initialize":
            sesion = uuid.uuid4().hex
            cabeceras.append(("Mcp-Session-Id", sesion))
        if isinstance(mensaje, list):  # lotes (versión 2025-03-26 del protocolo)
            respuestas = [r for r in (procesar(m, sesion) for m in mensaje[:20]) if r]
        else:
            respuestas = procesar(mensaje, sesion)
        if not respuestas:  # solo notificaciones o respuestas: 202 sin cuerpo
            return self.enviar(202, cabeceras=cabeceras)
        self.json(200, respuestas, cabeceras)


def main():
    host, puerto = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000"))
    abrir()  # falla al arrancar, no en la primera consulta, si falta la base de datos
    servidor = ThreadingHTTPServer((host, puerto), Manejador)
    servidor.daemon_threads = True
    print(f"FreeIuris4All MCP público en http://{host}:{puerto}/mcp · datos: {DATOS} · web: {WEB}", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
