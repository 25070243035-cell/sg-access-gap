-- Q3: data quality (services inside the study area only)
SELECT count(*)                                              AS n_services,
       count(*) FILTER (WHERE name IS NULL)                  AS n_no_name,
       round(100.0 * count(*) FILTER (WHERE name IS NULL) / count(*), 1) AS pct_no_name
FROM services WHERE in_area;

SELECT count(*) AS pairs_within_25m
FROM services a JOIN services b
  ON a.id < b.id AND ST_DWithin(a.geom_utm, b.geom_utm, 25)
WHERE a.in_area AND b.in_area;

-- The offending pairs (for your write-up / map)
SELECT a.osm_id AS a_id, a.name AS a_name, b.osm_id AS b_id, b.name AS b_name,
       round(ST_Distance(a.geom_utm, b.geom_utm)::numeric, 1) AS metres
FROM services a JOIN services b ON a.id < b.id AND ST_DWithin(a.geom_utm, b.geom_utm, 25)
WHERE a.in_area AND b.in_area ORDER BY metres;

-- Five random services to verify against a second source
SELECT osm_id, name, type, round(ST_Y(geom)::numeric,6) AS lat, round(ST_X(geom)::numeric,6) AS lon
FROM services WHERE in_area ORDER BY random() LIMIT 5;

-- === Run THIS part in your OLD project database (singapore_webgis) for the baseline ===
-- Replace the WKT with: SELECT ST_AsText(geom) FROM study_area;  (from the new database)
-- SELECT count(*) FROM services
-- WHERE category ILIKE 'health%' AND ST_Within(geom::geometry, ST_GeomFromText('<WKT>',4326));
