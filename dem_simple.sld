<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0"
 xmlns="http://www.opengis.net/sld"
 xmlns:ogc="http://www.opengis.net/ogc"
 xmlns:xlink="http://www.w3.org/1999/xlink"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:schemaLocation="http://www.opengis.net/sld
 http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>dem_simple</Name>
    <UserStyle>
      <Title>Simple DEM Elevation Ramp</Title>
      <FeatureTypeStyle>
        <Rule>
          <RasterSymbolizer>
            <ColorMap type="ramp">
              <ColorMapEntry color="#2166ac" quantity="-42"/>
              <ColorMapEntry color="#1a9850" quantity="0"/>
              <ColorMapEntry color="#91cf60" quantity="10"/>
              <ColorMapEntry color="#d9ef8b" quantity="25"/>
              <ColorMapEntry color="#fee08b" quantity="50"/>
              <ColorMapEntry color="#fc8d59" quantity="75"/>
              <ColorMapEntry color="#d73027" quantity="100"/>
              <ColorMapEntry color="#ffffff" quantity="114"/>
            </ColorMap>
          </RasterSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>