CREATE TABLE conversations (
    id           uuid        PRIMARY KEY,
    title        text,
    summary      text        NOT NULL DEFAULT '',
    -- Id del último mensaje que ya está contado dentro del resumen.
    summary_upto bigint      NOT NULL DEFAULT 0,
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE messages (
    id                bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id   uuid        NOT NULL REFERENCES conversations (id),
    role              text        NOT NULL CHECK (role IN ('user', 'assistant')),
    content           text        NOT NULL,
    status            text        NOT NULL CHECK (status IN
                                  ('complete', 'generating', 'truncated', 'cancelled', 'error')),
    -- La Idempotency-Key del envío. Solo la llevan los mensajes de la persona.
    client_key        uuid,
    -- En una respuesta, el mensaje que contesta.
    reply_to          bigint      REFERENCES messages (id),
    prompt_tokens     integer,
    completion_tokens integer,
    created_at        timestamptz NOT NULL DEFAULT now(),
    updated_at        timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX messages_by_conversation ON messages (conversation_id, id);

-- El doble envío: la misma clave no puede entrar dos veces en una conversación.
CREATE UNIQUE INDEX messages_client_key ON messages (conversation_id, client_key)
    WHERE client_key IS NOT NULL;

-- Una sola generación a la vez por conversación, aunque haya varias réplicas de chat.
CREATE UNIQUE INDEX messages_one_generating ON messages (conversation_id)
    WHERE status = 'generating';
