"""Los comandos del ranker: uv run reco <comando>."""
import argparse

from reco import config

MODOS = ["global", "por-usuario"]


def _descargar(a):
    from reco import descargar
    print("datos en", descargar.descargar())


def _convertir(a):
    from reco import convertir
    convertir.convertir()


def _partir(a):
    from reco import partir
    partir.guardar(a.modo)


def _azar(a):
    from reco import azar
    azar.correr(a.modo, k=config.K)


def _features(a):
    from reco import lote
    lote.guardar(a.modo, fuga=a.fuga)


def _entrenar(a):
    from reco import ranker
    ranker.guardar(a.modo, fuga=a.fuga)


def _informe(a):
    from reco import informe
    informe.informe(a.modo)


def _ranking(a):
    import pandas as pd
    from reco import features, informe, lote, ranker
    filas = lote.cargar(a.modo, "prueba")
    filas = filas[filas["userId"] == a.usuario]
    if filas.empty:
        raise SystemExit(f"el usuario {a.usuario} no tiene consulta de prueba")
    filas = filas.assign(puntaje=ranker.puntuar(ranker.cargar(a.modo, a.ranker), filas))
    orden = informe.listas(filas, filas["puntaje"], a.k)[int(filas["qid"].iloc[0])]
    pd.set_option("display.width", 200)
    print(filas.set_index("movieId").loc[orden, features.FEATURES + ["puntaje", "y"]].round(3).to_string())


def _servir(a):
    import uvicorn
    uvicorn.run("reco.api:app", host="127.0.0.1", port=a.puerto)


def _modo(s):
    s.add_argument("--modo", choices=MODOS, default="por-usuario")


def main(argv=None):
    p = argparse.ArgumentParser(prog="reco", description="Un ranker con LightGBM y features sin fugas.")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("descargar", help="baja MovieLens small y comprueba su MD5").set_defaults(f=_descargar)
    sub.add_parser("convertir", help="pasa los CSV a Parquet").set_defaults(f=_convertir)
    for nombre, f, ayuda in [("partir", _partir, "separa entrenamiento y prueba por tiempo"),
                             ("azar", _azar, "mide el recomendador al azar con k = 100"),
                             ("informe", _informe, "NDCG@10 contra el conteo y la calibración")]:
        s = sub.add_parser(nombre, help=ayuda)
        _modo(s)
        s.set_defaults(f=f)
    for nombre, f, ayuda in [("features", _features, "arma candidatos, features y etiquetas en DuckDB"),
                             ("entrenar", _entrenar, "entrena el binario y LambdaMART, y calibra")]:
        s = sub.add_parser(nombre, help=ayuda)
        _modo(s)
        s.add_argument("--fuga", action="store_true", help="la versión con fuga del futuro, para la falla 1")
        s.set_defaults(f=f)
    s = sub.add_parser("ranking", help="muestra el orden y las features de un usuario de prueba")
    _modo(s)
    s.add_argument("usuario", type=int)
    s.add_argument("--ranker", choices=["binario", "lambdamart"], default="lambdamart")
    s.add_argument("--k", type=int, default=config.K_RANKING)
    s.set_defaults(f=_ranking)
    s = sub.add_parser("servir", help="levanta la API en 127.0.0.1")
    s.add_argument("--puerto", type=int, default=8000)
    s.set_defaults(f=_servir)
    a = p.parse_args(argv)
    a.f(a)
