import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { Protocol } from 'pmtiles';
import './style.css';

/* ---------------------------------------------------------------------------
   Two deployments, one client:
   - SERVER mode (localhost): pg_tileserv MVT, pg_featureserv OGC API, GeoServer WMS/WFS
   - STATIC mode (GitHub Pages, or ?mode=static): everything from ONE PMTiles file
--------------------------------------------------------------------------- */
const LOCAL = ['localhost', '127.0.0.1'].includes(location.hostname);
const STATIC = new URLSearchParams(location.search).get('mode') === 'static' || !LOCAL;
const TILESERV = 'http://localhost:7800';
const FEATSERV = 'http://localhost:9000';
const GS = 'http://localhost:8081/geoserver';
const WS = 'sg';
const PM_URL = 'pmtiles://' + new URL('data/access.pmtiles', location.href).href;
const $ = (s) => document.querySelector(s);

maplibregl.addProtocol('pmtiles', new Protocol().tile);

const stats = await fetch('data/stats.json').then((r) => r.json()).catch(() => null);
const MIN = stats?.minutes ?? 15;
const THR = { fast: stats?.threshold_m ?? 1200, slow: stats?.threshold_slow_m ?? 900 };
let speed = 'fast';

const map = new maplibregl.Map({
  container: 'map',
  center: stats?.center ?? [103.85, 1.34],
  zoom: 12.3,
  hash: true,
  style: { version: 8,
    sources: { osm: { type: 'raster', tileSize: 256, maxzoom: 19,
      tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], attribution: 'Â© OpenStreetMap contributors' } },
    layers: [{ id: 'osm', type: 'raster', source: 'osm' }] },
});

window.__map = map;
window.__STATIC = STATIC;

map.addControl(new maplibregl.NavigationControl(), 'top-right');
map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right');
if (stats?.bbox) map.fitBounds([[stats.bbox[0], stats.bbox[1]], [stats.bbox[2], stats.bbox[3]]], { padding: 40, animate: false });

/* ---------- helpers ---------- */
async function vecRef(table, pmLayer) {
  if (STATIC) return { source: 'pm', 'source-layer': pmLayer };
  const id = 'ts_' + table;
  if (!map.getSource(id)) map.addSource(id, { type: 'vector', tiles: [`${TILESERV}/public.${table}/{z}/{x}/{y}.pbf`], maxzoom: 22 });
  let layerName = `public.${table}`;

try {
  const meta = await (await fetch(`${TILESERV}/public.${table}.json`)).json();
  layerName = meta.vector_layers?.[0]?.id ?? meta.id ?? layerName;
} catch {}

return { source: id, 'source-layer': layerName };
}
const wmsTiles = (layer, style = '') => `${GS}/${WS}/wms?service=WMS&version=1.1.1&request=GetMap&layers=${WS}:${layer}&styles=${style}&format=image/png&transparent=true&srs=EPSG:3857&width=256&height=256&bbox={bbox-epsg-3857}`;
const vis = (id, on) => map.getLayer(id) && map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');

function hexColour(thr) {
  return ['case', ['<=', ['to-number', ['get', 'pop'], 0], 0], 'rgba(0,0,0,0)',
    ['step', ['to-number', ['get', 'dist_m'], 99999],
      '#1a8f5a', thr * 0.33, '#9ccb5b', thr * 0.66, '#f2d45c', thr, '#ee7b3d', thr * 1.5, '#b3261e']];
}

map.on('load', async () => {
  if (STATIC) map.addSource('pm', { type: 'vector', url: PM_URL });

  /* hex grids: data-driven colour from the network distance in each cell */
  for (const r of [8, 9]) {
    const ref = await vecRef(`hex_res${r}`, `hex${r}`);
    map.addLayer({ id: `hex${r}`, type: 'fill', ...ref, layout: { visibility: r === 9 ? 'visible' : 'none' },
      paint: { 'fill-color': hexColour(THR.fast), 'fill-opacity': 0.62 } });
    map.addLayer({ id: `hex${r}-line`, type: 'line', ...ref, layout: { visibility: r === 9 ? 'visible' : 'none' },
      paint: { 'line-color': '#ffffff', 'line-width': 0.6, 'line-opacity': 0.7 } });
  }
  const ref9 = await vecRef('hex_res9', 'hex9');
  map.addLayer({ id: 'hex-3d', type: 'fill-extrusion', ...ref9, layout: { visibility: 'none' },
    paint: { 'fill-extrusion-color': hexColour(THR.fast), 'fill-extrusion-height': ['*', ['to-number', ['get', 'pop'], 0], 0.6], 'fill-extrusion-opacity': 0.85 } });

  /* walking reach vs straight-line buffer */
  const isoRef = await vecRef('isochrone_union', 'isochrone');
  map.addLayer({ id: 'iso', type: 'fill', ...isoRef, layout: { visibility: 'none' }, paint: { 'fill-color': '#0e7c86', 'fill-opacity': 0.22, 'fill-outline-color': '#0e7c86' } });
  const bufRef = await vecRef('buffer_union', 'buffer');
  map.addLayer({ id: 'buf', type: 'line', ...bufRef, layout: { visibility: 'none' }, paint: { 'line-color': '#c9372c', 'line-width': 2, 'line-dasharray': [3, 2] } });

  /* buildings (three delivery methods) */
  // Buildings MVT disabled: public.buildings is not yet available in PostGIS.
  if (!STATIC) {
    map.addSource('bld-wms', { type: 'raster', tileSize: 256, tiles: [wmsTiles('buildings')] });
    map.addLayer({ id: 'bld-wms', type: 'raster', source: 'bld-wms', layout: { visibility: 'none' } });
    map.addSource('dem', { type: 'raster', tileSize: 256, tiles: [wmsTiles('dem_area', 'dem_simple')] });
    map.addLayer({ id: 'dem', type: 'raster', source: 'dem', layout: { visibility: 'none' } }, 'hex9');
  }

  /* services: OGC API - Features in server mode, PMTiles layer in static mode */
  if (STATIC) {
    map.addLayer({ id: 'svc', type: 'circle', source: 'pm', 'source-layer': 'services', paint: svcPaint() });
  } else {
    map.addSource('svc', { type: 'geojson', data: `${FEATSERV}/collections/public.services/items.json?limit=20000` });
    map.addLayer({ id: 'svc', type: 'circle', source: 'svc', paint: svcPaint() });
  }

  wireUi();
  legend();
  gapPanel();
  popups();
});

function svcPaint() {
  return { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 11, 2.5, 16, 7],
    'circle-color': ['case', ['==', ['get', 'planning_area'], null], '#9ca3af', ['to-boolean', ['get', 'name']], '#0e7c86', '#d98e04'],
    'circle-stroke-color': '#fff', 'circle-stroke-width': 1 };
}

/* ---------- UI ---------- */
function wireUi() {
  if (STATIC) document.querySelectorAll('.server').forEach((e) => { e.classList.add('disabled'); e.querySelector('input').disabled = true; });
  $('#modeNote').textContent = STATIC
    ? 'Static mode: all layers are read from one PMTiles file with HTTP range requests, no server runs. WMS/WFS/elevation need the local server stack.'
    : 'Server mode: tiles from pg_tileserv, services from pg_featureserv (OGC API), elevation and buildings from GeoServer.';
  $('#thrFast').textContent = `${THR.fast} m in ${MIN} min`;
  $('#thrSlow').textContent = `${THR.slow} m in ${MIN} min`;

  document.querySelectorAll('input[name=hex]').forEach((el) => el.addEventListener('change', () => {
    const v = el.value; vis('hex8', v === '8'); vis('hex8-line', v === '8'); vis('hex9', v === '9'); vis('hex9-line', v === '9');
  }));
  document.querySelectorAll('input[name=speed]').forEach((el) => el.addEventListener('change', () => {
    speed = el.value; for (const id of ['hex8', 'hex9']) map.setPaintProperty(id, 'fill-color', hexColour(THR[speed]));
    map.setPaintProperty('hex-3d', 'fill-extrusion-color', hexColour(THR[speed]));
    legend(); gapPanel();
  }));
  $('#ext').addEventListener('change', (e) => {
    vis('hex-3d', e.target.checked); map.easeTo({ pitch: e.target.checked ? 55 : 0, duration: 600 });
  });
  $('#svc').addEventListener('change', (e) => vis('svc', e.target.checked));
  $('#iso').addEventListener('change', (e) => vis('iso', e.target.checked));
  $('#buf').addEventListener('change', (e) => vis('buf', e.target.checked));
  $('#dem').addEventListener('change', (e) => {
    vis('dem', e.target.checked);
    legend();
  });
  document.querySelectorAll('input[name=bld]').forEach((el) => el.addEventListener('change', () => setBuildings(el.value)));
}

let wfsLoaded = false;
async function setBuildings(mode) {
  vis('bld-mvt', mode === 'mvt'); vis('bld-wms', mode === 'wms'); vis('bld-wfs', mode === 'wfs');
  const info = $('#bldInfo'); info.textContent = '';
  if (mode === 'wfs' && !wfsLoaded) {
    const url = `${GS}/${WS}/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=${WS}:buildings&outputFormat=application/json&srsName=EPSG:4326`;
    info.textContent = 'Requesting every building in one WFS call...';
    const t0 = performance.now();
    try {
      const gj = await (await fetch(url)).json();
      map.addSource('bld-wfs', { type: 'geojson', data: gj });
      map.addLayer({ id: 'bld-wfs', type: 'fill', source: 'bld-wfs', paint: { 'fill-color': '#8b9aa5', 'fill-opacity': 0.55 } });
      wfsLoaded = true;
      info.textContent = `${gj.features.length.toLocaleString()} buildings in ${((performance.now() - t0) / 1000).toFixed(1)} s (one request).`;
    } catch (err) { info.textContent = 'WFS request failed: is GeoServer running and the layer sg:buildings published?'; }
  } else if (mode === 'wfs') vis('bld-wfs', true);
}

function legend() {
  const t = THR[speed];
  const cls = [['#1a8f5a', `< ${Math.round(t * 0.33)} m`], ['#9ccb5b', `${Math.round(t * 0.33)}-${Math.round(t * 0.66)} m`],
    ['#f2d45c', `${Math.round(t * 0.66)}-${t} m`], ['#ee7b3d', `${t}-${Math.round(t * 1.5)} m (beyond ${MIN} min)`], ['#b3261e', `> ${Math.round(t * 1.5)} m`]];

  const demLegend = $('#dem')?.checked
    ? `<h2>Elevation (metres)</h2>
       <div class="dem-gradient"></div>
       <div class="dem-labels"><span>-42 m</span><span>0 m</span><span>25 m</span><span>50 m</span><span>75 m</span><span>100 m</span><span>114 m</span></div>`
    : '';

  $('#legend').innerHTML = `<h2>Walking distance from hexagon centre to nearest service</h2>` +
    cls.map(([c, l]) => `<div><span class="sw" style="background:${c}"></span>${l}</div>`).join('') +
    `<h2>Services</h2><div><span class="sw" style="background:#0e7c86;border-radius:50%"></span>Named</div>
     <div><span class="sw" style="background:#d98e04;border-radius:50%"></span>No name tag in OSM</div>
     <div><span class="sw" style="background:#9ca3af;border-radius:50%"></span>Outside study area (still counts)</div>
     <div><span class="sw" style="background:rgba(14,124,134,.25);border-color:#0e7c86"></span>Walkable reach (network)</div>
     <div><span class="sw" style="border:2px dashed #c9372c"></span>Straight-line buffer</div>` +
    demLegend;
}
function gapPanel() {
  const el = $('#gap');
  if (!stats?.q7_pixel) { el.innerHTML = '<p class="note">Run analysis/03_run_analysis.py to fill in the headline numbers.</p>'; return; }
  const net = speed === 'fast' ? stats.q8.beyond_network_pct_48 : stats.q8.beyond_network_pct_36;
  const buf = speed === 'fast' ? stats.q7_pixel.beyond_buffer_pct : (stats.q7_pixel.beyond_buffer_pct_36 ?? stats.q7_pixel.beyond_buffer_pct);
  el.innerHTML = `<div class="big">${net.toFixed(1)}%</div>
    <div style="font-size:.85rem;margin:4px 0 2px">of residents live more than ${MIN} minutes' walk (${THR[speed]} m) from a service along the street network.</div>
    <div class="row"><span>Street network</span><div class="bar"><i style="width:${Math.min(net, 100)}%;background:var(--gap)"></i></div><b>${net.toFixed(1)}%</b></div>
    <div class="row"><span>Straight line</span><div class="bar"><i style="width:${Math.min(buf, 100)}%;background:var(--amber)"></i></div><b>${buf.toFixed(1)}%</b></div>
    <div class="note">A straight-line buffer (${THR[speed]} m) misses rivers, expressways and rail lines.</div>`;
}


function popups() {
  map.on('click', 'svc', (e) => {
    const p = e.features[0].properties;

    const name = p.name && p.name !== 'null'
      ? p.name
      : 'Unnamed service';

    const inside = p.planning_area !== null &&
                   p.planning_area !== undefined &&
                   p.planning_area !== '' &&
                   p.planning_area !== 'null';

    const details = [
      `<b>${name}</b>`,
      `Type: ${p.subcategory || 'Not specified'}`,
      `Study area: ${inside ? p.planning_area : 'Outside the study area'}`,
      p.address ? `Address: ${p.address}` : '',
      p.postcode ? `Postcode: ${p.postcode}` : '',
      p.phone ? `Phone: ${p.phone}` : '',
      p.opening_hours ? `Opening hours: ${p.opening_hours}` : '',
      p.website ? `<a href="${p.website}" target="_blank" rel="noopener">Website</a>` : '',
      `Source: ${p.source || 'Not specified'}`
    ].filter(Boolean);

    new maplibregl.Popup()
      .setLngLat(e.features[0].geometry.coordinates)
      .setHTML(details.join('<br>'))
      .addTo(map);
  });

  for (const id of ['hex8', 'hex9']) {
    map.on('click', id, (e) => {
      const p = e.features[0].properties;
      if (+p.pop <= 0) return;

      new maplibregl.Popup().setLngLat(e.lngLat).setHTML(
        `<b>H3 ${p.h3}</b><br>
        Residents: ${Math.round(p.pop).toLocaleString()}<br>
        Walk to nearest service: ${Math.round(p.dist_m)} m<br>
        Straight line: ${Math.round(p.straight_m)} m<br>
        Beyond ${MIN} min at ${THR.fast} m: ${Math.round(p.pop_beyond_48)} residents<br>
        At ${THR.slow} m: ${Math.round(p.pop_beyond_36)} residents`
      ).addTo(map);
    });
  }

  for (const id of ['svc', 'hex8', 'hex9']) {
    map.on('mouseenter', id, () => {
      map.getCanvas().style.cursor = 'pointer';
    });
    map.on('mouseleave', id, () => {
      map.getCanvas().style.cursor = '';
    });
  }
}


