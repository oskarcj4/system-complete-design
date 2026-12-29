-- pg_trgm permite que ILIKE '%piz%' use un índice.
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE dishes (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text    NOT NULL,
    description text    NOT NULL DEFAULT '',
    price_cents integer NOT NULL CHECK (price_cents > 0),
    available   boolean NOT NULL DEFAULT true,
    photo_key   text
);
CREATE INDEX dishes_name_trgm ON dishes USING gin (name gin_trgm_ops);

CREATE TABLE couriers (
    id        text    PRIMARY KEY,
    available boolean NOT NULL DEFAULT false,
    -- El pedido que lleva ahora. UNIQUE: un pedido no puede tener dos repartidores.
    order_id  bigint  UNIQUE
);

CREATE TABLE orders (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id text        NOT NULL,
    total_cents integer     NOT NULL CHECK (total_cents > 0),
    status      text        NOT NULL DEFAULT 'CREATED'
                CHECK (status IN ('CREATED', 'PAID', 'ASSIGNED', 'PICKED_UP', 'DELIVERED')),
    courier_id  text        REFERENCES couriers (id),
    -- Sube con cada cambio de estado: el navegador descarta un aviso más viejo que lo que ya muestra.
    version     integer     NOT NULL DEFAULT 1,
    created_at  timestamptz NOT NULL DEFAULT now(),
    paid_at     timestamptz
);
ALTER TABLE couriers ADD FOREIGN KEY (order_id) REFERENCES orders (id);
-- La segunda barrera: un repartidor no puede estar en dos pedidos en curso, lo diga el código que lo diga.
CREATE UNIQUE INDEX one_active_order_per_courier ON orders (courier_id)
    WHERE status IN ('ASSIGNED', 'PICKED_UP');
CREATE INDEX orders_waiting ON orders (paid_at) WHERE status = 'PAID';

CREATE TABLE order_items (
    order_id    bigint  NOT NULL REFERENCES orders (id),
    dish_id     bigint  NOT NULL REFERENCES dishes (id),
    quantity    integer NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    price_cents integer NOT NULL,
    PRIMARY KEY (order_id, dish_id)
);

CREATE TABLE payments (
    id           uuid        PRIMARY KEY,
    order_id     bigint      NOT NULL REFERENCES orders (id),
    customer_id  text        NOT NULL,
    idem_key     text        NOT NULL,
    request_hash text        NOT NULL,
    amount_cents integer     NOT NULL,
    status       text        NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'SUCCEEDED', 'DECLINED')),
    created_at   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (customer_id, idem_key)
);
-- Como mucho un pago vivo (pendiente o cobrado) por pedido. Un rechazo deja probar de nuevo.
CREATE UNIQUE INDEX one_live_payment ON payments (order_id) WHERE status <> 'DECLINED';

-- El proveedor de pagos simulado guarda aquí lo que cobró. En la vida real esta tabla está en otra empresa.
CREATE TABLE provider_charges (
    provider_key text        PRIMARY KEY,
    amount_cents integer     NOT NULL,
    approved     boolean     NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now()
);

-- El evento se escribe en la misma transacción que el cambio, y el relay lo publica después (M07).
CREATE TABLE outbox (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id     bigint      NOT NULL,
    type         text        NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    published_at timestamptz
);
CREATE INDEX outbox_pending ON outbox (id) WHERE published_at IS NULL;

-- La bandeja de avisos del cliente. event_id como clave primaria: un aviso repetido no entra dos veces.
CREATE TABLE notifications (
    event_id    bigint      PRIMARY KEY,
    order_id    bigint      NOT NULL REFERENCES orders (id),
    customer_id text        NOT NULL,
    message     text        NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

INSERT INTO dishes (name, description, price_cents, photo_key) VALUES
    ('Pizza margarita', 'Tomate, mozzarella y albahaca', 6500, NULL),
    ('Pizza de pepperoni', 'Pepperoni y mozzarella', 7500, NULL),
    ('Tacos al pastor', 'Tres tacos con piña', 4500, NULL),
    ('Pupusas revueltas', 'Dos pupusas con curtido', 3000, NULL),
    ('Ensalada César', 'Lechuga, crutones y aderezo', 4000, NULL);
INSERT INTO couriers (id) VALUES ('carlos'), ('diana');
