"""Asistente de FreeIuris4All: intermediario entre el chat de la web y FreeLLMAPI.

La web NUNCA ve la clave: el navegador habla con este servidor, y este con FreeLLMAPI (clave en la variable de entorno
FREELLMAPI_KEY) y con el servidor MCP público (de donde salen los textos literales y sus enlaces).
Todo lo configurable está en ajustes.ini e instrucciones.md (ver CONFIGURAR.md). Solo biblioteca estándar de Python.

  GET  /config  -> {"activo", "bienvenida", "preguntas", "mensajes_recordados", "longitud_mensaje", ...}
  POST /chat    <- {"mensajes": [{"rol": "usuario"|"asistente", "texto": "..."}]}
                -> {"respuesta": "..."}  o  {"error": "..."}

Variables de entorno: FREELLMAPI_KEY (secreta), FREELLMAPI_URL y MCP_URL (si están, mandan sobre ajustes.ini), HOST, PORT, ASISTENTE_AJUSTES (otro ajustes.ini, para pruebas),
FREEIURIS_WEB (dirección de la web que se cita).
TODO (fase posterior, no construir sin el visto bueno del titular): calendario, correo al titular cuando un visitante pida
más información. El sitio para engancharlo es responder(), después de obtener la respuesta final.
"""
import configparser
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MAX_CUERPO = 64 * 1024
CLAVE = os.environ.get("FREELLMAPI_KEY", "").strip()
WEB = os.environ.get("FREEIURIS_WEB", "https://freeiurisesp-3fec0.web.app").rstrip("/")

FUENTES = {  # función de ajustes.ini -> herramientas del servidor MCP público (README del MCP)
    "tc_sentencias": ["buscar_sentencias", "leer_sentencia", "sentencias_por_articulo", "materias",
                      "sentencias_por_materia"],
    "tc_autos": [],  # mismas herramientas con tipo=ATC; si está en "no" se fuerza tipo=STC
    "tjue": ["buscar_tjue", "leer_tjue"],
    "leyes_boe": ["buscar_ley", "estado_ley", "leer_articulo"],
    "cendoj": [],  # aún no está en el servidor público
    "orientar": [],  # sin herramientas: solo cambia sus instrucciones
}


def cargar_ajustes():
    ini = configparser.ConfigParser(interpolation=None)
    ini.BOOLEAN_STATES = {"si": True, "sí": True, "no": False}
    ini.read(os.environ.get("ASISTENTE_AJUSTES") or AQUI / "ajustes.ini", encoding="utf-8")
    c, k, l, m, mo = ini["CEREBRO"], ini["CONOCIMIENTO"], ini["LÍMITES"], ini["MEMORIA"], ini["MOTOR"]
    a = {
        # CEREBRO
        "nombre": c.get("nombre"), "bienvenida": c.get("bienvenida"), "aviso_final": c.get("aviso_final"),
        "preguntas": [p.strip() for p in c.get("preguntas_sugeridas", "").split("|") if p.strip()],
        # CONOCIMIENTO
        "fuentes": {f: k.getboolean(f, False) for f in FUENTES},
        "resultados": k.getint("resultados_por_busqueda"), "consultas": k.getint("consultas_por_pregunta"),
        "texto_por_consulta": k.getint("texto_por_consulta"),
        "mcp_url": os.environ.get("MCP_URL") or k.get("mcp_url"),  # la variable del alojamiento manda
        # LÍMITES
        "por_minuto": l.getint("mensajes_por_minuto"), "por_dia": l.getint("mensajes_por_dia"),
        "por_dia_total": l.getint("mensajes_por_dia_total"), "longitud_mensaje": l.getint("longitud_mensaje"),
        "longitud_conversacion": l.getint("longitud_conversacion"), "temas": l.get("temas_permitidos"),
        "origenes": {o.strip().rstrip("/") for o in l.get("origenes_permitidos").split(",") if o.strip()},
        "proxy": l.getboolean("detras_de_proxy"),
        # MEMORIA (vive en el navegador de cada visitante; el servidor solo usa los últimos N mensajes que recibe)
        "memoria": m.getboolean("activa"), "guardados": m.getint("mensajes_guardados"),
        "recordados": m.getint("mensajes_recordados"), "caducidad": m.getint("dias_caducidad"),
        # MOTOR
        "proveedor_url": (os.environ.get("FREELLMAPI_URL") or mo.get("proveedor_url")).rstrip("/"), "modelo": mo.get("modelo"),
        "modelo_reserva": mo.get("modelo_reserva", ""), "temperatura": mo.getfloat("temperatura"),
        "longitud_respuesta": mo.getint("longitud_respuesta"), "espera_maxima": mo.getint("espera_maxima"),
    }
    a["fuentes"]["tc_autos"] = a["fuentes"]["tc_autos"] and a["fuentes"]["tc_sentencias"]
    texto = (AQUI / c.get("instrucciones", "instrucciones.md")).read_text(encoding="utf-8")
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S).strip()  # las notas del titular no se envían
    funciones = [k.get(f + "_instrucciones") for f, activa in a["fuentes"].items() if activa and k.get(f + "_instrucciones")]
    if not a["fuentes"]["cendoj"] and k.get("cendoj_instrucciones"):
        funciones.append(k.get("cendoj_instrucciones"))  # su instrucción dice precisamente que no está disponible
    if not a["fuentes"]["orientar"]:
        funciones.append("No orientes ni expliques: limítate a buscar y citar el texto literal con su enlace.")
    texto += "\n\nFunciones:\n" + "\n".join(f"- {f}" for f in funciones)
    ayuda = AQUI / k.get("conocimiento", "conocimiento.md")
    if ayuda.exists():  # mapa de la web y preguntas frecuentes (lo escribe el titular)
        texto += "\n\nConocimiento de la web:\n" + re.sub(r"<!--.*?-->", "", ayuda.read_text(encoding="utf-8"), flags=re.S).strip()
    a["instrucciones"] = texto.replace("{NOMBRE}", a["nombre"]).replace("{TEMAS}", a["temas"]).replace("{WEB}", WEB)
    return a


A = cargar_ajustes()


def sin_clave(texto):
    """Ninguna respuesta ni registro puede contener la clave, aunque un error del proveedor la repitiera."""
    texto = str(texto)
    return texto.replace(CLAVE, "***") if CLAVE else texto


def registrar(*cosas):  # sin IP ni contenido de los mensajes
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *(sin_clave(c) for c in cosas), file=sys.stderr, flush=True)


# ------------------------------------------------------------------ límites por visitante
_cerrojo = threading.Lock()
_cubos = {}                      # ip -> (fichas, instante)
_dia = {"fecha": "", "ip": defaultdict(int), "total": 0}


def permitido(ip):
    """None si puede, o el motivo del rechazo."""
    ahora, hoy = time.monotonic(), time.strftime("%Y-%m-%d")
    with _cerrojo:
        if _dia["fecha"] != hoy:
            _dia.update(fecha=hoy, ip=defaultdict(int), total=0)
        if len(_cubos) > 50_000:
            _cubos.clear()
        fichas, antes = _cubos.get(ip, (A["por_minuto"], ahora))
        fichas = min(A["por_minuto"], fichas + (ahora - antes) * A["por_minuto"] / 60)
        if fichas < 1:
            _cubos[ip] = (fichas, ahora)
            return f"Demasiados mensajes seguidos (máximo {A['por_minuto']} por minuto). Espera un momento."
        if _dia["ip"][ip] >= A["por_dia"]:
            return f"Has llegado al máximo de {A['por_dia']} mensajes por día. Vuelve mañana."
        if A["por_dia_total"] and _dia["total"] >= A["por_dia_total"]:
            return "El asistente ha llegado a su límite diario. Vuelve mañana."
        _cubos[ip] = (fichas - 1, ahora)
        _dia["ip"][ip] += 1
        _dia["total"] += 1
    return None


# ------------------------------------------------------------------ biblioteca (servidor MCP público)
_mcp = {"sesion": None, "herramientas": None}
CON_LIMITE = {"buscar_sentencias", "sentencias_por_articulo", "sentencias_por_materia", "buscar_tjue", "buscar_ley"}


def mcp(metodo, params=None):
    cab = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if _mcp["sesion"]:
        cab["Mcp-Session-Id"] = _mcp["sesion"]
    cuerpo = json.dumps({"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params or {}}).encode()
    with urllib.request.urlopen(urllib.request.Request(A["mcp_url"], cuerpo, cab), timeout=60) as r:
        if metodo == "initialize":
            _mcp["sesion"] = r.headers.get("Mcp-Session-Id")
        datos = json.loads(r.read())
    if "error" in datos:
        raise RuntimeError(datos["error"].get("message"))
    return datos["result"]


def herramientas():
    """Herramientas del MCP permitidas en ajustes.ini, en el formato de "tools" de OpenAI."""
    if _mcp["herramientas"] is None:
        mcp("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                           "clientInfo": {"name": "freeiuris4all-asistente", "version": "1.0"}})
        validas = {h for f, activa in A["fuentes"].items() if activa for h in FUENTES[f]}
        lista = []
        for t in mcp("tools/list")["tools"]:
            if t["name"] in validas:
                esquema = json.loads(json.dumps(t["inputSchema"]))
                if not A["fuentes"]["tc_autos"] and "tipo" in esquema["properties"]:
                    esquema["properties"]["tipo"]["enum"] = ["STC"]
                lista.append({"type": "function", "function": {
                    "name": t["name"], "description": t["description"], "parameters": esquema}})
        _mcp["herramientas"] = lista
    return _mcp["herramientas"]


def consultar(nombre, argumentos):
    """Llama a una herramienta de la biblioteca y devuelve su texto (literal, con URL), recortado si es enorme."""
    if nombre not in {h["function"]["name"] for h in herramientas()}:
        return f"Error: herramienta no disponible: {nombre}"
    if not isinstance(argumentos, dict):
        return "Error: argumentos no válidos."
    if nombre in CON_LIMITE:
        try:
            argumentos["limite"] = min(int(argumentos.get("limite") or A["resultados"]), A["resultados"])
        except (TypeError, ValueError):
            argumentos["limite"] = A["resultados"]
    if not A["fuentes"]["tc_autos"] and "tipo" in argumentos:
        argumentos["tipo"] = "STC"
    try:
        res = mcp("tools/call", {"name": nombre, "arguments": argumentos})
    except Exception as e:  # noqa: BLE001
        registrar("biblioteca: error en", nombre, type(e).__name__)
        return "Error: la biblioteca no responde ahora mismo."
    texto = "\n".join(c.get("text", "") for c in res.get("content", []))
    if len(texto) > A["texto_por_consulta"]:
        # shortcut: se corta el texto; la IA debe pedir una sección concreta para citarlo entero
        texto = (texto[:A["texto_por_consulta"]] + "\n[TEXTO CORTADO AQUÍ por su longitud: no lo cites más allá de "
                 "este punto; pide una sección concreta (seccion/numero_seccion, punto) para leer el resto.]")
    return texto


# ------------------------------------------------------------------ FreeLLMAPI (compatible con OpenAI)
class ErrorProveedor(Exception):
    pass


def llamar_ia(mensajes, usar_herramientas):
    ultimo = None
    for modelo in [A["modelo"], A["modelo_reserva"]]:
        if not modelo:
            continue
        cuerpo = {"model": modelo, "messages": mensajes, "temperature": A["temperatura"],
                  "max_tokens": A["longitud_respuesta"]}
        if usar_herramientas:
            cuerpo["tools"] = herramientas()
        pet = urllib.request.Request(A["proveedor_url"] + "/chat/completions", json.dumps(cuerpo).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {CLAVE}",
                                      "User-Agent": "FreeIuris4All-asistente/1.0"})  # el UA de urllib lo bloquean algunos cortafuegos (403)
        try:
            with urllib.request.urlopen(pet, timeout=A["espera_maxima"]) as r:
                return json.loads(r.read())["choices"][0]["message"]
        except urllib.error.HTTPError as e:
            ultimo = e.code
            motivo = e.read()[:200].decode("utf-8", "replace").replace(CLAVE, "***") if CLAVE else ""
            registrar("proveedor: HTTP", e.code, "con el modelo", modelo, "·", motivo.replace("\n", " "))
            if e.code == 400 and usar_herramientas:
                raise ErrorProveedor("sin_herramientas")
        except Exception as e:  # noqa: BLE001  (red, tiempo agotado, respuesta rara)
            ultimo = type(e).__name__
            registrar("proveedor:", type(e).__name__, "con el modelo", modelo)
    raise ErrorProveedor(ultimo)


def contexto_previo(pregunta):
    """Plan B si el modelo no admite herramientas: buscar primero y dárselo como contexto."""
    trozos = []
    for nombre in ("buscar_ley", "buscar_sentencias", "buscar_tjue"):
        if nombre in {h["function"]["name"] for h in herramientas()}:
            trozos.append(f"### {nombre}\n" + consultar(nombre, {"texto": pregunta[:300]}))
    return ("Resultados de la biblioteca para la pregunta (cita solo de aquí, literal y con su URL):\n\n"
            + "\n\n".join(trozos))


def responder(historial):
    mensajes = [{"role": "system", "content": A["instrucciones"]}] + historial
    usar = True
    for _ in range(A["consultas"] + 1):
        try:
            m = llamar_ia(mensajes, usar and bool(herramientas()))
        except ErrorProveedor as e:
            if str(e) != "sin_herramientas":
                raise
            usar = False
            mensajes.insert(1, {"role": "system", "content": contexto_previo(historial[-1]["content"])})
            continue
        llamadas = m.get("tool_calls") or []
        if not llamadas:
            texto = (m.get("content") or "").strip() or "No he podido generar una respuesta."
            break
        mensajes.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": llamadas})
        for t in llamadas:
            try:
                args = json.loads(t["function"].get("arguments") or "{}")
            except ValueError:
                args = None
            mensajes.append({"role": "tool", "tool_call_id": t["id"], "content": consultar(t["function"]["name"], args)})
    else:
        texto = "He hecho demasiadas consultas sin llegar a una respuesta. Prueba a concretar la pregunta."
    # TODO (fase posterior): aquí se engancharía el aviso por correo al titular / agenda, si se aprueba.
    if A.get("aviso_final") and "asesoramiento jurídico" not in texto.lower():  # vacío = sin aviso (06/12/2026)
        texto += "\n\n" + A["aviso_final"]
    return sin_clave(texto)


def validar(datos):
    """Devuelve el historial en formato OpenAI o lanza ValueError con un mensaje para el visitante."""
    mensajes = datos.get("mensajes") if isinstance(datos, dict) else None
    if not isinstance(mensajes, list) or not mensajes:
        raise ValueError("Falta el mensaje.")
    if len(mensajes) > A["longitud_conversacion"]:
        raise ValueError("La conversación es demasiado larga. Pulsa «Borrar mi memoria» para empezar otra.")
    historial = []
    for m in mensajes[-A["recordados"] - 1:]:  # lo que recuerda: los últimos N mensajes + la pregunta actual
        if not isinstance(m, dict) or m.get("rol") not in ("usuario", "asistente") or not isinstance(m.get("texto"), str):
            raise ValueError("Formato de mensaje no válido.")
        limite = A["longitud_mensaje"] if m["rol"] == "usuario" else 20_000
        if not m["texto"].strip() or len(m["texto"]) > limite:
            raise ValueError(f"Cada mensaje debe tener entre 1 y {A['longitud_mensaje']} caracteres.")
        # el navegador nunca puede colar mensajes de sistema ni de herramientas: solo usuario y asistente
        historial.append({"role": "user" if m["rol"] == "usuario" else "assistant", "content": m["texto"]})
    if historial[-1]["role"] != "user":
        raise ValueError("El último mensaje debe ser del visitante.")
    return historial


# ------------------------------------------------------------------ HTTP
class Manejador(BaseHTTPRequestHandler):
    server_version = "FreeIuris4All-Asistente/1.0"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, formato, *args):
        registrar(self.command, self.path.split("?")[0], args[1] if len(args) > 1 else "")

    def origen(self):
        o = (self.headers.get("Origin") or "").rstrip("/")
        return o if o in A["origenes"] else None

    def enviar(self, estado, datos=None, cabeceras=()):
        cuerpo = sin_clave(json.dumps(datos, ensure_ascii=False)).encode() if datos is not None else b""
        self.send_response(estado)
        if self.origen():
            self.send_header("Access-Control-Allow-Origin", self.origen())
            self.send_header("Vary", "Origin")
        for k, v in cabeceras:
            self.send_header(k, v)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if cuerpo:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def ip(self):
        reenviada = [x.strip() for x in (self.headers.get("X-Forwarded-For") or "").split(",") if x.strip()]
        # la última IP la añade el alojamiento; las anteriores las puede inventar el visitante
        return reenviada[-1] if A["proxy"] and reenviada else self.client_address[0]

    def do_OPTIONS(self):
        if not self.origen():
            return self.enviar(403)
        self.enviar(204, cabeceras=[("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
                                    ("Access-Control-Allow-Headers", "Content-Type"),
                                    ("Access-Control-Max-Age", "86400")])

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta == "/config":
            return self.enviar(200, {"activo": bool(CLAVE), "nombre": A["nombre"], "bienvenida": A["bienvenida"],
                                     "preguntas": A["preguntas"], "longitud_mensaje": A["longitud_mensaje"],
                                     "memoria": {"activa": A["memoria"], "guardados": A["guardados"],
                                                 "recordados": A["recordados"], "dias": A["caducidad"]}})
        if ruta in ("/", "/salud"):
            return self.enviar(200, {"servicio": "asistente de FreeIuris4All", "activo": bool(CLAVE)})
        self.enviar(404, {"error": "No encontrado."})

    def do_POST(self):
        if self.path.split("?")[0] != "/chat":
            return self.enviar(404, {"error": "No encontrado."})
        if not self.origen():  # solo la web de FreeIuris4All (y las de ajustes.ini)
            self.close_connection = True
            return self.enviar(403, {"error": "Origen no permitido."})
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            largo = -1
        if not 0 < largo <= MAX_CUERPO:
            self.close_connection = True
            return self.enviar(413 if largo > MAX_CUERPO else 400, {"error": "Mensaje vacío o demasiado grande."})
        try:
            historial = validar(json.loads(self.rfile.read(largo)))
        except ValueError as e:
            return self.enviar(400, {"error": str(e) if not isinstance(e, json.JSONDecodeError) else "JSON no válido."})
        if not CLAVE:
            return self.enviar(503, {"error": "El asistente estará disponible próximamente."})
        motivo = permitido(self.ip())
        if motivo:
            return self.enviar(429, {"error": motivo}, cabeceras=[("Retry-After", "30")])
        try:
            self.enviar(200, {"respuesta": responder(historial)})
        except Exception as e:  # noqa: BLE001  sin detalles internos al visitante
            registrar("error al responder:", type(e).__name__)
            self.enviar(502, {"error": "El asistente no puede responder ahora mismo. Inténtalo más tarde."})


def main():
    host, puerto = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8100"))
    if not CLAVE:
        registrar("AVISO: falta la variable FREELLMAPI_KEY; el chat dirá que estará disponible próximamente.")
    servidor = ThreadingHTTPServer((host, puerto), Manejador)
    servidor.daemon_threads = True
    registrar(f"Asistente en http://{host}:{puerto} · modelo {A['modelo']} · biblioteca {A['mcp_url']}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
