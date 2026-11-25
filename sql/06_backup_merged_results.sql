-- Run BEFORE re-running the analysis on OSM-only services: keeps the CHAS+OSM results as a sensitivity case.
CREATE TABLE IF NOT EXISTS hex_res8_merged        AS SELECT * FROM hex_res8;
CREATE TABLE IF NOT EXISTS hex_res9_merged        AS SELECT * FROM hex_res9;
CREATE TABLE IF NOT EXISTS units_access_merged    AS SELECT * FROM units_access;
CREATE TABLE IF NOT EXISTS pop_points_merged      AS SELECT * FROM pop_points;
CREATE TABLE IF NOT EXISTS isochrone_union_merged AS SELECT * FROM isochrone_union;
CREATE TABLE IF NOT EXISTS buffer_union_merged    AS SELECT * FROM buffer_union;
CREATE TABLE IF NOT EXISTS q6_points_merged       AS SELECT * FROM q6_points;
CREATE TABLE IF NOT EXISTS q6_worst_merged        AS SELECT * FROM q6_worst;
