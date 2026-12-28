import numpy as np
import pytest

from exp import ips, politicas
from exp.mirar import falsos_positivos
from exp.obd import Registro, leer

ITEM = np.array([0, 1, 0, 1])
CLIC = np.array([1.0, 0, 0, 1])
PROP = np.array([0.5, 0.5, 0.25, 0.25])
NUEVA = (ITEM == 0).astype(float)     # siempre el ítem 0


def test_ips_y_snips_a_mano():
    w = ips.pesos(NUEVA, PROP)
    assert w.tolist() == [2, 0, 4, 0]
    assert ips.ips(CLIC, w) == 0.5                      # 2 / 4
    assert ips.snips(CLIC, w) == pytest.approx(1 / 3)   # 2 / 6
    assert ips.muestra_efectiva(w) == pytest.approx(1.8)  # 36 / 20


def test_el_tope_recorta_el_peso():
    w = ips.pesos(NUEVA, PROP, tope=3)
    assert w.tolist() == [2, 0, 3, 0]
    assert ips.snips(CLIC, w) == pytest.approx(0.4)     # 2 / 5


def test_propension_cero_es_un_error():
    with pytest.raises(ValueError):
        ips.pesos(NUEVA, np.array([0.5, 0.5, 0.0, 0.5]))


def test_lo_popular_suaviza_los_items_con_pocas_vistas():
    # ítem 0: 80 de 100; ítem 1: 1 de 1; ítem 2: 0 de 100. Media = 81 / 201
    item = np.array([0] * 100 + [1] + [2] * 100)
    clic = np.array([1.0] * 80 + [0] * 20 + [1] + [0] * 100)
    r = Registro(item, np.ones(201, dtype=int), clic, np.full(201, 0.5))
    assert politicas.mas_popular(r, suavizado=0) == 1     # 1.00 contra 0.80
    assert politicas.mas_popular(r, suavizado=10) == 0    # 0.76 contra 0.46


def test_leer_ordena_por_tiempo_y_avisa_si_falta_una_columna(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("timestamp,item_id,position,click,propensity_score\n"
                 "2,7,1,0,0.5\n1,3,2,1,0.25\n", encoding="utf-8")
    assert leer(f).item.tolist() == [3, 7]
    f.write_text("timestamp,item_id,position,click\n1,3,2,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="propensity_score"):
        leer(f)


def test_mirar_mas_veces_nunca_baja_los_falsos():
    cada_vez, al_final = falsos_positivos(14, 500, 0.05, 2000, semilla=1)
    assert cada_vez >= al_final
