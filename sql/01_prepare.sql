-- Run automatically by analysis/02_load_postgis.py. UTM zone 48N = EPSG:32648 (Singapore).
-- Change 32648 if you study another area.
ALTER TABLE study_area ALTER COLUMN geom TYPE geometry(MultiPolygon,4326) USING ST_Multi(geom);
ALTER TABLE buildings  ALTER COLUMN geom TYPE geometry(MultiPolygon,4326) USING ST_Multi(geom);
ALTER TABLE services   ALTER COLUMN geom TYPE geometry(Point,4326);

ALTER TABLE study_area ADD COLUMN IF NOT EXISTS id serial PRIMARY KEY;
ALTER TABLE services   ADD COLUMN IF NOT EXISTS id serial PRIMARY KEY;
ALTER TABLE buildings  ADD COLUMN IF NOT EXISTS id serial PRIMARY KEY;

UPDATE services SET name = NULL WHERE btrim(name) = '';

-- Metric copies (UTM) for distance / area work
ALTER TABLE services  ADD COLUMN IF NOT EXISTS geom_utm geometry(Point,32648);
ALTER TABLE buildings ADD COLUMN IF NOT EXISTS geom_utm geometry(MultiPolygon,32648);
ALTER TABLE buildings ADD COLUMN IF NOT EXISTS area_m2 double precision;
UPDATE services  SET geom_utm = ST_Transform(geom, 32648);
UPDATE buildings SET geom_utm = ST_Transform(geom, 32648);
UPDATE buildings SET area_m2  = ST_Area(geom_utm);

-- GiST indexes on the 4326 geometry (used by GeoServer, pg_tileserv, pg_featureserv).
-- The UTM index on buildings is created on purpose in sql/03_q2_index.sql (Q2 needs a before/after).
CREATE INDEX IF NOT EXISTS services_geom_gix  ON services  USING GIST (geom);
CREATE INDEX IF NOT EXISTS buildings_geom_gix ON buildings USING GIST (geom);
CREATE INDEX IF NOT EXISTS services_utm_gix   ON services  USING GIST (geom_utm);
ANALYZE services; ANALYZE buildings; ANALYZE study_area;
