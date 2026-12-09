"""Crea servidor/ramas_ts.json: lo que necesita el servidor para clasificar las sentencias del Tribunal Supremo que
aportan los conectores (POST /aporte), sin la base de datos completa del proyecto.

Saca los datos de FreeIuris4All/ramas/ramas.py (abreviaturas, leyes numeradas, rama y secciones de cada norma: la misma
lógica que ramas.clasificar) y de FreeIuris4All/web/ts_web.py (salas del TS y sus especialidades = Códigos del BOE).
Se rehace si cambian ramas.py, ts_web.py o los códigos del BOE:  python scripts/ramas_ts.py
"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PROYECTO = Path.home() / "OneDrive" / "文档" / "FreeIuris4All"
for d in ("ramas", "web"):
    sys.path.insert(0, str(PROYECTO / d))
import ramas  # noqa: E402
import ts_web  # noqa: E402

d = ramas._datos()
bloques, nombres = ts_web.especialidades(ramas.tc.conectar())
salas = [{"id": sid, "nombre": nombre, "patron": patron,
          "especialidades": [[c, nombres[c], grupo] for grupo, cs in bloques[sid] for c in cs]}
         for sid, nombre, _, _, _, patron in ts_web.SALAS]
datos = {
    "patrones": ramas.ABREVIATURAS,
    "numerada": ramas.NUMERADA.pattern, "articulo": ramas.ARTICULO.pattern, "rangos": ramas.RANGO,
    "numeradas": {"|".join(k): v for k, v in d["numeradas"].items()},
    "casa": d["casa"],
    "secciones": d["secciones"],
    "posicion": {f"{c}|{s or ''}": n for (c, s), n in d["posicion"].items()},
    "codigos": d["codigos"],
    "ramas": list(ramas.RAMAS), "transversales": sorted(ramas.TRANSVERSALES),
    "no_clasifican": sorted(ramas.NO_CLASIFICAN),
    "salas": salas,
}
assert d["casa"]["BOE-A-1889-4763"] == "civil" and salas[0]["id"] == "sala-primera" and salas[0]["especialidades"]
destino = AQUI.parent / "servidor" / "ramas_ts.json"
destino.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{destino}: {len(d['casa'])} normas con rama, {len(d['numeradas'])} leyes numeradas, "
      f"{sum(len(s['especialidades']) for s in salas)} especialidades en {len(salas)} salas")
