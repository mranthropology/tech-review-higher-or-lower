#!/usr/bin/env python3
"""Turn data/reviews.json into data/reviews.js so index.html also works from file://."""
import json
from pathlib import Path
d = Path(__file__).parent / "data"
rows = json.loads((d / "reviews.json").read_text())
rows = [r for r in rows if r.get("pros") or r.get("cons")]  # keep clue-bearing items
(d / "reviews.js").write_text("window.REVIEWS=" + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";")
print(f"wrote {len(rows)} products to data/reviews.js")
