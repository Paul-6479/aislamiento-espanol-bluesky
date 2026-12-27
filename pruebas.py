"""
Etapa 6: intenta tumbar el resultado cambiando una sola cosa a la vez.

Uso:  python pruebas.py aislamiento     (regla B, día 25 y todos los pares)
      python pruebas.py comunidades     (semillas nuevas, día 25 y regla B)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

import pandas as pd

import aislamiento
from aislamiento import CARPETA, HORAS, MINIMO, idioma_por_cuenta, leer, medir, pares_unicos, tabla
from comunidades import buscar, mostrar, revisar

DIA_26, DIA_25 = datetime(2026, 12, 26), datetime(2026, 12, 25)
BARAJADAS = 100
SIN = "sin_idioma"
PROCESOS = 3     # pocas a la vez, para no llenar la memoria


def idioma_regla_b(publi):
    """Regla B: al menos 2 publicaciones con idioma claro y 80% o más en ese idioma."""
    veces = publi.dropna(subset=["idioma"]).groupby(["cuenta", "idioma"]).size()
    total = veces.groupby("cuenta").transform("sum")
    return veces[(total >= 2) & (veces / total >= 0.8)].reset_index().set_index("cuenta")["idioma"]


def reportar(nombre, inter, idioma):
    """Mide una prueba y dice si aguantó según la regla fijada."""
    visto, azar, idiomas, tamano, _, t = medir(inter, idioma, BARAJADAS)
    r = tabla(visto, azar, idiomas, tamano)
    print(f"\n=== {nombre}: {t['usados']:,} pares usados de {t['pares']:,}")

    con_es = r[(r["idioma_1"] == "es") | (r["idioma_2"] == "es")].copy()
    con_es["con"] = con_es["idioma_1"].where(con_es["idioma_1"] != "es", con_es["idioma_2"])
    con_es["cuentas"] = con_es["cuentas_1"].where(con_es["idioma_1"] != "es", con_es["cuentas_2"])
    fila = con_es.set_index("con")
    aguanta = (fila.loc["es", "vistos"] > fila.loc["es", "azar_max"]
               and fila.loc["en", "vistos"] < fila.loc["en", "azar_min"])
    print("AGUANTA" if aguanta else "NO AGUANTA")

    # Español, inglés y los 4 idiomas que más se conectan con el español
    otros = con_es[~con_es["con"].isin(["es", "en"])].nlargest(4, "vistos_entre_esperados")
    ver = pd.concat([con_es[con_es["con"].isin(["es", "en"])], otros])
    ver["vistos"] = ver["vistos"].map(lambda v: f"{v:,}" if v >= MINIMO else f"<{MINIMO}")
    print(ver[["con", "cuentas", "vistos", "esperados", "azar_min", "azar_max",
               "vistos_entre_esperados"]].to_string(index=False), flush=True)
    r.insert(0, "prueba", nombre)
    return r


def probar_aislamiento():
    aislamiento.PROCESOS = PROCESOS
    inter, publi, _ = leer(DIA_26, HORAS)
    cuentas = pd.unique(inter[["origen", "destino"]].to_numpy().ravel())
    regla_a, regla_b = idioma_por_cuenta(publi), idioma_regla_b(publi)
    for nombre, regla in (("A", regla_a), ("B", regla_b)):
        falta = (~pd.Index(cuentas).isin(regla.index)).mean()
        print(f"Día 26, regla {nombre}: {falta:.0%} de las cuentas sin idioma asignado")
    todo = [reportar("Regla B, día 26", inter, regla_b)]

    inter_25, publi_25, _ = leer(DIA_25, HORAS)
    todo.append(reportar("Día 25, regla A", inter_25, idioma_por_cuenta(publi_25)))

    # Todos los pares: las cuentas sin idioma entran como un grupo más
    con_todas = regla_a.reindex(cuentas).fillna(SIN)
    todo.append(reportar("Todos los pares, día 26", inter, con_todas))
    pd.concat(todo).to_csv(CARPETA / "pruebas_aislamiento.csv", index=False)     # solo totales


def probar_comunidades():
    for nombre, dia, semillas in (("Día 26, semillas nuevas", DIA_26, range(10, 20)),
                                  ("Día 25", DIA_25, range(10))):
        inter, publi, _ = leer(dia, HORAS)
        numeros, cuentas = pd.factorize(pares_unicos(inter)[["x", "y"]].to_numpy().ravel())
        trabajos = [(numeros.reshape(-1, 2), len(cuentas), s, False) for s in semillas]
        with ProcessPoolExecutor(PROCESOS) as procesos:
            grupos = list(procesos.map(buscar, trabajos))
        # Las mismas comunidades se revisan con las dos reglas de idioma
        for letra, regla in (("A", idioma_por_cuenta), ("B", idioma_regla_b)):
            idioma = pd.Series(cuentas).map(regla(publi))
            con_idioma, es = idioma.notna().to_numpy(), (idioma == "es").to_numpy()
            print(f"\n=== {nombre}, regla {letra}")
            for k in (20, 50, 100):
                resultados = [revisar(g, es, con_idioma, k)[0] for g in grupos]
                veces = sum(r["de_espanol"] > 0 for r in resultados)
                print(f"k = {k}: aparece en {veces} de {len(grupos)} semillas", flush=True)
                if k == MINIMO:
                    for s, r in zip(semillas, resultados):
                        mostrar(f"  semilla {s}", r)


if __name__ == "__main__":
    {"aislamiento": probar_aislamiento, "comunidades": probar_comunidades}[sys.argv[1]]()
