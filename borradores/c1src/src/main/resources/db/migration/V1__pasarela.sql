-- Montos siempre en centavos (bigint). Nunca float.

CREATE TABLE merchants (
  id             bigint  PRIMARY KEY,
  name           text    NOT NULL,
  api_key_hash   bytea   NOT NULL UNIQUE CHECK (octet_length(api_key_hash) = 32),
  fee_bps        integer NOT NULL CHECK (fee_bps BETWEEN 0 AND 2000),   -- 350 = 3.50 %
  webhook_url    text    NOT NULL,
  webhook_secret text    NOT NULL CHECK (length(webhook_secret) >= 32)
);

-- ---------- Pagos: una máquina de estados ----------
CREATE TABLE payments (
  id             uuid        PRIMARY KEY DEFAULT uuidv7(),
  merchant_id    bigint      NOT NULL REFERENCES merchants,
  order_ref      text        NOT NULL CHECK (length(order_ref) BETWEEN 1 AND 64),
  amount         bigint      NOT NULL CHECK (amount BETWEEN 50 AND 99999999),
  currency       text        NOT NULL CHECK (currency = 'usd'),
  payment_method text        NOT NULL,                       -- pm_…: un token, nunca la tarjeta
  status         text        NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'unknown', 'succeeded', 'failed', 'refunded')),
  provider_id    text        UNIQUE,                         -- pi_…
  failure_code   text,
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now(),
  CHECK (status NOT IN ('succeeded', 'refunded') OR provider_id IS NOT NULL)
);
CREATE INDEX payments_created ON payments (created_at);
CREATE INDEX payments_open ON payments (updated_at) WHERE status IN ('pending', 'unknown');

-- La base rechaza una transición que no está en el dibujo, venga de donde venga el UPDATE.
CREATE FUNCTION payments_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    IF NEW.status <> 'pending' THEN
      RAISE EXCEPTION 'un pago nace en pending, no en %', NEW.status USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
  END IF;
  IF (NEW.merchant_id, NEW.amount, NEW.currency) IS DISTINCT FROM (OLD.merchant_id, OLD.amount, OLD.currency) THEN
    RAISE EXCEPTION 'el comercio, el monto y la moneda no cambian' USING ERRCODE = 'check_violation';
  END IF;
  IF NEW.status <> OLD.status AND (OLD.status, NEW.status) NOT IN (
       ('pending', 'unknown'), ('pending', 'succeeded'), ('pending', 'failed'),
       ('unknown', 'succeeded'), ('unknown', 'failed'), ('succeeded', 'refunded')) THEN
    RAISE EXCEPTION 'transición no permitida: % a %', OLD.status, NEW.status USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER payments_guard BEFORE INSERT OR UPDATE ON payments
  FOR EACH ROW EXECUTE FUNCTION payments_guard();

-- La clave se inserta antes que el pago, en la misma transacción: por eso la FK se comprueba al final.
CREATE TABLE idempotency_keys (
  merchant_id     bigint      NOT NULL REFERENCES merchants,
  idem_key        uuid        NOT NULL,
  request_hash    bytea       NOT NULL CHECK (octet_length(request_hash) = 32),
  payment_id      uuid        NOT NULL REFERENCES payments DEFERRABLE INITIALLY DEFERRED,
  locked_until    timestamptz,
  response_status smallint,
  response_body   text,
  created_at      timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (merchant_id, idem_key),
  CHECK ((response_status IS NULL) = (response_body IS NULL))
);

-- ---------- Ledger de doble entrada ----------
CREATE TABLE accounts (
  id          text   PRIMARY KEY,
  kind        text   NOT NULL CHECK (kind IN ('asset', 'liability', 'revenue')),
  merchant_id bigint REFERENCES merchants
);

CREATE TABLE ledger_tx (
  id         bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  payment_id uuid        NOT NULL REFERENCES payments,
  kind       text        NOT NULL CHECK (kind IN ('charge', 'refund')),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (payment_id, kind)                      -- un cobro y un reembolso por pago, como máximo
);

-- Positivo es débito, negativo es crédito. Un asiento completo suma cero.
CREATE TABLE ledger_entries (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tx_id      bigint NOT NULL REFERENCES ledger_tx,
  account_id text   NOT NULL REFERENCES accounts,
  amount     bigint NOT NULL CHECK (amount <> 0),
  currency   text   NOT NULL CHECK (currency = 'usd')
);
CREATE INDEX ledger_entries_tx ON ledger_entries (tx_id);

-- Se comprueba al hacer COMMIT (diferido): en medio de la transacción el asiento puede estar a medias.
CREATE FUNCTION ledger_balanced() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_tx    bigint;
  v_lines bigint;
  v_sum   numeric;
BEGIN
  IF TG_TABLE_NAME = 'ledger_tx' THEN v_tx := NEW.id; ELSE v_tx := NEW.tx_id; END IF;
  SELECT count(*), coalesce(sum(amount), 0) INTO v_lines, v_sum FROM ledger_entries WHERE tx_id = v_tx;
  IF v_lines < 2 OR v_sum <> 0 THEN
    RAISE EXCEPTION 'asiento % descuadrado: % líneas, suma %', v_tx, v_lines, v_sum
      USING ERRCODE = 'check_violation';
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER ledger_tx_balanced AFTER INSERT ON ledger_tx
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION ledger_balanced();
CREATE CONSTRAINT TRIGGER ledger_entry_balanced AFTER INSERT ON ledger_entries
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION ledger_balanced();

-- El ledger solo crece: un error se corrige con otro asiento, no editando el anterior.
CREATE FUNCTION ledger_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'el ledger no se edita ni se borra' USING ERRCODE = 'check_violation';
END $$;
CREATE TRIGGER ledger_tx_immutable BEFORE UPDATE OR DELETE ON ledger_tx
  FOR EACH ROW EXECUTE FUNCTION ledger_immutable();
CREATE TRIGGER ledger_entries_immutable BEFORE UPDATE OR DELETE ON ledger_entries
  FOR EACH ROW EXECUTE FUNCTION ledger_immutable();

-- ---------- Avisos al comercio (outbox) ----------
CREATE TABLE webhook_deliveries (
  id              uuid        PRIMARY KEY DEFAULT uuidv7(),   -- es el id del evento que ve la tienda
  merchant_id     bigint      NOT NULL REFERENCES merchants,
  payment_id      uuid        NOT NULL REFERENCES payments,
  type            text        NOT NULL,
  payload         text        NOT NULL,                       -- el body exacto que se firma y se manda
  attempts        integer     NOT NULL DEFAULT 0,
  next_attempt_at timestamptz NOT NULL DEFAULT now(),
  delivered_at    timestamptz,
  failed_at       timestamptz,
  last_error      text,
  UNIQUE (payment_id, type)
);
CREATE INDEX webhook_deliveries_due ON webhook_deliveries (next_attempt_at)
  WHERE delivered_at IS NULL AND failed_at IS NULL;

-- ---------- Avisos de Stripe (inbox) ----------
CREATE TABLE provider_events (
  event_id     text        PRIMARY KEY,
  type         text        NOT NULL,
  object_id    text        NOT NULL,                          -- pi_…
  received_at  timestamptz NOT NULL DEFAULT now(),
  processed_at timestamptz,
  attempts     integer     NOT NULL DEFAULT 0,
  last_error   text
);
CREATE INDEX provider_events_pending ON provider_events (received_at) WHERE processed_at IS NULL;

-- ---------- Conciliación ----------
CREATE TABLE reconciliation_runs (
  id          bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  day         date        NOT NULL,
  started_at  timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  checked     integer,
  problems    integer
);
-- Una sola corrida abierta por día.
CREATE UNIQUE INDEX reconciliation_runs_open ON reconciliation_runs (day) WHERE finished_at IS NULL;

CREATE TABLE reconciliation_items (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id      bigint NOT NULL REFERENCES reconciliation_runs,
  payment_id  uuid,
  provider_id text,
  problem     text   NOT NULL,
  detail      text   NOT NULL
);

-- ---------- La tienda de ejemplo ----------
CREATE TABLE shop_inbox (
  event_id    uuid        PRIMARY KEY,
  type        text        NOT NULL,
  payment_id  uuid        NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now()
);

-- ---------- Datos del laboratorio ----------
-- Las claves de API son tk_demo_norte y tk_demo_sur: solo sirven aquí. En la base queda su SHA-256.
INSERT INTO merchants VALUES
  (1, 'Tienda Norte', sha256('tk_demo_norte'::bytea), 350, 'http://tienda:8080/webhooks/pasarela/1',
   'secreto-de-laboratorio-tienda-norte-0001'),
  (2, 'Librería Sur', sha256('tk_demo_sur'::bytea), 290, 'http://tienda:8080/webhooks/pasarela/2',
   'secreto-de-laboratorio-libreria-sur-0002');
INSERT INTO accounts VALUES
  ('provider', 'asset', NULL),            -- lo que Stripe nos debe
  ('fees', 'revenue', NULL),              -- nuestra comisión
  ('merchant:1', 'liability', 1),         -- lo que le debemos a cada comercio
  ('merchant:2', 'liability', 2);

-- ---------- Permisos: mínimo privilegio. Nadie, salvo el dueño, borra. ----------
GRANT USAGE ON SCHEMA public TO pasarela_api, pasarela_worker, pasarela_tienda;
GRANT SELECT ON merchants, accounts TO pasarela_api, pasarela_worker;
-- La tienda solo necesita el secreto para verificar firmas, no el resto de la fila.
GRANT SELECT (id, webhook_secret) ON merchants TO pasarela_tienda;
GRANT SELECT, INSERT, UPDATE ON payments TO pasarela_api, pasarela_worker;
GRANT SELECT, INSERT ON ledger_tx, ledger_entries TO pasarela_api, pasarela_worker;
GRANT SELECT, INSERT, UPDATE ON idempotency_keys TO pasarela_api;
GRANT SELECT, INSERT ON webhook_deliveries TO pasarela_api;
GRANT SELECT, INSERT, UPDATE ON webhook_deliveries TO pasarela_worker;
GRANT SELECT, INSERT ON provider_events TO pasarela_api;
GRANT SELECT, UPDATE ON provider_events TO pasarela_worker;
GRANT SELECT, INSERT, UPDATE ON reconciliation_runs TO pasarela_worker;
GRANT SELECT, INSERT ON reconciliation_items TO pasarela_worker;
GRANT SELECT, INSERT ON shop_inbox TO pasarela_tienda;
