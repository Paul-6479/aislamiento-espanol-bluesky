"""
Versión 3D: el español al centro y una nube por idioma sobre una cuadrícula oscura.

- Cada punto son 20 cuentas (nunca una sola). Su lugar dentro de la nube es decorativo.
- La distancia del centro de cada nube al español sale de vistos / esperados:
  dentro del anillo hay más contacto que por azar, y fuera hay menos.
- El ángulo solo sirve para que no se encimen: no significa nada.
Uso:  python grafica_3d.py     (antes hay que correr aislamiento.py)
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from aislamiento import CARPETA, MINIMO

# idioma: (nombre, ángulo en el piso)
IDIOMAS = {"es": ("Español", 0), "ca": ("Catalán", 335), "gl": ("Gallego", 115), "en": ("Inglés", 185),
           "pt": ("Portugués", 118), "fr": ("Francés", 62), "ja": ("Japonés", 5), "de": ("Alemán", 268)}
# Color solo para los protagonistas; los demás en gris, y todos llevan su nombre
COLORES = {"es": "#338ced", "ca": "#e76624", "gl": "#00a888"}
GRIS, FONDO, LINEA = "#8a8f98", "#12151c", "#2b3140"
SALIDA = Path(__file__).parent / "grafica_3d.png"


def leer_tabla():
    """Cuentas de cada idioma y sus contactos con el español: vistos / esperados."""
    t = pd.read_csv(CARPETA / "aislamiento_2026-12-26.csv")
    t = t[(t["periodo"] == "las 3 horas") & ((t["idioma_1"] == "es") | (t["idioma_2"] == "es"))]
    datos = {}
    for f in t.itertuples():
        otro, cuentas = (f.idioma_2, f.cuentas_2) if f.idioma_1 == "es" else (f.idioma_1, f.cuentas_1)
        if otro in IDIOMAS:
            assert cuentas >= MINIMO, "hay un grupo demasiado chico"
            datos[otro] = (cuentas, f.vistos / f.esperados)
    return datos


def distancia(veces, mayor):
    """Escala logarítmica: cada vez que el contacto baja a la mitad, se aleja lo mismo."""
    return 3.6 + 1.9 * np.log2(mayor / veces)


def main():
    datos = leer_tabla()
    mayor = max(v for i, (_, v) in datos.items() if i != "es")
    anillo = distancia(1, mayor)
    figura = plt.figure(figsize=(12, 8.8), dpi=200, facecolor=FONDO)
    plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    eje = figura.add_axes([0, 0, 1, 1], projection="3d", facecolor=FONDO, computed_zorder=False)
    eje.set_proj_type("ortho")     # vista isométrica: sin perspectiva
    eje.view_init(elev=30, azim=45)
    eje.set_axis_off()

    # Cuadrícula del piso y anillo de "igual que el azar"
    lado = 20
    for m in np.linspace(-lado, lado, 21):
        eje.plot([m, m], [-lado, lado], [0, 0], color=LINEA, lw=.7, zorder=1, clip_on=False)
        eje.plot([-lado, lado], [m, m], [0, 0], color=LINEA, lw=.7, zorder=1, clip_on=False)
    vuelta = np.linspace(0, 2 * np.pi, 200)
    eje.plot(anillo * np.cos(vuelta), anillo * np.sin(vuelta), 0, color="#e8ebf0", lw=1.3, ls=(0, (5, 4)),
             zorder=2, clip_on=False)

    azar = np.random.default_rng(7)
    lugar = {}
    for i, (cuentas, veces) in datos.items():
        d, ang = 0 if i == "es" else distancia(veces, mayor), np.radians(IDIOMAS[i][1])
        lugar[i] = (d * np.cos(ang), d * np.sin(ang))
    for orden, i in enumerate(sorted(datos, key=lambda k: sum(lugar[k]))):     # de atrás hacia adelante
        cuentas, veces = datos[i]
        (x, y), n, color = lugar[i], cuentas // MINIMO, COLORES.get(i, GRIS)
        radio = 0.25 * np.cbrt(n)     # el volumen crece con el número de cuentas
        # Puntos repartidos parejo dentro de una esfera centrada en el piso (así su lugar se ve exacto)
        v = azar.normal(size=(n, 3))
        v *= (radio * azar.random(n) ** (1 / 3) / np.linalg.norm(v, axis=1))[:, None]
        if n == 1:
            v[:] = 0
        eje.scatter(x + v[:, 0], y + v[:, 1], v[:, 2], s=13 if n > 1 else 26, color=color,
                    alpha=.9 if i in COLORES else .5, linewidths=0, depthshade=False, zorder=3 + orden, clip_on=False)
        # Etiqueta flotante con una línea hasta su nube
        alto = radio + (4.2 if i == "es" else 1.3)
        eje.plot([x, x], [y, y], [radio, alto], color="#c9ced8", lw=.8, zorder=30, clip_on=False)
        dato = f"{veces:.0f} veces" if veces >= 10 else f"{veces:.2f} veces"
        eje.text(x, y, alto, f"{IDIOMAS[i][0]}\n{dato}", color="white", fontsize=11, fontweight="bold", ha="center",
                 va="bottom", zorder=31 + orden, bbox={"boxstyle": "round,pad=.35", "fc": "#1d2330", "ec": color, "lw": 1.2})
        print(f"{IDIOMAS[i][0]}: {n} puntos, {veces:.2f} veces, distancia {np.hypot(x, y):.1f} (anillo {anillo:.1f})")
    eje.set_xlim(-lado, lado); eje.set_ylim(-lado, lado); eje.set_zlim(-lado / 2, lado / 2)
    eje.set_box_aspect((2, 2, 1), zoom=1.5)

    figura.text(.03, .945, "¿Con quién se conectan las cuentas de español en Bluesky?", color="white",
                fontsize=19, fontweight="bold")
    figura.text(.03, .885, "Número = contactos con el español, comparados con el azar.\n"
                "Anillo punteado = igual que el azar (1 vez). Adentro hay más contacto; afuera, menos.",
                color="#b4bac6", fontsize=12, linespacing=1.4)
    figura.text(.03, .025,
                "Cada punto = 20 cuentas; su lugar dentro de la nube es decorativo. Lo que importa es la distancia del centro "
                "de cada nube al español, no la dirección.\n"
                "Datos: 3 horas del sábado 26 de diciembre de 2026. Solo pares con idioma conocido en ambas cuentas; "
                "el 77% de las cuentas no tiene idioma asignado.",
                color="#a3a9b5", fontsize=9.5, linespacing=1.5)
    figura.savefig(SALIDA, facecolor=FONDO)
    print(f"Guardada en {SALIDA}")


if __name__ == "__main__":
    main()
