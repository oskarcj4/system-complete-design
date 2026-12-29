CREATE TABLE encargos (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    duracion_ms  integer     NOT NULL CHECK (duracion_ms BETWEEN 1 AND 10000),
    estado       text        NOT NULL CHECK (estado IN ('pendiente', 'en_curso', 'hecho')),
    tomado_por   text,
    tomado_en    timestamptz,
    creado_en    timestamptz NOT NULL DEFAULT now(),
    terminado_en timestamptz
);

-- Los trabajadores solo miran los pendientes: el índice guarda solo esos.
CREATE INDEX encargos_pendientes ON encargos (id) WHERE estado = 'pendiente';
