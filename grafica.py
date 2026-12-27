"""
Gráfica final: de cada 100 contactos de las cuentas de español, con qué idioma son
y con cuál serían si se repartieran al azar. Solo usa totales por idioma.

Uso:  python grafica.py     (antes hay que correr aislamiento.py)
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from aislamiento import CARPETA, MINIMO

AZUL, GRIS = "#257de0", "#a3a3a3"          # azul = lo visto, gris = la referencia del azar
TINTA, TINTA_SUAVE = "#191919", "#666666"
NOMBRES = {"es": "Español", "en": "Inglés", "ca": "Catalán", "gl": "Gallego"}
SALIDA = Path(__file__).parent / "grafica_final.png"
TOTALES = Path(__file__).parent / "totales_por_idioma.csv"


def leer_espanol():
    """Totales del español con cada idioma, en las 3 horas del día principal."""
    t = pd.read_csv(CARPETA / "aislamiento_2026-12-26.csv")
    t = t[(t["periodo"] == "las 3 horas") & ((t["idioma_1"] == "es") | (t["idioma_2"] == "es"))].copy()
    assert t[["cuentas_1", "cuentas_2"]].min().min() >= MINIMO, "hay un grupo demasiado chico"
    t["con"] = t["idioma_1"].where(t["idioma_1"] != "es", t["idioma_2"])
    t["cuentas"] = t["cuentas_1"].where(t["idioma_1"] != "es", t["cuentas_2"])
    return t


def guardar_totales(t):
    """Tabla que sí se publica: sin idiomas de menos de 20 cuentas ni cruces de menos de 20 contactos."""
    publicar = t[(t["cuentas"] >= MINIMO) & (t["vistos"] >= MINIMO)].sort_values("vistos", ascending=False)
    publicar = publicar[["con", "cuentas", "vistos", "esperados", "vistos_entre_esperados"]]
    publicar.rename(columns={"con": "idioma"}).to_csv(TOTALES, index=False)


def preparar(t):
    """Suma los contactos de las cuentas de español por idioma, en porcentaje."""
    con = t["con"]
    suma = t.groupby(con.map(NOMBRES).fillna("Los demás"))[["vistos", "esperados"]].sum()
    # Un contacto español-español es de DOS cuentas de español, así que cuenta para ambas.
    # Así los dos totales son iguales, y vistos / azar da lo mismo con barras o con contactos.
    suma.loc["Español"] *= 2
    suma["veces"] = suma["vistos"] / suma["esperados"]
    suma[["vistos", "esperados"]] *= 100 / suma[["vistos", "esperados"]].sum()
    return suma.loc[[*NOMBRES.values(), "Los demás"]]


def numero(v):
    """Redondea a entero; con un decimal si es chico."""
    return "menos de 0.1" if v < 0.1 else f"{v:.0f}" if v >= 10 else f"{v:.1f}"


def main():
    t = leer_espanol()
    guardar_totales(t)
    d = preparar(t)
    print(d.round(2).to_string())
    plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    figura, eje = plt.subplots(figsize=(10, 6.6), dpi=200)
    figura.subplots_adjust(left=0.12, right=0.80, top=0.80, bottom=0.24)

    alto = 0.32
    for y, (_, f) in enumerate(d.iterrows()):
        for valor, color, lugar in ((f["vistos"], AZUL, y - 0.18), (f["esperados"], GRIS, y + 0.18)):
            eje.barh(lugar, valor, alto, color=color)
            eje.text(valor + 1, lugar, numero(valor), va="center", fontsize=11, color=TINTA)
        # A la derecha: vistos entre esperados
        veces = f"{f['veces']:.0f}" if f["veces"] >= 10 else f"{f['veces']:.2f}"
        eje.text(1.13, y, veces, transform=eje.get_yaxis_transform(), ha="center", va="center",
                 fontsize=15, fontweight="bold", color=TINTA)
    eje.text(1.13, -0.72, "Vistos / azar\n(1 = igual)", transform=eje.get_yaxis_transform(), ha="center",
             va="center", fontsize=10, color=TINTA_SUAVE)

    eje.set_yticks(range(len(d)), d.index, fontsize=12.5, color=TINTA)
    eje.invert_yaxis()
    eje.set_xlim(0, 100)
    eje.set_xlabel("De cada 100 contactos de las cuentas de español, vistos desde cada cuenta", fontsize=10.5, color=TINTA_SUAVE)
    eje.tick_params(axis="both", length=0)
    eje.tick_params(axis="x", colors=TINTA_SUAVE)
    eje.grid(axis="x", color="#e8e8e8", linewidth=0.8)
    eje.set_axisbelow(True)
    eje.spines[:].set_visible(False)

    figura.text(0.03, 0.945, "¿Con quién se conectan las cuentas de español en Bluesky?",
                fontsize=17, fontweight="bold", color=TINTA)
    figura.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=AZUL), plt.Rectangle((0, 0), 1, 1, color=GRIS)],
                  labels=["Lo que vimos", "Lo que saldría por azar"], loc="upper left",
                  bbox_to_anchor=(0.022, 0.925), ncol=2, frameon=False, fontsize=11.5, labelcolor=TINTA)
    figura.text(0.03, 0.025,
                "Visto desde cada cuenta = un contacto español-español cuenta para las dos. "
                "Si cada par se cuenta una vez, son 59 de cada 100 (1.1 por azar).\n"
                "Datos: 3 horas del sábado 26 de diciembre de 2026 (9:00, 15:00 y 21:00, UTC-6). "
                "Contacto = par de cuentas que interactuó al menos una vez.\n"
                "Azar = promedio de 100 repartos donde cada cuenta conserva cuántos contactos tiene. "
                "Solo pares con idioma conocido en ambas cuentas;\n"
                "el 77% de las cuentas no tiene idioma asignado. No incluye idiomas con menos de 20 cuentas.",
                fontsize=8.5, color=TINTA_SUAVE, linespacing=1.4)
    figura.savefig(SALIDA, facecolor="white")
    print(f"Guardada en {SALIDA}")


if __name__ == "__main__":
    main()
