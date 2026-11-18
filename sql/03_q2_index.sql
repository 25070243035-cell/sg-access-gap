-- Q2: buildings within 500 m of each service point (UTM geometry, metres).
-- Run the whole file with:  docker compose exec db psql -U <user> -d <db> -f /sql/03_q2_index.sql
\echo '=== A. NO GiST index on buildings.geom_utm ==='
DROP INDEX IF EXISTS buildings_geom_utm_gix;
ANALYZE buildings;
EXPLAIN (ANALYZE, BUFFERS)
SELECT s.id, count(b.id) AS n_buildings_500m
FROM services s LEFT JOIN buildings b ON ST_DWithin(s.geom_utm, b.geom_utm, 500)
WHERE s.in_area GROUP BY s.id;

\echo '=== B. WITH GiST index ==='
CREATE INDEX buildings_geom_utm_gix ON buildings USING GIST (geom_utm);
ANALYZE buildings;
EXPLAIN (ANALYZE, BUFFERS)
SELECT s.id, count(b.id) AS n_buildings_500m
FROM services s LEFT JOIN buildings b ON ST_DWithin(s.geom_utm, b.geom_utm, 500)
WHERE s.in_area GROUP BY s.id;

\echo '=== C. index present, but ST_Distance(a,b) < 500 instead of ST_DWithin ==='
EXPLAIN (ANALYZE, BUFFERS)
SELECT s.id, count(b.id) AS n_buildings_500m
FROM services s LEFT JOIN buildings b ON ST_Distance(s.geom_utm, b.geom_utm) < 500
WHERE s.in_area GROUP BY s.id;
-- Why C is slow: ST_DWithin is expanded by PostGIS into "bbox && expanded-bbox AND exact distance",
-- so the GiST index can prefilter. ST_Distance(...) < 500 is an opaque expression to the planner:
-- no index operator, so it must compute an exact distance for every service x building pair.
