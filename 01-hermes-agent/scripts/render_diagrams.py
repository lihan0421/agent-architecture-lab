#!/usr/bin/env python3
"""Render all 24 high-DPI architecture diagrams into assets/diagrams/."""

from __future__ import annotations

import concurrent.futures
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT.parent / "shared"))

from diagram_kit import render_html_to_png
from diagrams_part1 import DIAGRAMS_PART1
from diagrams_part2 import DIAGRAMS_PART2
from diagrams_part3 import DIAGRAMS_PART3

OUT_DIR = ROOT / "assets" / "diagrams"


def _render_one(item: tuple[str, object]) -> tuple[str, int, int, int]:
    filename, builder = item
    result = builder()
    if isinstance(result, tuple):
        html, fixed_h = result
    else:
        html, fixed_h = result, None
    out_path = OUT_DIR / filename
    w, h, size = render_html_to_png(html, out_path, fixed_height=fixed_h)
    return filename, w, h, size


def main() -> int:
    t0 = time.time()
    all_diagrams = DIAGRAMS_PART1 + DIAGRAMS_PART2 + DIAGRAMS_PART3
    only = set(sys.argv[1:])
    if only:
        all_diagrams = [d for d in all_diagrams if d[0] in only or any(k in d[0] for k in only)]
    print(f"Rendering {len(all_diagrams)} diagrams to {OUT_DIR} ...")
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for res in pool.map(_render_one, all_diagrams):
            name, w, h, size = res
            ok = w == 2880 and h >= 300 and size > 15_000
            status = "OK" if ok else "WARN"
            if not ok:
                failures += 1
            print(f"  [{status}] {name:38s} {w}x{h}  {size/1024:6.1f} KB")
    elapsed = time.time() - t0
    print(f"Done in {elapsed:.1f}s ({len(all_diagrams) - failures}/{len(all_diagrams)} clean).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
