"""Figuras de la guía C1. Cajas, flechas y diagramas de secuencia con las clases del curso."""
import pathlib
import sys
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from seqdiag import seq as _seq  # noqa: E402


def seq(sid, title, desc, actors, msgs):
    """Mensajes como (tipo, de, a, texto); seqdiag los espera como (de, a, texto, tipo)."""
    return _seq(sid, title, desc, actors, [(a, b, label, kind) for kind, a, b, label in msgs])

FIGS = []


def figure(svg, caption):
    FIGS.append(caption)
    n = len(FIGS)
    return (f'<figure class="figure">\n<div class="figure-frame">\n{svg}\n</div>\n'
            f'<figcaption><b>Figura C1.{n}.</b> {caption}</figcaption>\n</figure>\n')


def svg(fid, w, h, title, desc, parts):
    marker = (f'<defs><marker id="{fid}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
              'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="dg-arrow"/></marker></defs>')
    body = "\n".join(parts).replace("{a}", f"url(#{fid}a)")
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="{fid}t {fid}d">\n'
            f'<title id="{fid}t">{escape(title)}</title>\n<desc id="{fid}d">{escape(desc)}</desc>\n'
            f'{marker}\n{body}\n</svg>')


def box(x, y, w, h, label, sub=(), cls="dg-box", layer=None, mono=False):
    style = f' style="--c: var(--l-{layer})"' if layer else ""
    if layer:
        cls = "dg-layer"
    if isinstance(sub, str):
        sub = (sub,)
    out = [f'<rect class="{cls}"{style} x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>']
    cx = x + w / 2
    top = y + h / 2 - (len(sub) * 15) / 2 + 4
    m = " dg-mono" if mono else ""
    out.append(f'<text class="dg-label{m}" x="{cx}" y="{top}" text-anchor="middle">{escape(label)}</text>')
    for i, s in enumerate(sub):
        out.append(f'<text class="dg-tiny" x="{cx}" y="{top + 17 + i * 15}" text-anchor="middle">{escape(s)}</text>')
    return "".join(out)


def arrow(d, cls="dg-edge"):
    return f'<path class="{cls}" fill="none" d="{d}" marker-end="{{a}}"/>'


def text(x, y, s, cls="dg-tiny", anchor="middle"):
    return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{escape(s)}</text>'


def fig_arq():
    p = [
        box(10, 30, 130, 56, "Comercio", "curl o su servidor", layer="client"),
        box(230, 20, 160, 76, "api", ("cobra, reembolsa,", "recibe avisos"), layer="service"),
        box(230, 190, 160, 76, "worker", ("avisa, resuelve,", "concilia"), layer="service"),
        box(600, 30, 160, 56, "Stripe", "modo de prueba", layer="external"),
        box(10, 200, 130, 56, "tienda", "recibe el aviso", layer="client"),
        box(450, 110, 120, 56, "primario", "PostgreSQL", layer="db"),
        box(640, 190, 120, 56, "réplica", "solo lectura", layer="db"),
        arrow("M140 50 H226"), text(183, 42, "REST + clave"),
        arrow("M390 40 H596"), text(495, 32, "PaymentIntent"),
        arrow("M600 70 H394"), text(495, 84, "webhook firmado"),
        arrow("M370 96 L450 122"), text(428, 102, "SQL", anchor="start"),
        arrow("M370 190 L450 156"), text(428, 188, "SQL", anchor="start"),
        arrow("M230 228 H144"), text(187, 220, "HMAC"),
        arrow("M570 150 L640 196"), text(618, 164, "WAL", anchor="start"),
        arrow("M390 74 C520 90 560 210 636 220", "dg-feedback"), text(526, 236, "lecturas"),
        arrow("M390 250 C500 300 690 150 690 90", "dg-feedback"), text(540, 292, "resolver y conciliar"),
    ]
    return figure(svg("fc1arq", 770, 305, "Las piezas de la pasarela",
                      "Un comercio llama a la api, que cobra en Stripe y guarda en el primario. La réplica copia el WAL y "
                      "atiende lecturas. El worker manda avisos firmados a la tienda, resuelve pagos abiertos y concilia.", p),
                  "Cuatro procesos de una misma imagen (<code>migrate</code>, <code>api</code>, <code>worker</code> y "
                  "<code>tienda</code>), dos PostgreSQL y Stripe. La línea punteada es un camino que no pasa por el usuario.")


def fig_tablas():
    p = [
        box(20, 30, 160, 56, "merchants", "clave, comisión, secreto", layer="db", mono=True),
        box(300, 30, 170, 56, "payments", "estado y monto", layer="db", mono=True),
        box(590, 30, 170, 56, "idempotency_keys", "huella y respuesta", layer="db", mono=True),
        box(300, 140, 170, 56, "ledger_tx", "un asiento", layer="db", mono=True),
        box(590, 140, 170, 56, "ledger_entries", "sus líneas", layer="db", mono=True),
        box(20, 140, 160, 56, "accounts", "a quién se anota", layer="db", mono=True),
        box(20, 250, 160, 56, "shop_inbox", "lo que ya vio la tienda", layer="client", mono=True),
        box(300, 250, 170, 56, "webhook_deliveries", "outbox", layer="queue", mono=True),
        box(590, 250, 170, 56, "provider_events", "inbox de Stripe", layer="queue", mono=True),
        arrow("M300 58 H184"), text(242, 50, "merchant_id"),
        arrow("M590 58 H474"), text(532, 50, "payment_id"),
        arrow("M385 140 V90"), text(394, 118, "payment_id", anchor="start"),
        arrow("M590 168 H474"), text(532, 160, "tx_id"),
        arrow("M640 196 C560 225 260 225 182 186"), text(410, 214, "account_id"),
        arrow("M300 262 C250 215 260 110 320 90"), text(262, 240, "payment_id", anchor="end"),
    ]
    return figure(svg("fc1tab", 770, 320, "Las tablas y sus referencias",
                      "payments apunta a merchants. idempotency_keys, ledger_tx y webhook_deliveries apuntan a payments. "
                      "ledger_entries apunta a ledger_tx y a accounts. provider_events y shop_inbox no tienen claves foráneas.", p),
                  "Las nueve tablas de datos (faltan las dos de la conciliación). Todo gira alrededor de "
                  "<code>payments</code>; el dinero vive aparte, en el ledger.")


def fig_estados():
    p = [
        box(20, 110, 130, 56, "pending", "nace aquí", mono=True),
        box(250, 20, 140, 56, "unknown", "no hubo respuesta", cls="dg-warnbox", mono=True),
        box(450, 110, 140, 56, "succeeded", "hay asiento", cls="dg-ok", mono=True),
        box(450, 220, 140, 56, "failed", "no se cobró", cls="dg-bad", mono=True),
        box(640, 110, 120, 56, "refunded", "devuelto", mono=True),
        arrow("M110 108 C140 60 190 48 246 48"),
        arrow("M152 138 H446"), text(250, 130, "Stripe dice que sí"),
        arrow("M110 168 C150 250 300 248 446 248"), text(230, 228, "Stripe dice que no"),
        arrow("M392 50 C450 50 500 70 510 106"), text(486, 62, "después: sí", anchor="start"),
        arrow("M330 78 C340 170 380 225 446 236"), text(326, 184, "después: no", anchor="end"),
        arrow("M592 138 H636"),
    ]
    return figure(svg("fc1est", 770, 290, "Máquina de estados de un pago",
                      "pending puede pasar a unknown, succeeded o failed. unknown puede pasar a succeeded o failed. "
                      "succeeded solo puede pasar a refunded. Ninguna otra transición existe.", p),
                  "Seis flechas y ninguna más. El trigger <code>payments_guard</code> rechaza cualquier otra, "
                  "la escriba la api, el worker o tú con <code>psql</code>.")


def fig_asiento():
    p = [
        text(20, 24, "Cobro de 100.00 USD con 3.50 % de comisión (montos en centavos)", "dg-group", "start"),
        box(20, 40, 230, 66, "provider", ("activo: Stripe nos debe", "+10000"), layer="external", mono=True),
        box(270, 40, 230, 66, "merchant:1", ("pasivo: debemos a la tienda", "-9650"), layer="client", mono=True),
        box(520, 40, 230, 66, "fees", ("ingreso: la comisión", "-350"), layer="service", mono=True),
        box(270, 130, 230, 44, "suma = 0", cls="dg-ok"),
        arrow("M135 108 L268 150"), arrow("M385 108 V126"), arrow("M635 108 L502 150"),
        text(20, 212, "El reembolso: las mismas tres líneas con el signo cambiado", "dg-group", "start"),
        box(20, 228, 230, 48, "provider  -10000", mono=True),
        box(270, 228, 230, 48, "merchant:1  +9650", mono=True),
        box(520, 228, 230, 48, "fees  +350", mono=True),
    ]
    return figure(svg("fc1led", 770, 290, "Un asiento de doble entrada",
                      "El cobro anota 10000 en provider, menos 9650 en merchant:1 y menos 350 en fees: suma cero. "
                      "El reembolso repite las líneas con el signo contrario.", p),
                  "La comisión es <code>(10000 × 350 + 5000) / 10000 = 350</code>, en enteros. Positivo es débito y "
                  "negativo es crédito: un asiento que no suma cero perdió o inventó dinero.")


def fig_apply():
    fuentes = [("La api", "respuesta del cobro"), ("Inbox", "webhook de Stripe"),
               ("Resolver", "pago abierto"), ("Conciliación", "diferencia del día")]
    p = []
    for i, (a, b) in enumerate(fuentes):
        y = 14 + i * 66
        p.append(box(20, y, 180, 52, a, b, layer="service"))
        p.append(arrow(f"M202 {y + 26} C250 {y + 26} 250 138 296 138"))
    p += [
        box(300, 92, 190, 92, "apply()", ("FOR UPDATE del pago", "¿sigue abierto?", "una sola transacción"), mono=True),
        box(570, 24, 180, 52, "payments", "nuevo estado", layer="db", mono=True),
        box(570, 112, 180, 52, "ledger", "asiento", layer="db", mono=True),
        box(570, 200, 180, 52, "outbox", "aviso pendiente", layer="queue", mono=True),
        arrow("M492 116 C530 116 530 50 566 50"), arrow("M492 138 H566"), arrow("M492 160 C530 160 530 226 566 226"),
    ]
    return figure(svg("fc1apl", 770, 280, "Cuatro caminos hacia un solo punto de escritura",
                      "La api, la inbox, el resolver y la conciliación llaman a apply, que bloquea la fila del pago y en "
                      "una transacción cambia el estado, escribe el asiento y encola el aviso.", p),
                  "Da igual quién llegue primero. El segundo espera el lock, encuentra el pago cerrado y no escribe nada.")


def fig_idem():
    p = []
    filas = [("INSERT … ON CONFLICT DO NOTHING", "¿insertó?", "sí: Run, cobra", "dg-ok"),
             ("comparar request_hash", "¿el mismo body?", "no: 422", "dg-bad"),
             ("mirar response_status", "¿ya respondió?", "sí: Replay", "dg-ok"),
             ("tomar locked_until", "¿lo tiene otra?", "sí: 409, reintenta", "dg-warnbox")]
    for i, (a, b, c, cls) in enumerate(filas):
        y = 14 + i * 76
        p.append(box(20, y, 330, 52, a, b, mono=True))
        p.append(box(480, y, 270, 52, c, cls=cls))
        p.append(arrow(f"M352 {y + 26} H476"))
        p.append(arrow(f"M185 {y + 54} V{y + 72}"))
    p.append(box(20, 318, 330, 44, "venció: Run, retoma el mismo pago", cls="dg-ok"))
    return figure(svg("fc1ide", 770, 375, "Qué pasa con una Idempotency-Key al llegar",
                      "Si el INSERT inserta, la clave es nueva y se cobra. Si no: con otro body, 422; con respuesta "
                      "guardada, se repite; con el lease vigente, 409; con el lease vencido, se retoma el mismo pago.", p),
                  "De arriba abajo. La primary key <code>(merchant_id, idem_key)</code> decide quién es el primero: "
                  "la base, no una comprobación en Java.")


def fig_inbox():
    p = [
        box(20, 40, 130, 56, "Stripe", "puede repetir", layer="external"),
        box(230, 40, 170, 56, "/webhooks/stripe", "verifica la firma", layer="service", mono=True),
        box(480, 40, 180, 56, "provider_events", "PK: event_id", layer="queue", mono=True),
        box(480, 160, 180, 56, "worker", "lee la inbox", layer="service"),
        box(230, 160, 170, 56, "Stripe: retrieve", "el estado de ahora", layer="external"),
        box(20, 160, 130, 56, "apply()", "ver figura C1.5", mono=True),
        arrow("M152 68 H226"), arrow("M402 68 H476"), arrow("M570 98 V156"),
        arrow("M478 188 H404"), arrow("M228 188 H154"),
        text(315, 118, "responde 200 sin hacer el trabajo"),
    ]
    return figure(svg("fc1inb", 770, 235, "El camino de un webhook de Stripe",
                      "El endpoint verifica la firma, guarda el evento en provider_events y responde 200. El worker lo lee, "
                      "pregunta a Stripe el estado actual del cobro y llama a apply.", p),
                  "El evento solo dice <em>qué mirar</em>. El estado se lo preguntas a Stripe.")


def fig_firma():
    p = [
        box(20, 20, 200, 52, "secreto del comercio", "solo tienda y pasarela", layer="db"),
        box(20, 100, 90, 52, "t", "segundos", mono=True),
        box(120, 100, 100, 52, "body", "bytes", mono=True),
        box(300, 60, 160, 60, "HMAC-SHA256", "sobre t.body", mono=True),
        box(530, 60, 230, 60, "Pasarela-Signature", "t=…,v1=hex", layer="queue", mono=True),
        arrow("M222 46 C260 46 260 80 296 80"), arrow("M222 126 C260 126 260 100 296 100"), arrow("M462 90 H526"),
        text(20, 190, "La tienda recalcula con su secreto y acepta solo si:", "dg-group", "start"),
        box(20, 205, 230, 50, "|ahora - t| <= 300 s", "no es una captura vieja", cls="dg-ok"),
        box(270, 205, 230, 50, "v1 coincide", "MessageDigest.isEqual", cls="dg-ok"),
        box(520, 205, 240, 50, "event id nuevo", "PK de shop_inbox", cls="dg-ok"),
    ]
    return figure(svg("fc1fir", 770, 270, "Firma y verificación de un aviso",
                      "La pasarela calcula HMAC-SHA256 del timestamp, un punto y el body con el secreto del comercio. La "
                      "tienda comprueba la antigüedad, compara en tiempo constante y deduplica por el id del evento.", p),
                  "La firma cubre la hora y el body: cambiar cualquiera de los dos la invalida.")


def fig_reintentos():
    p = [text(20, 24, "Un aviso que la tienda no contesta (esperas calculadas con first-delay = 10 s)", "dg-group", "start")]
    esperas = [10, 20, 40, 80, 160, 320, 640]
    for i in range(8):
        x = 20 + i * 94
        p.append(box(x, 50, 66, 46, f"#{i + 1}", cls="dg-bad" if i == 7 else "dg-box", mono=True))
        if i < 7:
            p.append(arrow(f"M{x + 68} 73 H{x + 91}"))
            p.append(text(x + 80, 118, f"{esperas[i]} s"))
    p.append(box(560, 140, 190, 40, "failed_at: se abandona", cls="dg-bad"))
    p.append(arrow("M711 98 V136"))
    p.append(text(20, 165, "Suma de las esperas: 1270 s, unos 21 minutos", "dg-small", "start"))
    return figure(svg("fc1rei", 770, 195, "Reintentos con espera creciente",
                      "Ocho intentos separados por 10, 20, 40, 80, 160, 320 y 640 segundos, 1270 segundos en total. "
                      "Después del octavo la fila queda marcada como fallida.", p),
                  "Cada espera es el doble de la anterior. Una tienda caída más de 21 minutos pierde el aviso: por eso "
                  "también puede preguntar con <code>GET /v1/payments/{id}</code>.")


def fig_concilia():
    p = [
        text(130, 22, "Lo nuestro (payments)", "dg-group"), text(640, 22, "Lo de Stripe (list)", "dg-group"),
        text(385, 22, "Hallazgo", "dg-group"),
    ]
    filas = [("succeeded 1000", "succeeded 1000", "coincide", "dg-ok"),
             ("unknown 2000", "succeeded 2000", "resuelto", "dg-ok"),
             ("succeeded 3000", "succeeded 3001", "monto_distinto", "dg-bad"),
             ("failed 4000", "succeeded 4000", "cobrado_sin_registrar", "dg-bad"),
             ("(no está)", "succeeded 700", "no_existe_aqui", "dg-bad"),
             ("unknown 500", "(no está)", "sin_rastro", "dg-warnbox")]
    for i, (a, b, c, cls) in enumerate(filas):
        y = 36 + i * 54
        p.append(box(20, y, 220, 42, a, mono=True))
        p.append(box(530, y, 220, 42, b, mono=True))
        p.append(box(280, y, 210, 42, c, cls=cls, mono=True))
    return figure(svg("fc1con", 770, 370, "Las dos columnas de la conciliación",
                      "Se comparan pago por pago: coincidencias, pagos abiertos que se resuelven, montos distintos, cobros "
                      "sin registrar, cobros que no existen aquí y pagos sin rastro en Stripe.", p),
                  "Solo la fila <code>resuelto</code> cambia datos, porque su respuesta no admite dudas. Las rojas las "
                  "tiene que mirar una persona.")


def fig_hilos():
    p = [text(20, 22, "Secuencial: la espera total es la suma", "dg-group", "start")]
    for i in range(8):
        p.append(box(20 + i * 92, 34, 86, 36, f"retrieve {i + 1}", mono=True))
    p.append(text(20, 112, "Con Semaphore(4): cuatro a la vez, el mismo trabajo en dos tandas", "dg-group", "start"))
    for i in range(8):
        col, row = divmod(i, 4)
        p.append(box(20 + col * 92, 124 + row * 42, 86, 36, f"retrieve {i + 1}", layer="service", mono=True))
    p.append(box(300, 124, 450, 162, "un solo hilo escribe en la base",
                 ("los hilos virtuales solo preguntan", "el resultado se recorre en el orden de entrada",
                  "un plazo por lote evita quedar colgado"), cls="dg-ok"))
    return figure(svg("fc1hil", 770, 300, "Consultas en serie y en paralelo",
                      "En serie, ocho consultas seguidas. Con un semáforo de cuatro permisos, dos tandas de cuatro. "
                      "La escritura en la base sigue en un solo hilo.", p),
                  "Si cada consulta tarda L, en serie son 8 × L y con cuatro permisos 2 × L. L lo mides tú.")


def fig_dup():
    s = seq("fc1dup", "Falla 1: el mismo pago dos veces a la vez",
            "Las dos requests llegan con la misma clave. La primera inserta la clave y cobra; la segunda encuentra la "
            "clave tomada y recibe 409. Un reintento posterior recibe la respuesta guardada.",
            [("c", "Comercio"), ("a", "api"), ("d", "PostgreSQL"), ("s", "Stripe")],
            [("req", "c", "a", "POST /v1/payments (clave K)"), ("req", "c", "a", "POST /v1/payments (clave K)"),
             ("req", "a", "d", "INSERT K: entra"), ("fail", "a", "d", "INSERT K: conflicto"),
             ("res", "a", "c", "409 IN_PROGRESS"), ("req", "a", "s", "create, clave pay-{id}"),
             ("res", "s", "a", "succeeded"), ("res", "a", "c", "201"),
             ("req", "c", "a", "reintento, clave K"), ("res", "a", "c", "201 replay")])
    return figure(s, "Un 409 no es un error del pago: dice que esperes y preguntes otra vez.")


def fig_timeout():
    s = seq("fc1to", "Falla 2: Stripe cobra y la respuesta se pierde",
            "La api llama a Stripe, Stripe cobra y la respuesta no llega. El pago queda unknown y la api responde 202. "
            "El reintento vuelve a llamar con la misma clave de Stripe y recibe el resultado original.",
            [("c", "Comercio"), ("a", "api"), ("d", "PostgreSQL"), ("s", "Stripe")],
            [("req", "c", "a", "POST (clave K)"), ("req", "a", "s", "create, pay-{id}"),
             ("fail", "s", "a", "respuesta perdida"), ("req", "a", "d", "status = unknown"),
             ("res", "a", "c", "202 unknown"), ("req", "c", "a", "POST (clave K)"),
             ("req", "a", "s", "create, pay-{id}"), ("res", "s", "a", "el mismo pi_…"),
             ("req", "a", "d", "succeeded + asiento"), ("res", "a", "c", "201")])
    return figure(s, "<code>unknown</code> es la respuesta honesta: ni éxito ni fracaso. La clave "
                     "<code>pay-{id}</code> es la que permite preguntar sin cobrar otra vez.")


def fig_replica():
    s = seq("fc1rep", "Falla 3: leer justo después de escribir, con la réplica atrasada",
            "El pago se escribe en el primario y se devuelve su LSN. Sin el header, la lectura va a la réplica y no "
            "encuentra nada. Con el header, la api ve que la réplica no llegó a ese LSN y lee del primario.",
            [("c", "Comercio"), ("a", "api"), ("p", "primario"), ("r", "réplica")],
            [("req", "c", "a", "POST /v1/payments"), ("req", "a", "p", "escribe"),
             ("res", "a", "c", "201 + Pasarela-LSN"), ("req", "c", "a", "GET sin header"),
             ("req", "a", "r", "SELECT"), ("fail", "a", "c", "404"),
             ("req", "c", "a", "GET con Min-LSN"), ("req", "a", "r", "¿ya aplicaste?"),
             ("fail", "r", "a", "no"), ("req", "a", "p", "SELECT"), ("res", "a", "c", "200")])
    return figure(s, "El 404 no es un bug de la réplica: es la replicación asíncrona haciendo lo que hace.")


def fig_descuadre():
    p = [
        box(20, 40, 150, 56, "BEGIN", "rol pasarela_api", mono=True),
        box(200, 40, 170, 56, "INSERT línea", "provider -1000", mono=True),
        box(400, 40, 170, 56, "INSERT línea", "merchant:1 +999", mono=True),
        box(600, 40, 150, 56, "COMMIT", "corre el trigger", cls="dg-bad", mono=True),
        arrow("M172 68 H196"), arrow("M372 68 H396"), arrow("M572 68 H596"),
        arrow("M675 98 V136"),
        box(470, 140, 280, 56, "check_violation", "suma -1: no queda ninguna línea", cls="dg-bad", mono=True),
        text(20, 160, "Los INSERT pasan: a mitad de camino un asiento", "dg-small", "start"),
        text(20, 180, "a medias es normal. Se juzga al final.", "dg-small", "start"),
    ]
    return figure(svg("fc1des", 770, 210, "Falla 4: un asiento al que le falta un centavo",
                      "Los dos INSERT se aceptan. Al hacer COMMIT corre el trigger diferido, ve que la suma es menos uno "
                      "y aborta la transacción entera.", p),
                  "<code>DEFERRABLE INITIALLY DEFERRED</code> mueve la comprobación al <code>COMMIT</code>.")
