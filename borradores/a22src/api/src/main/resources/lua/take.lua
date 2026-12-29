-- Toma el siguiente trabajo, solo si nadie está generando.
-- KEYS: 1 lock:gen, 2 queue, 3 reservations
-- ARGV: 1 owner, 2 leaseMs, 3 capacity
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)

-- El turno está ocupado. Si es mío y estoy pidiendo otro, la respuesta anterior
-- se perdió (un timeout de red): devuelvo el mismo trabajo en lugar de dejarlo morir.
local lock = redis.call('GET', KEYS[1])
if lock then
  local id, owner = string.match(lock, '^(.-)|(.*)$')
  if owner ~= ARGV[1] then return {} end
  local mine = redis.call('HMGET', 'job:' .. id, 'user', 'prompt', 'model', 'maxTokens',
    'cost', 'weight', 'state')
  if mine[7] == 'running' then
    redis.call('PEXPIRE', KEYS[1], ARGV[2])
    redis.call('ZADD', KEYS[3], 'XX', now + tonumber(ARGV[2]), id)
    return {id, mine[2], mine[3], mine[4], mine[5], mine[6]}
  end
  redis.call('DEL', KEYS[1])
end

while true do
  local head = redis.call('ZRANGE', KEYS[2], 0, 0)
  if #head == 0 then return {} end
  local id = head[1]
  local job = 'job:' .. id
  redis.call('ZREM', KEYS[2], id)

  local j = redis.call('HMGET', job, 'user', 'prompt', 'model', 'maxTokens', 'cost', 'weight')
  if not j[1] then
    redis.call('ZREM', KEYS[3], id)
  elseif redis.call('EXISTS', 'hb:' .. id) == 0 then
    -- Nadie pregunta por este trabajo: se devuelve la reserva entera y se pasa al siguiente.
    if redis.call('ZREM', KEYS[3], id) == 1 then
      -- Si la clave del saldo ya venció, el balde está lleno: no hay nada que devolver.
      local q = 'quota:' .. j[1]
      local tokens = tonumber(redis.call('HGET', q, 'tokens'))
      if tokens then
        redis.call('HSET', q, 'tokens', math.min(tonumber(ARGV[3]), tokens + tonumber(j[5])))
      end
      redis.call('DEL', 'active:' .. j[1])
      redis.call('HSET', job, 'state', 'abandoned')
    end
  else
    redis.call('SET', KEYS[1], id .. '|' .. ARGV[1], 'PX', ARGV[2])
    redis.call('HSET', job, 'state', 'running')
    redis.call('ZADD', KEYS[3], now + tonumber(ARGV[2]), id)
    return {id, j[2], j[3], j[4], j[5], j[6]}
  end
end
