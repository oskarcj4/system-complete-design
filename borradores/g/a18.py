# Genera proyectos/a18-kafka.html. Uso: python borradores/g/a18.py <carpeta para el fragmento>
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from a18_comun import lib  # noqa: E402
import a18_1, a18_2, a18_3  # noqa: E402,E401

lib.SCR = pathlib.Path(sys.argv[1]).resolve()

META = {
    'id': 'a18', 'num': 'A18', 'file': 'a18-kafka.html', 'title': 'Kafka con reintentos y DLQ',
    'desc': 'Los cobros mensuales de una suscripción sobre Kafka en modo KRaft, con Spring Boot y PostgreSQL: claves y '
            'particiones, grupos, lag y rebalanceo, productor idempotente, tabla de procesados, topics de reintento, '
            'DLQ y reinyección, reproceso y procesamiento en paralelo sin perder orden.',
    'lead': 'Cobrar a cada cliente una sola vez cuando el log puede entregar dos. Vas a matar al worker entre el cobro '
            'y la confirmación, a envenenar una partición, a ver un reintento cobrar el precio viejo y a volver a leer '
            'el pasado. El cobro es simulado; las fallas son de verdad.',
    'block': 'Bloque 5', 'time': '5 a 7 h', 'mods': 'M07', 'exercises': True,
}

body = a18_1.build() + a18_2.build() + a18_3.build()
lib.check_ids(body)
sys.exit(lib.build(META, body, 'a18'))
