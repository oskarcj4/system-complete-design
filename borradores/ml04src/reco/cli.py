"""Los comandos de la recuperación: uv run reco <comando>."""
import argparse

from reco import config

MODOS = ["global", "por-usuario"]
MODELOS = ["torres", "torres-sin-logq", "torres-texto", "torres-sin-logq-texto"]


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


def _texto(a):
    from reco import texto
    texto.calcular()


def _entrenar(a):
    from reco import torres
    torres.guardar(a.modo, logq=not a.sin_logq, con_texto=a.texto)


def _indexar(a):
    from reco import informe
    informe.indexar(a.modo, a.modelo)


def _pgvector(a):
    from reco import informe
    informe.medir_pg(a.modo, a.modelo)


def _candidatos(a):
    from reco import recuperar
    recuperar.mostrar(a.modo, a.modelo, a.indice, a.usuario, a.k, a.solo_stock)


def _informe(a):
    from reco import informe
    informe.informe(a.modo, a.modelo)


def _servir(a):
    import uvicorn
    uvicorn.run("reco.api:app", host="127.0.0.1", port=a.puerto)


def _comun(s, modelo: bool = False):
    s.add_argument("--modo", choices=MODOS, default="por-usuario")
    if modelo:
        s.add_argument("--modelo", choices=MODELOS, default="torres")


def main(argv=None):
    p = argparse.ArgumentParser(prog="reco", description="Recuperación con dos torres y búsqueda vectorial.")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("descargar", help="baja MovieLens small y comprueba su MD5").set_defaults(f=_descargar)
    sub.add_parser("convertir", help="pasa los CSV a Parquet").set_defaults(f=_convertir)
    sub.add_parser("texto", help="opcional: vectores de texto con Ollama").set_defaults(f=_texto)
    for nombre, f, ayuda in [("partir", _partir, "separa entrenamiento y prueba por tiempo"),
                             ("azar", _azar, "mide el recomendador al azar con k = 100")]:
        s = sub.add_parser(nombre, help=ayuda)
        _comun(s)
        s.set_defaults(f=f)
    s = sub.add_parser("entrenar", help="entrena las dos torres y guarda los vectores")
    _comun(s)
    s.add_argument("--sin-logq", action="store_true", help="sin la corrección por frecuencia")
    s.add_argument("--texto", action="store_true", help="suma el vector de texto a la torre de ítems")
    s.set_defaults(f=_entrenar)
    for nombre, f, ayuda in [("indexar", _indexar, "construye la exacta, HNSW e IVF-PQ y los mide"),
                             ("pgvector", _pgvector, "carga los vectores en PostgreSQL y lo mide"),
                             ("informe", _informe, "recall@100 contra la línea base, con intervalos")]:
        s = sub.add_parser(nombre, help=ayuda)
        _comun(s, modelo=True)
        s.set_defaults(f=f)
    s = sub.add_parser("candidatos", help="muestra los candidatos de un usuario")
    _comun(s, modelo=True)
    s.add_argument("usuario", type=int)
    s.add_argument("--indice", choices=["exacta", "hnsw", "ivfpq"], default="hnsw")
    s.add_argument("--k", type=int, default=20)
    s.add_argument("--solo-stock", action="store_true")
    s.set_defaults(f=_candidatos)
    s = sub.add_parser("servir", help="levanta la API en 127.0.0.1")
    s.add_argument("--puerto", type=int, default=8000)
    s.set_defaults(f=_servir)
    a = p.parse_args(argv)
    a.f(a)
