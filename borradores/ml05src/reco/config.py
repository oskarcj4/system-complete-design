"""Dónde viven los datos del laboratorio y las constantes que comparten los pasos."""
import os
from pathlib import Path

DATOS = Path(os.environ.get("RECO_DATOS", "datos"))
CRUDO = DATOS / "crudo"
PARQUET = DATOS / "parquet"
PARTICION = DATOS / "particion"
FEATURES = DATOS / "features"
MODELOS = DATOS / "modelos"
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

CANDIDATOS = 200
K_RANKING = 10
VENTANA_DIAS = 30
MIN_HISTORIA = 5
FRACCION_CALIBRACION = 0.2

ARBOLES = {"n_estimators": 200, "learning_rate": 0.05, "num_leaves": 31, "min_child_samples": 50,
           "random_state": SEMILLA, "deterministic": True, "force_row_wise": True, "verbose": -1}

ZONA_LOTE = "UTC"
ZONA = os.environ.get("RECO_ZONA", ZONA_LOTE)
RANKER_API = os.environ.get("RECO_RANKER", "lambdamart")
