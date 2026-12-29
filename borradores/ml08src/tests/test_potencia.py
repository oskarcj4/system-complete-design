from exp import potencia


def test_regla_16_del_modulo():
    # 16 * 0.05 * 0.95 / 0.001^2 = 760 000
    assert round(potencia.regla_16(0.0475, 0.001)) == 760_000


def test_la_mitad_de_delta_cuesta_cuatro_veces():
    assert potencia.regla_16(0.0475, 0.0005) == 4 * potencia.regla_16(0.0475, 0.001)


def test_el_n_calculado_alcanza_la_potencia():
    n = potencia.n_proporciones(0.05, 0.01)
    assert potencia.potencia_de(n, 0.05, 0.01) >= 0.8
    assert potencia.potencia_de(n // 2, 0.05, 0.01) < 0.8


def test_sin_redondear_pide_un_poco_menos():
    # 2 * (1.95996 + 0.84162)^2 = 15.70, menos que 16
    assert potencia.n_medias(1.0, 1.0) == 16
    assert potencia.n_medias(1.0, 0.1) == 1570
