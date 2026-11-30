"""Dónde viven los datos del laboratorio y las constantes que comparten los pasos."""
import os
from pathlib import Path

DATOS = Path(os.environ.get("RECO_DATOS", "datos"))
CRUDO = DATOS / "crudo"
PARQUET = DATOS / "parquet"
PARTICION = DATOS / "particion"
MATRIZ = DATOS / "matriz"
MODELOS = DATOS / "modelos"
INFORME = DATOS / "informe"

URL_ZIP = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
URL_MD5 = URL_ZIP + ".md5"
MD5_ZIP = "31a303aabbc519bd33d025e44d6c2570"
CARPETA_ZIP = "ml-latest-small"

UMBRAL_POSITIVO = float(os.environ.get("RECO_UMBRAL", "4.0"))
FRACCION_PRUEBA = 0.10
FRACCION_VALIDACION = 0.10
K = 10
BOOTSTRAP_N = 1000
SEMILLA = 42

ALS = {"factores": 64, "regularizacion": 0.1, "alpha": 10.0, "iteraciones": 15}
BPR = {"factores": 64, "tasa": 0.01, "regularizacion": 0.01, "iteraciones": 100}
REJILLA = {
    "als": {"factores": (16, 32, 64, 128), "regularizacion": (0.01, 0.1, 1.0), "alpha": (1.0, 10.0, 40.0)},
    "bpr": {"factores": (32, 64, 128), "tasa": (0.01, 0.05), "regularizacion": (0.001, 0.01)},
}

CANDIDATOS = 100
DIVERSIDAD = float(os.environ.get("RECO_DIVERSIDAD", "0.3"))
MODELO_API = os.environ.get("RECO_MODELO", "als")
