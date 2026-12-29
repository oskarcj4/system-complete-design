"""Los ocho comandos pymk."""
import argparse

from personas import config


def _descargar(a):
    from personas import datos
    datos.descargar()


def _preparar(a):
    from personas import datos
    datos.preparar()


def _cargar(a):
    from personas import cargar
    cargar.cargar()


def _listas(a):
    from personas import listas
    listas.cargar()


def _sugerir(a):
    from personas import servicio
    for item in servicio.real().sugerencias(a.persona, a.k, a.metodo):
        print(item["id"], "en común:", item["en_comun"][:5])


def _evaluar(a):
    from personas import evaluar
    evaluar.informe(a.red)


def _comparar(a):
    from personas import comparar
    comparar.comparar(a.red, config.SIN_TOPE if a.sin_tope else config.TOPE)


def _servir(a):
    import uvicorn
    uvicorn.run("personas.api:app", host="127.0.0.1", port=a.puerto)


def main():
    p = argparse.ArgumentParser(prog="pymk")
    sub = p.add_subparsers(required=True)
    for nombre, f, ayuda in [("descargar", _descargar, "baja ego-Facebook"),
                             ("preparar", _preparar, "genera y esconde aristas"),
                             ("cargar", _cargar, "carga Neo4j"),
                             ("listas", _listas, "carga Redis")]:
        sub.add_parser(nombre, help=ayuda).set_defaults(func=f)
    s = sub.add_parser("sugerir", help="sugerencias para una persona")
    s.add_argument("persona", type=int)
    s.add_argument("--k", type=int, default=config.K)
    s.add_argument("--metodo", default="adamic_adar",
                   choices=["comunes", "jaccard", "adamic_adar", "ppr"])
    s.set_defaults(func=_sugerir)
    for nombre, f, ayuda in [("evaluar", _evaluar, "recall sobre las ocultas"),
                             ("comparar", _comparar, "Neo4j contra Redis")]:
        s = sub.add_parser(nombre, help=ayuda)
        s.add_argument("--red", default="facebook", choices=list(config.ETIQUETAS))
        s.set_defaults(func=f)
    s.add_argument("--sin-tope", action="store_true")
    s = sub.add_parser("servir", help="levanta la API")
    s.add_argument("--puerto", type=int, default=8000)
    s.set_defaults(func=_servir)
    a = p.parse_args()
    a.func(a)
