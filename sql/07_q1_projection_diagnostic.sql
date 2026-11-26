WITH measurements AS (
    SELECT
        geom,
        ST_Y(ST_Centroid(geom)) AS lat
    FROM study_area
)
SELECT
    ST_Area(geom::geography) AS geography_m2,
    ST_Area(ST_Transform(geom, 32648)) AS utm_m2,
    ST_Area(ST_Transform(geom, 3857)) AS web_mercator_m2,
    ST_Area(ST_Transform(geom, 3857))
        / ST_Area(geom::geography) AS mercator_over_geography,
    ST_Area(ST_Transform(geom, 32648))
        / ST_Area(geom::geography) AS utm_over_geography,
    ST_Area(ST_Transform(geom, 3857))
        / ST_Area(ST_Transform(geom, 32648)) AS mercator_over_utm,
    1 / POWER(COS(RADIANS(lat)), 2) AS spherical_area_factor,
    POWER(
        1 - 0.00669437999014 * POWER(SIN(RADIANS(lat)), 2),
        2
    ) /
    (
        (1 - 0.00669437999014)
        * POWER(COS(RADIANS(lat)), 2)
    ) AS ellipsoidal_mercator_area_factor,
    lat AS centroid_latitude
FROM measurements;
