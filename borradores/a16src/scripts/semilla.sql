-- 20 000 recetas inventadas, siempre las mismas. Los triggers encolan cada una para el relay.
-- Correr una sola vez: docker compose exec -T postgres psql -U app -d app < scripts/semilla.sql
INSERT INTO recetas (titulo, ingredientes, pasos, dieta, minutos, valoraciones)
SELECT plato || ' de ' || base || ' ' || estilo,
       base || E'\n' || extra || E'\naceite\nsal',
       'Preparar ' || base || ' con ' || extra || ' y cocinar.',
       (ARRAY['omnivora', 'vegetariana', 'vegana'])[1 + n % 3],
       10 + (n * 7) % 110,
       (n * 13) % 50
FROM (
  SELECT n,
         (ARRAY['Sopa', 'Guiso', 'Tarta', 'Ensalada', 'Milanesas', 'Torta', 'Puré', 'Arroz'])[1 + n % 8] AS plato,
         (ARRAY['lentejas', 'zanahoria', 'pollo', 'calabaza', 'berenjena', 'chocolate', 'patata', 'choclo',
                'espinaca', 'manzana', 'porotos'])[1 + n % 11] AS base,
         (ARRAY['al horno', 'casera', 'rápida', 'con limón', 'de la abuela', 'picante', 'sin gluten'])
           [1 + n % 7] AS estilo,
         (ARRAY['cebolla', 'ajo', 'queso', 'tomate', 'huevos', 'leche', 'perejil', 'morrón', 'arroz',
                'nueces', 'miel', 'jengibre', 'comino'])[1 + n % 13] AS extra
  FROM generate_series(1, 20000) AS n
) AS s;
ANALYZE recetas;
