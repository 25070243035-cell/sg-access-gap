"""Applies the three small code fixes. Run from the repo root:  python tools/patch_files.py
Each fix reports OK or 'not found' (then edit by hand using the text shown)."""
from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    s = p.read_text(encoding="utf-8-sig")
    if new in s:
        print("already applied:", label); return
    if old not in s:
        print("NOT FOUND (edit by hand):", label); return
    p.write_bytes(s.replace(old, new, 1).encode("utf-8"))
    print("OK:", label)

# 1. analysis reads the OSM services, not the merged earlier dataset
patch("analysis/03_run_analysis.py",
      'data/processed/healthcare_facilities.geojson', 'data/processed/services_osm.geojson',
      "analysis uses services_osm.geojson")
# 2. like-for-like straight-line figure at the slow speed
patch("analysis/03_run_analysis.py",
      'res["q8"]["points_lost"] = res["q8"]["beyond_network_pct_36"] - res["q8"]["beyond_network_pct_48"]',
      'res["q8"]["points_lost"] = res["q8"]["beyond_network_pct_36"] - res["q8"]["beyond_network_pct_48"]\n'
      'res["q7_pixel"]["beyond_buffer_pct_36"] = beyond(pop.str_m, THR_SLOW)',
      "adds beyond_buffer_pct_36 to results")
# 3. client: services layer + like-for-like buffer
patch("client/src/main.js", "public.healthcare_facilities", "public.services", "client reads public.services")
patch("client/src/main.js",
      "const buf = stats.q7_pixel.beyond_buffer_pct;",
      "const buf = speed === 'fast' ? stats.q7_pixel.beyond_buffer_pct : (stats.q7_pixel.beyond_buffer_pct_36 ?? stats.q7_pixel.beyond_buffer_pct);",
      "buffer % matches the selected speed")
patch("client/src/main.js", "A straight-line buffer (${THR.fast} m)", "A straight-line buffer (${THR[speed]} m)", "note text uses selected distance")
