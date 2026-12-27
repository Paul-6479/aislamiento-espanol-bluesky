"""
Escucha Bluesky en vivo y guarda quién interactúa con quién.

Solo lee datos públicos: no inicia sesión, no publica y no da "me gusta".
No guarda textos ni nombres. Cada cuenta se cambia por un código secreto.
Uso en vivo:       python recolectar.py --minutos 3
Uso con el pasado: python recolectar.py --minutos 60 --desde "2026-12-28 09:00"
"""
import argparse
import asyncio
import hashlib
import json
import secrets
import sqlite3
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import websockets    # mantiene abierta la conexión por donde llegan los datos

# "Jetstream" es el canal público de Bluesky. Pedimos solo lo que vamos a usar.
SERVIDOR = "wss://jetstream2.us-east.bsky.network/subscribe"
TIPOS = {"app.bsky.feed.like": "me_gusta",
         "app.bsky.feed.repost": "compartir",
         "app.bsky.feed.post": "publicacion"}
# Fuera del proyecto a propósito: así no se sube a GitHub ni a iCloud por accidente
CARPETA = Path.home() / "datos-bluesky"
GUARDAR_CADA = 2      # segundos entre cada guardado en disco
SILENCIO_MAX = 30     # segundos sin recibir nada antes de reconectar
TOLERANCIA = 10       # segundos que pueden faltar al inicio antes de decir "ya se borró"


class FaltanDatos(Exception):
    """Bluesky ya no tiene el inicio del periodo que pedimos."""


def abrir_base(carpeta):
    """Crea (o abre) la base de datos y la clave secreta para ocultar cuentas."""
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo_clave = carpeta / "clave.txt"
    if not archivo_clave.exists():
        archivo_clave.write_text(secrets.token_hex(32))
    clave = bytes.fromhex(archivo_clave.read_text())

    base = sqlite3.connect(carpeta / "bluesky.db")
    # PRIMARY KEY = no se puede repetir. Si un evento llega dos veces, entra una sola.
    base.executescript("""
        CREATE TABLE IF NOT EXISTS interacciones
            (id TEXT PRIMARY KEY, tiempo_us INTEGER, origen TEXT, destino TEXT, tipo TEXT);
        CREATE TABLE IF NOT EXISTS publicaciones
            (id TEXT PRIMARY KEY, tiempo_us INTEGER, cuenta TEXT, idioma TEXT);
    """)
    return base, clave


def ocultar(texto, clave):
    """Cambia un dato por un código. El mismo dato da siempre el mismo código."""
    return hashlib.blake2b(texto.encode(), key=clave, digest_size=8).hexdigest()


def cuenta_de(direccion):
    """Saca la cuenta de una dirección como at://CUENTA/app.bsky.feed.post/123"""
    if isinstance(direccion, str) and direccion.startswith("at://"):
        return direccion.split("/")[2]
    return None


def leer_evento(evento, clave):
    """Convierte un mensaje de Bluesky en (interacción, publicación).

    Cualquiera de las dos puede ser None si el mensaje no trae ese dato.
    """
    cambio = evento.get("commit") or {}
    # Solo nos sirven cosas nuevas ("create"), no lo que se borra o se edita
    if evento.get("kind") != "commit" or cambio.get("operation") != "create":
        return None, None
    tipo = TIPOS.get(cambio.get("collection"))
    if tipo is None:
        return None, None

    contenido, origen, cuando = cambio["record"], evento["did"], evento["time_us"]
    codigo = ocultar(f"{origen}/{cambio['collection']}/{cambio['rkey']}", clave)
    interaccion = publicacion = None

    if tipo == "publicacion":
        # El idioma lo declara la app de cada quien. Si declara varios, no adivinamos.
        idiomas = {str(i).split("-")[0].lower() for i in contenido.get("langs") or []}
        idioma = idiomas.pop() if len(idiomas) == 1 else None
        publicacion = (codigo, cuando, ocultar(origen, clave), idioma)
        respuesta = contenido.get("reply")
        destino = cuenta_de(respuesta["parent"]["uri"]) if respuesta else None
        tipo = "respuesta"
    else:
        destino = cuenta_de(contenido["subject"]["uri"])

    # Responderse o darse "me gusta" a uno mismo no conecta a dos personas
    if destino and destino != origen:
        interaccion = (codigo, cuando, ocultar(origen, clave), ocultar(destino, clave), tipo)
    return interaccion, publicacion


async def escuchar(base, clave, segundos, servidor=SERVIDOR, desde_us=None):
    """Recibe datos hasta que se acabe el tiempo. Si se corta, retoma donde iba.

    Con desde_us pide eventos pasados, y para según la hora de los eventos, no la del reloj.
    """
    cuentas = Counter()
    interacciones, publicaciones = [], []     # lo que falta por guardar en disco
    ultimo_us, espera = desde_us, 1
    hasta_us = desde_us + round(segundos * 1e6) if desde_us else None
    anterior_us = None     # hora del evento anterior, para medir huecos
    inicio = ultimo_guardado = time.monotonic()
    # El pasado llega más rápido que en vivo; este límite solo evita esperar para siempre
    fin = inicio + (max(segundos, 600) if desde_us else segundos)

    def guardar():
        # "with base" guarda todo o nada: nunca queda un guardado a medias
        nonlocal ultimo_guardado
        with base:
            base.executemany("INSERT OR IGNORE INTO interacciones VALUES (?,?,?,?,?)", interacciones)
            base.executemany("INSERT OR IGNORE INTO publicaciones VALUES (?,?,?,?)", publicaciones)
        interacciones.clear()
        publicaciones.clear()
        ultimo_guardado = time.monotonic()

    try:
        while time.monotonic() < fin and not cuentas["completo"]:
            url = servidor + "?" + "&".join(f"wantedCollections={c}" for c in TIPOS)
            if ultimo_us:
                url += f"&cursor={ultimo_us}"     # "sígueme desde este momento"
            try:
                async with websockets.connect(url, max_size=2**22, close_timeout=1) as canal:
                    while (falta := fin - time.monotonic()) > 0:
                        try:
                            mensaje = await asyncio.wait_for(canal.recv(), min(SILENCIO_MAX, falta))
                        except TimeoutError:
                            if time.monotonic() >= fin:
                                break
                            raise
                        espera = 1     # ya llegan datos: se olvida la espera larga
                        try:
                            evento = json.loads(mensaje)
                            cuando = evento["time_us"]
                            if desde_us and anterior_us is None and cuando - desde_us > TOLERANCIA * 1e6:
                                raise FaltanDatos(datetime.fromtimestamp(cuando / 1e6))
                            if hasta_us and cuando >= hasta_us:
                                cuentas["completo"] = 1     # ya llegamos al final del periodo
                                break
                            if anterior_us is not None:
                                cuentas["hueco_us"] = max(cuentas["hueco_us"], cuando - anterior_us)
                            anterior_us = cuando
                            cuentas["mensajes"] += 1
                            cuentas["bytes"] += len(mensaje)
                            interaccion, publicacion = leer_evento(evento, clave)
                            ultimo_us = cuando
                        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
                            cuentas["mal_formados"] += 1     # se cuenta, no se esconde
                            continue
                        if interaccion:
                            interacciones.append(interaccion)
                        if publicacion:
                            publicaciones.append(publicacion)
                        if time.monotonic() - ultimo_guardado >= GUARDAR_CADA:
                            guardar()
            except (OSError, TimeoutError, websockets.WebSocketException) as error:
                cuentas["cortes"] += 1
                print(f"Se cortó ({type(error).__name__}: {error}). Reintento en {espera} s", flush=True)
                await asyncio.sleep(max(0, min(espera, fin - time.monotonic())))
                espera = min(espera * 2, 60)     # cada vez espera más, para no saturar al servidor
    finally:
        guardar()     # también si lo detienes con Ctrl+C
    cuentas["segundos"] = round(time.monotonic() - inicio)
    return cuentas


def resumen(base, cuentas):
    """Imprime solo totales, nunca cuentas individuales."""
    seg = max(cuentas["segundos"], 1)
    print(f"\nEsta corrida: {cuentas['mensajes']:,} mensajes en {seg} s "
          f"({cuentas['mensajes'] / seg:.0f} por segundo, {cuentas['bytes'] / 1e6:.1f} MB)")
    print(f"Cortes: {cuentas['cortes']}   Mensajes mal formados: {cuentas['mal_formados']}   "
          f"Hueco más largo: {cuentas['hueco_us'] / 1e6:.1f} s")
    print("\nTotal guardado en la base:")
    for tipo, n in base.execute("SELECT tipo, COUNT(*) FROM interacciones GROUP BY tipo ORDER BY 2 DESC"):
        print(f"  {tipo:<10} {n:>10,}")
    total, sin_idioma = base.execute("SELECT COUNT(*), SUM(idioma IS NULL) FROM publicaciones").fetchone()
    print(f"\nPublicaciones: {total:,} ({sin_idioma or 0:,} sin un idioma claro)")
    consulta = "SELECT idioma, COUNT(*) FROM publicaciones WHERE idioma IS NOT NULL GROUP BY idioma ORDER BY 2 DESC LIMIT 8"
    for idioma, n in base.execute(consulta):
        print(f"  {idioma:<4} {n:>8,}  ({n / total:.1%})")


def main():
    opciones = argparse.ArgumentParser(description="Guarda interacciones públicas de Bluesky")
    opciones.add_argument("--minutos", type=float, default=3, help="cuánto tiempo escuchar")
    opciones.add_argument("--carpeta", type=Path, default=CARPETA, help="dónde guardar los datos")
    opciones.add_argument("--desde", type=datetime.fromisoformat,
                          help='bajar datos pasados desde esta hora local, por ejemplo "2026-12-28 09:00"')
    a = opciones.parse_args()

    desde_us = round(a.desde.timestamp() * 1e6) if a.desde else None
    if desde_us and desde_us / 1e6 + a.minutos * 60 > time.time():
        opciones.error("ese periodo todavía no termina; espera a que pase completo")

    base, clave = abrir_base(a.carpeta)
    que = f"Bajando {a.minutos:g} minutos desde {a.desde}" if a.desde else f"Escuchando {a.minutos:g} minutos"
    print(f"{que}. Para detenerlo antes: Ctrl+C (lo recibido se guarda).", flush=True)
    try:
        cuentas = asyncio.run(escuchar(base, clave, a.minutos * 60, desde_us=desde_us))
        resumen(base, cuentas)
        if desde_us and not cuentas["completo"]:
            raise SystemExit("\nOJO: el periodo quedó INCOMPLETO. Vuelve a correr el mismo comando; no se duplica nada.")
    except FaltanDatos as error:
        raise SystemExit(f"\nBluesky ya borró el inicio de ese periodo: lo más viejo que tiene es de {error}. "
                         "No se guardó nada de esta corrida.")
    except KeyboardInterrupt:
        print("\nDetenido. Lo recibido quedó guardado.")
    finally:
        base.close()


if __name__ == "__main__":
    main()
