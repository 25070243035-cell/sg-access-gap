-- Handy checks for Q5 (compare with numberMatched) and sanity
SELECT count(*) AS named_in_area FROM services WHERE in_area AND name IS NOT NULL;
SELECT 'services' t, count(*) FROM services UNION ALL SELECT 'buildings', count(*) FROM buildings;
SELECT f_table_name, f_geometry_column, srid, type FROM geometry_columns ORDER BY 1;
