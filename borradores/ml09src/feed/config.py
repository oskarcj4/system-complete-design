"""Rutas, direcciones y perillas. Todo lo que se puede cambiar sin tocar el código está aquí."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
CRUDO = DATOS / "crudo"
ARTEFACTOS = DATOS / "artefactos"
MODELOS = DATOS / "modelos"

URL_ZIP = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"

REDIS_URL = os.getenv("FEED_REDIS", "redis://127.0.0.1:56379/0")
KAFKA = os.getenv("FEED_KAFKA", "127.0.0.1:19092")
OTLP = os.getenv("FEED_OTLP", "http://127.0.0.1:54318/v1/traces")
API = os.getenv("FEED_API", "http://127.0.0.1:8000")
TOPICO = "eventos"
GRUPO = "features"

SEMILLA = 7
UMBRAL_POSITIVO = 4.0
CORTE_ARTEFACTOS = 0.70   # antes de esto se construyen vecinos y vectores
CORTE_RANKER = 0.85       # entre los dos cortes se entrena el ranker; después es el tráfico
DIMENSIONES = 32
VECINOS = 50
RECIENTES = 20
POR_FUENTE = 100

# Presupuesto en milisegundos. La suma es 200 y una prueba lo comprueba.
PRESUPUESTO_MS = {"features": 20, "candidatos": 40, "filtros": 15, "ranker": 80, "reranking": 15, "margen": 30}
TOTAL_MS = 200

HILOS_RANKER = 4
RANKER_DEMORA_MS = int(os.getenv("FEED_RANKER_DEMORA_MS", "0"))   # solo para la falla 2
CANARY_PCT = int(os.getenv("FEED_CANARY", "0"))                   # porcentaje de usuarios con el modelo v2
CACHE_LOCAL_S = float(os.getenv("FEED_CACHE_LOCAL_S", "1.0"))     # 0 apaga el caché en el proceso
FALLOS_PARA_ABRIR = 5
ABIERTO_S = 5.0
