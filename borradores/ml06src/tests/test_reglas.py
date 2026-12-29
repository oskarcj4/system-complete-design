from personas import reglas


def test_el_bloqueo_vale_en_las_dos_direcciones():
    m = reglas.MemoriaReglas()
    m.bloquear(1, 2)
    assert reglas.filtrar(1, [2, 3], m.leer(1)) == [3]
    assert reglas.filtrar(2, [1, 3], m.leer(2)) == [3]


def test_el_rechazo_vale_en_las_dos_direcciones():
    m = reglas.MemoriaReglas()
    m.rechazar(1, 2)
    assert reglas.filtrar(2, [1], m.leer(2)) == []


def test_nunca_se_sugiere_a_si_misma():
    assert reglas.filtrar(1, [1, 2], reglas.Reglas()) == [2]


def test_la_explicacion_respeta_la_privacidad():
    r = reglas.Reglas(bloqueados={4}, privados={3})
    assert reglas.explicar({5, 3, 4, 2}, r) == [2, 5]


def test_el_cupo_no_cuenta_dos_veces():
    m = reglas.MemoriaReglas()
    assert m.reservar(1, [10, 11, 12], 2) == [10, 11]
    assert m.reservar(1, [12, 11, 10], 2) == [11, 10]
