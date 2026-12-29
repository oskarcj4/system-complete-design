"""Productor y consumidor de Redpanda. La clave del mensaje es la persona: sus eventos llegan en orden."""
import json
import uuid

import redis
from confluent_kafka import Consumer, Producer
from confluent_kafka.admin import AdminClient, NewTopic

from feed import config, tienda


def validar(crudo: bytes) -> dict:
    """Un evento mal formado no se reintenta: se rechaza."""
    ev = json.loads(crudo)
    if not isinstance(ev, dict) or not {"event_id", "user_id", "movie_id", "rating"} <= ev.keys():
        raise ValueError("faltan campos")
    return {"event_id": str(ev["event_id"]), "user_id": int(ev["user_id"]),
            "movie_id": int(ev["movie_id"]), "rating": float(ev["rating"])}


def crear_topico() -> None:
    admin = AdminClient({"bootstrap.servers": config.KAFKA})
    if config.TOPICO in admin.list_topics(timeout=10).topics:
        return
    for futuro in admin.create_topics([NewTopic(config.TOPICO, num_partitions=3, replication_factor=1)]).values():
        futuro.result()


def productor() -> Producer:
    return Producer({"bootstrap.servers": config.KAFKA, "linger.ms": 5, "acks": "all",
                     "message.timeout.ms": 3000})


def publicar(p: Producer, ev: dict) -> None:
    p.produce(config.TOPICO, key=str(ev["user_id"]), value=json.dumps(ev).encode())
    p.poll(0)


def reproducir(filas, cuantos: int) -> int:
    """Publica los primeros eventos del tráfico. El id sale del contenido: repetir el comando no cuenta dos veces."""
    p, n = productor(), 0
    for e in filas.head(cuantos).itertuples():
        nombre = f"{e.user_id}:{e.movie_id}:{e.ts}"
        publicar(p, {"event_id": str(uuid.uuid5(uuid.NAMESPACE_URL, nombre)), "user_id": int(e.user_id),
                     "movie_id": int(e.movie_id), "rating": float(e.rating)})
        n += 1
    p.flush()
    return n


def consumir(r: redis.Redis, peliculas: dict) -> None:
    """Confirma el offset después de aplicar. Si Redis falla, el proceso termina y al volver repite desde ahí."""
    c = Consumer({"bootstrap.servers": config.KAFKA, "group.id": config.GRUPO,
                  "enable.auto.commit": False, "auto.offset.reset": "earliest"})
    c.subscribe([config.TOPICO])
    aplicados = repetidos = 0
    try:
        while True:
            m = c.poll(1.0)
            if m is None:
                continue
            if m.error():
                print(f"error del broker: {m.error()}")
                continue
            try:
                ev = validar(m.value())
            except (ValueError, TypeError) as error:
                print(f"evento descartado en el offset {m.offset()}: {error}")
            else:
                generos = peliculas.get(ev["movie_id"], {}).get("generos", [])
                if tienda.aplicar_evento(r, ev, generos):
                    aplicados += 1
                else:
                    repetidos += 1
            c.commit(message=m, asynchronous=False)
            if (aplicados + repetidos) % 500 == 0:
                print(f"{aplicados} aplicados, {repetidos} repetidos")
    finally:
        print(f"{aplicados} aplicados, {repetidos} repetidos")
        c.close()
