"""Fixes garbled characters (e.g. 'canâ€™t') in client files and saves them as plain UTF-8 (no BOM).
Run from the repo root:  python tools/fix_encoding.py"""
from pathlib import Path
MAP = {"â€™": "'", "â€˜": "'", "â€œ": '"', "â€\x9d": '"', "â€“": "-", "â€”": "-", "â€¦": "...",
       "Â·": "·", "Â ": " ", "Ã—": "×", "â‰¤": "<=", "â‰¥": ">="}
for f in ["client/index.html", "client/src/main.js", "client/src/style.css"]:
    p = Path(f)
    s = p.read_text(encoding="utf-8-sig")
    n = 0
    for bad, good in MAP.items():
        n += s.count(bad); s = s.replace(bad, good)
    p.write_bytes(s.encode("utf-8"))        # UTF-8, no BOM; line endings unchanged
    print(f, "- replaced", n, "garbled sequences")
