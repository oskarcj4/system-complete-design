import pytest

from feed import eventos, tienda


def test_el_mismo_evento_cuenta_una_vez(redis_sync):
    ev = {"event_id": "x", "user_id": 2, "movie_id": 20, "rating": 4.0}
    assert tienda.aplicar_evento(redis_sync, ev, ["Comedy"]) is True
    assert tienda.aplicar_evento(redis_sync, ev, ["Comedy"]) is False
    assert redis_sync.hget("u:2", "n") == "1"
    assert redis_sync.zscore("popular", "20") == 3.0 and redis_sync.hget("i:20", "positivos") == "3"


def test_un_rating_bajo_no_sube_la_popularidad(redis_sync):
    tienda.aplicar_evento(redis_sync, {"event_id": "y", "user_id": 2, "movie_id": 30, "rating": 1.0}, ["Drama"])
    assert redis_sync.zscore("popular", "30") == 1.0 and redis_sync.sismember("u:2:vistos", "30")


def test_validar_rechaza_lo_incompleto():
    with pytest.raises(ValueError):
        eventos.validar(b'{"user_id": 1}')
    with pytest.raises(ValueError):
        eventos.validar(b"no es json")
