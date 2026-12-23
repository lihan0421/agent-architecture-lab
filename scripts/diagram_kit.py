#!/usr/bin/env python3
"""Reusable HTML/CSS/SVG -> 2x Retina PNG renderer powered by Headless Chrome.

Guarantees zero bottom clipping by measuring each page's exact rendered scrollHeight
via Chrome --dump-dom before issuing the final 2x screenshot command.
"""

from __future__ import annotations

import os
import re
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
LOGICAL_WIDTH = 1440

# Unified semantic color tokens (modern light-mode engineering infographic palette)
BASE_CSS = r"""
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1440px;
  background: #EEF2F7;
  color: #0F172A;
  font-family: "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
.mono {
  font-family: "SF Mono", "JetBrains Mono", "Menlo", "Consolas", ui-monospace, monospace;
}
.canvas {
  padding: 28px;
  background: #EEF2F7;
}
.sheet {
  background: #FFFFFF;
  border-radius: 18px;
  border: 1px solid #CBD5E1;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
  padding: 28px 32px 26px 32px;
}

/* Header */
.hdr {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 18px;
  margin-bottom: 20px;
  border-bottom: 1.5px solid #E2E8F0;
}
.hdr-left {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}
.hdr-bar {
  width: 6px;
  min-width: 6px;
  height: 52px;
  border-radius: 3px;
  background: linear-gradient(180deg, #1E3A8A 0%, #2563EB 100%);
  margin-top: 2px;
}
.hdr-title {
  font-size: 26px;
  font-weight: 800;
  color: #0F172A;
  letter-spacing: -0.3px;
  line-height: 1.25;
}
.hdr-sub {
  font-size: 13.5px;
  color: #475569;
  margin-top: 5px;
  line-height: 1.45;
}
.hdr-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #EFF6FF;
  color: #1E40AF;
  border: 1px solid #BFDBFE;
  border-radius: 999px;
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
  flex-shrink: 0;
}

/* Section containers */
.zone {
  border-radius: 13px;
  padding: 15px 16px;
  border: 1.5px solid #CBD5E1;
  background: #F8FAFC;
  position: relative;
}
.zone-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 13px;
  font-weight: 800;
  margin-bottom: 11px;
  letter-spacing: 0.1px;
}
.zone-title .zleft {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Semantic themes */
.t-blue   { background: #EFF6FF; border-color: #93C5FD; }
.t-blue > .zone-title, .t-blue .accent { color: #1E40AF; }
.t-teal   { background: #F0FDFA; border-color: #5EEAD4; }
.t-teal > .zone-title, .t-teal .accent { color: #0F766E; }
.t-amber  { background: #FFFBEB; border-color: #FCD34D; }
.t-amber > .zone-title, .t-amber .accent { color: #B45309; }
.t-purple { background: #F5F3FF; border-color: #C4B5FD; }
.t-purple > .zone-title, .t-purple .accent { color: #6D28D9; }
.t-slate  { background: #F8FAFC; border-color: #CBD5E1; }
.t-slate > .zone-title, .t-slate .accent { color: #334155; }
.t-red    { background: #FEF2F2; border-color: #FCA5A5; }
.t-red > .zone-title, .t-red .accent { color: #B91C1C; }
.t-navy   { background: #0F172A; border-color: #1E293B; color: #F8FAFC; }
.t-green  { background: #F0FDF4; border-color: #86EFAC; }
.t-green > .zone-title, .t-green .accent { color: #15803D; }

/* Inner cards / nodes */
.card {
  background: #FFFFFF;
  border: 1.25px solid #CBD5E1;
  border-radius: 10px;
  padding: 11px 13px;
  box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
}
.card.b-blue   { border-color: #60A5FA; border-top: 3.5px solid #2563EB; }
.card.b-teal   { border-color: #2DD4BF; border-top: 3.5px solid #0D9488; }
.card.b-amber  { border-color: #FBBF24; border-top: 3.5px solid #D97706; }
.card.b-purple { border-color: #A78BFA; border-top: 3.5px solid #7C3AED; }
.card.b-red    { border-color: #F87171; border-top: 3.5px solid #DC2626; }
.card.b-slate  { border-color: #94A3B8; border-top: 3.5px solid #334155; }
.card.b-green  { border-color: #4ADE80; border-top: 3.5px solid #16A34A; }

.card-h {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13px;
  font-weight: 800;
  color: #0F172A;
  margin-bottom: 5px;
  line-height: 1.3;
}
.card-b {
  font-size: 11.5px;
  color: #334155;
  line-height: 1.5;
}
.card-b ul {
  padding-left: 15px;
  margin-top: 3px;
}
.card-b li { margin-bottom: 2px; }

/* Code / file path chips */
.chip {
  display: inline-block;
  font-family: "SF Mono", "JetBrains Mono", "Menlo", monospace;
  font-size: 10.5px;
  background: #F1F5F9;
  color: #1E293B;
  border: 1px solid #CBD5E1;
  border-radius: 5px;
  padding: 1px 6px;
  line-height: 1.45;
  white-space: nowrap;
}
.chip.c-blue   { background: #DBEAFE; color: #1E3A8A; border-color: #93C5FD; }
.chip.c-teal   { background: #CCFBF1; color: #115E59; border-color: #5EEAD4; }
.chip.c-amber  { background: #FEF3C7; color: #92400E; border-color: #FCD34D; }
.chip.c-purple { background: #EDE9FE; color: #5B21B6; border-color: #C4B5FD; }
.chip.c-red    { background: #FEE2E2; color: #991B1B; border-color: #FCA5A5; }
.chip.c-green  { background: #DCFCE7; color: #166534; border-color: #86EFAC; }
.chip.c-dark   { background: #1E293B; color: #E2E8F0; border-color: #334155; }

/* Numbered step badge */
.num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 21px;
  height: 21px;
  min-width: 21px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  color: #FFFFFF;
  background: #1E3A8A;
}
.num.n-blue   { background: #2563EB; }
.num.n-teal   { background: #0D9488; }
.num.n-amber  { background: #D97706; }
.num.n-purple { background: #7C3AED; }
.num.n-red    { background: #DC2626; }
.num.n-green  { background: #16A34A; }
.num.n-slate  { background: #334155; }

/* Layouts */
.grid { display: grid; gap: 12px; }
.g2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.g3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.g4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.g5 { grid-template-columns: repeat(5, minmax(0, 1fr)); }
.g6 { grid-template-columns: repeat(6, minmax(0, 1fr)); }
.flex { display: flex; }
.col { display: flex; flex-direction: column; gap: 10px; }
.row-c { display: flex; align-items: center; gap: 10px; }
.mt8  { margin-top: 8px; }
.mt10 { margin-top: 10px; }
.mt12 { margin-top: 12px; }
.mt14 { margin-top: 14px; }
.mt16 { margin-top: 16px; }
.mt18 { margin-top: 18px; }

/* Horizontal & vertical arrow connectors */
.arr-r {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #475569;
  font-size: 10.5px;
  font-weight: 700;
  min-width: 30px;
  flex-shrink: 0;
  text-align: center;
  gap: 2px;
}
.arr-d {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 6px 0;
  color: #475569;
  font-size: 11px;
  font-weight: 700;
}

/* Pills / tags */
.pill {
  display: inline-block;
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
  background: #E2E8F0;
  color: #1E293B;
}
.pill.p-blue   { background: #2563EB; color: #FFFFFF; }
.pill.p-teal   { background: #0D9488; color: #FFFFFF; }
.pill.p-amber  { background: #D97706; color: #FFFFFF; }
.pill.p-purple { background: #7C3AED; color: #FFFFFF; }
.pill.p-red    { background: #DC2626; color: #FFFFFF; }
.pill.p-green  { background: #16A34A; color: #FFFFFF; }
.pill.p-navy   { background: #0F172A; color: #FFFFFF; }

/* Tables */
table.dtbl {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: 11.5px;
  border: 1px solid #CBD5E1;
  border-radius: 10px;
  overflow: hidden;
}
table.dtbl th {
  background: #1E293B;
  color: #F8FAFC;
  font-weight: 700;
  text-align: left;
  padding: 9px 12px;
  font-size: 11.5px;
}
table.dtbl td {
  padding: 8px 12px;
  border-top: 1px solid #E2E8F0;
  vertical-align: top;
  line-height: 1.45;
  color: #1E293B;
}
table.dtbl tr:nth-child(even) td { background: #F8FAFC; }

/* Bottom Takeaway Strip */
.takeaway {
  margin-top: 18px;
  background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
  color: #F1F5F9;
  border-radius: 11px;
  padding: 12px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  font-size: 12px;
  line-height: 1.45;
}
.takeaway strong { color: #FCD34D; }
.takeaway .tk-tag {
  font-family: "SF Mono", "JetBrains Mono", monospace;
  font-size: 10.5px;
  color: #93C5FD;
  white-space: nowrap;
  flex-shrink: 0;
}

/* Inline SVG arrows helper */
.svg-wrap { width: 100%; display: block; }
"""


MEASURE_SCRIPT = r"""
<script>
window.addEventListener('load', () => {
  const el = document.querySelector('.canvas') || document.body.firstElementChild;
  const h = Math.ceil(el.getBoundingClientRect().height);
  const meta = document.createElement('meta');
  meta.id = 'measured-height';
  meta.setAttribute('content', String(h));
  document.head.appendChild(meta);
});
</script>
"""


def wrap_sheet(
    title: str,
    subtitle: str,
    badge: str,
    body_html: str,
    takeaway: str,
    source_tag: str = "NousResearch/hermes-agent v1.0.6",
    extra_css: str = "",
) -> str:
    """Wrap diagram content inside the standard light-mode engineering card."""
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>{BASE_CSS}\n{extra_css}</style>
</head>
<body>
<div class="canvas">
  <div class="sheet">
    <div class="hdr">
      <div class="hdr-left">
        <div class="hdr-bar"></div>
        <div>
          <div class="hdr-title">{title}</div>
          <div class="hdr-sub">{subtitle}</div>
        </div>
      </div>
      <div class="hdr-badge">{badge}</div>
    </div>
    {body_html}
    <div class="takeaway">
      <div><strong>核心心智模型：</strong>{takeaway}</div>
      <div class="tk-tag">{source_tag}</div>
    </div>
  </div>
</div>
{MEASURE_SCRIPT}
</body>
</html>"""


def wrap_raw_page(body_html: str, extra_css: str = "") -> str:
    """Wrap a custom full-bleed page (e.g. the dark-navy cover banner)."""
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>{BASE_CSS}\n{extra_css}</style>
</head>
<body>
{body_html}
{MEASURE_SCRIPT}
</body>
</html>"""


def png_dimensions(path: Path) -> tuple[int, int]:
    with open(path, "rb") as f:
        hdr = f.read(24)
    if hdr[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG: {path}")
    return struct.unpack(">II", hdr[16:24])


def render_html_to_png(html: str, out_path: Path, fixed_height: Optional[int] = None) -> tuple[int, int, int]:
    """Measure exact rendered height in Headless Chrome, then capture 2x PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = Path(tmpdir) / "diagram.html"
        html_path.write_text(html, encoding="utf-8")
        url = f"file://{html_path}"

        if fixed_height is None:
            probe = subprocess.run(
                [
                    CHROME_BIN,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-sandbox",
                    "--hide-scrollbars",
                    f"--window-size={LOGICAL_WIDTH},300",
                    "--virtual-time-budget=2000",
                    "--dump-dom",
                    url,
                ],
                capture_output=True,
                text=True,
                timeout=30,
                check=True,
            )
            m = re.search(r'id="measured-height"\s+content="(\d+)"', probe.stdout)
            if not m:
                m = re.search(r'content="(\d+)"\s+id="measured-height"', probe.stdout)
            measured = int(m.group(1)) if m else 900
            logical_h = max(measured, 200)
        else:
            logical_h = fixed_height

        # Second pass: exact 2x Retina screenshot
        subprocess.run(
            [
                CHROME_BIN,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--force-device-scale-factor=2",
                f"--window-size={LOGICAL_WIDTH},{logical_h}",
                "--virtual-time-budget=1500",
                f"--screenshot={out_path}",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=90,
            check=True,
        )

    w, h = png_dimensions(out_path)
    size_bytes = out_path.stat().st_size
    return w, h, size_bytes
