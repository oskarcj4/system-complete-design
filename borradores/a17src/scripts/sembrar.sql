-- 20 000 lugares repartidos al azar por la zona de servicio. setseed: cada corrida genera los mismos.
SELECT setseed(0.17);
TRUNCATE places RESTART IDENTITY;
INSERT INTO places (name, category, pos)
SELECT 'Lugar ' || n,
       (ARRAY['restaurante', 'farmacia', 'mercado', 'tienda'])[1 + (n % 4)],
       ST_SetSRID(ST_MakePoint(-74.15 + random() * 0.13,     -- longitud
                               4.55 + random() * 0.20),      -- latitud
                  4326)::geography
FROM generate_series(1, 20000) AS n;
ANALYZE places;
