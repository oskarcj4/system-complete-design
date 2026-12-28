-- Admite un trabajo: cobra la reserva y lo pone en la cola, todo o nada.
-- KEYS: 1 quota:{user}, 2 active:{user}, 3 queue, 4 queue:seq, 5 reservations
-- ARGV: 1 id, 2 user, 3 prompt, 4 model, 5 maxTokens, 6 cost, 7 weight,
--       8 capacity, 9 refill/s, 10 maxQueue, 11 hbMs, 12 queueWaitMs
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
local cost = tonumber(ARGV[6])
local capacity = tonumber(ARGV[8])
local refill = tonumber(ARGV[9])

if cost > capacity then return {'TOO_BIG', tostring(cost)} end
if redis.call('EXISTS', KEYS[2]) == 1 then return {'BUSY', '5'} end
if redis.call('ZCARD', KEYS[3]) >= tonumber(ARGV[10]) then return {'QUEUE_FULL', '15'} end

local b = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local tokens = tonumber(b[1]) or capacity
local ts = tonumber(b[2]) or now
tokens = math.min(capacity, tokens + (now - ts) / 1000 * refill)

if tokens < cost then
  return {'NO_QUOTA', tostring(math.ceil((cost - tokens) / refill))}
end
tokens = tokens - cost
redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', now)
-- Vence cuando ya se habría llenado solo, con margen para lo que espera en la cola.
redis.call('EXPIRE', KEYS[1], math.ceil(capacity / refill + tonumber(ARGV[12]) / 1000) + 600)

local job = 'job:' .. ARGV[1]
redis.call('HSET', job, 'user', ARGV[2], 'prompt', ARGV[3], 'model', ARGV[4],
  'maxTokens', ARGV[5], 'cost', ARGV[6], 'weight', ARGV[7], 'state', 'queued')
redis.call('EXPIRE', job, 3600)
redis.call('SET', KEYS[2], ARGV[1], 'EX', 3600)
redis.call('SET', 'hb:' .. ARGV[1], '1', 'PX', ARGV[11])
redis.call('ZADD', KEYS[3], redis.call('INCR', KEYS[4]), ARGV[1])
redis.call('ZADD', KEYS[5], now + tonumber(ARGV[12]), ARGV[1])

return {'OK', tostring(math.floor(tokens)), tostring(redis.call('ZRANK', KEYS[3], ARGV[1]) + 1)}
