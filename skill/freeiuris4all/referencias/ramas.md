# Fichas por rama del Derecho

Cada ficha dice **por dónde y cómo buscar** en esa rama: leyes (con la abreviatura que entiende `leer_articulo`,
comprobada contra el BOE), sala del CENDOJ (`organo`), materias del tesauro del TC (rutas exactas para `materias` /
`sentencias_por_materia`), relevancia del TJUE, palabras de búsqueda útiles y **a qué otra rama remitir** cuando la
consulta la toca.

Los números de artículo que se mencionan son orientación para empezar a buscar: **léelos siempre con `leer_articulo`**
antes de citarlos. Las rutas del tesauro y las abreviaturas sí están comprobadas (06/12/2026).

Una consulta casi nunca es de una sola rama: un despido de una embarazada es Social + Constitucional (art. 14 CE) +
UE (directiva de igualdad); una estafa con tarjeta es Penal + Civil (responsabilidad civil) + Consumo. Trabaja cada
rama implicada con su ficha y únelas en la respuesta.

Índice: [Constitucional](#constitucional) · [Civil](#civil) · [Mercantil](#mercantil-dentro-de-civil) ·
[Consumo](#consumo-y-condiciones-generales) · [Penal](#penal) · [Social](#social-laboral-y-seguridad-social) ·
[Contencioso-administrativo](#contencioso-administrativo) · [Tributario](#tributario) ·
[Derecho de la UE](#derecho-de-la-ue) · [Procesal y Poder Judicial](#procesal-común-y-poder-judicial) ·
[Comunidades autónomas](#derecho-autonómico)

---

## Constitucional

**Cuándo:** derechos fundamentales, recurso de amparo, inconstitucionalidad de una ley, reparto de competencias
Estado–comunidades autónomas, y como **segunda capa de cualquier rama** cuando hay un derecho fundamental en juego
(igualdad, tutela judicial, presunción de inocencia, intimidad, libertad de expresión…).

**Leyes:** `CE` (Constitución), `LOTC` (Ley Orgánica del Tribunal Constitucional: amparo arts. 41 ss., especial
trascendencia constitucional art. 50), `LOREG` (electoral), `CEDH` (solo para `sentencias_por_articulo`; el Convenio no
es una ley del BOE consolidada).

**Herramientas:** `sentencias_por_articulo(articulo, "CE")` es la puerta principal: el TC indexa cada artículo de la CE
que aplica. Luego `leer_sentencia` del FJ indicado. Para conceptos: `buscar_sentencias` con la fórmula del TC
(`"especial trascendencia constitucional"`, `"juicio de proporcionalidad"`, `"canon de motivación reforzada"`,
`"contenido esencial"`, `"doctrina de la conexión de antijuridicidad"`).

**Tesauro del TC** (raíz `Conceptos constitucionales`):
- `Conceptos constitucionales >> Derechos fundamentales >> …` — un nodo por derecho: `Derecho a la igualdad`,
  `Derecho a no padecer discriminación`, `Derecho a la tutela judicial efectiva` (con submaterias: acceso a la
  jurisdicción, acceso al recurso legal…), `Derecho a la tutela judicial sin indefensión`,
  `Derecho a un proceso con todas las garantías`, `Derecho a la presunción de inocencia`, `Derecho a la legalidad penal`,
  `Derecho a la libertad personal`, `Derecho a la intimidad personal y familiar`, `Derecho al honor`,
  `Derecho a la propia imagen`, `Derecho a la protección de datos personales`, `Derecho al secreto de las comunicaciones`,
  `Derecho a la inviolabilidad del domicilio`, `Derecho a la integridad física y moral`, `Derecho a la vida`,
  `Derecho de reunión y de manifestación`, `Derecho de asociación`, `Derecho a la huelga`,
  `Derecho a la negociación colectiva`, `Derecho a la educación`, `Derecho a acceder a los cargos públicos`,
  `Derecho a acceder a las funciones públicas`, `Derecho a participar en los asuntos públicos`, `Derecho de sufragio`,
  `Derecho a la vivienda`, `Derecho al trabajo`…
- `Conceptos constitucionales >> Justicia constitucional` (procesos y procedimiento ante el TC: amparo,
  inconstitucionalidad, conflictos).
- `Conceptos constitucionales >> Principios constitucionales`, `>> Poderes públicos`, `>> Bloque de constitucionalidad`
  (competencias, estatutos de autonomía), `>> Constitución económica`, `>> Derecho electoral`, `>> Partidos políticos`.

**CENDOJ:** normalmente no hace falta; si se trata de cómo aplican los jueces un derecho fundamental en una materia,
la sala correspondiente del Supremo.

**TJUE / TEDH:** en igualdad, datos personales y garantías procesales, el TC cita al TJUE y al TEDH. TJUE disponible
(`buscar_tjue`); TEDH **no** está en la biblioteca: no cites sentencias del TEDH que no hayas leído en otra fuente.

**Remitir a:** la rama material del caso (el TC no resuelve el fondo civil, penal o laboral; examina si se vulneró un
derecho fundamental).

Notas de método:
- El **fallo** dice si se otorga/deniega el amparo o se declara inconstitucional; los FJ, el porqué.
- Distingue **Pleno** (doctrina general, inconstitucionalidad) de **Salas/Secciones** (amparo).
- Autos (`tipo="ATC"`): inadmisiones, suspensiones, aclaraciones. Rara vez son doctrina; úsalos para cuestiones
  procesales ante el TC.

---

## Civil

**Cuándo:** obligaciones y contratos, responsabilidad civil extracontractual, familia, sucesiones, propiedad y
derechos reales, arrendamientos, propiedad horizontal, registros. (En FreeIuris4All, Mercantil y Consumo van dentro
de Civil; tienen ficha propia más abajo.)

**Leyes y abreviaturas:**
| Abreviatura | Ley |
|---|---|
| `CC` | Código Civil (RD 24/07/1889) — obligaciones (1088 ss.), contratos (1254 ss.), resp. extracontractual (1902 ss.), familia, sucesiones |
| `LAU` | Ley 29/1994, de Arrendamientos Urbanos (cuidado con las disposiciones transitorias según la fecha del contrato) |
| `LPH` | Ley 49/1960, de Propiedad Horizontal |
| `LH` | Ley Hipotecaria (Decreto 08/02/1946) |
| `LRC` / `ley del registro civil` | Ley 20/2011, del Registro Civil |
| `LCCI` | Ley 5/2019, de contratos de crédito inmobiliario |
| `LJV` | Ley 15/2015, de la Jurisdicción Voluntaria |
| `TRLPI` / `LPI` | Propiedad intelectual (RDLeg 1/1996) |
| `ley de arrendamientos rústicos`, `ley de costas`… | buscar por nombre o con `buscar_ley` |
| `LEC` | Proceso civil (ver «Procesal») |

**Fecha:** en contratos de tracto sucesivo (arrendamientos) y sucesiones, la ley aplicable es la del momento del
contrato / del fallecimiento. Usa `fecha` en `leer_articulo` y lee las **disposiciones transitorias**
(`"disposición transitoria primera"`…).

**CENDOJ:** `organo="ts civil"` (Sala Primera). Audiencias Provinciales (`ap`) para criterios de instancia cuando el
Supremo no se ha pronunciado (son orientativas). TSJ en su Sala de lo Civil y Penal solo para derecho civil foral
(`tsj civil y penal`).

**Tesauro del TC** (raíz `Conceptos materiales`): `Contratos` (`>> Cláusulas contractuales`,
`>> Contrato de arrendamiento`, `>> Intereses de demora`, `>> Obligaciones contractuales`…), `Responsabilidad civil`
(`>> Indemnización`, `>> Daños`, `>> Responsabilidad civil derivada de delito`, `>> Responsabilidad objetiva`…),
`Familia` (`>> Filiación`, `>> Matrimonio`, `>> Unión de hecho`, `>> Ruptura de la convivencia`,
`>> Derecho de alimentos`, `>> Adopción`, `>> Guarda de menores`, `>> Familia monoparental`…), `Derecho sucesorio`,
`Derecho de propiedad`, `Derechos reales`, `Propiedad horizontal`, `Vivienda`, `Personas físicas`.
Procesal: `Conceptos procesales >> Proceso civil` (`>> Proceso de ejecución hipotecaria`, `>> Juicio de desahucio`,
`>> Recurso de casación civil`, `>> Procesos sobre guarda y custodia`…).

**Palabras de búsqueda (CENDOJ):** `"responsabilidad extracontractual"`, `"culpa extracontractual"`,
`"prescripción" "1968"`, `"retraso desleal"`, `"actos propios"`, `"enriquecimiento injusto"`,
`"cláusula rebus sic stantibus"`, `"vicios ocultos"`, `"saneamiento por evicción"`, `"custodia compartida"`,
`"pensión compensatoria"`, `"legítima"`, `"preterición"`, `"desheredación"`, `"precario"`, `"usucapión"`.
El Supremo fija doctrina con fórmulas: `"fijamos la siguiente doctrina"`, `"doctrina jurisprudencial"`,
`"interés casacional"`.

**Remitir a:** Consumo (si una parte es consumidor), Mercantil (sociedades, títulos, concurso), Constitucional
(igualdad en filiación, intimidad, honor), Procesal (plazos, costas, ejecución), Tributario (impuesto de sucesiones,
plusvalía), UE (cláusulas abusivas, crédito al consumo).

---

## Mercantil (dentro de Civil)

**Leyes:** `CCom` (Código de Comercio 1885), `LSC` (RDLeg 1/2010, Sociedades de Capital), `TRLC` / `ley concursal`
(RDLeg 1/2020, texto refundido de la Ley Concursal), `LCS` (Ley 50/1980, Contrato de Seguro), `LCCh` / `ley cambiaria`
(Ley 19/1985), `LCD` (Ley 3/1991, Competencia Desleal), `LDC` (Ley 15/2007, Defensa de la Competencia),
`ley de patentes` (Ley 24/2015), `ley de marcas` (Ley 17/2001), `LMV` / `ley del mercado de valores` (Ley 6/2023, de
los Mercados de Valores y de los Servicios de Inversión; el texto refundido de 2015 está derogado).

**Atención:** la Ley Concursal de 2003 está derogada; para concursos declarados antes del TRLC (01/09/2020) usa
`leer_articulo("Ley 22/2003", …, fecha)`. Las sociedades anteriores a 2010 se regían por la LSA/LSRL (derogadas).

**CENDOJ:** `ts civil` (el Supremo resuelve el mercantil en la Sala Primera). Juzgados de lo Mercantil no están en el
buscador como órgano propio; sus apelaciones van a secciones especializadas de las `ap`.

**Tesauro del TC:** `Conceptos materiales >> Empresas`, `>> Personas jurídicas`, `>> Procedimiento concursal`,
`>> Seguros`, `>> Banca`, `>> Defensa de la competencia`, `>> Propiedad industrial`, `>> Mercado de valores`.

**Palabras:** `"levantamiento del velo"`, `"acción social de responsabilidad"`, `"acción individual de responsabilidad"`,
`"deber de lealtad"`, `"calificación culpable"`, `"créditos contra la masa"`, `"exoneración del pasivo insatisfecho"`,
`"cláusula limitativa"`, `"cláusula delimitadora"` (seguros, art. 3 LCS), `"interés de demora" "artículo 20"` (seguros).

**Remitir a:** Consumo (si el cliente es consumidor: banca, seguros), UE (competencia, marcas, insolvencia),
Social (créditos laborales en el concurso), Tributario.

---

## Consumo y condiciones generales

**Leyes:** `TRLGDCU` / `ley de consumidores` (RDLeg 1/2007), `LCGC` (Ley 7/1998, condiciones generales de la
contratación), `LCCI` (Ley 5/2019, crédito inmobiliario), Ley 16/2011 de contratos de crédito al consumo
(`LCC`), Ley de Usura de 1908 (`ley de usura`), CC arts. 1255 ss.

**El TJUE es imprescindible aquí.** La Directiva 93/13 sobre cláusulas abusivas la interpreta el TJUE y vincula a los
jueces españoles. Busca con `buscar_tjue`: `"cláusula abusiva"`, `"cláusula suelo"`, `"vencimiento anticipado"`,
`"intereses de demora" consumidor`, `"control de transparencia"`, `"efecto restitutorio"`, `"IRPH"`,
`"gastos hipotecarios"`, `"plazo de prescripción" restitución`. Asuntos conocidos que puedes leer directamente con
`leer_tjue`: C-415/11 (Aziz), C-154/15 (Gutiérrez Naranjo, cláusula suelo), C-125/18 (IRPH), C-224/19 (acumulado con C-259/19;
gastos y prescripción: búscalo como `C-224/19`) — compruébalos con la herramienta antes de citarlos.

**CENDOJ:** `ts civil` (doctrina del Pleno de la Sala Primera sobre cláusula suelo, gastos, IRPH, usura en tarjetas
revolving); `ap` para criterios de las Audiencias.

**Tesauro del TC:** `Conceptos materiales >> Defensa de los consumidores`, `>> Contratos >> Cláusulas contractuales`,
`Conceptos procesales >> Proceso civil >> Proceso de ejecución hipotecaria` (control de oficio de cláusulas abusivas;
el TC ha otorgado amparos por no plantear cuestión prejudicial o no aplicar la doctrina del TJUE).

**Palabras (CENDOJ):** `"control de transparencia"`, `"doble control de transparencia"`, `"cláusula suelo"`,
`"tarjeta revolving" usura`, `"interés notablemente superior al normal del dinero"`, `"gastos de formalización"`,
`"comisión de apertura"`, `"vencimiento anticipado"`.

**Remitir a:** Civil (efectos de la nulidad, restitución, prescripción), Procesal (ejecución hipotecaria, costas en
consumo), UE.

---

## Penal

**Leyes:** `CP` (LO 10/1995, Código Penal), `LECrim` (RD 14/09/1882), `LOGP` (LO 1/1979, General Penitenciaria),
`LORPM` (LO 5/2000, responsabilidad penal de los menores), `LOVG` (LO 1/2004, violencia de género), Ley de Seguridad
Vial `LSV` (infracciones administrativas de tráfico; los delitos están en el CP).

**Fecha — decisiva:** se aplica la ley vigente **al cometer el hecho**, salvo que la posterior sea más favorable
(retroactividad de la ley penal favorable). Lee el artículo con `fecha` = fecha de los hechos **y** hoy, y compara.

**CENDOJ:** `ts penal` (Sala Segunda: casación penal, doctrina). `an penal` / `an apelacion` (terrorismo, grandes
fraudes, crimen organizado). `tsj civil y penal` (aforados; apelación contra sentencias del jurado). `ap` (la mayoría
de delitos graves se juzgan en las Audiencias Provinciales).

**Tesauro del TC:** `Conceptos materiales >> Infracciones penales >> Delitos`, `>> Penas`,
`>> Responsabilidad penal`, `>> Régimen penitenciario`; `Conceptos procesales >> Proceso penal` (`>> Prueba penal`,
`>> Prisión provisional`, `>> Sentencia penal`, `>> Recurso de apelación penal`, `>> Recurso de casación penal`,
`>> Orden europea de detención y entrega`, `>> Extradición`, `>> Instrucción penal`, `>> Juicio oral`…).
Derechos: `Derecho a la presunción de inocencia`, `Derecho a la legalidad penal`, `Derecho a la libertad personal`,
`Derecho al secreto de las comunicaciones`, `Derecho a un proceso con todas las garantías`.
`sentencias_por_articulo("25", "CE")` = legalidad penal; `("24.2", "CE")` = presunción de inocencia y garantías.

**Palabras:** `"prueba indiciaria"`, `"prueba de cargo"`, `"declaración de la víctima" "credibilidad"`,
`"conexión de antijuridicidad"`, `"cadena de custodia"`, `"dolo eventual"`, `"error de prohibición"`,
`"dilaciones indebidas"`, `"atenuante de reparación"`, `"continuidad delictiva"`, `"concurso medial"`,
`"agravante de género"`, `"acuerdo del Pleno no jurisdiccional"`.

**Remitir a:** Constitucional (presunción de inocencia, intimidad en registros/intervenciones), Civil (responsabilidad
civil derivada del delito, arts. 109 ss. CP), UE (orden europea de detención, derechos procesales del investigado),
Contencioso (sanciones administrativas por los mismos hechos: *non bis in idem*).

---

## Social (laboral y Seguridad Social)

**Leyes:** `ET` (RDLeg 2/2015, Estatuto de los Trabajadores — **la numeración cambió respecto del de 1995**; para hechos
anteriores al 13/11/2015 lee el texto antiguo con `leer_articulo("Real Decreto Legislativo 1/1995", …)`), `LRJS` (Ley
36/2011, jurisdicción social), `LGSS` (RDLeg 8/2015), `LPRL` (Ley 31/1995, prevención de riesgos), `LISOS` (RDLeg
5/2000, infracciones y sanciones en el orden social), `LOLS` (LO 11/1985, libertad sindical), `TREBEP` (empleados
públicos: ver Contencioso).

**CENDOJ:** `ts social` (Sala Cuarta: unificación de doctrina — la doctrina está en la sentencia que **unifica**),
`tsj social` (suplicación: la gran mayoría de los asuntos laborales terminan aquí), `an social` (conflictos colectivos
de ámbito superior a una comunidad autónoma).

**Tesauro del TC:** `Conceptos materiales >> Trabajo` (`>> Despido`, `>> Salario`, `>> Contrato de trabajo`,
`>> Jornada laboral`, `>> Permisos laborales`, `>> Negociación colectiva`, `>> Relaciones laborales`…),
`>> Seguridad Social` (`>> Prestaciones de la Seguridad Social`, `>> Jubilación`, `>> Incapacidad laboral`…),
`>> Sindicatos`; `Conceptos procesales >> Proceso laboral` (`>> Recurso de suplicación`, `>> Demanda laboral`…).
Derechos: `Derecho a no padecer discriminación`, `Derecho a la huelga`, `Derecho a la negociación colectiva`,
`Derecho a la intimidad personal y familiar` (videovigilancia, registros), `Derecho a la protección de datos personales`.

**Palabras:** `"despido nulo" embarazada`, `"garantía de indemnidad"`, `"despido objetivo"`, `"causas económicas"`,
`"registro de jornada"`, `"videovigilancia"`, `"falso autónomo"`, `"cesión ilegal"`, `"sucesión de empresa"`,
`"modificación sustancial"`, `"incapacidad permanente total"`, `"recargo de prestaciones"`.

**TJUE:** muy relevante (tiempo de trabajo, igualdad, temporalidad en el sector público, sucesión de empresas):
`buscar_tjue("contrato de duración determinada" "sector público")`, `("tiempo de trabajo" guardia)`…

**Remitir a:** Constitucional (discriminación, garantía de indemnidad), UE, Contencioso (sanciones de la Inspección,
empleo público), Mercantil (concurso del empleador).

---

## Contencioso-administrativo

**Cuándo:** actos y reglamentos de cualquier Administración, sanciones administrativas, responsabilidad patrimonial,
contratación pública, función pública, urbanismo, extranjería, expropiación, subvenciones.

**Leyes:** `LPAC` (Ley 39/2015, procedimiento administrativo común), `LRJSP` (Ley 40/2015, régimen jurídico del sector
público: responsabilidad patrimonial arts. 32 ss., potestad sancionadora), `LJCA` (Ley 29/1998, jurisdicción
contencioso-administrativa), `LCSP` (Ley 9/2017, contratos del sector público), `TREBEP` / `EBEP` (RDLeg 5/2015,
empleado público), `LBRL` (Ley 7/1985, régimen local), `LOEx` / `ley de extranjería` (LO 4/2000), `LEF` (Ley de
Expropiación Forzosa de 1954), `TRLSRU` / `ley del suelo` (RDLeg 7/2015), `ley de aguas` (RDLeg 1/2001),
`LSV` / `ley de tráfico` (RDLeg 6/2015), `LOPDGDD` (LO 3/2018, protección de datos).
Antes del 02/10/2016 el procedimiento se regía por la Ley 30/1992 (derogada): `leer_articulo("Ley 30/1992", …)`.

**CENDOJ:** `ts contencioso` (Sala Tercera: desde 2016, recurso de casación por **interés casacional objetivo** — la
doctrina está en los FJ que «fijan» o «responden a la cuestión de interés casacional»), `tsj contencioso` (la mayoría
de recursos contra la Administración autonómica y local), `an contencioso` (actos de ministros, órganos centrales).

**Tesauro del TC:** `Conceptos materiales >> Administraciones públicas`, `>> Procedimiento administrativo`,
`>> Derecho administrativo sancionador`, `>> Expropiación`, `>> Extranjería`, `>> Ordenación del territorio`,
`>> Medio ambiente`, `>> Dominio público`, `>> Educación`, `>> Sanidad`; `Conceptos procesales >>
Proceso contencioso-administrativo` (`>> Inadmisión de recurso contencioso-administrativo`, `>> Recurso de casación
contencioso-administrativo`, `>> Proceso contencioso-electoral`…). Derechos: `Derecho a la legalidad sancionadora`,
`Derecho a acceder a las funciones públicas`.

**Palabras:** `"interés casacional objetivo"`, `"responsabilidad patrimonial" "funcionamiento anormal"`,
`"antijuridicidad del daño"`, `"silencio administrativo"`, `"caducidad del procedimiento"`, `"principio de
proporcionalidad" sanción`, `"desviación de poder"`, `"motivación" "discrecionalidad técnica"`.

**Remitir a:** Tributario (si el acto es tributario), Constitucional (sanciones: art. 25 CE; competencias), Social
(personal laboral de la Administración), UE (contratación pública, medio ambiente, extranjería).

---

## Tributario

**Leyes:** `LGT` (Ley 58/2003, General Tributaria), `LIRPF` / `irpf` (Ley 35/2006), `LIVA` / `iva` (Ley 37/1992), `LIS`
(Ley 27/2014, Impuesto sobre Sociedades), Ley del Impuesto sobre Sucesiones y Donaciones (`LISD`, Ley 29/1987),
texto refundido de Haciendas Locales (`TRLRHL`, RDLeg 2/2004: IBI, plusvalía municipal), ITPAJD (`ITP`, RDLeg 1/1993). Los tributos cedidos tienen además normativa **autonómica**.

**Fecha — decisiva:** los impuestos se devengan por periodos; lee el artículo vigente en el **devengo** (31/12 en IRPF).

**CENDOJ:** `ts contencioso` (la Sala Tercera, Sección Segunda, resuelve lo tributario), `an contencioso`
(resoluciones del TEAC), `tsj contencioso` (TEAR y tributos autonómicos/locales). Los TEAR/TEAC no están en el CENDOJ.

**Tesauro del TC:** `Conceptos constitucionales >> Constitución económica` y `>> Principios constitucionales` (capacidad
económica, no confiscatoriedad, reserva de ley tributaria), `Conceptos materiales >> Ordenamiento jurídico`. El TC
anuló la plusvalía municipal (busca `buscar_sentencias("plusvalía capacidad económica", anno_desde=2017)`).

**Palabras:** `"capacidad económica"`, `"principio de regularización íntegra"`, `"motivación de la culpabilidad"`,
`"comprobación de valores"`, `"simulación" tributaria`, `"conflicto en la aplicación de la norma"`,
`"prescripción" "derecho a determinar la deuda"`.

**Remitir a:** Contencioso (procedimiento y recursos), Constitucional, UE (IVA: la Directiva del IVA la interpreta el
TJUE, `buscar_tjue("impuesto sobre el valor añadido" …)`), Penal (delito fiscal, arts. 305 ss. CP).

---

## Derecho de la UE

**Fuentes en FreeIuris4All:** sentencias del **Tribunal de Justicia** en español (`buscar_tjue`, `leer_tjue`). Los
reglamentos y directivas **no** se leen con `leer_articulo` (es solo para el BOE): si hace falta su texto, da el enlace
de EUR-Lex y cita la norma sin entrecomillar lo que no hayas leído.

**Método:**
1. Identifica la directiva o reglamento implicado (consumidores 93/13, igualdad 2006/54, tiempo de trabajo 2003/88,
   trabajo de duración determinada 1999/70, datos RGPD 2016/679, IVA 2006/112…).
2. `buscar_tjue` con el concepto técnico, **como lo dice el TJUE** (traducción oficial: «cláusula abusiva», «juez
   nacional», «principio de efectividad», «trabajador con contrato de duración determinada»).
3. `leer_tjue` de los puntos clave y del **fallo** (lo que «declara» el Tribunal de Justicia).
4. Mira si el TC o el Supremo lo han aplicado: `buscar_sentencias("Tribunal de Justicia" + concepto)`;
   `buscar_cendoj('"Tribunal de Justicia" …', organo=…)`.

**Autoridad:** la interpretación del TJUE en una cuestión prejudicial vincula a todos los jueces nacionales; el juez
puede tener que inaplicar la norma española contraria (primacía).

**Remitir a:** la rama nacional donde se aplica.

---

## Procesal común y Poder Judicial

**Leyes:** `LEC` (Ley 1/2000: supletoria de todos los procesos — plazos, costas art. 394, recursos, ejecución), `LOPJ`
(LO 6/1985: organización, nulidad de actuaciones art. 238 ss., abstención y recusación, aforamientos), `LJV`,
ley de asistencia jurídica gratuita (`buscar_ley("asistencia jurídica gratuita")`), Ley Orgánica 5/2024 del Derecho de
Defensa y medios adecuados de solución de controversias (`LO 5/2024`; ojo: la `LO 1/2025`, de eficiencia del Servicio Público de
Justicia, cambió la LEC desde el 03/04/2025 — para actos anteriores, `leer_articulo("LEC", …, fecha)`).

**Tesauro del TC:** `Conceptos procesales >> Procedimiento judicial` (`>> Costas procesales`, `>> Plazos procesales`,
`>> Cosa juzgada`, `>> Medidas cautelares`, `>> Ejecución de resoluciones judiciales`, `>> Justicia gratuita`,
`>> Error judicial`, `>> Dilaciones indebidas en el procedimiento`, `>> Postulación`, `>> Incidentes procesales`…),
`>> Jurisdicción`. Muchísima doctrina de amparo sobre `Derecho a la tutela judicial efectiva` (emplazamientos
edictales, acceso al recurso, motivación, incongruencia) — `buscar_sentencias('"emplazamiento edictal"')`,
`('incongruencia omisiva')`, `('"acceso al recurso"')`.

**CENDOJ:** la sala del orden correspondiente; para la LEC, `ts civil`.

---

## Derecho autonómico

- Las leyes autonómicas consolidadas en el BOE se leen igual con `leer_articulo` (usa `buscar_ley` para su
  `BOE-A-…`; el título incluye la comunidad). Derecho civil foral: Cataluña (Código civil de Cataluña), Aragón (Código
  del Derecho Foral), Navarra (Fuero Nuevo), País Vasco (Ley 5/2015), Galicia (Ley 2/2006), Baleares (Compilación).
- Si el BOE no la tiene consolidada, la herramienta no la encontrará: dilo y remite al diario oficial autonómico.
- Jurisprudencia: `tsj civil y penal` (casación foral), `tsj contencioso`; TC para conflictos de competencia
  (`Conceptos constitucionales >> Bloque de constitucionalidad`).
