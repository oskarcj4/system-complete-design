"""exp potencia | ab | obd"""
import argparse
from pathlib import Path

from exp import cuped, evaluar, potencia
from exp.estadistica import comparar, srm
from exp.simulador import Mundo, por_dia, por_usuario, simular


def _potencia(a) -> None:
    var = a.p * (1 - a.p)
    n = potencia.n_proporciones(a.p, a.delta)
    print(f"regla 16 sigma2/delta2 : {potencia.regla_16(var, a.delta):,.0f}")
    print(f"dos proporciones       : {n:,}")
    print(f"potencia con ese n     : {potencia.potencia_de(n, a.p, a.delta):.3f}")


def _linea(nombre: str, d) -> None:
    print(f"{nombre:<8} diferencia {d.diferencia:+.4f}  "
          f"IC95 [{d.bajo:+.4f}, {d.alto:+.4f}]  p = {d.p:.4f}")


def _ab(a) -> None:
    m = Mundo(usuarios=a.usuarios, dias=a.dias, efecto=a.efecto,
              novedad=a.novedad, perdidos=a.perdidos)
    c, t = simular(m, a.semilla)
    chi2, p = srm(len(c.antes), len(t.antes))
    print(f"SRM: {len(c.antes)} contra {len(t.antes)}, chi2 = {chi2:.2f}, "
          f"p = {p:.2g}")
    yc, yt = por_usuario(c), por_usuario(t)
    _linea("simple", comparar(yc, yt))
    ac, at, th = cuped.ajustar_grupos(yc, c.antes.astype(float),
                                      yt, t.antes.astype(float))
    _linea("CUPED", comparar(ac, at))
    print(f"theta = {th:.3f}")
    for dia, d in enumerate(por_dia(c, t), 1):
        print(f"día {dia:>2}: {d:+.4f}")


def _obd(a) -> None:
    filas, n = evaluar.evaluar(Path(a.carpeta), a.campana, a.tope)
    print(f"registro de la política BTS: {n:,} filas")
    for f in filas:
        e = f.estimado
        print(f"\npolítica: {f.politica}")
        print(f"  IPS    {e.ips:.5f}")
        print(f"  SNIPS  {e.snips:.5f}  IC95 [{e.bajo:.5f}, {e.alto:.5f}]")
        print(f"  medido {f.medido:.5f}  ({f.medido_filas:,} filas al azar)")
        print(f"  peso máximo {e.peso_maximo:.1f}, muestra efectiva "
              f"{e.muestra_efectiva:,.0f}, filas útiles {e.filas_utiles:,}")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="exp")
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("potencia")
    p.add_argument("--p", type=float, default=0.05)
    p.add_argument("--delta", type=float, default=0.001)
    p.set_defaults(fn=_potencia)
    s = sub.add_parser("ab")
    s.add_argument("--usuarios", type=int, default=20_000)
    s.add_argument("--dias", type=int, default=14)
    s.add_argument("--efecto", type=float, default=0.002)
    s.add_argument("--novedad", type=float, default=0.0)
    s.add_argument("--perdidos", type=float, default=0.0)
    s.add_argument("--semilla", type=int, default=1)
    s.set_defaults(fn=_ab)
    o = sub.add_parser("obd")
    o.add_argument("carpeta", help="la carpeta obd/ del repositorio zr-obp")
    o.add_argument("--campana", default="all", choices=["all", "men", "women"])
    o.add_argument("--tope", type=float, default=None)
    o.set_defaults(fn=_obd)
    args = ap.parse_args(argv)
    args.fn(args)
