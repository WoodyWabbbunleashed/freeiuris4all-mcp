"""Prueba de las aportaciones (POST /aporte) SIN red: Firestore e IA simulados.

Uso:  python scripts/probar_aportes.py
Casos: nueva → pendiente_confirmar; misma IP otra vez → no cuenta; idéntica desde otra IP → verificada; huella distinta
→ en_revision; ROJ/ECLI incoherentes, huella falsa y otro tribunal → rechazadas; cuerpo enorme → 413; sin cuenta de
servicio → inactivo (503); clasificación por leyes y por IA (lista cerrada); firma RS256 comprobada con openssl (si está
instalado); y, si existe la base de datos del proyecto, que la clasificación coincide con ramas.clasificar.
Termina con "PRUEBA SUPERADA".
"""
import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "servidor"))
import aportes  # noqa: E402
import servidor  # noqa: E402


class FirestoreFalso:
    """Misma interfaz que aportes.Firestore, en memoria, con las mismas condiciones (crear / updateTime)."""

    def __init__(self):
        self.docs, self.reloj = {}, 0

    def leer(self, col, id_):
        d = self.docs.get((col, id_))
        return (copy.deepcopy(d[0]), d[1]) if d else None

    def escribir(self, escrituras):
        for col, id_, campos, cuando in escrituras:
            previo = self.docs.get((col, id_))
            if (cuando is None and previo) or (cuando is not None and (not previo or previo[1] != cuando)):
                raise aportes.Conflicto
        for col, id_, campos, cuando in escrituras:
            self.reloj += 1
            base = self.docs[(col, id_)][0] if cuando is not None else {}
            self.docs[(col, id_)] = ({**base, **copy.deepcopy(campos)}, f"t{self.reloj}")


def sentencia(numero=1234, anno=2025, sala="Civil", extra=""):
    roj, ecli = f"STS {numero}/{anno}", f"ECLI:ES:TS:{anno}:{numero}"
    partes = [["ficha", None, f"Roj: {roj} - {ecli}"], ["ficha", None, "Id Cendoj: 28079110012025100123"],
              ["ficha", None, f"Órgano: Tribunal Supremo. Sala de lo {sala}"], ["ficha", None, f"Fecha: 03/02/{anno}"],
              ["antecedentes", 1, "PRIMERO.- La demandante reclamó una indemnización por los daños sufridos. " * 10],
              ["fundamentos", 1, "PRIMERO.- Conforme al artículo 1902 del Código Civil, el que por acción u omisión "
                                 "causa daño a otro, interviniendo culpa o negligencia, está obligado a reparar el daño "
                                 "causado. Y el art. 1903 CC extiende esa responsabilidad. " * 6 + extra],
              ["fundamentos", 2, "SEGUNDO.- Costas, art. 398 LEC. " * 5],
              ["fallo", None, "FALLAMOS: Desestimar el recurso de casación. " * 3]]
    texto = "\n".join(p[2] for p in partes)
    return {"roj": roj, "ecli": ecli, "fecha": f"03/02/{anno}", "organo": f"Tribunal Supremo. Sala de lo {sala}",
            "reference": "11223344", "partes": partes, "sha256": hashlib.sha256(texto.encode()).hexdigest()}


def enviar(d, ip, almacen, ia=lambda p, s, pista: None):
    return aportes.aportar(json.dumps(d).encode(), ip, almacen, ia)


fs = FirestoreFalso()
aportes._vistos.clear()

# 1. Nueva → pendiente_confirmar; la IA no responde → respaldo por las leyes citadas (art. 1902 CC → Código Civil)
codigo, r = enviar(sentencia(), "1.1.1.1", fs)
assert (codigo, r["estado"], r["nueva"]) == (200, "pendiente_confirmar", True), r
ficha = fs.leer("ts_sentencias", "STS-1234-2025")[0]
assert ficha["sala"] == "sala-primera" and ficha["clasificacion"] == aportes.CLASIFICACION["leyes"], ficha
assert ficha["ley"] == "BOE-A-1889-4763" and ficha["articulo"] == "1902" and ficha["fecha"] == "2025-02-03", ficha
assert ficha["especialidad"] != aportes.SIN and ficha["especialidad_nombre"], ficha
assert "ip" not in json.dumps(ficha).lower().replace("tipo", "")  # sin IP
texto = fs.leer("ts_textos", "STS-1234-2025")[0]
assert json.loads(texto["partes"]) == sentencia()["partes"]
print("1 nueva:", ficha["roj"], "·", ficha["especialidad_nombre"], "·", ficha["materia"])

# 1b. La IA SIEMPRE clasifica y recibe la de las leyes como pista: si coincide → «ia_leyes»; si elige otra, manda la IA
pistas = []
sala1 = aportes.sala_de(sentencia()["organo"])
por_ley = next(e for e in sala1["especialidades"] if e[0] == ficha["especialidad"])
otra_esp = next(e for e in sala1["especialidades"] if e[0] != ficha["especialidad"])
c1 = aportes.clasificar(sentencia()["partes"], sentencia()["organo"], ia=lambda p, s, pista: pistas.append(pista) or por_ley)
c2 = aportes.clasificar(sentencia()["partes"], sentencia()["organo"], ia=lambda p, s, pista: otra_esp)
assert pistas and pistas[0][0] == sala1["especialidades"].index(por_ley) + 1 and pistas[0][1:] == ("BOE-A-1889-4763", "1902"), pistas
assert c1["clasificacion"] == aportes.CLASIFICACION["ia_leyes"] and c1["especialidad"] == por_ley[0], c1
assert c2["clasificacion"] == aportes.CLASIFICACION["ia"] and c2["especialidad"] == otra_esp[0], c2
assert c2["ley"] == "BOE-A-1889-4763"  # la ley citada se conserva aunque la IA elija otra especialidad
print("1b IA siempre: con pista de las leyes; coincide → ia_leyes; distinta → manda la IA")

# 2. La misma IP otra vez → no cuenta como confirmación
codigo, r = enviar(sentencia(), "1.1.1.1", fs)
assert r["estado"] == "pendiente_confirmar" and fs.leer("ts_sentencias", "STS-1234-2025")[0]["confirmaciones"] == 1

# 3. Idéntica desde otra IP → verificada
codigo, r = enviar(sentencia(), "2.2.2.2", fs)
assert r["estado"] == "verificada" and fs.leer("ts_sentencias", "STS-1234-2025")[0]["confirmaciones"] == 2, r
print("2-3 duplicada: misma IP no cuenta; otra IP → verificada")

# 4. Mismo ROJ con otro texto → en_revision (y se apunta la huella)
otra = sentencia(extra="Texto alterado.")
codigo, r = enviar(otra, "3.3.3.3", fs)
f = fs.leer("ts_sentencias", "STS-1234-2025")[0]
assert r["estado"] == "en_revision" and f["estado"] == "en_revision" and f["huellas_discrepantes"] == [otra["sha256"]]
assert json.loads(fs.leer("ts_textos", "STS-1234-2025")[0]["partes"]) == sentencia()["partes"]  # el texto no cambia
codigo, r = enviar(sentencia(), "4.4.4.4", fs)  # una confirmación del original no lo vuelve a mostrar
assert fs.leer("ts_sentencias", "STS-1234-2025")[0]["estado"] == "en_revision"
print("4 discrepante → en_revision")

# 5. Rechazos: nada se guarda
antes = len(fs.docs)
malas = {"ROJ/ECLI": {**sentencia(), "ecli": "ECLI:ES:TS:2025:9999"},
         "año": {**sentencia(), "ecli": "ECLI:ES:TS:2024:1234"},
         "huella": {**sentencia(), "sha256": "0" * 64},
         "fecha": {**sentencia(), "fecha": "31/02/2025"},
         "órgano": {**sentencia(), "organo": "Audiencia Provincial de Madrid"},
         "otro tribunal": {**sentencia(), "roj": "SAP 1234/2025"},
         "cabecera": {**sentencia(numero=77), "roj": "STS 78/2025", "ecli": "ECLI:ES:TS:2025:78"},
         "sección": {**sentencia(), "partes": [["inventada", None, "x" * 2000]]}}
for nombre, d in malas.items():
    codigo, r = enviar(d, "5.5.5.5", fs)
    assert codigo == 400 and "rechazada" in r["error"], (nombre, r)
assert enviar("no es un objeto", "5.5.5.5", fs)[0] == 400
assert aportes.aportar(b"{roto", "5.5.5.5", fs)[0] == 400
assert len(fs.docs) == antes
print("5 rechazadas:", ", ".join(malas))

# 6. Sin cuenta de servicio → inactivo, no guarda nada
assert aportes.ALMACEN is None, "la prueba debe correr SIN la variable FIREBASE_SERVICE_ACCOUNT"
codigo, r = aportes.aportar(json.dumps(sentencia(numero=555)).encode(), "6.6.6.6")
assert codigo == 503 and r["error"] == aportes.INACTIVO
print("6 sin cuenta de servicio → «aún no está en funcionamiento»")

# 7. Sin leyes reconocibles en la Sala de lo Penal → la IA elige de la lista cerrada; respuesta fuera de lista → nada
pen = sentencia(numero=900, sala="Penal")
pen["partes"] = [p if p[0] != "fundamentos" else [p[0], p[1], "PRIMERO.- Se desestima el motivo. " * 30]
                 for p in pen["partes"]]
pen["sha256"] = hashlib.sha256("\n".join(p[2] for p in pen["partes"]).encode()).hexdigest()
vistas = []
enviar(pen, "7.7.7.7", fs, ia=lambda p, s, pista: vistas.append((s["id"], pista)) or s["especialidades"][0])
f = fs.leer("ts_sentencias", "STS-900-2025")[0]
assert vistas == [("sala-segunda", None)] and f["clasificacion"] == aportes.CLASIFICACION["ia"], f
pen2 = {**pen, "roj": "STS 901/2025", "ecli": "ECLI:ES:TS:2025:901"}
pen2["partes"] = [[s, n, t.replace("STS 900/2025", "STS 901/2025").replace("2025:900", "2025:901")]
                  for s, n, t in pen["partes"]]
pen2["sha256"] = hashlib.sha256("\n".join(p[2] for p in pen2["partes"]).encode()).hexdigest()
enviar(pen2, "7.7.7.7", fs, ia=lambda p, s, pista: None)
f = fs.leer("ts_sentencias", "STS-901-2025")[0]
assert f["especialidad"] == aportes.SIN and f["clasificacion"] == aportes.CLASIFICACION["ninguna"], f
# La IA real solo acepta un número de la lista
aportes.IA_CLAVE, urlopen = "x", urllib.request.urlopen


class Resp:
    def __init__(self, t):
        self.t = t

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def read(self):
        return json.dumps({"choices": [{"message": {"content": self.t}}]}).encode()


sala = aportes.datos()["salas"][1]
for respuesta, esperado in [("3", sala["especialidades"][2]), ("99999", None), ("ninguna", None), ("0", None)]:
    urllib.request.urlopen = lambda *a, **k: Resp(respuesta)
    assert aportes.por_ia(pen["partes"], sala) == esperado, respuesta
    assert aportes.por_ia(pen["partes"], sala, (2, "BOE-A-1995-25444", "138")) == esperado, respuesta
urllib.request.urlopen, aportes.IA_CLAVE = urlopen, ""
print("7 clasificación por IA: solo de la lista cerrada")

# 8. HTTP: cuerpo enorme → 413; sin cuenta → 503
http = ThreadingHTTPServer(("127.0.0.1", 0), servidor.Manejador)
threading.Thread(target=http.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{http.server_address[1]}/aporte"


def post(datos, cab=None):
    pet = urllib.request.Request(url, datos, {"Content-Type": "application/json", **(cab or {})})
    try:
        with urllib.request.urlopen(pet, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


codigo, r = post(b"x", {"Content-Length": str(aportes.MAX_APORTE + 1)})
assert codigo == 413, (codigo, r)
codigo, r = post(json.dumps(sentencia()).encode())
assert codigo == 503 and r["error"] == aportes.INACTIVO, (codigo, r)
http.shutdown()
print("8 HTTP: cuerpo enorme → 413; sin cuenta → 503")

# 9. Firma RS256 sin dependencias, comprobada con openssl
if shutil.which("openssl"):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out",
                        str(t / "k.pem")], check=True, capture_output=True)
        subprocess.run(["openssl", "pkey", "-in", str(t / "k.pem"), "-pubout", "-out", str(t / "p.pem")], check=True,
                       capture_output=True)
        (t / "d").write_bytes(b"cabecera.datos")
        (t / "s").write_bytes(aportes.firmar_rs256(b"cabecera.datos", (t / "k.pem").read_text()))
        v = subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(t / "p.pem"), "-signature", str(t / "s"),
                            str(t / "d")], capture_output=True, text=True)
        assert "Verified OK" in v.stdout, v.stdout + v.stderr
    print("9 firma RS256 verificada por openssl")
else:
    print("9 (openssl no está instalado: firma no comprobada)")

# 10. Misma clasificación que FreeIuris4All/ramas/ramas.py con las sentencias reales de prueba (si hay base de datos)
try:
    sys.path.insert(0, str(Path.home() / "OneDrive" / "文档" / "FreeIuris4All" / "ramas"))
    import ramas
    sys.path.insert(0, str(ramas.RAIZ / "ts"))
    import ts
    filas = ramas.tc.conectar().execute("SELECT roj, texto FROM ts_fuente WHERE texto IS NOT NULL").fetchall()
except Exception as e:  # noqa: BLE001
    filas = []
    print(f"10 (sin base de datos del proyecto: {type(e).__name__})")
for roj, texto in filas:
    partes = [list(p) for p in ts.partes_ts(texto)]
    a, b = ramas.clasificar(partes), aportes.por_leyes(partes)
    assert (a["codigo"], a["ley"], a["articulo"]) == ((b or {}).get("codigo"), (b or {}).get("ley"),
                                                      (b or {}).get("articulo")), (roj, a["materia"], b)
if filas:
    print(f"10 clasificación idéntica a ramas.clasificar en {len(filas)} sentencias reales")

print("PRUEBA SUPERADA")
