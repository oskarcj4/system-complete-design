"""Por qué ALS recomienda una película: el factor de un usuario sale de una fórmula cerrada que se puede partir."""
import numpy as np
import pandas as pd

from reco import config, factores, partir


def gram(V: np.ndarray) -> np.ndarray:
    """VᵀV, la parte de la ecuación que es igual para todos los usuarios."""
    Vd = V.astype(np.float64)
    return Vd.T @ Vd


def ecuacion(V, YtY, idx, conf, reg: float):
    """A = VᵀV + λI + Σ (c − 1) v vᵀ y b = Σ c v, sobre las películas que el usuario eligió."""
    Y = V[idx].astype(np.float64)
    c = np.asarray(conf, dtype=np.float64)
    A = YtY + reg * np.eye(V.shape[1]) + (Y.T * (c - 1)) @ Y
    return A, Y.T @ c


def factor_de(V, idx, conf, reg: float, YtY=None) -> np.ndarray:
    """El factor de alguien a partir de lo que eligió, sin reentrenar: x = A⁻¹ b."""
    A, b = ecuacion(V, gram(V) if YtY is None else YtY, idx, conf, reg)
    return np.linalg.solve(A, b)


def explicar(V, idx, conf, reg: float, item: int, n: int = 5, YtY=None):
    """El puntaje de item partido en lo que aporta cada película elegida: c_j · v_jᵀ A⁻¹ v_item."""
    A, _ = ecuacion(V, gram(V) if YtY is None else YtY, idx, conf, reg)
    w = np.linalg.solve(A, V[item].astype(np.float64))
    aportes = np.asarray(conf, dtype=np.float64) * (V[idx].astype(np.float64) @ w)
    orden = np.argsort(-aportes, kind="stable")[:n]
    return float(aportes.sum()), [(int(idx[i]), float(aportes[i])) for i in orden]


def mostrar(modo: str, usuario: int, pelicula: int, n: int = 5):
    f = factores.cargar(modo, "als")
    train, _ = partir.cargar(modo)
    titulos = pd.read_parquet(config.PARQUET / "peliculas.parquet").set_index("movieId")["titulo"]
    pos = train[(train["userId"] == usuario) & (train["rating"] >= config.UMBRAL_POSITIVO)]
    idx, item = f.indices(pos["movieId"].tolist()), f.indices([pelicula])
    if len(idx) == 0 or len(item) == 0:
        raise SystemExit("el usuario no tiene positivos o la película no estaba en el entrenamiento")
    conf = np.full(len(idx), 1.0 + f.params["alpha"])
    total, aportes = explicar(f.V, idx, conf, f.params["regularizacion"], int(item[0]), n)
    p = f.puntajes(usuario)
    print(f"{pelicula}  {titulos[pelicula]}")
    if p is not None:
        print(f"puntaje del modelo:   {p[item[0]]:.4f}")
    print(f"puntaje recalculado: {total:.4f}, con {len(idx)} películas que le gustaron\n")
    for j, s in aportes:
        print(f"{s:>8.4f}  {titulos[int(f.items[j])]}")
