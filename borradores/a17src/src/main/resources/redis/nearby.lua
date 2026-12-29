-- KEYS: drivers:geo, drivers:seen. ARGV: lon, lat, radio en m, límite, hora de corte en ms.
-- Sin COUNT: los fantasmas se saltan antes de contar, o la respuesta saldría corta.
local hits = redis.call('GEOSEARCH', KEYS[1], 'FROMLONLAT', ARGV[1], ARGV[2],
                        'BYRADIUS', ARGV[3], 'm', 'ASC', 'WITHDIST')
local limit = tonumber(ARGV[4])
local cutoff = tonumber(ARGV[5])
local out = {}
for _, hit in ipairs(hits) do
  if #out >= limit * 2 then
    break
  end
  local seen = redis.call('ZSCORE', KEYS[2], hit[1])
  if seen and tonumber(seen) >= cutoff then
    out[#out + 1] = hit[1]
    out[#out + 1] = hit[2]
  end
end
return out
