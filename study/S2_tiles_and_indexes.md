# S2 – Tiles and indexes

> Write this page in YOUR OWN WORDS (notes paraphrased from the docs lose marks). One page plus one diagram you drew yourself.
> Primary sources: OGC standards, PostGIS and GeoServer manuals, h3geo.org, OSMnx docs, Fu & Sun (2011), Peng & Tsou (2003).

## Must explain
- XYZ tile scheme and zoom levels (4^z tiles at zoom z)
- Raster vs vector tiles (MVT, PMTiles and HTTP range requests)
- GiST index and the bounding-box prefilter (link to your Q2)
- H3 hexagons and resolutions (edge length and area at 8 and 9)

Diagram idea: R-tree boxes around features with a query box overlapping a few leaves.

## My note

(write here)

![diagram](diagrams/S2_tiles_and_indexes.png)
