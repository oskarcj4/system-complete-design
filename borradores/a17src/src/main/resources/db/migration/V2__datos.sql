-- 200 repartidores y cuatro zonas de Bogotá, dibujadas a ojo para el laboratorio.
INSERT INTO drivers (id, name)
SELECT n, 'Repartidor ' || n FROM generate_series(1, 200) AS n;

-- Cada anillo empieza y termina en el mismo punto, y cada par es "longitud latitud".
INSERT INTO zones (id, name, area) VALUES
  (1, 'Chapinero',   'SRID=4326;POLYGON((-74.070 4.630, -74.045 4.630, -74.045 4.670, -74.070 4.670, -74.070 4.630))'),
  (2, 'Usaquén',     'SRID=4326;POLYGON((-74.055 4.670, -74.020 4.670, -74.020 4.740, -74.055 4.740, -74.055 4.670))'),
  (3, 'Centro',      'SRID=4326;POLYGON((-74.090 4.590, -74.060 4.590, -74.060 4.630, -74.090 4.630, -74.090 4.590))'),
  (4, 'Teusaquillo', 'SRID=4326;POLYGON((-74.100 4.630, -74.070 4.630, -74.070 4.660, -74.100 4.660, -74.100 4.630))');
