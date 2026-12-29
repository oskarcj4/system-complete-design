"""Rutas, constantes y perillas. Todo lo que se puede cambiar está aquí."""
import os
from pathlib import Path

DATOS = Path(os.getenv("PYMK_DATOS", "datos"))
SNAP = DATOS / "snap"
GRAFO = DATOS / "grafo"
INFORME = DATOS / "informe"

# ego-Facebook de SNAP. SNAP no publica un checksum: este SHA-256 se calculó
# sobre el archivo descargado el 28 de diciembre de 2026.
URL_SNAP = "https://snap.stanford.edu/data/facebook_combined.txt.gz"
SHA256_SNAP = "125e84db872eeba443d270c70315c256b0af43a502fcfe51f50621166ad035d7"

SEMILLA = 2026
OCULTAS = 0.10

# El grafo sintético: un anillo de mundo pequeño más unas cuentas famosas.
SINTETICO = {"nodos": 20_000, "vecinos": 20, "reconexion": 0.1,
             "famosos": 5, "seguidores": 4_000}
BASE_SINTETICA = 100_000

NEO4J_URI = os.getenv("PYMK_NEO4J", "bolt://127.0.0.1:57687")
NEO4J_AUTH = ("neo4j", os.getenv("PYMK_NEO4J_CLAVE", "laboratorio-ml06"))
REDIS_URL = os.getenv("PYMK_REDIS", "redis://127.0.0.1:56379/0")

ETIQUETAS = {"facebook": "Facebook", "sintetico": "Sintetico"}

TOPE = 200          # amigos que se leen de cada amigo intermedio
SIN_TOPE = 10**9
K = 10
CUPO_DIARIO = 20    # sugerencias distintas por persona y por día
AMORTIGUACION = 0.85  # dampingFactor de PageRank: la caminata sigue con 0.85
ITERACIONES = 20
MUESTRA = 200       # personas que se miden en la evaluación
