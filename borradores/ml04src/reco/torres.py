"""Las dos torres: una convierte la historia de una persona en un vector, la otra convierte una película."""
import json
import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from torch import nn

from reco import catalogo, config, ejemplos, partir, texto


class Torres(nn.Module):
    def __init__(self, n_items: int, n_generos: int, dim: int, d_texto: int = 0):
        super().__init__()
        self.historia = nn.Embedding(n_items + 1, dim, padding_idx=0)
        self.usuario = nn.Sequential(nn.Linear(dim, dim), nn.ReLU(), nn.Linear(dim, dim))
        self.item_id = nn.Embedding(n_items + 1, dim, padding_idx=0)
        self.genero = nn.Linear(n_generos, dim, bias=False)
        self.texto = nn.Linear(d_texto, dim, bias=False) if d_texto else None
        self.item = nn.Sequential(nn.Linear(dim, dim), nn.ReLU(), nn.Linear(dim, dim))

    def torre_usuario(self, hist: torch.Tensor) -> torch.Tensor:
        suma = self.historia(hist).sum(dim=1)
        n = (hist > 0).sum(dim=1, keepdim=True).clamp(min=1)
        return F.normalize(self.usuario(suma / n), dim=-1)

    def torre_item(self, ids: torch.Tensor, generos: torch.Tensor, txt: torch.Tensor | None = None):
        x = self.item_id(ids) + self.genero(generos)
        if self.texto is not None:
            x = x + self.texto(txt)
        return F.normalize(self.item(x), dim=-1)


def perdida(u: torch.Tensor, v: torch.Tensor, objetivos: torch.Tensor,
            log_q: torch.Tensor | None, temperatura: float) -> torch.Tensor:
    """Softmax sobre el lote: cada fila tiene que poner arriba su propia película."""
    logits = u @ v.T / temperatura
    if log_q is not None:
        logits = logits - log_q[objetivos][None, :]
    choque = objetivos[None, :] == objetivos[:, None]
    choque.fill_diagonal_(False)
    logits = logits.masked_fill(choque, float("-inf"))
    return F.cross_entropy(logits, torch.arange(len(u)))


def log_frecuencia(objetivos: np.ndarray, n_items: int) -> torch.Tensor:
    conteo = np.bincount(objetivos, minlength=n_items + 1).astype(np.float64)
    return torch.tensor(np.log(np.maximum(conteo, 1) / conteo.sum()), dtype=torch.float32)


def nombre(logq: bool, con_texto: bool) -> str:
    return "torres" + ("" if logq else "-sin-logq") + ("-texto" if con_texto else "")


def ruta(modo: str, nom: str, ext: str):
    return config.MODELOS / modo / f"{nom}.{ext}"


def entrenar(hist, obj, generos, txt, n_items: int, params: dict, logq: bool, semilla: int = config.SEMILLA):
    torch.manual_seed(semilla)
    gen = torch.Generator().manual_seed(semilla)
    hist, obj = torch.from_numpy(hist), torch.from_numpy(obj)
    G = torch.from_numpy(generos)
    T = torch.from_numpy(txt) if txt is not None else None
    modelo = Torres(n_items, G.shape[1], params["dim"], T.shape[1] if T is not None else 0)
    opt = torch.optim.Adam(modelo.parameters(), lr=params["tasa"])
    log_q = log_frecuencia(obj.numpy(), n_items) if logq else None
    curva, t0 = [], time.perf_counter()
    for epoca in range(params["epocas"]):
        orden, total = torch.randperm(len(obj), generator=gen), 0.0
        for i in range(0, len(obj), params["lote"]):
            b = orden[i:i + params["lote"]]
            o = obj[b]
            u = modelo.torre_usuario(hist[b])
            v = modelo.torre_item(o, G[o], T[o] if T is not None else None)
            loss = perdida(u, v, o, log_q, params["temperatura"])
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item() * len(b)
        curva.append(round(total / len(obj), 4))
        print(f"época {epoca + 1:>2}: pérdida {curva[-1]:.4f}")
    return modelo, curva, time.perf_counter() - t0


@torch.no_grad()
def vectores(modelo: Torres, cat: catalogo.Catalogo, pos: pd.DataFrame, txt_de, largo: int) -> dict:
    """Los vectores que se guardan: uno por persona del entrenamiento y uno por película del catálogo."""
    modelo.eval()
    usuarios, hist = ejemplos.historias_actuales(pos, cat.idx, largo)
    U = modelo.torre_usuario(torch.from_numpy(hist)).numpy()
    movies = cat.peliculas["movieId"].to_numpy()
    txt = torch.from_numpy(txt_de(movies)) if modelo.texto is not None else None
    V = modelo.torre_item(torch.from_numpy(cat.ids(movies)), torch.from_numpy(cat.multi_hot(movies)), txt).numpy()
    return {"usuarios": np.array(usuarios), "U": U.astype(np.float32), "peliculas": movies,
            "V": V.astype(np.float32), "en_train": cat.ids(movies) > 0}


def guardar(modo: str, logq: bool = True, con_texto: bool = False, params: dict = config.TORRES) -> str:
    train, _ = partir.cargar(modo)
    cat = catalogo.Catalogo(pd.read_parquet(config.PARQUET / "peliculas.parquet"), train)
    pos = ejemplos.positivos(train)
    hist, obj = ejemplos.pares(pos, cat.idx, params["historia"])
    txt_de = texto.cargar() if con_texto else None
    txt = txt_de(sorted(cat.idx, key=cat.idx.get), relleno=True) if con_texto else None
    print(f"{len(obj)} ejemplos, {cat.n_items} películas conocidas, {len(cat.generos)} géneros")
    modelo, curva, seg = entrenar(hist, obj, cat.tabla_generos(), txt, cat.n_items, params, logq)
    nom = nombre(logq, con_texto)
    ruta(modo, nom, "pt").parent.mkdir(parents=True, exist_ok=True)
    meta = {"nombre": nom, "modo": modo, "params": params, "logq": logq, "texto": con_texto,
            "n_items": cat.n_items, "generos": cat.generos, "curva": curva, "segundos": round(seg, 1),
            "d_texto": 0 if txt is None else int(txt.shape[1])}
    torch.save({"estado": modelo.state_dict(), "meta": meta}, ruta(modo, nom, "pt"))
    np.savez(ruta(modo, nom, "npz"), **vectores(modelo, cat, pos, txt_de, params["historia"]))
    ruta(modo, nom, "json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{nom}: {seg:.1f} s; guardado en {ruta(modo, nom, 'pt')} y {ruta(modo, nom, 'npz')}")
    return nom


def cargar_modelo(modo: str, nom: str) -> tuple[Torres, dict]:
    paquete = torch.load(ruta(modo, nom, "pt"), weights_only=True)
    m = paquete["meta"]
    modelo = Torres(m["n_items"], len(m["generos"]), m["params"]["dim"], m["d_texto"])
    modelo.load_state_dict(paquete["estado"])
    modelo.eval()
    return modelo, m


def cargar_vectores(modo: str, nom: str) -> dict:
    p = ruta(modo, nom, "npz")
    if not p.exists():
        raise SystemExit(f"falta {p}: corre antes uv run reco entrenar --modo {modo}")
    with np.load(p) as z:
        return {k: z[k] for k in z.files}
