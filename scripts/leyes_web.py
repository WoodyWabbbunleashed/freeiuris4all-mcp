"""Crea servidor/leyes_web.json: {identificador del BOE: dirección de su página en la web de FreeIuris4All}.
Así leer_articulo y estado_ley enlazan primero a FreeIuris4All (con el ancla del artículo, que es la misma que en el
BOE: #art1902, #a24…) y solo si la ley no tiene página, al BOE.

Se rehace tras regenerar la web:  python scripts/leyes_web.py
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SITIO = Path.home() / "FreeIuris4All-datos" / "sitio" / "leyes"
sys.path.insert(0, str(Path.home() / "OneDrive" / "文档" / "FreeIuris4All" / "ley"))
from leyes import LEYES  # noqa: E402


def slug(texto):  # = FreeIuris4All/web/generar.py
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "x"


carpetas = {d.name for d in SITIO.iterdir() if d.is_dir()}
mapa = {}
for d in carpetas:
    if re.fullmatch(r"[a-z]+-[a-z]-\d{4}-\d+", d) and (SITIO / d / "index.html").exists():
        mapa[d.upper()] = f"/leyes/{d}/"
for id_boe, (nombre, _) in LEYES.items():
    assert slug(nombre) in carpetas, nombre
    mapa[id_boe] = f"/leyes/{slug(nombre)}/"
assert mapa["BOE-A-1889-4763"] == "/leyes/codigo-civil/" and len(mapa) > 9000
(AQUI.parent / "servidor" / "leyes_web.json").write_text(json.dumps(mapa, sort_keys=True, separators=(",", ":")),
                                                         encoding="utf-8")
print(len(mapa), "leyes con página en la web")
