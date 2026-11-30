"""Provoca las fallas de «para ti»: uv run python fallas.py sobreajuste | prueba | nuevas"""
import sys

from reco import busqueda, config, evaluar, partir


def sobreajuste():
    train, _ = partir.cargar("por-usuario")
    a, b = busqueda.validacion(train)
    for reg in (0.0001, config.ALS["regularizacion"]):
        print(f"\n== ALS con regularización {reg}: NDCG@{config.K} en validación")
        for k in (8, 32, 128, 256):
            r = busqueda.medir("als", config.ALS | {"factores": k, "regularizacion": reg}, a, b)
            print(f"  factores {k:>3}: {r['ndcg']:.4f}  ({r['segundos']} s)")


def prueba():
    honesto = busqueda.buscar("por-usuario", "als", sobre_prueba=False, guardar=False)
    elegido = {c: honesto.loc[0, c].item() for c in config.ALS}
    train, test = partir.cargar("por-usuario")
    real = busqueda.medir("als", elegido, train, test)
    tramposo = busqueda.buscar("por-usuario", "als", sobre_prueba=True, guardar=False)
    print(f"\nelegido en validación y medido una vez en la prueba: {real['ndcg']:.4f}")
    print(f"el mejor de {len(tramposo)} medidos en la prueba:          {tramposo.loc[0, 'ndcg']:.4f}")


def nuevas():
    train, test = partir.cargar("por-usuario")
    conocidas = set(train["movieId"].unique())
    rel = evaluar.relevantes_de(test)
    total = sum(len(r) for r in rel.values())
    fuera = sum(len(r - conocidas) for r in rel.values())
    sin_nada = sum(1 for r in rel.values() if not r & conocidas)
    print(f"positivos de prueba: {total}; de películas sin columna en V: {fuera} ({100 * fuera / total:.1f} %)")
    print(f"usuarios con todos sus positivos de prueba fuera de V: {sin_nada} de {len(rel)}")


ESCENARIOS = {"sobreajuste": sobreajuste, "prueba": prueba, "nuevas": nuevas}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ESCENARIOS:
        sys.exit(f"uso: uv run python fallas.py {' | '.join(ESCENARIOS)}")
    ESCENARIOS[sys.argv[1]]()
