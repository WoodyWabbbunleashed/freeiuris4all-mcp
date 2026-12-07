# FreeIuris4All — conector para tu IA

Con este conector, tu IA responde con el **texto literal** de la ley y de las sentencias españolas, con el enlace
al párrafo exacto, en vez de inventar.

Qué puede consultar:
- **Tribunal Constitucional**: todas las sentencias y autos desde 1980 (por artículo, por materia o por palabras).
- **Legislación**: cualquier ley consolidada del BOE, en la versión vigente en la fecha que le pidas, comparada en
  directo con el BOE.
- **Tribunal de Justicia de la UE**: sus sentencias en español.
- **Tribunal Supremo, Audiencia Nacional, Tribunales Superiores y Audiencias Provinciales**: en directo desde el
  buscador oficial del CENDOJ (solo en este conector de escritorio).

## Instalación (Claude Desktop)

1. Descarga `FreeIuris4All.mcpb`.
2. Haz doble clic en el archivo (o, en Claude Desktop: **Configuración → Extensiones → Instalar extensión…** y elige el
   archivo).
3. Pulsa **Instalar**. No hace falta instalar nada más: Claude Desktop trae lo necesario.

## La skill (recomendada)

`freeiuris4all-skill.zip` enseña a la IA a usar bien el conector: qué herramienta usar en cada caso, cómo buscar,
cómo citar con enlace y qué hacer si algo falla.

En Claude: **Configuración → Capacidades → Skills → Subir skill** y elige el `.zip` (sin descomprimir).

## Cómo usarlo

Pregunta con normalidad: «¿Qué dice el artículo 1902 del Código Civil?», «¿Qué ha dicho el Tribunal Constitucional
sobre la videovigilancia en el trabajo?», «Busca sentencias del Supremo sobre el retraso desleal desde 2024».

Límites del CENDOJ (para no sobrecargar el buscador oficial): una petición cada 5 segundos y hasta 20 sentencias
distintas por conversación. Si el CENDOJ pide una comprobación de seguridad, el conector se detiene.

## Funcionamiento técnico

- El Tribunal Constitucional, el TJUE y las leyes se consultan en el servidor público de FreeIuris4All; las leyes se
  comparan además con el BOE en directo.
- El CENDOJ se consulta desde tu ordenador. Nada se guarda en el disco.
- Cuando una resolución o ley no se encuentra o una herramienta falla, el conector envía a FreeIuris4All un aviso
  técnico (herramienta, referencia y error) para corregirlo. Nunca envía tu pregunta ni datos personales.

Código abierto (licencia MIT): https://github.com/WoodyWabbbunleashed/freeiuris4all-mcp
Web: https://freeiurisesp-3fec0.web.app
