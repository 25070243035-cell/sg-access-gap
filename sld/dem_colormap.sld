<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc">
  <NamedLayer><Name>dem</Name><UserStyle><Title>Elevation (m)</Title>
    <FeatureTypeStyle><Rule><RasterSymbolizer><Opacity>0.75</Opacity>
      <ColorMap type="ramp">
        <ColorMapEntry color="#000000" quantity="-32768" opacity="0"/>
        <ColorMapEntry color="#cfe8c0" quantity="0"  label="0 m"/>
        <ColorMapEntry color="#e8f0b0" quantity="20" label="20 m"/>
        <ColorMapEntry color="#f2d98a" quantity="50" label="50 m"/>
        <ColorMapEntry color="#d9a066" quantity="100" label="100 m"/>
        <ColorMapEntry color="#8c5a3c" quantity="170" label="170 m"/>
      </ColorMap></RasterSymbolizer></Rule></FeatureTypeStyle>
  </UserStyle></NamedLayer>
</StyledLayerDescriptor>
