"""Dónde viven los datos del laboratorio y las constantes que comparten los pasos."""
import os
from pathlib import Path

DATOS = Path(os.environ.get("RECO_DATOS", "datos"))
CRUDO = DATOS / "crudo"
PARQUET = DATOS / "parquet"
PARTICION = DATOS / "particion"
MODELOS = DATOS / "modelos"
INDICES = DATOS / "indices"
TEXTO = DATOS / "texto"
INFORME = DATOS / "informe"

URL_ZIP = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
URL_MD5 = URL_ZIP + ".md5"
MD5_ZIP = "31a303aabbc519bd33d025e44d6c2570"
CARPETA_ZIP = "ml-latest-small"

UMBRAL_POSITIVO = float(os.environ.get("RECO_UMBRAL", "4.0"))
FRACCION_PRUEBA = 0.10
K = 100
BOOTSTRAP_N = 1000
SEMILLA = 42

TORRES = {"dim": 64, "historia": 50, "lote": 512, "epocas": 10, "tasa": 0.003, "temperatura": 0.05}
HNSW = {"m": 32, "ef_construccion": 200, "ef_busqueda": 128}
IVFPQ = {"nlist": 64, "nprobe": 8, "subvectores": 16, "bits": 8}

STOCK = float(os.environ.get("RECO_STOCK", "0.9"))
PG_URL = os.environ.get("RECO_PG", "postgresql://reco:reco@127.0.0.1:55440/reco")
PG_EF = 128

OLLAMA = os.environ.get("RECO_OLLAMA", "http://127.0.0.1:11434")
MODELO_TEXTO = "nomic-embed-text"
MODELO_API = os.environ.get("RECO_MODELO", "torres")
INDICE_API = os.environ.get("RECO_INDICE", "hnsw")
