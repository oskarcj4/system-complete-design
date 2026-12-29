-- Alarga el lease del que está generando. Devuelve 0 si ya no es suyo.
-- KEYS: 1 lock:gen, 2 reservations
-- ARGV: 1 id, 2 owner, 3 leaseMs
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)

if redis.call('GET', KEYS[1]) ~= ARGV[1] .. '|' .. ARGV[2] then return 0 end
redis.call('PEXPIRE', KEYS[1], ARGV[3])
redis.call('ZADD', KEYS[2], 'XX', now + tonumber(ARGV[3]), ARGV[1])
return 1
