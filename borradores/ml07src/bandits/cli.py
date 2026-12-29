"""Los seis comandos: bandits una, comparar, contextual, registrar, evaluar y bucle."""

import argparse

import numpy as np

from bandits import config


def _una(a):
    from bandits.entorno import Entorno
    from bandits.politicas import crear
    from bandits.simular import correr

    entorno = Entorno(config.CTR, a.n, a.semilla)
    politica = crear(a.politica, entorno.brazos)
    corrida = correr(politica, entorno, a.semilla)
    for nombre, veces, est in zip(config.NOMBRES, corrida.jugadas, politica.estimaciones()):
        print(f"{nombre}: {veces} impresiones, CTR estimado {est:.4f}")
    print(f"clics: {corrida.clics}")
    print(f"arrepentimiento: {corrida.arrepentimiento:.1f}")


def _comparar(a):
    from bandits import varias
    from bandits.politicas import POLITICAS

    semillas = range(a.semillas)
    res = {p: varias.muchas(p, semillas, a.n) for p in POLITICAS}
    print(varias.tabla(res.values()))
    print(f"guardado en {varias.guardar(res.values(), 'comparacion')}")
    if a.semillas < 2:
        return
    print("diferencia de arrepentimiento contra codicioso, intervalo del 95 %:")
    for p in ("epsilon", "ucb1", "thompson"):
        media, bajo, alto = varias.diferencia(res[p], res["codicioso"])
        print(f"  {p}: {media:+.1f} [{bajo:+.1f}, {alto:+.1f}]")


def _contextual(a):
    from bandits import contextual as c

    brazos = len(c.THETA)
    finales = {"azar": [], "thompson": [], "linucb": []}
    for s in range(a.semillas):
        for nombre, politica in (("azar", c.AlAzar(brazos)),
                                 ("thompson", c.SinContexto(brazos, s)),
                                 ("linucb", c.LinUCB(brazos, 3))):
            finales[nombre].append(c.correr_contextual(politica, a.n, s)[-1])
    for nombre, valores in finales.items():
        bajo, alto = np.percentile(valores, [10, 90])
        print(f"{nombre:<10} media {np.mean(valores):8.1f}   p10 {bajo:8.1f}   p90 {alto:8.1f}")


def _registrar(a):
    from bandits import registro

    ruta = registro.registrar(config.DATOS / "decisiones.jsonl", a.n, a.semilla, a.epsilon)
    print(f"escrito {ruta}")


def _evaluar(a):
    from bandits import registro

    registro.informe(config.DATOS / "decisiones.jsonl")


def _bucle(a):
    from bandits import bucle

    for modo in bucle.MODOS:
        print(f"{modo:<10}{bucle.simular(modo, a.semilla).resumen()}")


def analizador():
    p = argparse.ArgumentParser(prog="bandits", description="Bandits contra un simulador.")
    sub = p.add_subparsers(required=True)

    def comando(nombre, funcion, ayuda):
        s = sub.add_parser(nombre, help=ayuda)
        s.set_defaults(funcion=funcion)
        return s

    s = comando("una", _una, "una política con una semilla")
    s.add_argument("politica", choices=["azar", "codicioso", "epsilon", "ucb1", "thompson"])
    s.add_argument("--n", type=int, default=config.IMPRESIONES)
    s.add_argument("--semilla", type=int, default=0)
    s = comando("comparar", _comparar, "las cinco políticas con muchas semillas")
    s.add_argument("--n", type=int, default=config.IMPRESIONES)
    s.add_argument("--semillas", type=int, default=config.SEMILLAS)
    s = comando("contextual", _contextual, "LinUCB contra Thompson sin contexto")
    s.add_argument("--n", type=int, default=config.IMPRESIONES)
    s.add_argument("--semillas", type=int, default=10)
    s = comando("registrar", _registrar, "escribe el log de decisiones con propensión")
    s.add_argument("--n", type=int, default=50_000)
    s.add_argument("--semilla", type=int, default=0)
    s.add_argument("--epsilon", type=float, default=config.EPSILON)
    comando("evaluar", _evaluar, "ingenuo, IPS y verdad sobre el log")
    s = comando("bucle", _bucle, "el bucle de retroalimentación en tres modos")
    s.add_argument("--semilla", type=int, default=7)
    return p


def main(argv=None):
    a = analizador().parse_args(argv)
    a.funcion(a)
