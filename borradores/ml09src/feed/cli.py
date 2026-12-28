"""Los comandos: uv run feed <comando>."""
import argparse

import pandas as pd
import redis
import uvicorn

from feed import cargar, config, datos, entrenar, evaluar, eventos, offline


def cliente() -> redis.Redis:
    return redis.Redis.from_url(config.REDIS_URL, decode_responses=True)


def main() -> None:
    ap = argparse.ArgumentParser(prog="feed")
    sub = ap.add_subparsers(dest="comando", required=True)
    for nombre in ("descargar", "preparar", "cargar", "topico", "consumir", "evaluar"):
        sub.add_parser(nombre)
    sub.add_parser("entrenar").add_argument("--romper", action="store_true", help="v2 aprende etiquetas al azar")
    sub.add_parser("reproducir").add_argument("--eventos", type=int, default=2000)
    sub.add_parser("servir").add_argument("--puerto", type=int, default=8000)
    a = ap.parse_args()

    if a.comando == "descargar":
        datos.descargar()
    elif a.comando == "topico":
        eventos.crear_topico()
    elif a.comando == "servir":
        uvicorn.run("feed.api:app", host="127.0.0.1", port=a.puerto, access_log=False)
    elif a.comando == "consumir":
        try:
            eventos.consumir(cliente(), datos.peliculas())
        except KeyboardInterrupt:
            pass
    else:
        base, tramo, trafico = datos.tramos(datos.eventos())
        if a.comando == "preparar":
            offline.preparar(base)
        elif a.comando == "entrenar":
            entrenar.entrenar(base, tramo, datos.peliculas(), a.romper)
        elif a.comando == "cargar":
            cargar.cargar(cliente(), pd.concat([base, tramo]), datos.peliculas())
        elif a.comando == "reproducir":
            print(f"{eventos.reproducir(trafico, a.eventos)} eventos publicados")
        elif a.comando == "evaluar":
            evaluar.evaluar(pd.concat([base, tramo]), trafico, datos.peliculas())


if __name__ == "__main__":
    main()
