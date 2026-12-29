-- 101 cuentas: la 1 es famosa (la siguen las otras 100) y a la 2 la siguen 40.
TRUNCATE users, follows, tweets, fanout_outbox, likes, tweet_counts, counter_batches CASCADE;

INSERT INTO users (id, handle)
SELECT n, CASE n WHEN 1 THEN 'famosa' WHEN 2 THEN 'autora' ELSE 'cuenta' || n END
FROM generate_series(1, 101) AS n;
SELECT setval(pg_get_serial_sequence('users', 'id'), 101);

INSERT INTO follows SELECT n, 1 FROM generate_series(2, 101) AS n;
INSERT INTO follows SELECT n, 2 FROM generate_series(3, 42) AS n;

UPDATE users u SET followers_count = (SELECT count(*) FROM follows f WHERE f.followee_id = u.id);
-- El mismo umbral que CELEBRITY_THRESHOLD en compose.yaml.
UPDATE users SET celebrity = followers_count >= 50;
