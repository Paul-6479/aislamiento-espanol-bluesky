# ¿Qué tan aislada está la comunidad en español de Bluesky?

![Nubes de cuentas por idioma, con el español al centro](grafica_3d.png)

## Pregunta
¿Las cuentas que publican en español interactúan sobre todo entre ellas? ¿Con qué otro idioma se conectan más, comparado con lo que saldría por azar?

## Resultado
![De cada 100 contactos de las cuentas de español: vistos y por azar](grafica_final.png)

Las cuentas que publican en español en Bluesky interactúan principalmente entre sí: de cada 100 contactos, 74 se establecieron con otras cuentas en español, frente a los 2 que cabría esperar por azar. Ese 74 está visto desde cada cuenta: un contacto entre dos cuentas en español se cuenta para las dos. Si cada par se cuenta una sola vez, son 59 de cada 100 (58.7 %), frente a 1 por azar (1.1 %). Asimismo, registraron más conexiones de las esperadas con cuentas en catalán (13 veces lo esperado) y en gallego (12 veces lo esperado). Una posible explicación es que estos tres idiomas se hablan en España, aunque esta variable no se midió. En cambio, se observó solo una cuarta parte de los contactos esperados con cuentas en inglés, pese a que existen muchas más cuentas en ese idioma que en español. Este resultado se mantuvo al modificar el criterio de idioma, el día y los pares de cuentas analizados, salvo en el caso del gallego, que no se pudo medir con la regla de idioma estricta porque quedaban menos de 20 cuentas.

Estos datos no representan a todas las personas hispanohablantes de Bluesky: el 77 % de las cuentas no tiene un idioma asignado, y la información corresponde únicamente a dos días de Navidad, con tres horas de actividad en cada uno. Además, antes del análisis hubo una prueba de 9 minutos que ya apuntaba en esta dirección, y esos minutos están dentro de la hora de las 15:00 del 26 de diciembre, que forma parte de los datos principales.

## Cómo se hizo
1. **Datos.** Interacciones públicas de Bluesky ("me gusta", compartir y respuestas) del 26 de diciembre de 2026: tres horas, desde las 9:00, 15:00 y 21:00 (UTC-6). El 25 de diciembre se usó solo para comparar.
2. **Idioma de una cuenta.** El que declara en más de la mitad de sus publicaciones con idioma claro. Lo declara la aplicación de cada quien, así que puede tener errores.
3. **Contacto.** Un par de cuentas que interactuó al menos una vez. Cada par se cuenta una sola vez.
4. **Comparación con el azar.** Se barajaron los contactos 100 veces: cada cuenta conserva cuántos tiene, pero cambia con quién. Solo se usan pares donde se conoce el idioma de las dos cuentas (497,360 de 2,146,208).
5. **Comunidades.** Se buscaron grupos con el método Leiden, sin decirle el idioma al programa.

Las reglas se fijaron antes de ver los resultados de este análisis, pero no a ciegas del todo: una prueba previa de 9 minutos, dentro de la hora de las 15:00 del 26 de diciembre, ya apuntaba en esta dirección.

## ¿Aguanta el resultado?
Contactos vistos / esperados por azar (1 = igual que el azar):

| Prueba | Español con español | Con inglés | Con catalán | Con gallego |
|---|---|---|---|---|
| **Principal** (26 de diciembre) | 35 | 0.25 | 13.5 | 12.2 |
| Regla de idioma más estricta | 42 | 0.21 | 13.9 | no se pudo medir* |
| 25 de diciembre | 32 | 0.26 | 14.9 | 19.5 |
| Incluir cuentas sin idioma | 38 | 0.26 | 19.9 | 13.3 |

\* Con la regla estricta quedaban menos de 20 cuentas en gallego, así que su resultado no está comprobado con esa regla.

Sin conocer el idioma, el programa encontró una comunidad mayoritariamente de español en 19 de 20 intentos con los datos del 26 y en 10 de 10 con los del 25. En dos redes barajadas al azar no apareció ninguna.

## Límites
- El 77 % de las cuentas no tiene idioma asignado: solo se conoce el de quienes publicaron en esas horas.
- Son dos días seguidos de Navidad, no una semana normal.
- El orden entre catalán y gallego no es firme: son grupos chicos y cambió según el día.
- Los números de idiomas distintos no se comparan directo para decir cuál está "más aislado": dependen del tamaño de cada grupo.
- Hubo 21 cortes de conexión el 26 y 26 el 25. El programa retomó donde iba; al volver a bajar los minutos alrededor del hueco más largo de cada hora (4.2 segundos como máximo), los datos fueron idénticos.

## Privacidad
- No se guardaron textos, nombres ni usuarios. Cada cuenta se cambió por un código.
- **Los datos de las cuentas no están en este repositorio**, porque con quién interactúa alguien puede delatarlo aunque su nombre no aparezca.
- Solo se publican totales por idioma, sin grupos de menos de 20 cuentas. `totales_por_idioma.csv` tampoco incluye idiomas con menos de 20 contactos vistos con el español. En la gráfica 3D cada punto son 20 cuentas.

## Cómo repetirlo
Requiere Python 3.11 o más nuevo.

```
python3 -m venv ~/.venvs/bluesky
~/.venvs/bluesky/bin/pip install -r requirements.txt
~/.venvs/bluesky/bin/python recolectar.py --minutos 60 --desde "AAAA-MM-DD 09:00"
```

Hay que correr `recolectar.py` una vez por cada hora (9:00, 15:00 y 21:00), una después de otra. Bluesky solo guarda unas 37 horas hacia atrás, así que ya no se pueden bajar los mismos días: habría que cambiar las fechas en el código.

| Archivo | Qué hace |
|---|---|
| `recolectar.py` | Guarda quién interactúa con quién, con códigos en lugar de cuentas |
| `aislamiento.py` | Compara los contactos vistos con los del azar |
| `comunidades.py` | Busca comunidades sin usar el idioma |
| `pruebas.py` | Repite todo cambiando una cosa a la vez |
| `grafica.py`, `grafica_3d.py` | Hacen las dos gráficas; `grafica.py` también crea la tabla de totales |
| `totales_por_idioma.csv` | Contactos vistos y esperados del español con cada idioma; cada par se cuenta una vez |

## Créditos
- Proyecto de referencia: [bluesky, de DylanTombs](https://github.com/DylanTombs/data-science-projects/tree/main/bluesky) (licencia MIT). No se usó su código.
- Hecho con ayuda de Claude Code.

## Licencia
[MIT](LICENSE)
