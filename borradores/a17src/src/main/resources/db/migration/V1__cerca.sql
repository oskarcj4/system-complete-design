CREATE EXTENSION IF NOT EXISTS postgis;

-- Los lugares no se mueven. geography: las distancias salen en metros, sobre la Tierra.
CREATE TABLE places (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name      text   NOT NULL,
    category  text   NOT NULL,
    pos       geography(Point, 4326) NOT NULL,
    -- Longitud (X) primero y latitud (Y) después. La caja rechaza las dos coordenadas invertidas.
    CONSTRAINT places_in_area CHECK (
        ST_X(pos::geometry) BETWEEN -74.25 AND -73.98
        AND ST_Y(pos::geometry) BETWEEN 4.45 AND 4.85)
);
CREATE INDEX places_pos_gist ON places USING gist (pos);

-- Las geocercas: polígonos que responden "en qué zona cae este punto".
CREATE TABLE zones (
    id    integer PRIMARY KEY,
    name  text    NOT NULL,
    area  geography(Polygon, 4326) NOT NULL
);
CREATE INDEX zones_area_gist ON zones USING gist (area);

CREATE TABLE drivers (
    id    integer PRIMARY KEY,
    name  text    NOT NULL
);

-- La última posición conocida de cada repartidor. Es el respaldo cuando Redis no contesta.
CREATE TABLE driver_last (
    driver_id    integer     PRIMARY KEY REFERENCES drivers (id),
    pos          geography(Point, 4326) NOT NULL,
    recorded_at  timestamptz NOT NULL
);
CREATE INDEX driver_last_pos_gist ON driver_last USING gist (pos);

-- El recorrido. La clave primaria hace que reintentar un lote no duplique nada.
CREATE TABLE driver_history (
    driver_id    integer     NOT NULL REFERENCES drivers (id),
    recorded_at  timestamptz NOT NULL,
    pos          geography(Point, 4326) NOT NULL,
    PRIMARY KEY (driver_id, recorded_at)
);
