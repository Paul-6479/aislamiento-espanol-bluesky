"""
Busca comunidades usando solo quién interactúa con quién, sin decirle el idioma.
Al final revisa si alguna resultó ser "de español".

Uso:  python comunidades.py --semillas 10
"""
import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

import igraph
import leidenalg
import numpy as np
import pandas as pd

from aislamiento import HORAS, MINIMO, idioma_por_cuenta, leer, pares_unicos

TAMANOS = (20, 50, 100)     # k: se ignoran las comunidades más chicas que esto
PROCESOS = 3                # búsquedas a la vez (pocas, para no llenar la memoria)


def buscar(trabajo):
    """Devuelve a qué comunidad pertenece cada cuenta. Aquí NO entra el idioma."""
    aristas, n, semilla, al_azar = trabajo
    red = igraph.Graph(n=n, edges=aristas)
    if al_azar:
        # Red de control: cada cuenta conserva cuántos contactos tiene, pero no con quién
        random.seed(semilla)
        red.rewire(n=10 * len(aristas))
    grupos = leidenalg.find_partition(red, leidenalg.ModularityVertexPartition, seed=semilla)
    return np.array(grupos.membership)


def revisar(miembros, es, con_idioma, k):
    """Aplica las reglas fijadas y resume las comunidades "de español"."""
    tamano = np.bincount(miembros)
    conocidas = np.bincount(miembros, weights=con_idioma)
    espanol = np.bincount(miembros, weights=es)
    # Al menos k cuentas, al menos 20 con idioma, y más de la mitad de esas en español
    cumple = (tamano >= k) & (conocidas >= 20) & (espanol > conocidas / 2)
    dentro = cumple[miembros]
    return {"comunidades": int((tamano >= k).sum()), "de_espanol": int(cumple.sum()),
            "cuentas": int(dentro.sum()), "con_idioma": int(conocidas[cumple].sum()),
            "en_espanol": int(espanol[cumple].sum()),
            "parte_del_total_es": espanol[cumple].sum() / es.sum()}, dentro


def mostrar(nombre, r):
    """Una línea por búsqueda, solo con totales."""
    texto = f"{nombre}: {r['comunidades']:,} comunidades, {r['de_espanol']} de español"
    if r["de_espanol"]:
        texto += (f" | {r['cuentas']:,} cuentas, {r['con_idioma']:,} con idioma "
                  f"({r['con_idioma'] / r['cuentas']:.0%}), de ellas {r['en_espanol'] / r['con_idioma']:.0%} en español"
                  f" | reúne el {r['parte_del_total_es']:.0%} de las cuentas de español")
    print(texto, flush=True)


def main():
    opciones = argparse.ArgumentParser(description="Busca comunidades sin usar el idioma")
    opciones.add_argument("--dia", type=datetime.fromisoformat, default=datetime(2026, 12, 26))
    opciones.add_argument("--semillas", type=int, default=10)
    a = opciones.parse_args()

    inter, publi, _ = leer(a.dia, HORAS)
    pares = pares_unicos(inter)
    numeros, cuentas = pd.factorize(pares[["x", "y"]].to_numpy().ravel())
    aristas = numeros.reshape(-1, 2)
    print(f"Red: {len(cuentas):,} cuentas y {len(aristas):,} pares", flush=True)

    # Primero las comunidades (10 semillas reales y 2 de control)...
    trabajos = [(aristas, len(cuentas), s, False) for s in range(a.semillas)]
    trabajos += [(aristas, len(cuentas), s, True) for s in range(2)]
    with ProcessPoolExecutor(PROCESOS) as procesos:
        grupos = list(procesos.map(buscar, trabajos))
    reales, control = grupos[:a.semillas], grupos[a.semillas:]

    # ...y hasta ahora se mira el idioma
    idioma = pd.Series(cuentas).map(idioma_por_cuenta(publi))
    con_idioma, es = idioma.notna().to_numpy(), (idioma == "es").to_numpy()
    print(f"Sin idioma asignado: {(~con_idioma).sum():,} ({(~con_idioma).mean():.0%}). "
          f"De español: {es.sum():,}, el {es.sum() / con_idioma.sum():.1%} de las que tienen idioma")

    for k in TAMANOS:
        print(f"\n=== Tamaño mínimo k = {k}")
        resultados = [revisar(g, es, con_idioma, k) for g in reales]
        for s, (r, _) in enumerate(resultados):
            mostrar(f"semilla {s}", r)
        veces = sum(r["de_espanol"] > 0 for r, _ in resultados)
        print(f"Aparece en {veces} de {a.semillas} semillas")
        for s, g in enumerate(control):
            mostrar(f"control al azar {s}", revisar(g, es, con_idioma, k)[0])

    # ¿Son las mismas cuentas en cada semilla? 100% = idénticas
    dentro = [d for _, d in (revisar(g, es, con_idioma, MINIMO) for g in reales)]
    parecido = [(x & y).sum() / max((x | y).sum(), 1) for i, x in enumerate(dentro) for y in dentro[i + 1:]]
    if parecido:
        print(f"\nCuentas en común entre semillas: {np.mean(parecido):.0%} en promedio "
              f"(de {min(parecido):.0%} a {max(parecido):.0%})")

    # Qué otros idiomas hay dentro, en la semilla 0; se ocultan grupos de menos de 20
    dentro_idiomas = idioma[dentro[0]].value_counts()
    print("Idiomas dentro (semilla 0):", dentro_idiomas[dentro_idiomas >= MINIMO].to_dict())


if __name__ == "__main__":
    main()
