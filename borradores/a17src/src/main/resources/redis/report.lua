-- KEYS: drivers:geo, drivers:seen. ARGV: lon, lat, id, ahora en ms.
-- Los dos conjuntos cambian juntos: un script corre sin que nadie se meta en medio.
redis.call('GEOADD', KEYS[1], ARGV[1], ARGV[2], ARGV[3])
redis.call('ZADD', KEYS[2], ARGV[4], ARGV[3])
return 1
