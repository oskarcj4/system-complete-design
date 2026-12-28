-- El documento es el log. documents guarda lo que hace falta para escribir en él sin pisarse.
CREATE TABLE documents (
    id         uuid        PRIMARY KEY,
    title      text        NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    -- Sube cada vez que un proceso toma el documento. Una escritura con una época vieja no entra.
    epoch      bigint      NOT NULL DEFAULT 0,
    head_rev   bigint      NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE revisions (
    doc_id     uuid        NOT NULL REFERENCES documents (id),
    rev        bigint      NOT NULL CHECK (rev > 0),
    op         jsonb       NOT NULL,
    client_id  text        NOT NULL,
    seq        bigint      NOT NULL,
    user_name  text        NOT NULL,
    epoch      bigint      NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (doc_id, rev),
    UNIQUE (doc_id, client_id, seq)
);

CREATE TABLE snapshots (
    doc_id     uuid        NOT NULL REFERENCES documents (id),
    rev        bigint      NOT NULL,
    object_key text        NOT NULL,
    sha256     text        NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (doc_id, rev)
);
