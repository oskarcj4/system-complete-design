-- Las dos extensiones son "trusted": las puede crear el dueño de la base.
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- unaccent() no es IMMUTABLE porque su diccionario podría cambiar, y una columna generada exige IMMUTABLE.
-- Esta envoltura fija el diccionario. Si cambias las reglas de unaccent, hay que reescribir la tabla.
CREATE FUNCTION f_unaccent(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
  AS $$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$;

-- Como "spanish", pero quitando acentos antes de reducir cada palabra a su raíz.
CREATE TEXT SEARCH CONFIGURATION es_recetas (COPY = pg_catalog.spanish);
ALTER TEXT SEARCH CONFIGURATION es_recetas
  ALTER MAPPING FOR hword, hword_part, word WITH unaccent, spanish_stem;

CREATE TABLE recetas (
  id            bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  titulo        text        NOT NULL CHECK (length(titulo) BETWEEN 3 AND 120),
  ingredientes  text        NOT NULL,                       -- uno por línea
  pasos         text        NOT NULL,
  dieta         text        NOT NULL CHECK (dieta IN ('omnivora', 'vegetariana', 'vegana')),
  minutos       int         NOT NULL CHECK (minutos BETWEEN 1 AND 1440),
  valoraciones  int         NOT NULL DEFAULT 0 CHECK (valoraciones >= 0),
  version       bigint      NOT NULL DEFAULT 1,             -- la que viaja a Elasticsearch
  borrada       boolean     NOT NULL DEFAULT false,
  actualizada   timestamptz NOT NULL DEFAULT now(),
  busqueda      tsvector    GENERATED ALWAYS AS (
                    setweight(to_tsvector('es_recetas', titulo), 'A') ||
                    setweight(to_tsvector('es_recetas', ingredientes), 'B') ||
                    setweight(to_tsvector('es_recetas', pasos), 'C')) STORED,
  titulo_plano  text        GENERATED ALWAYS AS (lower(f_unaccent(titulo))) STORED
);

-- Índices parciales: las recetas borradas no ocupan sitio.
CREATE INDEX recetas_busqueda_gin ON recetas USING gin (busqueda) WHERE NOT borrada;
CREATE INDEX recetas_titulo_trgm  ON recetas USING gin (titulo_plano gin_trgm_ops) WHERE NOT borrada;

-- La api no puede borrar filas: borrar es marcar.
GRANT USAGE ON SCHEMA public TO recetas_app;
GRANT SELECT, INSERT, UPDATE ON recetas TO recetas_app;
