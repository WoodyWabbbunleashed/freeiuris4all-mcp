"""Construye las DOS descargas de FreeIuris4All en conector/dist/:

  FreeIuris4All.mcpb          conector de escritorio (doble clic → Claude Desktop lo instala). Lleva el programa en
                              Node (Claude Desktop trae Node: el usuario no instala nada) y pdf.js para leer los PDF.
  freeiuris4all-skill.zip     la skill de investigación jurídica (Claude → Ajustes → Capacidades → Skills → Subir).

Uso (desde la carpeta mcp):  python conector/construir.py
Antes: python scripts/leyes_web.py si ha cambiado la web. La versión está en conector/manifest.json.
Al final imprime la huella SHA-256 de cada archivo (para publicarla junto a la descarga).
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MCP = AQUI.parent
sys.path.insert(0, str(MCP / "servidor"))
import servidor  # noqa: E402

TITULOS = {"buscar_sentencias": "Buscar en el Tribunal Constitucional", "leer_sentencia": "Leer una STC o un ATC",
           "sentencias_por_articulo": "Resoluciones del TC que citan un artículo",
           "materias": "Materias del tesauro del TC", "sentencias_por_materia": "Resoluciones del TC por materia",
           "buscar_tjue": "Buscar en el TJUE", "leer_tjue": "Leer una sentencia del TJUE",
           "buscar_ley": "Buscar una ley en el BOE", "estado_ley": "Vigencia de una ley",
           "leer_articulo": "Leer un artículo (doble verificación con el BOE)",
           "informar_incidencia": "Informar de una incidencia"}


def herramientas_remotas():
    # El servidor web trae también las del CENDOJ; el conector las hace en local (desde el PC del usuario): fuera.
    lista = [h for h in servidor.responder({"method": "tools/list"}, "")["tools"]
             if h["name"] not in {"buscar_cendoj", "leer_cendoj", "jurisprudencia_sobre_articulo"}]
    assert {h["name"] for h in lista} == set(TITULOS), "faltan títulos de herramientas"
    for h in lista:
        h["title"] = TITULOS[h["name"]]
    (AQUI / "server" / "herramientas_remotas.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1),
                                                                encoding="utf-8")
    return lista


ARCHIVOS = ["manifest.json", "icon.png", "package.json", "README.md", "LICENSE", "server/consola.js", "server/index.js", "server/cendoj.js",
            "server/ts.js", "server/pdf.js", "server/herramientas_remotas.json", "server/lib/pdf.mjs",
            "server/lib/pdf.worker.mjs", "server/lib/LICENSE-pdfjs.txt"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    remotas = herramientas_remotas()
    man = json.loads((AQUI / "manifest.json").read_text(encoding="utf-8"))
    locales = [("guia_freeiuris4all", "Guía de búsqueda y cita de leyes y jurisprudencia."),
               ("buscar_cendoj", "Busca en directo en el CENDOJ: Tribunal Supremo, Audiencia Nacional, TSJ y Audiencias."),
               ("leer_cendoj", "Texto literal de una sentencia del CENDOJ (entera o por secciones)."),
               ("jurisprudencia_sobre_articulo", "Texto vigente de un artículo y resoluciones del CENDOJ que lo citan.")]
    man["tools"] = [{"name": h["name"], "description": h["title"]} for h in remotas] + \
                   [{"name": n, "description": d} for n, d in locales]
    (AQUI / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    dist = AQUI / "dist"
    dist.mkdir(exist_ok=True)
    mcpb = dist / "FreeIuris4All.mcpb"
    skill = MCP / "skill" / "freeiuris4all"
    with zipfile.ZipFile(mcpb, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for a in ARCHIVOS:
            z.write(AQUI / a, a)
        for p in sorted(skill.rglob("*.md")):  # la skill va también dentro del conector (herramienta guia_freeiuris4all)
            z.write(p, Path("skill") / p.relative_to(skill))
    zskill = dist / "freeiuris4all-skill.zip"
    with zipfile.ZipFile(zskill, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(skill.rglob("*")):
            if p.is_file():
                z.write(p, Path("freeiuris4all") / p.relative_to(skill))
    for p in (mcpb, zskill):
        print(f"{p.name}  {p.stat().st_size / 1e6:.2f} MB  SHA-256 {sha(p)}")
    print("versión", man["version"])


if __name__ == "__main__":
    main()
