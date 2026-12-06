"""Prueba del servidor MCP público: lo arranca en este ordenador, le hace peticiones HTTP reales (como Claude o ChatGPT)
y comprueba que el texto devuelto es LITERAL, idéntico al de la web y al de las fuentes oficiales.

Uso (después de python scripts/preparar_datos.py):
  python scripts/probar.py
Si todo va bien termina con "PRUEBA SUPERADA". Hace unas 8 consultas reales al BOE (doble verificación).
Al terminar apaga el servidor.
"""
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import preparar_datos as pd  # noqa: E402  (importa tc.py, generar.py y tjue_web.py del proyecto)

sys.path.insert(0, str(AQUI.parent / "servidor"))
import servidor  # noqa: E402

WEB = "https://freeiurisesp-3fec0.web.app"
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PUERTO = s.getsockname()[1]
URL = f"http://127.0.0.1:{PUERTO}/mcp"
entorno = {**os.environ, "PORT": str(PUERTO), "HOST": "127.0.0.1", "LIMITE_MINUTO": "1000"}
entorno.pop("FREEIURIS_WEB", None)
proceso = subprocess.Popen([sys.executable, str(AQUI.parent / "servidor" / "servidor.py")], env=entorno)
siguiente, SESION = 0, None


def http(cuerpo, metodo="POST", cabeceras=None):
    datos = cuerpo if isinstance(cuerpo, bytes) or cuerpo is None else json.dumps(cuerpo).encode()
    pet = urllib.request.Request(URL, data=datos, method=metodo, headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
        **({"Mcp-Session-Id": SESION} if SESION else {}), **(cabeceras or {})})
    try:
        with urllib.request.urlopen(pet, timeout=120) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def enviar(metodo, params=None):
    global siguiente
    siguiente += 1
    estado, cab, cuerpo = http({"jsonrpc": "2.0", "id": siguiente, "method": metodo, **({"params": params} if params else {})})
    assert estado == 200 and cab["Content-Type"].startswith("application/json"), (estado, cuerpo)
    r = json.loads(cuerpo)
    assert r["id"] == siguiente, r
    return r, cab


def llamar(herramienta, error=False, **argumentos):
    r, _ = enviar("tools/call", {"name": herramienta, "arguments": argumentos})
    texto = r["result"]["content"][0]["text"]
    assert r["result"]["isError"] is error, texto
    print(f"\n### {herramienta}({argumentos})\n{texto[:600]}{' […]' if len(texto) > 600 else ''}")
    return texto


def literal(texto):
    return re.search(r"=== TEXTO LITERAL ===\n(.*)\n=== FIN DEL TEXTO ===", texto, re.S)[1]


def esperado_tc(num, anno, auto=False):
    con = sqlite3.connect(f"file:{pd.tc.DB}?mode=ro", uri=True)
    fila = con.execute("SELECT id_tc, numero, anno, tc_json, tc_sha256, boe_ref, boe_xml, boe_sha256 FROM fuente "
                       "WHERE tipo=? AND numero=? AND anno=?", ("AUTO" if auto else "SENTENCIA", num, anno)).fetchone()
    return pd.resolucion_tc(fila, auto)["partes"]


try:
    for _ in range(60):  # espera a que arranque
        try:
            if http(None, "GET")[0] == 405:
                break
        except OSError:
            time.sleep(0.5)
    else:
        raise SystemExit("El servidor no arrancó")

    # Protocolo: initialize (con sesión), notificación (202), tools/list
    r, cab = enviar("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                   "clientInfo": {"name": "probar.py", "version": "1"}})
    assert r["result"]["serverInfo"]["name"] == "freeiuris4all" and r["result"]["protocolVersion"] == "2025-06-18"
    SESION = cab["Mcp-Session-Id"]
    assert http({"jsonrpc": "2.0", "method": "notifications/initialized"})[0] == 202
    nombres = {h["name"] for h in enviar("tools/list")[0]["result"]["tools"]}
    assert nombres == {"buscar_sentencias", "leer_sentencia", "sentencias_por_articulo", "materias",
                       "sentencias_por_materia", "buscar_tjue", "leer_tjue", "buscar_ley", "estado_ley",
                       "leer_articulo", "informar_incidencia"}, nombres
    assert not any("cendoj" in n for n in nombres)

    # 1. STC 53/1985, FJ 11: idéntico, carácter a carácter, al de la web; sin avisos añadidos
    texto = llamar("leer_sentencia", numero=53, anno=1985, seccion="fundamentos", numero_seccion=11)
    assert texto.startswith("STC 53/1985") and "AVISO" not in texto
    partes = esperado_tc(53, 1985)
    assert literal(texto) == "\n\n".join(p[2] for p in partes if p[0] == "fundamentos" and p[1] == 11)
    assert f"{WEB}/tc/stc-1985-53.html#fj-11" in texto
    assert "Fuente: BOE BOE-T-" in texto and re.search(r"SHA-256 del XML original del BOE: [0-9a-f]{64}", texto)
    entera = llamar("leer_sentencia", numero=53, anno=1985)
    # 152.000 caracteres: no se recorta, se pide por partes
    assert "demasiado largo" in entera and "fundamentos 1–14" in entera and "=== TEXTO LITERAL" not in entera
    for seccion in ("antecedentes", "fallo", "voto"):
        texto = llamar("leer_sentencia", numero=53, anno=1985, seccion=seccion)
        assert literal(texto) == "\n\n".join(p[2] for p in partes if p[0] == seccion)
        assert f"{WEB}/tc/stc-1985-53.html#{seccion}" in texto
    corta = llamar("leer_sentencia", numero=1, anno=2010)  # sentencia entera en una sola respuesta
    assert literal(corta) == "\n\n".join(p[2] for p in esperado_tc(1, 2010))

    # 2. Búsqueda: cada fragmento es un párrafo literal de esa sentencia
    texto = llamar("buscar_sentencias", texto='"derecho al honor"', limite=5)
    bloques = texto.split("\n\n---\n\n")
    assert len(bloques) == 5
    for b in bloques:
        num, anno = map(int, re.search(r"STC (\d+)/(\d{4})", b).groups())
        fragmento = b[b.index("Fragmento literal:\n«") + 20:b.rindex("»")]
        assert "derecho al honor" in fragmento.lower(), fragmento
        assert fragmento in {p[2] for p in esperado_tc(num, anno)}, f"STC {num}/{anno}: fragmento no literal"
        assert f"{WEB}/tc/stc-{anno}-{num}.html" in b
    llamar("buscar_sentencias", texto="nasciturus", anno_desde=1985, anno_hasta=1985)

    # 3. Autos del TC
    texto = llamar("buscar_sentencias", texto="inadmisión recurso amparo", tipo="ATC", limite=3)
    num, anno = map(int, re.search(r"ATC (\d+)/(\d{4})", texto).groups())
    texto = llamar("leer_sentencia", numero=num, anno=anno, tipo="ATC")
    assert f"{WEB}/tc/atc-{anno}-{num}.html" in texto
    assert literal(texto) == "\n\n".join(p[2] for p in esperado_tc(num, anno, auto=True))

    # 4. Artículo 24 CE y materias
    texto = llamar("sentencias_por_articulo", articulo="24", limite=5)
    assert int(texto.split()[0]) > 1000 and "Artículo 24" in texto and "Constitución española" in texto
    assert "Conceptos constitucionales" in llamar("materias")
    texto = llamar("materias", ruta="Conceptos constitucionales")
    primera = re.search(r"- (Conceptos constitucionales >> [^\n]+?)  \(", texto)[1]
    texto = llamar("sentencias_por_materia", ruta=primera, limite=3)
    assert re.match(r"\d+ sentencia", texto) and f"{WEB}/tc/stc-" in texto
    assert re.match(r"\d+ auto", llamar("sentencias_por_materia", ruta=primera, tipo="ATC", limite=3))

    # 5. TJUE: búsqueda y lectura por asunto, idénticas al texto de la web
    texto = llamar("buscar_tjue", texto='"libre circulación de trabajadores"', limite=3)
    assert f"{WEB}/tjue/6" in texto
    texto = llamar("leer_tjue", referencia="C-229/19", punto=25, punto_hasta=26)
    assert f"{WEB}/tjue/62019cj0229.html#punto-25" in texto and "EUR-Lex" in texto
    con = sqlite3.connect(f"file:{pd.tc.DB}?mode=ro", uri=True)
    xhtml = con.execute("SELECT xhtml FROM ue_sentencia WHERE celex='62019CJ0229'").fetchone()[0]
    puntos = pd.parrafos_tjue(pd.tjue_web.limpiar(xhtml)[0])
    assert literal(texto) == "\n\n".join(p[2] for p in puntos if p[1] in (25, 26))

    # 6. BOE con doble verificación EN DIRECTO
    texto = llamar("leer_articulo", ley="Código Civil", articulo="1902")
    assert "BOE-A-1889-4763" in texto and "COINCIDEN" in texto and "daño" in literal(texto)
    assert f"URL: {WEB}/leyes/codigo-civil/#art1902" in texto and "BOE: https://www.boe.es/buscar/act.php?id=BOE-A-1889-4763#art1902" in texto
    texto = llamar("leer_articulo", ley="Constitución Española", articulo="135", fecha="2005-06-30")
    assert "29/12/1978" in texto, texto
    assert "BOE-A-2000-323" in llamar("estado_ley", ley="LEC")
    assert f"BOE-A-1994-26003 · Ley 29/1994" in llamar("buscar_ley", texto="arrendamientos urbanos")

    # 7. Errores y límites: se explican sin romper el servidor
    llamar("leer_sentencia", error=True, numero=99999, anno=1900)
    llamar("leer_sentencia", error=True, numero=53, anno=1985, seccion="fundamentos", numero_seccion=999)
    llamar("leer_sentencia", error=True, numero="cincuenta", anno=1985)
    llamar("buscar_sentencias", error=True, texto="x" * 400)
    r, _ = enviar("tools/call", {"name": "buscar_cendoj", "arguments": {}})
    assert r["error"]["code"] == -32602
    assert http(b"{" * 70000)[0] == 413
    assert http(b"no es json")[0] == 400
    # 8. Incidencias: la de la IA, la automática (referencia que no existe) y el formulario de la web
    assert "registrada" in llamar("informar_incidencia", tipo="no_encontrada", referencia="STC 999/2099",
                                  detalle="prueba de probar.py")
    def post_incidencia(datos, origen=None):
        pet = urllib.request.Request(URL.replace("/mcp", "/incidencia"), json.dumps(datos).encode(), method="POST",
                                     headers={"Content-Type": "application/json", **({"Origin": origen} if origen else {})})
        try:
            with urllib.request.urlopen(pet, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
    assert post_incidencia({"tipo": "queja", "detalle": "La página de prueba no carga bien."}, WEB) == 200
    assert post_incidencia({"tipo": "queja", "detalle": "corto"}, WEB) == 400
    assert post_incidencia({"tipo": "queja", "detalle": "Desde otra web que no es la nuestra."}, "https://malicioso.example") == 403
    assert post_incidencia({"tipo": "cendoj", "referencia": "STS 1/2099", "detalle": "prueba", "origen": "conector"}) == 200
    servidor.LIMITE_MINUTO = 3  # límite por IP (en el propio módulo, sin esperar un minuto)
    assert [servidor.permitido("1.2.3.4") for _ in range(4)] == [True, True, True, False]
finally:
    proceso.terminate()
    proceso.wait(timeout=30)
print("\nPRUEBA SUPERADA")
