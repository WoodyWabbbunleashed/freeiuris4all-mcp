"""Prepara la base de datos REDUCIDA y de solo lectura que usa el servidor MCP público.

Uso (en el ordenador del titular, con la carpeta FreeIuris4All al lado de esta):
  python scripts/preparar_datos.py            # todo: TC (sentencias y autos), TJUE y huellas de las leyes
  python scripts/preparar_datos.py --sin-tjue # sin el TJUE (base más pequeña)
Resultado: C:\\Users\\danie\\FreeIuris4All-datos\\mcp_publico.sqlite (+ .gz para subirlo y su SHA-256 en pantalla).
Solo LEE tc.sqlite. Reutiliza las funciones de la web (tc.py, generar.py, tjue_web.py): el texto es el MISMO que
muestra la web, párrafo a párrafo; un assert lo comprueba en cada resolución.

Qué guarda (y qué no):
- doc: una fila por resolución (STC, ATC, STJUE) con su ficha, fuente oficial, SHA-256 del original y sus párrafos
  literales [[sección, número, texto], …] comprimidos (zlib).
- fts: índice de búsqueda SIN copia del texto (contentless). rowid = doc * 100000 + nº de párrafo.
  Los doc van en bloques (STC 1…, ATC 2…, TJUE 3…) ordenados por año: así filtrar por tipo y año es un rango de rowid.
- articulo, materia: citas de artículos y descriptores del tesauro del TC (como mcp/indexar.py).
- ley, bloque: de cada ley consolidada guardada, la huella SHA-256 de cada versión de cada artículo. Basta para la
  DOBLE VERIFICACIÓN con el BOE en directo sin subir los 2,6 GB de XML.
"""
import gzip
import hashlib
import html
import json
import re
import shutil
import sqlite3
import sys
import time
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

PROYECTO = Path(__file__).resolve().parents[2] / "FreeIuris4All"
sys.path[:0] = [str(PROYECTO / "tc"), str(PROYECTO / "web")]
import tc  # noqa: E402  partes_boe / partes_tc / boe_valido
import generar  # noqa: E402  texto_html, fecha_iso, ruta_descriptor, url_sentencia: lo mismo que la web
import tjue_web  # noqa: E402  limpiar, nombre, url

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "servidor"))
import boe as boe_srv  # noqa: E402  clave_articulo y parrafos: las mismas que usa el servidor al verificar

SALIDA = tc.DB.parent / "mcp_publico.sqlite"
TEMPORAL = SALIDA.with_suffix(".tmp")
BLOQUE = {"STC": 100000, "ATC": 200000, "TJUE": 300000}
PARRAFOS = 100000  # rowid = doc * PARRAFOS + orden


def visible(h):
    """Texto visible de un HTML, sin espacios (para comparar con el texto plano)."""
    return re.sub(r"\s", "", html.unescape(re.sub(r"<[^>]+>", "", h)))


def tc_filas(tipo):
    ultimo = 0
    while True:
        con = sqlite3.connect(f"file:{tc.DB}?mode=ro", uri=True, timeout=120)
        lote = con.execute("""SELECT id_tc, numero, anno, tc_json, tc_sha256, boe_ref, boe_xml, boe_sha256
                              FROM fuente WHERE tipo = ? AND id_tc > ? ORDER BY id_tc LIMIT 200""",
                           (tipo, ultimo)).fetchall()
        con.close()
        if not lote:
            return
        yield from lote
        ultimo = lote[-1][0]


def resolucion_tc(fila, auto):
    """Mismo criterio que generar.pagina_sentencia: None si la web no genera página."""
    id_tc, num, anno, crudo, tc_sha, boe_ref, boe_xml, boe_sha = fila
    j = json.loads(crudo)
    boe_ok = not auto and bool(boe_xml) and tc.boe_valido(boe_xml, j)
    partes = tc.partes_boe(boe_xml) if boe_ok else None
    tiene_texto = tc.partes_tc(j) if auto else (j.get("RESOLUCIONES_FUNDAMENTOS") or j.get("RESOLUCIONES_DICTAMEN"))
    if not partes and not tiene_texto and not (auto and (j.get("AVISO") or j.get("RESUMEN"))):
        return None
    if partes:
        fuente = f"BOE {boe_ref} (publicación oficial)"
        fuente_url, sha = f"https://www.boe.es/diario_boe/txt.php?id={boe_ref}", boe_sha
        fuente_sha = "XML original del BOE"
    else:
        partes = tc.partes_tc(j)
        fuente = ("Buscador oficial del TC (los autos no se publican en el BOE)" if auto else
                  "Buscador oficial del TC (el BOE no ofrece esta resolución en texto)")
        fuente_url, sha, fuente_sha = tc.TC_WEB.format(id_tc), tc_sha, "JSON original del TC"
    # FIDELIDAD: el texto plano guardado es exactamente el texto visible de la página web
    # (sin lo que la web añade alrededor: títulos "I. Antecedentes" que no traía el original y el enlace "#" de cada ancla)
    web = re.sub(r'<h2 id="\w+">[^<]*</h2>|<a class="enlace-ancla"[^>]*>#</a>', "", generar.texto_html(partes))
    assert visible(web) == re.sub(r"\s", "", "".join(p[2] for p in partes)), (num, anno)
    nota = []
    if j.get("AVISO"):
        nota.append(f"Aviso del Tribunal Constitucional: {j['AVISO']}")
    if auto and not partes and j.get("RESUMEN"):
        nota.append(f"Nota del Tribunal Constitucional: {j['RESUMEN'].strip()}")
    ficha = {"ecli": next((p[2] for p in partes if p[2].startswith("ECLI:")), None),
             "organo": (j.get("COMPETENCIAS") or {}).get("NOMBRE", ""),
             "procedimiento": ", ".join(a["ASUNTOS"]["TIPOS_RECURSO"]["NOMBRE"]
                                        for a in j.get("RESOLUCIONES_ASUNTOS") or []),
             "id_tc": id_tc, "fuente_sha": fuente_sha}
    return dict(tipo="ATC" if auto else "STC", numero=num, anno=anno, celex=None,
                nombre=f"{'ATC' if auto else 'STC'} {num}/{anno}", fecha=generar.fecha_iso(j.get("FECHA_REGISTRO")),
                url=generar.url_sentencia(num, anno, auto), fuente=fuente, fuente_url=fuente_url, sha256=sha,
                ficha=ficha, nota="\n".join(nota), partes=[[p[0], p[1], p[2]] for p in partes if p[2].strip()], j=j)


BLOQUES_HTML = re.compile(r"(<(?:p|table|tr|td|th|br|li|h\d)\b[^>]*>)")


def parrafos_tjue(limpio):
    """[["punto", N|None, texto]] a partir del HTML limpio de tjue_web.limpiar (el que muestra la web)."""
    salida, punto = [], None
    for i, trozo in enumerate(BLOQUES_HTML.split(limpio)):
        if i % 2:  # posiciones impares: la etiqueta de bloque que separa (las de texto, como <em>, se quedan)
            m = re.search(r'\bid="punto-(\d+)"', trozo)
            if m:
                punto = int(m[1])
            continue
        t = " ".join(html.unescape(re.sub(r"<[^>]+>", "", trozo)).split())
        if t:
            salida.append(["punto", punto, t])
    assert visible(limpio) == re.sub(r"\s", "", "".join(p[2] for p in salida)), "texto TJUE alterado"
    return salida


assert parrafos_tjue('<p><strong>Índice</strong></p><p>Intro</p><table id="punto-1"><tr><td><p>1</p></td><td><p>Uno &amp; <em>dos</em></p>'
                     '</td></tr></table><p id="punto-2"> 2 Tres</p>') == \
    [["punto", None, "Índice"], ["punto", None, "Intro"], ["punto", 1, "1"], ["punto", 1, "Uno & dos"], ["punto", 2, "2 Tres"]]


def tjue_filas():
    con = sqlite3.connect(f"file:{tc.DB}?mode=ro", uri=True, timeout=120)
    ultimo = ""
    while True:
        lote = con.execute("SELECT celex, ecli, fecha, titulo, xhtml, sha256 FROM ue_sentencia WHERE celex > ? "
                           "ORDER BY celex LIMIT 200", (ultimo,)).fetchall()
        if not lote:
            return
        ultimo = lote[-1][0]
        for celex, ecli, fecha, titulo, xhtml, sha in lote:
            limpio, _ = tjue_web.limpiar(xhtml)
            trozos = [p.strip() for p in (titulo or "").split("#")]
            yield dict(tipo="TJUE", numero=None, anno=int((fecha or "0000")[:4]), celex=celex,
                       nombre=tjue_web.nombre(celex, fecha, titulo), fecha=fecha or "", url=tjue_web.url(celex),
                       fuente="EUR-Lex (Oficina de Publicaciones de la UE), texto en español; © Unión Europea, "
                              "reutilización conforme a la Decisión 2011/833/UE",
                       fuente_url=f"https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:{celex}", sha256=sha,
                       ficha={"ecli": ecli, "partes": trozos[1] if len(trozos) > 1 else None,
                              "procedimiento": trozos[2] if len(trozos) > 2 else None, "fuente_sha": "XHTML original"},
                       nota="", partes=parrafos_tjue(limpio), j=None)


def crear(db):
    db.executescript("""
        PRAGMA page_size = 4096;
        CREATE TABLE doc(doc INTEGER PRIMARY KEY, tipo TEXT, numero INTEGER, anno INTEGER, celex TEXT, nombre TEXT,
            fecha TEXT, url TEXT, fuente TEXT, fuente_url TEXT, sha256 TEXT, ficha TEXT, nota TEXT, partes BLOB);
        CREATE TABLE articulo(doc INTEGER, norma TEXT, articulo TEXT, num TEXT, ffjj TEXT);
        CREATE TABLE materia(doc INTEGER, ruta TEXT, ffjj TEXT);
        CREATE VIRTUAL TABLE fts USING fts5(texto, content='', tokenize='unicode61 remove_diacritics 2');
        CREATE TABLE ley(id_boe TEXT PRIMARY KEY, nombre TEXT, titulo TEXT, fecha_actualizacion TEXT, descargado TEXT);
        CREATE TABLE bloque(id_boe TEXT, bloque_id TEXT, clave TEXT, fecha_vigencia TEXT, sha256 BLOB);
        CREATE TABLE info(clave TEXT PRIMARY KEY, valor TEXT);
    """)


def guardar_docs(db, tipo, resoluciones, tesauro):
    resoluciones.sort(key=lambda r: (r["anno"], r["fecha"], r["numero"] or 0, r["celex"] or ""))
    for k, r in enumerate(resoluciones, 1):
        doc = BLOQUE[tipo] + k
        assert len(r["partes"]) < PARRAFOS and k < 100000
        db.execute("INSERT INTO doc VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (doc, tipo, r["numero"], r["anno"], r["celex"], r["nombre"], r["fecha"], r["url"], r["fuente"],
                    r["fuente_url"], r["sha256"], json.dumps(r["ficha"], ensure_ascii=False), r["nota"],
                    zlib.compress(json.dumps(r["partes"], ensure_ascii=False).encode(), 9)))
        db.executemany("INSERT INTO fts(rowid, texto) VALUES(?,?)",
                       [(doc * PARRAFOS + i, p[2]) for i, p in enumerate(r["partes"])])
        j = r.pop("j")
        if j:
            for a in j.get("RESOLUCIONES_ARTICULOS") or []:  # igual que mcp/indexar.py
                art = (a.get("ARTICULOS") or {}).get("TEXTO_ARTICULO") or ""
                norma = ((a.get("ARTICULOS") or {}).get("NORMATIVAS_CITADAS") or {}).get("TEXTO") or ""
                m = re.match(r"Art[íi]culo\s+([\d.]+\d)", art)
                db.execute("INSERT INTO articulo VALUES(?,?,?,?,?)", (doc, norma, art, m[1] if m else None, a.get("FFJJ")))
            for d in j.get("RESOLUCIONES_DESCRIPTORES") or []:
                if not d["DESCRIPTORES"].get("CANDIDATO"):  # mismo criterio que la web
                    db.execute("INSERT INTO materia VALUES(?,?,?)",
                               (doc, " >> ".join(generar.ruta_descriptor(d["DESCRIPTORES"], tesauro)), d.get("NUM_FJ")))
        r["partes"] = None  # libera memoria
    db.commit()
    print(f"{tipo}: {len(resoluciones)} resoluciones", flush=True)


def guardar_leyes(db):
    con = sqlite3.connect(f"file:{tc.DB}?mode=ro", uri=True, timeout=120)
    ids = [x[0] for x in con.execute("SELECT id_boe FROM ley ORDER BY id_boe")]
    for n, id_boe in enumerate(ids, 1):
        nombre, titulo, act, desc, xml = con.execute(
            "SELECT nombre, titulo, fecha_actualizacion, descargado, texto_xml FROM ley WHERE id_boe=?",
            (id_boe,)).fetchone()
        db.execute("INSERT INTO ley VALUES(?,?,?,?,?)", (id_boe, nombre, titulo, act, desc))
        filas = []
        for b in ET.fromstring(xml).iter("bloque"):
            clave = boe_srv.clave_articulo(b.get("titulo")) if b.get("tipo") == "precepto" else None
            if not clave:
                continue
            for v in b.findall("version"):
                filas.append((id_boe, b.get("id"), clave, v.get("fecha_vigencia"), boe_srv.huella(v)))
        db.executemany("INSERT INTO bloque VALUES(?,?,?,?,?)", filas)
        if n % 500 == 0:
            db.commit()
            print(f"leyes: {n}/{len(ids)}", flush=True)
    db.commit()
    print(f"leyes: {len(ids)}", flush=True)


def main():
    inicio = time.time()
    tesauro = json.loads(generar.TESAURO.read_text(encoding="utf-8")) if generar.TESAURO.exists() else {}
    TEMPORAL.unlink(missing_ok=True)
    db = sqlite3.connect(TEMPORAL)
    crear(db)
    for tipo, auto in (("SENTENCIA", False), ("AUTO", True)):
        lista = [r for r in (resolucion_tc(f, auto) for f in tc_filas(tipo)) if r]
        guardar_docs(db, "ATC" if auto else "STC", lista, tesauro)
    if "--sin-tjue" not in sys.argv:
        guardar_docs(db, "TJUE", list(tjue_filas()), tesauro)
    guardar_leyes(db)
    db.executescript("""
        CREATE INDEX doc_num ON doc(tipo, numero, anno);
        CREATE INDEX doc_celex ON doc(celex);
        CREATE INDEX articulo_num ON articulo(num);
        CREATE INDEX materia_ruta ON materia(ruta);
        CREATE INDEX bloque_clave ON bloque(id_boe, clave);
        INSERT INTO fts(fts) VALUES('optimize');
    """)
    db.execute("INSERT INTO info VALUES('creado', ?)", (time.strftime("%Y-%m-%d %H:%M"),))
    db.commit()
    db.execute("VACUUM")
    db.close()
    TEMPORAL.replace(SALIDA)
    gz = SALIDA.with_name(SALIDA.name + ".gz")
    with open(SALIDA, "rb") as f, gzip.open(gz, "wb", compresslevel=6) as g:
        shutil.copyfileobj(f, g, 1 << 20)
    h = hashlib.sha256()
    with open(gz, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    print(f"FIN en {time.time() - inicio:.0f} s\n{SALIDA}: {SALIDA.stat().st_size / 1e6:.0f} MB\n"
          f"{gz}: {gz.stat().st_size / 1e6:.0f} MB\nSHA-256 del .gz: {h.hexdigest()}")


if __name__ == "__main__":
    main()
