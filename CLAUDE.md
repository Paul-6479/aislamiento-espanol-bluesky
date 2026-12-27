# Proyecto: ¿Qué tan aislada está la comunidad en español de Bluesky?

## Pregunta que quiero responder
¿Las cuentas que publican en español interactúan sobre todo entre ellas?
¿Con qué otro idioma se conectan más, comparado con lo que saldría por azar?

El proyecto termina cuando pueda contestar esto con números y una gráfica.
Nada de dashboards, videos 3D ni páginas web.

## Cómo quiero que trabajes conmigo
- Soy estudiante y quiero aprender: explica qué haces y por qué, breve y sin tecnicismos.
- Haz un solo paso a la vez. Al terminar, detente y espera mi visto bueno.
- Antes de escribir código, dime tu plan en máximo 5 líneas.
- Comenta todo el código en español.
- Las decisiones de análisis las tomo yo: dame 2 opciones con ventajas y desventajas.
- No inventes datos. Si algo falla, muéstrame el error.
- Al cerrar cada etapa, hazme 2 preguntas para comprobar que la entendí.

## Privacidad (no se negocia)
- Los datos viven en `~/datos-bluesky/`, fuera del proyecto. Nunca subirlos a GitHub,
  ni la base `bluesky.db` ni `clave.txt`.
- No guardar textos, nombres ni usuarios. Las cuentas se guardan como código.
- El código no las vuelve anónimas del todo: con quién interactúa alguien puede delatarlo.
  Por eso solo se publican totales por grupo, nunca cuentas ni grupos de menos de 20.
- En la gráfica no se señala ninguna cuenta individual.
- Al terminar el proyecto, recordarme borrar `~/datos-bluesky/`.

## Datos técnicos
- Python 3.11 o más nuevo, con el entorno en `~/.venvs/bluesky` (fuera del proyecto, por iCloud).
- Librerías: websockets, numpy, pandas, matplotlib, python-igraph, leidenalg.
- `recolectar.py` ya está probado con datos reales. Guarda en SQLite dos tablas:
  - `interacciones` (id, tiempo_us, origen, destino, tipo): me_gusta, compartir, respuesta
  - `publicaciones` (id, tiempo_us, cuenta, idioma): idioma vacío si no declara uno solo
- El idioma lo declara la app de cada quien, así que puede estar mal.
- Usa Jetstream v1. Bluesky recomienda v2 para proyectos nuevos, pero su formato es otro:
  no cambiarlo sin avisarme.
- Proyecto de referencia: https://github.com/DylanTombs/data-science-projects/tree/main/bluesky
  (licencia MIT). Si se usa código suyo, dar crédito en el README.

## Comprobaciones obligatorias
- **Comparar siempre contra el azar.** La mayoría publica en inglés, así que casi cualquiera
  tendrá muchos contactos en inglés. Lo que importa es: contactos vistos / contactos
  esperados si cada cuenta conservara cuántos tiene pero se repartieran al azar.
- Contar cada par de cuentas una sola vez, aunque interactúen muchas veces.
- Decir siempre cuántas cuentas NO tienen idioma conocido: son la mayoría.
- Repetir la búsqueda de comunidades con varias semillas y varios tamaños mínimos (k).
  Si el resultado cambia, no es firme.
- No llamar "español" a una comunidad sin revisar cuántas de sus cuentas tienen idioma.
- Reportar cortes de conexión y huecos de tiempo.
- Las reglas (cuándo una cuenta "es de español", el k) se fijan ANTES de ver el resultado final.

## Reglas fijadas (antes de ver resultados)
- **Idioma de una cuenta, regla principal (A), fijada el 2026-12-26:** al menos 1 publicación
  con idioma claro, y más de la mitad de ellas en ese idioma. Igual para todos los idiomas.
- **Regla estricta (B), solo para la etapa 6:** al menos 2 publicaciones con idioma claro,
  y 80% o más en ese idioma.
- Las que no cumplan quedan "sin idioma asignado", y siempre se dice cuántas son.
- **Día principal, fijado el 2026-12-26:** sábado 26 de diciembre de 2026, 1 hora desde las
  9:00, 15:00 y 21:00 (UTC-6). Con estos datos se responde la pregunta.
- **Día extra, solo para comparar en la etapa 6:** 25 de diciembre, mismas horas. Es Navidad,
  un día poco típico. Está en la misma base: separar siempre por fecha con `tiempo_us`.
- **Azar, fijado el 2026-12-27 antes de ver resultados:** solo pares únicos con idioma conocido en
  las dos cuentas, 100 barajadas, cada cuenta conserva cuántos contactos tiene. Se mide con las 3 horas
  juntas y también cada hora por separado. Usar todos los pares queda para la etapa 6.
- **Comunidades, fijado antes de ver resultados:** red con todas las cuentas del día principal, sin
  usar el idioma. Leiden con 10 semillas. Tamaño mínimo k = 20, y se repite con 50 y 100.
  - Una comunidad es "de español" solo si al menos 20 de sus cuentas tienen idioma conocido y más
    de la mitad de esas son de español.
  - El resultado es firme si aparece una así en al menos 9 de las 10 semillas.
- **Etapa 6, fijado antes de ver resultados:** cambiar una sola cosa a la vez (regla B, día 25, todos
  los pares, otras 10 semillas). El resultado aguanta si en cada prueba español-español supera a todas
  las barajadas y español-inglés queda debajo de todas. Siempre se reportan los números.
  - Revisar también si el catalán sigue siendo el que más se conecta con el español.
- **Gráficas, decidido en la etapa 7:** son dos. `grafica_final.png` (barras) es la principal y
  `grafica_3d.png` es la portada del README. En la 3D cada punto son 20 cuentas, nunca una.

## Etapas
1. [x] Recolectar 3 minutos y entender qué se guardó
2. [x] Decidir cuándo una cuenta cuenta como "de español"
3. [x] Recolectar en serio: 1 hora en 3 horarios distintos
4. [x] Medir el aislamiento contra el azar
5. [x] Buscar comunidades y ver si aparece una en español sin decirle el idioma
6. [x] Poner a prueba: otro horario, otras semillas, otra regla de idioma
7. [x] Gráfica final y conclusión (la conclusión la escribo yo)
8. [x] README y subir a GitHub
