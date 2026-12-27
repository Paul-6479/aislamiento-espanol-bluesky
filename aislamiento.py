"""
Mide si las cuentas "de español" se conectan entre ellas más de lo que saldría por azar.

Contacto = par de cuentas que interactuó al menos una vez (se cuenta una sola vez).
Azar     = cada cuenta conserva cuántos contactos tiene, pero se baraja con quién.
Solo usa pares donde se conoce el idioma de las dos cuentas (regla A).
Uso:  python aislamiento.py --barajadas 100
"""
import argparse
import random
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import igraph
import numpy as np
import pandas as pd

CARPETA = Path.home() / "datos-bluesky"
HORAS = (9, 15, 21)     # UTC-6; cada una dura 60 minutos
MINIMO = 20             # nunca se muestran grupos más chicos que esto
PROCESOS = 6            # cuántas barajadas se hacen a la vez


def leer(dia, horas):
    """Lee interacciones y publicaciones de esas horas."""
    inicios = [round(datetime(dia.year, dia.month, dia.day, h).timestamp() * 1e6) for h in horas]
    donde = " OR ".join(f"(tiempo_us >= {a} AND tiempo_us < {a + 3_600_000_000})" for a in inicios)
    # mode=ro: solo lectura, así es imposible dañar los datos
    base = sqlite3.connect(f"file:{CARPETA}/bluesky.db?mode=ro", uri=True)
    inter = pd.read_sql(f"SELECT tiempo_us, origen, destino FROM interacciones WHERE {donde}", base)
    publi = pd.read_sql(f"SELECT cuenta, idioma FROM publicaciones WHERE {donde}", base)
    base.close()
    return inter, publi, inicios


def idioma_por_cuenta(publi):
    """Regla A: al menos 1 publicación con idioma claro y más de la mitad en ese idioma."""
    veces = publi.dropna(subset=["idioma"]).groupby(["cuenta", "idioma"]).size()
    parte = veces / veces.groupby("cuenta").transform("sum")
    return parte[parte > 0.5].reset_index().set_index("cuenta")["idioma"]


def pares_unicos(inter):
    """Cada par de cuentas una sola vez, sin importar quién empezó ni cuántas veces."""
    primero = inter["origen"].where(inter["origen"] < inter["destino"], inter["destino"])
    segundo = inter["destino"].where(inter["origen"] < inter["destino"], inter["origen"])
    return pd.DataFrame({"x": primero, "y": segundo}).drop_duplicates()


def contar(aristas, grupo, n):
    """Tabla con cuántos contactos hay entre cada par de idiomas."""
    a, b = grupo[aristas[:, 0]], grupo[aristas[:, 1]]
    tabla = np.bincount(np.minimum(a, b) * n + np.maximum(a, b), minlength=n * n).reshape(n, n)
    return np.maximum(tabla, tabla.T)     # se lee igual en los dos sentidos


def barajar(trabajo):
    """Intercambia contactos al azar. Cada cuenta termina con los mismos que tenía."""
    aristas, grupo, n, semilla = trabajo
    random.seed(semilla)     # la misma semilla da siempre el mismo resultado
    red = igraph.Graph(n=len(grupo), edges=aristas)
    red.rewire(n=10 * len(aristas))     # 10 intentos de intercambio por contacto
    nuevas = np.array(red.get_edgelist())
    # Comprobaciones: nadie ganó ni perdió contactos, y no hay pares repetidos
    antes, ahora = (np.bincount(e.ravel(), minlength=len(grupo)) for e in (aristas, nuevas))
    assert (antes == ahora).all() and red.is_simple(), "la barajada cambió los contactos"
    return contar(nuevas, grupo, n)


def medir(inter, idioma, barajadas):
    """Devuelve lo visto, todas las barajadas, los idiomas y los totales del periodo."""
    pares = pares_unicos(inter)
    todas = pd.unique(pares[["x", "y"]].to_numpy().ravel())
    sin_idioma = int((~pd.Index(todas).isin(idioma.index)).sum())
    usados = pares[pares["x"].isin(idioma.index) & pares["y"].isin(idioma.index)]

    # Se cambia cada cuenta y cada idioma por un número, para calcular rápido
    numeros, cuentas = pd.factorize(usados[["x", "y"]].to_numpy().ravel())
    aristas = numeros.reshape(-1, 2)
    grupo, idiomas = pd.factorize(idioma.loc[cuentas], sort=True)
    n = len(idiomas)

    trabajos = [(aristas, grupo, n, semilla) for semilla in range(barajadas)]
    with ProcessPoolExecutor(PROCESOS) as grupo_procesos:
        azar = np.array(list(grupo_procesos.map(barajar, trabajos)))
    totales = {"cuentas": len(todas), "sin_idioma": sin_idioma, "pares": len(pares), "usados": len(usados)}
    return contar(aristas, grupo, n), azar, list(idiomas), np.bincount(grupo, minlength=n), \
        np.bincount(grupo, weights=np.bincount(aristas.ravel()), minlength=n), totales


def tabla(visto, azar, idiomas, tamano):
    """Una fila por par de idiomas. Se quitan idiomas de menos de 20 cuentas."""
    filas = []
    for i, a in enumerate(idiomas):
        for j in range(i, len(idiomas)):
            if min(tamano[i], tamano[j]) < MINIMO:
                continue
            esperado = azar[:, i, j].mean()
            filas.append({"idioma_1": a, "idioma_2": idiomas[j], "cuentas_1": tamano[i], "cuentas_2": tamano[j],
                          "vistos": visto[i, j], "esperados": round(esperado, 1),
                          "azar_min": azar[:, i, j].min(), "azar_max": azar[:, i, j].max(),
                          "vistos_entre_esperados": round(visto[i, j] / esperado, 2) if esperado else None})
    return pd.DataFrame(filas)


def main():
    opciones = argparse.ArgumentParser(description="Contactos vistos contra contactos por azar")
    opciones.add_argument("--dia", type=datetime.fromisoformat, default=datetime(2026, 12, 26))
    opciones.add_argument("--barajadas", type=int, default=100)
    opciones.add_argument("--solo-probar", action="store_true", help="comprueba el método sin enseñar resultados")
    a = opciones.parse_args()

    inter, publi, inicios = leer(a.dia, HORAS)
    idioma = idioma_por_cuenta(publi)     # se decide con las tres horas juntas
    periodos = {"las 3 horas": inter}
    for h, inicio in zip(HORAS, inicios):
        periodos[f"{h}:00"] = inter[(inter["tiempo_us"] >= inicio) & (inter["tiempo_us"] < inicio + 3_600_000_000)]

    todo = []
    for nombre, datos in periodos.items():
        visto, azar, idiomas, tamano, grados, t = medir(datos, idioma, a.barajadas)
        print(f"\n=== {nombre}: {t['usados']:,} pares usados de {t['pares']:,}. "
              f"Sin idioma asignado: {t['sin_idioma']:,} de {t['cuentas']:,} cuentas "
              f"({t['sin_idioma'] / t['cuentas']:.0%})", flush=True)
        if a.solo_probar:
            # El azar debe parecerse a la fórmula teórica: contactos de A x contactos de B / total
            i, j = np.argsort(grados)[-2:]
            teoria = grados[i] * grados[j] / grados.sum()
            print(f"Prueba con los 2 idiomas más grandes: azar / fórmula = {azar[:, i, j].mean() / teoria:.3f}")
            continue
        resultado = tabla(visto, azar, idiomas, tamano)
        resultado.insert(0, "periodo", nombre)
        todo.append(resultado)

        es = resultado[(resultado["idioma_1"] == "es") | (resultado["idioma_2"] == "es")].copy()
        es["con"] = es["idioma_1"].where(es["idioma_1"] != "es", es["idioma_2"])
        es = es[es["esperados"] >= MINIMO].sort_values("vistos_entre_esperados", ascending=False)
        es["vistos"] = es["vistos"].map(lambda v: f"{v:,}" if v >= MINIMO else f"<{MINIMO}")
        print("Español con cada idioma (solo si por azar se esperan 20 contactos o más):")
        print(es[["con", "vistos", "esperados", "azar_min", "azar_max", "vistos_entre_esperados"]].to_string(index=False))
        propios = resultado[(resultado["idioma_1"] == resultado["idioma_2"]) & (resultado["esperados"] >= MINIMO)]
        print("Cada idioma consigo mismo:")
        print(propios[["idioma_1", "cuentas_1", "vistos", "esperados", "vistos_entre_esperados"]].to_string(index=False))

    if todo:
        salida = CARPETA / f"aislamiento_{a.dia:%Y-%m-%d}.csv"     # solo totales por idioma
        pd.concat(todo).to_csv(salida, index=False)
        print(f"\nTabla completa en {salida}")


if __name__ == "__main__":
    main()
