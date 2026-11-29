"""Los índices de vecinos: la búsqueda exacta, HNSW e IVF-PQ de FAISS, medidos contra la exacta."""
import time

import faiss
import numpy as np

from reco import config

TIPOS = ["exacta", "hnsw", "ivfpq"]


def _f32(x: np.ndarray) -> np.ndarray:
    return np.ascontiguousarray(x, dtype=np.float32)


def construir(tipo: str, V: np.ndarray) -> tuple[faiss.Index, float]:
    """El índice con los vectores en el orden de V: la posición i del índice es la fila i de V."""
    V, d, t0 = _f32(V), V.shape[1], time.perf_counter()
    if tipo == "exacta":
        idx = faiss.IndexFlatIP(d)
    elif tipo == "hnsw":
        idx = faiss.IndexHNSWFlat(d, config.HNSW["m"], faiss.METRIC_INNER_PRODUCT)
        idx.hnsw.efConstruction = config.HNSW["ef_construccion"]
        idx.hnsw.efSearch = config.HNSW["ef_busqueda"]
    elif tipo == "ivfpq":
        p = config.IVFPQ
        idx = faiss.IndexIVFPQ(faiss.IndexFlatIP(d), d, p["nlist"], p["subvectores"], p["bits"],
                               faiss.METRIC_INNER_PRODUCT)
        idx.train(V)
        idx.nprobe = p["nprobe"]
    else:
        raise ValueError(f"índice desconocido: {tipo}")
    idx.add(V)
    return idx, time.perf_counter() - t0


def tamano(idx: faiss.Index) -> int:
    return int(faiss.serialize_index(idx).nbytes)


def parametros(idx: faiss.Index, permitidas: np.ndarray | None):
    """Los parámetros de una búsqueda filtrada y el selector, que tiene que seguir vivo mientras se busca."""
    if permitidas is None:
        return None, None
    sel = faiss.IDSelectorBatch(np.ascontiguousarray(permitidas, dtype=np.int64))
    if isinstance(idx, faiss.IndexHNSWFlat):
        p = faiss.SearchParametersHNSW()
        p.efSearch = idx.hnsw.efSearch
    elif isinstance(idx, faiss.IndexIVFPQ):
        p = faiss.SearchParametersIVF()
        p.nprobe = idx.nprobe
    else:
        p = faiss.SearchParameters()
    p.sel = sel
    return p, sel


def buscar(idx: faiss.Index, Q: np.ndarray, k: int, permitidas: np.ndarray | None = None):
    """Las k posiciones más cercanas de cada consulta; -1 donde no encontró nada."""
    p, _sel = parametros(idx, permitidas)
    puntajes, pos = idx.search(_f32(Q), k, params=p) if p is not None else idx.search(_f32(Q), k)
    return pos, puntajes


def recall_contra_exacta(aprox: np.ndarray, exacta: np.ndarray) -> float:
    """De los k vecinos exactos, qué fracción encontró el índice aproximado, en promedio."""
    k = exacta.shape[1]
    return float(np.mean([len(set(a[a >= 0]) & set(e[e >= 0])) / k for a, e in zip(aprox, exacta)]))


def latencias(idx: faiss.Index, Q: np.ndarray, k: int, permitidas=None) -> dict:
    """Una consulta por vez, como llegan a la API: la mediana y el percentil 99 en milisegundos."""
    Q, ms = _f32(Q), []
    p, _sel = parametros(idx, permitidas)
    for q in Q:
        t0 = time.perf_counter()
        idx.search(q[None, :], k, params=p) if p is not None else idx.search(q[None, :], k)
        ms.append(1000 * (time.perf_counter() - t0))
    return {"p50_ms": round(float(np.percentile(ms, 50)), 3), "p99_ms": round(float(np.percentile(ms, 99)), 3)}


def ruta(modo: str, nom: str, tipo: str, sufijo: str = ""):
    return config.INDICES / modo / f"{nom}-{tipo}{sufijo}.faiss"


def guardar(idx: faiss.Index, modo: str, nom: str, tipo: str, sufijo: str = "") -> None:
    r = ruta(modo, nom, tipo, sufijo)
    r.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(idx, str(r))


def cargar(modo: str, nom: str, tipo: str, sufijo: str = "") -> faiss.Index:
    r = ruta(modo, nom, tipo, sufijo)
    if not r.exists():
        raise SystemExit(f"falta {r}: corre antes uv run reco indexar --modo {modo}")
    return faiss.read_index(str(r))
