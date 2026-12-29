-- Cierra lo que quedó abierto: reservas vencidas y trabajos que nadie espera.
-- KEYS: 1 lock:gen, 2 queue, 3 reservations
-- ARGV: 1 capacity
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
local capacity = tonumber(ARGV[1])
local died, expired, abandoned = 0, 0, 0

local function refund(user, cost)
  local q = 'quota:' .. user
  local tokens = tonumber(redis.call('HGET', q, 'tokens'))
  if tokens then
    redis.call('HSET', q, 'tokens', math.min(capacity, tokens + tonumber(cost)))
  end
end

local function close(id, state, giveBack)
  local job = 'job:' .. id
  local j = redis.call('HMGET', job, 'user', 'cost')
  redis.call('ZREM', KEYS[2], id)
  redis.call('ZREM', KEYS[3], id)
  if j[1] then
    if giveBack then refund(j[1], j[2]) end
    redis.call('HSET', job, 'state', state, 'charged', giveBack and 0 or j[2])
    redis.call('DEL', 'active:' .. j[1])
  end
end

-- 1) Reservas cuyo plazo pasó.
for _, id in ipairs(redis.call('ZRANGEBYSCORE', KEYS[3], '-inf', now, 'LIMIT', 0, 100)) do
  if redis.call('HGET', 'job:' .. id, 'state') == 'running' then
    -- El proceso que generaba dejó de renovar: la CPU ya se gastó, no se devuelve.
    close(id, 'failed', false)
    local lock = redis.call('GET', KEYS[1])
    if lock and string.sub(lock, 1, #id + 1) == id .. '|' then redis.call('DEL', KEYS[1]) end
    died = died + 1
  else
    close(id, 'expired', true)
    expired = expired + 1
  end
end

-- 2) En la cola sin heartbeat: el navegador se fue. Se devuelve todo.
for _, id in ipairs(redis.call('ZRANGE', KEYS[2], 0, -1)) do
  if redis.call('EXISTS', 'hb:' .. id) == 0 then
    close(id, 'abandoned', true)
    abandoned = abandoned + 1
  end
end

return {died, expired, abandoned}
