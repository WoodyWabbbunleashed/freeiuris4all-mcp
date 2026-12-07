# Cómo citar

Principio: el lector debe poder **comprobar cada cita con un clic** y encontrar exactamente las mismas palabras.

## Reglas comunes

1. El texto entre «» se copia **tal cual** del bloque `=== TEXTO LITERAL ===` o del `Fragmento literal`: con sus
   erratas, sus mayúsculas, su puntuación y sus comillas internas. No modernices («sólo» se queda «sólo»), no
   corrijas, no traduzcas.
2. Para omitir: `[…]`. Para una aclaración tuya dentro de la cita: `[sic]` o `[se refiere al art. 55.5 b) ET]`, entre
   corchetes. Nunca cambies palabras sin corchetes.
3. Debajo, la referencia y el enlace **copiado de la línea `URL:`** con su ancla.
4. Si la cita es larga, cita la frase decisiva y enlaza el apartado entero.
5. Si citas algo que el tribunal cita (una sentencia que reproduce otra), dilo: «STS X, FJ 3, reproduciendo la STS Y».
   No atribuyas a Y palabras que solo has leído en X sin decirlo.
6. Nunca pongas entre «» algo que no hayas leído en esta conversación. Si mencionas una sentencia que no has podido
   leer (p. ej. del TEDH), hazlo sin comillas y dilo: «(citada por la STC …; no consultada directamente)».

## Por tipo de fuente

| Fuente | Forma de la referencia | Enlace |
|---|---|---|
| Ley | `Art. 1902 CC` / `Art. 55.5 b) ET` / `Disposición transitoria segunda LAU` (+ «en la redacción vigente desde dd/mm/aaaa» si importa) | `URL:` de FreeIuris4All (`…/leyes/codigo-civil/#art1902`); si no hay, `BOE:` |
| Sentencia del TC | `STC 292/2000, de 30 de noviembre, FJ 7` | `…/tc/stc-2000-292.html#fj-7` |
| Auto del TC | `ATC 40/2020, de 30 de abril, FJ 2` | `…/tc/atc-2020-40.html` (+ ancla si la da) |
| Voto particular | `STC 31/2010, voto particular del magistrado …` (nombre tal como sale en el texto) | `#voto-1` |
| Fallo | `STC 92/2008, fallo` | `#fallo` |
| TJUE | `STJUE de 14 de marzo de 2013, Aziz, C-415/11 (ECLI:EU:C:2013:164), apartado 50` | `…/tjue/62011cj0415.html#punto-50` |
| Tribunal Supremo | `STS 1390/2026, de 9 de septiembre (ECLI:ES:TS:2026:3698), FJ 3` — o con el ROJ: `STS 3698/2026` | `URL:` del CENDOJ (y, si se quiere, `PDF oficial:`) |
| Audiencia Provincial / TSJ / AN | `SAP Madrid (Sección 10.ª) 123/2025, de …` — como figure en la ficha; ROJ y ECLI siempre | `URL:` del CENDOJ |

Notas:
- Los meses van en letra («de 30 de noviembre») aunque la herramienta dé `30/11/2000`.
- `FJ` = fundamento jurídico (TC); en el Supremo, «FJ 3» = el fundamento «TERCERO».
- El TJUE llama «apartados» a sus puntos numerados; el ancla es `#punto-N`.
- Número de resolución ≠ ROJ: `Nº de Resolución: 1390/2026` es el número de la sentencia; `STS 3698/2026` es el
  identificador del CENDOJ. Ambos sirven si van con su ECLI; no los mezcles.

## Ejemplo de bloque de cita

```markdown
> «La apreciación de la doctrina del retraso desleal exige que, además del transcurso de un dilatado plazo temporal,
> por más que no exceda del plazo de caducidad o de prescripción, concurra una conducta que, objetivamente haya creado
> en la otra parte la confianza en que la acción no se ejercitará y convierta en desleal el ejercicio de la acción».
>
> — STS 1390/2026, de 9 de septiembre (ECLI:ES:TS:2026:3698), FJ 3, reproduciendo la STS 983/2025, de 19 de junio ·
> [CENDOJ](https://www.poderjudicial.es/search/TS/openDocument/325d09364d22f0d6a0a8778d75e36f0d/20260924)
```

## En un escrito (demanda, recurso, dictamen)

- Antes de redactar, haz la investigación completa y guarda (en la conversación) cada cita con su enlace.
- En el cuerpo del escrito: la cita literal con su referencia; los enlaces, en nota o en un anexo «Fuentes».
- Hechos y pretensiones son del usuario: no inventes datos del caso. Si faltan (fechas, cuantías, juzgado), deja
  marcadores visibles: `[FECHA DEL DESPIDO]`.
- Comprueba que cada artículo citado está **vigente en la fecha que importa** (la de los hechos para el fondo; la de
  presentación del escrito para normas procesales).
- Al final, una lista «Fuentes consultadas» con todos los enlaces usados.
