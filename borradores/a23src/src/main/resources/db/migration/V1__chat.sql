-- El mensaje y su estado. El buzón de una persona son sus filas sin delivered_at.
CREATE TABLE messages (
    sender        text        NOT NULL,
    id            uuid        NOT NULL,   -- lo genera el cliente: con él se reconoce un reintento
    recipient     text        NOT NULL,
    seq           bigint      NOT NULL,   -- orden dentro del buzón del destinatario
    body          text        NOT NULL CHECK (length(body) BETWEEN 1 AND 4000),
    created_at    timestamptz NOT NULL DEFAULT now(),
    delivered_at  timestamptz,
    read_at       timestamptz,
    PRIMARY KEY (sender, id),
    UNIQUE (recipient, seq),
    CHECK (read_at IS NULL OR delivered_at IS NOT NULL)
);

-- Índice parcial: solo lo pendiente. Lo entregado sale del índice y no lo hace crecer.
CREATE INDEX messages_pending ON messages (recipient, seq) WHERE delivered_at IS NULL;

-- Un contador por destinatario. Su fila es además el lock que ordena los envíos a una misma persona.
CREATE TABLE mailbox_counters (
    recipient  text   PRIMARY KEY,
    last_seq   bigint NOT NULL
);
