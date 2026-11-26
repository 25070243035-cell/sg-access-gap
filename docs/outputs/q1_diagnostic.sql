SELECT
    ST_SRID(geom) AS srid,
    GeometryType(geom) AS geometry_type,
    ST_IsValid(geom) AS is_valid,
    ST_Area(geom::geography) AS geography_m2,
    ST_Area(ST_Transform(geom, 32648)) AS utm_m2,
    ST_Area(ST_Transform(geom, 3857)) AS mercator_m2,
    ST_X(ST_Centroid(geom)) AS centroid_lon,
    ST_Y(ST_Centroid(geom)) AS centroid_lat
FROM study_area;
