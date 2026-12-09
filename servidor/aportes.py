"""Aportaciones del conector: cada sentencia del Tribunal Supremo que alguien lee con el conector se publica sola en la
web (modelo "biblioteca + aportaciones"; decisión del usuario: aportación AUTOMÁTICA, solo la sentencia pública,
nunca la consulta de quien la lee).

POST /aporte {roj, ecli, fecha, organo, reference, partes: [[sección, número, párrafo]…], sha256}
  1. Comprueba la forma: ROJ «STS N/AAAA», ECLI «ECLI:ES:TS:AAAA:N» del mismo número y año, fecha válida del mismo
     año, órgano del Tribunal Supremo, el ROJ y el ECLI dentro del texto (cabecera del CENDOJ), texto mínimo y huella
     SHA-256 = la del texto enviado. Si algo falla, se rechaza y no se guarda nada.
  2. Sin repetir (documento = ROJ): misma huella = confirmación (la 2.ª de otro origen → «verificada»); huella distinta
     → «en_revision» (deja de mostrarse hasta que el titular lo revise en la consola de Firebase).
  3. Clasifica (decisión del usuario, 10/12/2026: la IA SIEMPRE): sala (del órgano); la IA (Groq) elige SOLO de la
     lista cerrada de especialidades de la sala, con la clasificación por las leyes citadas como pista (misma lógica
     que FreeIuris4All/ramas/ramas.py clasificar, datos en ramas_ts.json). Si la IA falla o no hay clave, vale la de
     las leyes. Queda marcado cómo se clasificó.
  4. Guarda en Firestore: ts_sentencias/{STS-N-AAAA} (ficha, para listas) y ts_textos/{STS-N-AAAA} (texto). Nunca IP.

Variables de entorno (Railway → Variables):
  FIREBASE_SERVICE_ACCOUNT  JSON de la cuenta de servicio de Firebase (Configuración → Cuentas de servicio →
                            Generar nueva clave privada). Sin ella, /aporte responde «aún no está en funcionamiento».
  FREELLMAPI_KEY, FREELLMAPI_URL, FREELLMAPI_MODELO  la IA que clasifica (sin clave: solo por las leyes citadas).
Sin dependencias: la firma RS256 del acceso a Google se hace con la biblioteca estándar (ver firmar_rs256).
"""
import base64
import datetime
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

MAX_APORTE = 900_000          # bytes del cuerpo (un documento de Firestore admite 1 MiB)
MIN_TEXTO = 1500              # caracteres mínimos del texto
MAX_NUEVAS_DIA = 3000         # sentencias nuevas al día como mucho (cuota gratuita de Firestore: 20.000 escrituras)
VISIBLES = ("pendiente_confirmar", "verificada")
SECCIONES = {"ficha", "preambulo", "antecedentes", "fundamentos", "fallo", "voto"}
SIN = "sin-especialidad"
CLASIFICACION = {"leyes": "automática por las leyes citadas", "ia": "clasificación automática (IA)",
                 "ia_leyes": "clasificación automática (IA, coincide con las leyes citadas)",
                 "ninguna": "sin clasificar"}

_cuenta = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "").strip()
CUENTA = json.loads(_cuenta) if _cuenta else None
IA_CLAVE = os.environ.get("FREELLMAPI_KEY", "").strip()
IA_URL = (os.environ.get("FREELLMAPI_URL") or "https://api.groq.com/openai/v1").rstrip("/")
IA_MODELO = os.environ.get("FREELLMAPI_MODELO", "openai/gpt-oss-120b")
INACTIVO = "Las aportaciones aún no están en funcionamiento."


class Rechazo(ValueError):
    pass


class Conflicto(Exception):
    """Otro envío cambió el mismo documento a la vez: se vuelve a intentar."""


# ------------------------------------------------------------------------------------------- comprobaciones
def _fecha(f, anno):
    f = str(f or "").strip()
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", f) or re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", f)
    if not m:
        raise Rechazo("fecha no válida")
    a, me, di = (m[3], m[2], m[1]) if "/" in f else (m[1], m[2], m[3])
    try:
        iso = datetime.date(int(a), int(me), int(di))
    except ValueError:
        raise Rechazo("fecha no válida") from None
    if iso.year != anno or iso > datetime.date.today():
        raise Rechazo("la fecha no cuadra con el ROJ")
    return iso.isoformat()


def comprobar(d):
    """Devuelve la aportación limpia o lanza Rechazo (no se guarda nada)."""
    if not isinstance(d, dict):
        raise Rechazo("envío no válido")
    roj = " ".join(str(d.get("roj") or "").split()).upper()
    ecli = str(d.get("ecli") or "").strip().upper()
    r = re.fullmatch(r"STS (\d{1,6})/(\d{4})", roj)
    e = re.fullmatch(r"ECLI:ES:TS:(\d{4}):(\d{1,6})", ecli)
    if not r or not e or int(r[1]) != int(e[2]) or r[2] != e[1] or not 1979 <= int(r[2]) <= time.gmtime().tm_year:
        raise Rechazo("ROJ y ECLI no cuadran (se admiten sentencias del Tribunal Supremo: «STS N/AAAA»)")
    fecha = _fecha(d.get("fecha"), int(r[2]))
    organo = " ".join(str(d.get("organo") or "").split())[:200]
    if "tribunal supremo" not in organo.lower():
        raise Rechazo("el órgano no es el Tribunal Supremo")
    reference = str(d.get("reference") or "")
    if not re.fullmatch(r"\d{0,20}", reference):
        raise Rechazo("reference no válida")
    partes = d.get("partes")
    if not isinstance(partes, list) or not partes or len(partes) > 20_000:
        raise Rechazo("faltan las partes del texto")
    limpias = []
    for p in partes:
        if not (isinstance(p, list) and len(p) == 3 and p[0] in SECCIONES and isinstance(p[2], str)
                and (p[1] is None or (isinstance(p[1], int) and not isinstance(p[1], bool) and 0 < p[1] < 1000))):
            raise Rechazo("partes con formato no válido")
        limpias.append(p)
    texto = "\n".join(p[2] for p in limpias)
    if len(texto) < MIN_TEXTO:
        raise Rechazo("texto demasiado corto")
    sha = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    if str(d.get("sha256") or "").lower() != sha:
        raise Rechazo("la huella SHA-256 no corresponde al texto")
    plano = " ".join(texto.split())
    if f"Roj: {roj}" not in plano or ecli not in plano.upper():
        raise Rechazo("el texto no tiene la cabecera del CENDOJ con ese ROJ y ECLI")
    return {"id": roj.replace(" ", "-").replace("/", "-"), "roj": roj, "ecli": ecli, "fecha": fecha, "organo": organo,
            "reference": reference, "partes": limpias, "sha256": sha}


# ------------------------------------------------------------------------------------------- clasificación
_datos = {}


def datos():
    if not _datos:
        j = json.loads((Path(__file__).with_name("ramas_ts.json")).read_text(encoding="utf-8"))
        j["patrones"] = [(re.compile(p), i) for p, i in j["patrones"]]
        j["numerada"], j["articulo"] = re.compile(j["numerada"]), re.compile(j["articulo"])
        j["secciones"] = {i: [tuple(s) for s in v] for i, v in j["secciones"].items()}
        _datos.update(j)
    return _datos


def sala_de(organo):
    """= FreeIuris4All/web/ts_web.py sala_de."""
    return next((s for s in datos()["salas"] if re.search(s["patron"], organo, re.I)), None)


def citas(texto):
    """[(id_boe, artículo)] de las leyes que menciona el texto. = ramas.citas (sin la cita literal)."""
    d = datos()
    hallados = [(m.start(), m.end(), i) for pat, i in d["patrones"] for m in pat.finditer(texto)]
    for m in d["numerada"].finditer(texto):
        rango = " ".join(m[1].lower().replace("á", "a").replace("-", " ").replace(".", "").split())
        i = d["numeradas"].get(f"{d['rangos'][rango]}|{m[2]}|{m[3]}")
        if i:
            hallados.append((m.start(), m.end(), i))
    hallados.sort()
    salida, fin_previo, previo = [], 0, None
    for a, b, i in hallados:
        if a < fin_previo:
            continue
        if previo == i and a - fin_previo < 80 and not re.search(r"(?i)\bart|[.;:]\s", texto[fin_previo:a]):
            fin_previo = b
            continue
        articulo = None
        arts = list(d["articulo"].finditer(texto, max(fin_previo, a - 80), a))
        if arts and not re.search(r"[;:»”\"]", texto[arts[-1].end():a]):
            articulo = arts[-1][1].replace(".", "")
        salida.append((i, articulo))
        fin_previo, previo = b, i
    return salida


def por_leyes(partes):
    """= ramas.clasificar: {codigo, seccion, materia, ley, articulo} por las citas de los fundamentos (o de todo salvo
    la ficha si ahí no hay ley sustantiva), o None si no cita leyes de los códigos que conoce ramas.py."""
    d = datos()

    def contar(parrafos):
        utiles = [(i, a) for i, a in citas("\n".join(parrafos)) if i in d["casa"] and i not in d["no_clasifican"]]
        por_rama = Counter(d["casa"][i] for i, _ in utiles)
        return utiles, por_rama, Counter({r: n for r, n in por_rama.items() if r not in d["transversales"]})

    utiles, por_rama, sustantivas = contar([p for s, _, p in partes if s == "fundamentos"])
    if not sustantivas:
        otro = contar([p for s, _, p in partes if s != "ficha"])
        if otro[2] or not por_rama:
            utiles, por_rama, sustantivas = otro
    elegir = sustantivas or por_rama
    if not elegir:
        return None
    rama = max(elegir, key=lambda r: (elegir[r], -d["ramas"].index(r)))
    en_rama = [(i, a) for i, a in utiles if d["casa"][i] == rama]
    por_materia = Counter(s for i, _ in en_rama for s in d["secciones"][i])
    codigo, seccion = max(por_materia, key=lambda m: (por_materia[m], -d["posicion"][f"{m[0]}|{m[1] or ''}"]))
    ley = Counter(i for i, _ in en_rama if (codigo, seccion) in d["secciones"][i]).most_common(1)[0][0]
    arts = Counter(a for i, a in en_rama if i == ley and a)
    s = " ".join((seccion or "").split()).upper()
    return {"codigo": codigo, "materia": d["codigos"].get(codigo, codigo) + (f" › {s}" if s else ""), "ley": ley,
            "articulo": arts.most_common(1)[0][0] if arts else None}


def por_ia(partes, sala, pista=None):
    """La IA elige UNA especialidad de la lista cerrada de la sala (número), o None. Solo recibe texto público.
    pista = (número en la lista, ley, artículo) de la clasificación por leyes, o None."""
    if not IA_CLAVE:
        return None
    lista = sala["especialidades"]
    fund = "\n".join(p for s, _, p in partes if s == "fundamentos") or "\n".join(p for s, _, p in partes if s != "ficha")
    opciones = "\n".join(f"{n}. {nombre}" for n, (_, nombre, _) in enumerate(lista, 1))
    pregunta = (f"Sentencia del Tribunal Supremo, {sala['nombre']}. Elige la especialidad que mejor la describe de "
                f"esta lista cerrada y responde SOLO con su número (0 si ninguna encaja):\n{opciones}\n\n"
                # sin esto la IA elegía «Recursos extraordinarios» casi siempre: toda sentencia del TS resuelve un recurso
                "Clasifica por el ASUNTO DE FONDO que se discute (contrato, responsabilidad, familia, sociedades…), no "
                "por la vía procesal: casi todas las sentencias del Supremo resuelven un recurso de casación o por "
                "infracción procesal, y eso no las hace procesales. Elige una especialidad procesal o de recursos solo "
                "si lo que se discute en el fondo es una cuestión procesal.\n\n"
                + (f"Pista (no obligatoria): por las leyes que más cita ({pista[1]}"
                   + (f", art. {pista[2]}" if pista[2] else "") + f"), un programa propone la {pista[0]}. "
                   "Úsala solo si el asunto de los fundamentos lo confirma.\n\n" if pista else "")
                + f"Fundamentos de la sentencia (extracto):\n{fund[:6000]}")
    cuerpo = {"model": IA_MODELO, "temperature": 0, "max_tokens": 2000, "reasoning_effort": "low",  # gpt-oss razona antes: con 400 a veces no llegaba a dar el número
              "messages": [{"role": "user", "content": pregunta}]}
    pet = urllib.request.Request(IA_URL + "/chat/completions", json.dumps(cuerpo).encode(), {
        "Content-Type": "application/json", "Authorization": f"Bearer {IA_CLAVE}",
        "User-Agent": "FreeIuris4All-aportes/1.0"})  # el UA de urllib lo bloquea Groq (403)
    try:
        with urllib.request.urlopen(pet, timeout=40) as r:
            texto = json.loads(r.read())["choices"][0]["message"]["content"] or ""
    except Exception as e:  # noqa: BLE001  sin IA, la sentencia se publica igual «sin clasificar»
        print(f"APORTE: la IA no clasificó ({type(e).__name__} {getattr(e, 'code', '')})", file=sys.stderr, flush=True)
        return None
    m = re.search(r"\d+", texto)
    if not m:
        print(f"APORTE: la IA no dio número ({texto[:80]!r})", file=sys.stderr, flush=True)
    n = int(m[0]) if m else 0
    return lista[n - 1] if 0 < n <= len(lista) else None


def clasificar(partes, organo, ia=por_ia):
    sala = sala_de(organo)
    salida = {"sala": sala["id"] if sala else None, "especialidad": SIN, "especialidad_nombre": None, "rama": None,
              "materia": None, "ley": None, "articulo": None, "clasificacion": CLASIFICACION["ninguna"]}
    if not sala:
        return salida
    nombres = {c: (n, g) for c, n, g in sala["especialidades"]}
    try:
        leyes = por_leyes(partes)
    except Exception as e:  # noqa: BLE001  un fallo del clasificador no debe perder la aportación
        print(f"APORTE: fallo al clasificar por leyes ({type(e).__name__}: {e})", file=sys.stderr, flush=True)
        leyes = None
    if leyes:
        salida.update(materia=leyes["materia"], ley=leyes["ley"], articulo=leyes["articulo"])
    por_ley = leyes["codigo"] if leyes and leyes["codigo"] in nombres else None
    codigos = [c for c, _, _ in sala["especialidades"]]
    pista = (codigos.index(por_ley) + 1, leyes["ley"], leyes["articulo"]) if por_ley else None
    if (elegida := ia(partes, sala, pista)):
        salida.update(especialidad=elegida[0], especialidad_nombre=elegida[1], rama=elegida[2],
                      clasificacion=CLASIFICACION["ia_leyes" if elegida[0] == por_ley else "ia"])
    elif por_ley:  # respaldo: la IA falló, no hay clave o no eligió ninguna
        salida.update(especialidad=por_ley, especialidad_nombre=nombres[por_ley][0], rama=nombres[por_ley][1],
                      clasificacion=CLASIFICACION["leyes"])
    return salida


# ------------------------------------------------------------------------------------------- Firestore (REST)
def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=")


def _der(b, i):
    """(etiqueta, contenido, siguiente posición) de un elemento DER."""
    etiqueta, largo, i = b[i], b[i + 1], i + 2
    if largo & 0x80:
        n = largo & 0x7F
        largo, i = int.from_bytes(b[i:i + n], "big"), i + n
    return etiqueta, b[i:i + largo], i + largo


def _clave_rsa(pem):
    """(n, e, d) de una clave privada PKCS#8 (la que da Google: «-----BEGIN PRIVATE KEY-----»)."""
    der = base64.b64decode("".join(l for l in pem.strip().splitlines() if "-----" not in l))
    _, pk, _ = _der(der, 0)                      # PrivateKeyInfo
    _, _, i = _der(pk, 0)                        # versión
    _, _, i = _der(pk, i)                        # algoritmo
    _, rsa, _ = _der(pk, i)                      # OCTET STRING con RSAPrivateKey
    _, sec, _ = _der(rsa, 0)
    enteros, i = [], 0
    while i < len(sec) and len(enteros) < 4:
        _, v, i = _der(sec, i)
        enteros.append(int.from_bytes(v, "big"))
    return enteros[1], enteros[2], enteros[3]


def firmar_rs256(datos, pem):
    """Firma RSASSA-PKCS1-v1_5 con SHA-256 (RFC 8017) solo con la biblioteca estándar."""
    n, e, d = _clave_rsa(pem)
    k = (n.bit_length() + 7) // 8
    t = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(datos).digest()
    m = int.from_bytes(b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t, "big")
    s = pow(m, d, n)
    assert pow(s, e, n) == m  # comprobación: la firma se verifica con la clave pública
    return s.to_bytes(k, "big")


def _valor(v):
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, list):
        return {"arrayValue": {"values": [_valor(x) for x in v]}}
    return {"stringValue": str(v)}


def _python(v):
    if "integerValue" in v:
        return int(v["integerValue"])
    if "arrayValue" in v:
        return [_python(x) for x in v["arrayValue"].get("values", [])]
    return next(iter(v.values()))


class Firestore:
    """Lo mínimo de la API REST: leer un documento y escribir varios a la vez (commit atómico con condiciones)."""

    def __init__(self, cuenta):
        self.cuenta, self.token, self.caduca = cuenta, None, 0
        self.raiz = f"projects/{cuenta['project_id']}/databases/(default)/documents"
        self.cerrojo = threading.Lock()

    def _token(self):
        with self.cerrojo:
            if time.time() < self.caduca - 300:
                return self.token
            ahora = int(time.time())
            cab = {"alg": "RS256", "typ": "JWT", "kid": self.cuenta.get("private_key_id", "")}
            dat = {"iss": self.cuenta["client_email"], "scope": "https://www.googleapis.com/auth/datastore",
                   "aud": self.cuenta.get("token_uri", "https://oauth2.googleapis.com/token"), "iat": ahora,
                   "exp": ahora + 3600}
            firma = _b64(json.dumps(cab).encode()) + b"." + _b64(json.dumps(dat).encode())
            jwt = firma + b"." + _b64(firmar_rs256(firma, self.cuenta["private_key"]))
            cuerpo = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                             "assertion": jwt.decode()}).encode()
            with urllib.request.urlopen(urllib.request.Request(dat["aud"], cuerpo), timeout=30) as r:
                j = json.loads(r.read())
            self.token, self.caduca = j["access_token"], ahora + int(j.get("expires_in", 3600))
            return self.token

    def _pedir(self, metodo, ruta, cuerpo=None):
        pet = urllib.request.Request(f"https://firestore.googleapis.com/v1/{ruta}", method=metodo,
                                     data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                     headers={"Authorization": f"Bearer {self._token()}",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(pet, timeout=30) as r:
            return json.loads(r.read())

    def leer(self, coleccion, id_):
        """(campos, updateTime) o None."""
        try:
            j = self._pedir("GET", f"{self.raiz}/{coleccion}/{id_}")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise
        return {k: _python(v) for k, v in j.get("fields", {}).items()}, j["updateTime"]

    def escribir(self, escrituras):
        """escrituras = [(coleccion, id, campos, condición)]; condición: None (crear), o updateTime (actualizar
        solo esos campos si nadie lo ha cambiado). Todo o nada; si una condición falla, Conflicto."""
        lista = []
        for col, id_, campos, cuando in escrituras:
            w = {"update": {"name": f"{self.raiz}/{col}/{id_}", "fields": {k: _valor(v) for k, v in campos.items()}}}
            if cuando is None:
                w["currentDocument"] = {"exists": False}
            else:
                w["currentDocument"] = {"updateTime": cuando}
                w["updateMask"] = {"fieldPaths": list(campos)}
            lista.append(w)
        try:
            self._pedir("POST", f"{self.raiz.rsplit('/documents', 1)[0]}/documents:commit", {"writes": lista})
        except urllib.error.HTTPError as e:
            if e.code in (400, 409) and re.search(rb"FAILED_PRECONDITION|ALREADY_EXISTS", e.read()):
                raise Conflicto from None
            raise


ALMACEN = Firestore(CUENTA) if CUENTA else None

# ------------------------------------------------------------------------------------------- recepción
# shortcut: la «confirmación independiente» se distingue solo por IP y en memoria (no se guardan IP en Firestore); si el
# servidor se reinicia, una misma IP podría confirmar dos veces. Mejorar si aparecen aportaciones falsas.
_vistos = set()
_nuevas = {}
_cerrojo = threading.Lock()


def _ahora():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def aportar(cuerpo, ip, almacen=None, ia=por_ia):
    """Devuelve (código HTTP, respuesta). cuerpo = bytes del POST."""
    almacen = almacen or ALMACEN
    if not almacen:
        return 503, {"ok": False, "error": INACTIVO}
    try:
        a = comprobar(json.loads(cuerpo))
    except ValueError as e:  # incluye Rechazo y JSON no válido
        return 400, {"ok": False, "error": f"Aportación rechazada: {e}" if isinstance(e, Rechazo) else "JSON no válido"}
    clave = (a["id"], ip)
    with _cerrojo:  # un envío cada vez: la cuota de Firestore es pequeña y así no se pisan
        for _ in range(3):
            try:
                return _guardar(a, clave, almacen, ia)
            except Conflicto:
                continue
    return 409, {"ok": False, "error": "Otro envío de la misma sentencia a la vez; inténtalo de nuevo."}


def _guardar(a, clave, almacen, ia):
    previo = almacen.leer("ts_sentencias", a["id"])
    ahora = _ahora()
    if previo is None:
        dia = ahora[:10]
        if _nuevas.get(dia, 0) >= MAX_NUEVAS_DIA:
            return 429, {"ok": False, "error": "Tope diario de aportaciones nuevas alcanzado."}
        ficha = {"roj": a["roj"], "ecli": a["ecli"], "fecha": a["fecha"], "organo": a["organo"],
                 "reference": a["reference"], "sha256": a["sha256"], **clasificar(a["partes"], a["organo"], ia),
                 "estado": "pendiente_confirmar", "confirmaciones": 1, "huellas_discrepantes": [],
                 "creada": ahora, "actualizada": ahora}
        texto = {"roj": a["roj"], "sha256": a["sha256"], "partes": json.dumps(a["partes"], ensure_ascii=False)}
        almacen.escribir([("ts_textos", a["id"], texto, None), ("ts_sentencias", a["id"], ficha, None)])
        if dia not in _nuevas:
            _nuevas.clear()
        _nuevas[dia] = _nuevas.get(dia, 0) + 1
        _vistos.add(clave)
        print(f"APORTE nueva {a['roj']} · {ficha['sala']} · {ficha['especialidad']} · {ficha['clasificacion']}",
              file=sys.stderr, flush=True)
        return 200, {"ok": True, "estado": "pendiente_confirmar", "nueva": True}
    campos, cuando = previo
    if campos.get("sha256") == a["sha256"]:
        if clave in _vistos:
            return 200, {"ok": True, "estado": campos["estado"], "nueva": False}
        n = campos.get("confirmaciones", 1) + 1
        estado = "verificada" if campos["estado"] == "pendiente_confirmar" and n >= 2 else campos["estado"]
        almacen.escribir([("ts_sentencias", a["id"], {"confirmaciones": n, "estado": estado, "actualizada": ahora},
                           cuando)])
        _vistos.add(clave)
        return 200, {"ok": True, "estado": estado, "nueva": False}
    otras = campos.get("huellas_discrepantes") or []
    if a["sha256"] not in otras:
        almacen.escribir([("ts_sentencias", a["id"], {"huellas_discrepantes": (otras + [a["sha256"]])[-20:],
                                                       "estado": "en_revision", "actualizada": ahora}, cuando)])
        print(f"APORTE discrepante {a['roj']}: pasa a en_revision", file=sys.stderr, flush=True)
    return 200, {"ok": True, "estado": "en_revision", "nueva": False}
