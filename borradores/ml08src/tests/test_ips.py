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
    r = Registro(np.array([0] * 10 + [1]), np.ones(11, dtype=int),
                 np.array([1.0] * 5 + [0] * 5 + [1]), np.full(11, 0.5))
    assert politicas.mas_popular(r, suavizado=0) == 1    # 1/1 gana a 5/10
    r2 = Registro(r.item, r.posicion,
                  np.array([1.0] * 9 + [0] + [1]), r.propension)
    assert politicas.mas_popular(r2, suavizado=0) == 1
    assert politicas.mas_popular(r2, suavizado=100) in (0, 1)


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
