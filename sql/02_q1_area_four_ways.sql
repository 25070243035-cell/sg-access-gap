-- Q1: one area, four CRS.
SELECT
  ST_Area(geom)                                   AS a1_deg2_on_4326,
  ST_Area(geom::geography)                        AS a2_m2_geography,
  ST_Area(ST_Transform(geom, 32648))              AS a3_m2_utm48n,
  ST_Area(ST_Transform(geom, 3857))               AS a4_m2_web_mercator,
  ST_Area(ST_Transform(geom, 3857)) / ST_Area(ST_Transform(geom, 32648)) AS ratio_3857_over_utm,
  1 / POWER(COS(RADIANS(ST_Y(ST_Centroid(geom)))), 2)                   AS expected_1_over_cos2_lat,
  ST_Y(ST_Centroid(geom))                         AS centre_latitude
FROM study_area;
