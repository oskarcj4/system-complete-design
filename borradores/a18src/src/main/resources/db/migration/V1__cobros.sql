-- Treinta clientes con el mismo plan. El precio vive acá: un cobro usa el precio vigente cuando se procesa.
CREATE TABLE customers (
    id              text    PRIMARY KEY,
    price_cents     integer NOT NULL CHECK (price_cents > 0),
    issued_version  bigint  NOT NULL DEFAULT 0,   -- último número que repartió la api
    applied_version bigint  NOT NULL DEFAULT 0    -- último número que aplicó el worker
);

INSERT INTO customers (id, price_cents)
SELECT 'cus-' || lpad(n::text, 2, '0'), 990 FROM generate_series(1, 30) AS n;

-- Qué evento ya tiene número: volver a pedir el mismo cobro repite el mismo evento.
CREATE TABLE issued_events (
    event_id    text   PRIMARY KEY,
    customer_id text   NOT NULL REFERENCES customers,
    version     bigint NOT NULL,
    UNIQUE (customer_id, version)
);

-- La memoria del consumidor idempotente: una fila por grupo y evento.
CREATE TABLE processed_events (
    consumer     text        NOT NULL,
    event_id     text        NOT NULL,
    processed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (consumer, event_id)
);

-- El cobro simulado. Sin UNIQUE (customer_id, period) a propósito: si el dedupe falla, se ve.
CREATE TABLE charges (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  text        NOT NULL REFERENCES customers,
    period       text        NOT NULL,
    amount_cents integer     NOT NULL,
    event_id     text        NOT NULL,
    version      bigint      NOT NULL,
    worker       text        NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now()
);

-- Fallas provocadas: "los próximos N eventos de este tipo de este cliente fallan" (-1: siempre).
CREATE TABLE faults (
    customer_id text    NOT NULL,
    event_type  text    NOT NULL,
    remaining   integer NOT NULL,
    PRIMARY KEY (customer_id, event_type)
);

-- La proyección del grupo reports: se puede borrar y reconstruir desde el log.
CREATE TABLE period_totals (
    period text    PRIMARY KEY,
    events integer NOT NULL
);
