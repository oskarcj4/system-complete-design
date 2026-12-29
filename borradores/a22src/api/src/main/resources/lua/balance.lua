-- Lee el saldo con la recarga hasta ahora. No escribe nada.
-- KEYS: 1 quota:{user}
-- ARGV: 1 capacity, 2 refill/s
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
local capacity = tonumber(ARGV[1])
local b = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local tokens = tonumber(b[1]) or capacity
local ts = tonumber(b[2]) or now
return math.floor(math.min(capacity, tokens + (now - ts) / 1000 * tonumber(ARGV[2])))
