-- Cancela un trabajo que todavía espera y devuelve toda la reserva.
-- KEYS: 1 queue, 2 reservations
-- ARGV: 1 id, 2 user, 3 capacity
local job = 'job:' .. ARGV[1]
local j = redis.call('HMGET', job, 'user', 'cost', 'state')

if j[1] ~= ARGV[2] then return {'NOT_FOUND'} end
if j[3] ~= 'queued' then return {'NOT_QUEUED', j[3]} end
redis.call('ZREM', KEYS[1], ARGV[1])
if redis.call('ZREM', KEYS[2], ARGV[1]) == 1 then
  local q = 'quota:' .. j[1]
  local tokens = tonumber(redis.call('HGET', q, 'tokens'))
  if tokens then
    redis.call('HSET', q, 'tokens', math.min(tonumber(ARGV[3]), tokens + tonumber(j[2])))
  end
end
redis.call('HSET', job, 'state', 'cancelled')
redis.call('DEL', 'active:' .. j[1], 'hb:' .. ARGV[1])
return {'OK'}
