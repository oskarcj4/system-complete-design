-- En las pruebas no corre db/init: el rol tiene que existir antes de la migración.
CREATE ROLE recetas_app LOGIN PASSWORD 'prueba';
