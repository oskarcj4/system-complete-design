-- KEYS: drivers:geo, drivers:seen. ARGV: hora de corte en ms, máximo por pasada.
-- Buscar y borrar en el mismo script: un reporte no puede colarse entre las dos cosas.
local old = redis.call('ZRANGEBYSCORE', KEYS[2], '-inf', '(' .. ARGV[1], 'LIMIT', 0, ARGV[2])
if #old > 0 then
  redis.call('ZREM', KEYS[1], unpack(old))
  redis.call('ZREM', KEYS[2], unpack(old))
end
return #old
