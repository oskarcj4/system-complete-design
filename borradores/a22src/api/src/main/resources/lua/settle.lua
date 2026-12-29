-- Reconcilia una reserva exactamente una vez: cobra lo real y libera el turno.
-- KEYS: 1 lock:gen, 2 reservations
-- ARGV: 1 id, 2 owner, 3 state, 4 actual, 5 answer, 6 in, 7 out, 8 capacity
local job = 'job:' .. ARGV[1]
local j = redis.call('HMGET', job, 'user', 'cost')

-- La marca de "ya liquidado" es salir del sorted set: solo un ZREM devuelve 1.
if redis.call('ZREM', KEYS[2], ARGV[1]) == 0 or not j[1] then
  if redis.call('GET', KEYS[1]) == ARGV[1] .. '|' .. ARGV[2] then redis.call('DEL', KEYS[1]) end
  return {'ALREADY'}
end

local capacity = tonumber(ARGV[8])
local delta = tonumber(j[2]) - tonumber(ARGV[4])
local q = 'quota:' .. j[1]
local tokens = tonumber(redis.call('HGET', q, 'tokens'))
-- delta negativo: costó más que lo reservado y el saldo puede quedar en deuda.
if tokens then
  redis.call('HSET', q, 'tokens', math.min(capacity, tokens + delta))
end

redis.call('HSET', job, 'state', ARGV[3], 'answer', ARGV[5], 'in', ARGV[6], 'out', ARGV[7],
  'charged', ARGV[4])
redis.call('DEL', 'active:' .. j[1])
if redis.call('GET', KEYS[1]) == ARGV[1] .. '|' .. ARGV[2] then redis.call('DEL', KEYS[1]) end
return {'OK', tostring(delta)}
