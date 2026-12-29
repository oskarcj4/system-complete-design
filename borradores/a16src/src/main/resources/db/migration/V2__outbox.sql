-- Lo que falta indexar. Solo guarda QUÉ receta cambió; el relay lee su estado actual al enviarla.
CREATE TABLE outbox_busqueda (
  id        bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  receta_id bigint      NOT NULL REFERENCES recetas (id),
  creado    timestamptz NOT NULL DEFAULT now(),
  intentos  int         NOT NULL DEFAULT 0,
  proximo   timestamptz NOT NULL DEFAULT now(),
  error     text
);
CREATE INDEX outbox_pendientes ON outbox_busqueda (id) WHERE intentos < 8;

-- A qué índices escribe el relay. Durante un reindexado son dos.
CREATE TABLE destinos_indice (
  nombre text        PRIMARY KEY,
  listo  boolean     NOT NULL DEFAULT false,   -- true cuando terminó su relleno
  creado timestamptz NOT NULL DEFAULT now()
);
INSERT INTO destinos_indice (nombre, listo) VALUES ('recetas-v1', true);

-- La versión y el evento los pone la base: ningún camino de escritura puede olvidarlos.
CREATE FUNCTION recetas_versionar() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  NEW.version := OLD.version + 1;
  NEW.actualizada := now();
  RETURN NEW;
END $$;

CREATE FUNCTION recetas_encolar() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO outbox_busqueda (receta_id) VALUES (NEW.id);
  RETURN NULL;
END $$;

CREATE TRIGGER recetas_antes_de_cambiar BEFORE UPDATE ON recetas
  FOR EACH ROW EXECUTE FUNCTION recetas_versionar();
CREATE TRIGGER recetas_despues_de_escribir AFTER INSERT OR UPDATE ON recetas
  FOR EACH ROW EXECUTE FUNCTION recetas_encolar();

GRANT SELECT, INSERT, UPDATE, DELETE ON outbox_busqueda, destinos_indice TO recetas_app;
