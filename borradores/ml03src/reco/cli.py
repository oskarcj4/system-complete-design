"""Los comandos de «para ti»: uv run reco <comando>."""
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


def _matriz(a):
    from reco import matriz
    matriz.guardar(a.modo)


def _azar(a):
    from reco import azar
    azar.correr(a.modo)


def _entrenar(a):
    from reco import factores
    for nombre in factores.MODELOS if a.modelo == "todos" else [a.modelo]:
        factores.guardar(a.modo, nombre)


def _buscar(a):
    from reco import busqueda
    busqueda.buscar(a.modo, a.modelo)


def _para_ti(a):
    from reco import factores
    factores.mostrar(a.modo, a.modelo, a.usuario, a.k, a.diversidad)


def _explicar(a):
    from reco import explicar
    explicar.mostrar(a.modo, a.usuario, a.pelicula, a.n)


def _informe(a):
    from reco import informe
    informe.informe(a.modo, a.k, a.diversidad)


def _servir(a):
    import uvicorn
    uvicorn.run("reco.api:app", host="127.0.0.1", port=a.puerto)


def _modo(s, por_defecto="por-usuario"):
    s.add_argument("--modo", choices=MODOS, default=por_defecto)


def main(argv=None):
    p = argparse.ArgumentParser(prog="reco", description="«Para ti» con factorización implícita.")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("descargar", help="baja MovieLens small y comprueba su MD5").set_defaults(f=_descargar)
    sub.add_parser("convertir", help="pasa los CSV a Parquet").set_defaults(f=_convertir)
    for nombre, f, ayuda in [("partir", _partir, "separa entrenamiento y prueba por tiempo"),
                             ("matriz", _matriz, "arma la matriz de positivos en CSR"),
                             ("azar", _azar, "mide el recomendador al azar")]:
        s = sub.add_parser(nombre, help=ayuda)
        _modo(s)
        s.set_defaults(f=f)
    s = sub.add_parser("entrenar", help="entrena ALS, BPR o los dos y guarda sus factores")
    _modo(s)
    s.add_argument("--modelo", choices=["als", "bpr", "todos"], default="todos")
    s.set_defaults(f=_entrenar)
    s = sub.add_parser("buscar", help="prueba la rejilla de hiperparámetros en validación")
    _modo(s)
    s.add_argument("--modelo", choices=["als", "bpr"], default="als")
    s.set_defaults(f=_buscar)
    s = sub.add_parser("para-ti", help="muestra la lista de un usuario")
    _modo(s)
    s.add_argument("usuario", type=int)
    s.add_argument("--modelo", choices=["als", "bpr"], default="als")
    s.add_argument("--k", type=int, default=config.K)
    s.add_argument("--diversidad", type=float, default=0.0)
    s.set_defaults(f=_para_ti)
    s = sub.add_parser("explicar", help="parte el puntaje de ALS en lo que aporta cada película vista")
    _modo(s)
    s.add_argument("usuario", type=int)
    s.add_argument("pelicula", type=int)
    s.add_argument("--n", type=int, default=5)
    s.set_defaults(f=_explicar)
    s = sub.add_parser("informe", help="compara los modelos con la línea base, con intervalos")
    _modo(s)
    s.add_argument("--k", type=int, default=config.K)
    s.add_argument("--diversidad", type=float, default=config.DIVERSIDAD)
    s.set_defaults(f=_informe)
    s = sub.add_parser("servir", help="levanta la API en 127.0.0.1")
    s.add_argument("--puerto", type=int, default=8000)
    s.set_defaults(f=_servir)
    a = p.parse_args(argv)
    a.f(a)
