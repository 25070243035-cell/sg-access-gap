
<StyledLayerDescriptor version="1.0.0"
 xmlns="http://www.opengis.net/sld"
 xmlns:ogc="http://www.opengis.net/ogc"
 xmlns:xlink="http://www.w3.org/1999/xlink"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:schemaLocation="http://www.opengis.net/sld
 http://schemas.opengis.net/sld/1.0.0/StyledLayerDescriptor.xsd">

  <NamedLayer>
    <Name>dem_colormap</Name>
    <UserStyle>
      <Title>Singapore DEM Elevation Colour Ramp</Title>
      <Abstract>Elevation visualisation for the Singapore study area</Abstract>

      <FeatureTypeStyle>
        <Rule>
          <RasterSymbolizer>
            <Opacity>0.85</Opacity>
            <ColorMap type="ramp" extended="true">
              <ColorMapEntry color="#2166ac" quantity="-42" label="Below 0 m"/>
              <ColorMapEntry color="#1a9850" quantity="0" label="0 m"/>
              <ColorMapEntry color="#91cf60" quantity="10" label="10 m"/>
              <ColorMapEntry color="#d9ef8b" quantity="25" label="25 m"/>
              <ColorMapEntry color="#fee08b" quantity="50" label="50 m"/>
              <ColorMapEntry color="#fc8d59" quantity="75" label="75 m"/>
              <ColorMapEntry color="#d73027" quantity="100" label="100 m"/>
              <ColorMapEntry color="#ffffff" quantity="114" label="114 m"/>
            </ColorMap>
          </RasterSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
