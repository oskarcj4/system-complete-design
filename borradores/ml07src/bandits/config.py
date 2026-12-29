"""Las constantes de la guía, en un solo lugar."""

import os
from pathlib import Path

DATOS = Path(os.environ.get("BANDITS_DATOS", "datos"))

# Tres miniaturas de un video (M47, sección 47.5). El CTR real es del simulador:
# ninguna política lo lee.
NOMBRES = ("miniatura 1", "miniatura 2", "miniatura 3")
CTR = (0.040, 0.050, 0.065)

IMPRESIONES = 10_000
SEMILLAS = 30

EPSILON = 0.1
CALENTAMIENTO = 20      # pruebas por brazo antes de que el codicioso decida
MUESTRAS_PROPENSION = 1_000

# Bandit contextual: el vector es [1, es_de_accion, es_movil]. El CTR real es theta · x.
THETA = (
    (0.040, 0.000, 0.010),   # la cara del protagonista
    (0.030, 0.050, 0.000),   # la escena de acción
    (0.050, -0.020, -0.005),  # el afiche
)
ALFA = 0.1              # ancho del bono de LinUCB
RIDGE = 1.0             # la regularización de LinUCB

# El bucle de retroalimentación (M47, sección 47.7).
ITEMS = 20
DIAS = 30
SESIONES = 1_000
LUGARES = 5
CTR_ITEM = 0.05
