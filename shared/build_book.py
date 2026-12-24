#!/usr/bin/env python3
"""Reusable single-page Markdown & zero-CDN interactive HTML book compiler.

Usage:
    python3 shared/build_book.py \
        --project-dir 01-hermes-agent \
        --title "一文读懂 Hermes Agent 架构设计" \
        --brand "☤ Hermes Agent v1.0.6" \
        --out-md HERMES_AGENT_DEEP_DIVE.md \
        --github-url https://github.com/lihan0421/agent-architecture-lab/tree/main/01-hermes-agent
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path


def slugify(text: str) -> str:
    clean = re.sub(r"[`*_~]", "", text).strip().lower()
    clean = re.sub(r"[^\w\u4e00-\u9fff\-\s]", "", clean)
    clean = re.sub(r"\s+", "-", clean).strip("-")
    return clean or "section"


def inline_md(text: str, img_prefix: str = "assets/diagrams/") -> str:
    placeholders: list[str] = []

    def hold(raw_html: str) -> str:
        idx = len(placeholders)
        placeholders.append(raw_html)
        return f"\x00PH{idx}\x00"

    def _img(m: re.Match[str]) -> str:
        alt, src = m.group(1), m.group(2)
        if src.startswith("../assets/diagrams/"):
            src = img_prefix + src[len("../assets/diagrams/"):]
        elif src.startswith("assets/diagrams/"):
            src = img_prefix + src[len("assets/diagrams/"):]
        return hold(
            f'<figure class="fig"><img src="{html.escape(src)}" alt="{html.escape(alt)}" loading="lazy" onclick="openLightbox(this.src, this.alt)">'
            f'<figcaption>{html.escape(alt)} <span class="fig-hint">（点击放大查看 2x 高清图）</span></figcaption></figure>'
        )

    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _img, text)
    s = re.sub(r"`([^`]+)`", lambda m: hold(f"<code>{html.escape(m.group(1))}</code>"), s)
    s = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: hold(f'<a href="{html.escape(m.group(2))}" target="_blank" rel="noopener">{html.escape(m.group(1))}</a>'),
        s,
    )
    s = html.escape(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    for idx, val in enumerate(placeholders):
        s = s.replace(f"\x00PH{idx}\x00", val)
    return s


def md_to_html(md_text: str, img_prefix: str = "assets/diagrams/") -> tuple[str, list[dict[str, object]]]:
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[dict[str, object]] = []
    used_ids: set[str] = set()

    def unique_id(title: str) -> str:
        base = slugify(title)
        cid = base
        k = 2
        while cid in used_ids:
            cid = f"{base}-{k}"
            k += 1
        used_ids.add(cid)
        return cid

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            lang = stripped[3:].strip() or "text"
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_esc = html.escape("\n".join(code_lines))
            out.append(
                f'<div class="code-wrap"><div class="code-bar"><span class="code-lang">{html.escape(lang)}</span>'
                f'<button class="copy-btn" onclick="copyCode(this)">复制代码</button></div>'
                f'<pre><code class="lang-{html.escape(lang)}">{code_esc}</code></pre></div>'
            )
            continue

        if not stripped:
            i += 1
            continue

        if stripped in ("---", "***", "___"):
            out.append("<hr>")
            i += 1
            continue

        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            hid = unique_id(raw_title)
            if lvl <= 3:
                toc.append({"level": lvl, "id": hid, "text": re.sub(r"[`*_]", "", raw_title)})
            out.append(f'<h{lvl} id="{hid}">{inline_md(raw_title, img_prefix)}</h{lvl}>')
            i += 1
            continue

        if re.match(r"^!\[[^\]]*\]\([^)]+\)$", stripped):
            out.append(inline_md(stripped, img_prefix))
            i += 1
            continue

        if stripped.startswith(">"):
            bq_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            out.append("<blockquote>" + "<br>".join(inline_md(b, img_prefix) for b in bq_lines) + "</blockquote>")
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|?$", lines[i + 1].strip()):
            hdr_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(f"<th>{inline_md(c, img_prefix)}</th>" for c in hdr_cells)
            tbody = "".join("<tr>" + "".join(f"<td>{inline_md(c, img_prefix)}</td>" for c in row) + "</tr>" for row in rows)
            out.append(f'<div class="tbl-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>')
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                item_txt = re.sub(r"^[-*]\s+", "", lines[i].strip())
                if item_txt.startswith("[ ] "):
                    items.append(f'<li class="task"><input type="checkbox" disabled> {inline_md(item_txt[4:], img_prefix)}</li>')
                elif item_txt.startswith(("[x] ", "[X] ")):
                    items.append(f'<li class="task"><input type="checkbox" checked disabled> {inline_md(item_txt[4:], img_prefix)}</li>')
                else:
                    items.append(f"<li>{inline_md(item_txt, img_prefix)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{inline_md(item_txt, img_prefix)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        p_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith(("#", "```", ">", "|"))
                or nxt in ("---", "***", "___")
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or re.match(r"^!\[[^\]]*\]\([^)]+\)$", nxt)
            ):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f"<p>{inline_md(' '.join(p_lines), img_prefix)}</p>")

    return "\n".join(out), toc


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root {
  --bg: #F8FAFC;
  --surface: #FFFFFF;
  --surface-2: #F1F5F9;
  --text: #0F172A;
  --muted: #475569;
  --border: #E2E8F0;
  --accent: __ACCENT__;
  --accent-soft: __ACCENT_SOFT__;
  --code-bg: #0F172A;
  --code-fg: #E2E8F0;
  --inline-code: #F1F5F9;
  --inline-fg: #1E3A8A;
  --bq-bg: #F0F9FF;
  --bq-border: __ACCENT__;
}
[data-theme="dark"] {
  --bg: #0B1120;
  --surface: #111827;
  --surface-2: #1E293B;
  --text: #F1F5F9;
  --muted: #94A3B8;
  --border: #1E293B;
  --accent: #60A5FA;
  --accent-soft: rgba(59,130,246,0.16);
  --code-bg: #020617;
  --code-fg: #E2E8F0;
  --inline-code: #1E293B;
  --inline-fg: #93C5FD;
  --bq-bg: rgba(30,58,138,0.22);
  --bq-border: #60A5FA;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Segoe UI", sans-serif;
  line-height: 1.78;
}
#progress {
  position: fixed; top: 0; left: 0; height: 3px; width: 0;
  background: linear-gradient(90deg, #2563EB, #0D9488, #7C3AED);
  z-index: 999; transition: width 0.08s linear;
}
.topbar {
  position: fixed; top: 0; left: 0; right: 0; height: 56px;
  background: var(--surface); border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 18px; z-index: 100; gap: 12px;
}
.top-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.back-hub {
  display: inline-flex; align-items: center; gap: 5px;
  text-decoration: none; font-size: 12.5px; font-weight: 700;
  color: var(--accent); background: var(--accent-soft);
  padding: 5px 11px; border-radius: 8px; white-space: nowrap;
}
.back-hub:hover { opacity: 0.85; }
.brand { font-weight: 800; font-size: 14.5px; display: flex; align-items: center; gap: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.brand span { color: var(--muted); font-weight: 600; font-size: 13px; }
.top-tools { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
#search {
  width: 210px; padding: 6px 11px; border-radius: 8px;
  border: 1px solid var(--border); background: var(--surface-2); color: var(--text); font-size: 13px;
}
.btn {
  border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
  padding: 6px 11px; border-radius: 8px; font-size: 12.5px; font-weight: 600; cursor: pointer; text-decoration: none; white-space: nowrap;
}
.btn:hover { border-color: var(--accent); color: var(--accent); }
.layout { display: flex; padding-top: 56px; min-height: 100vh; }
.sidebar {
  position: fixed; top: 56px; left: 0; bottom: 0; width: 300px;
  background: var(--surface); border-right: 1px solid var(--border);
  overflow-y: auto; padding: 16px 14px 40px;
}
.sidebar-meta {
  font-size: 12px; color: var(--muted); padding: 9px 11px; margin-bottom: 10px;
  background: var(--surface-2); border-radius: 8px; line-height: 1.5;
}
.toc a {
  display: block; text-decoration: none; color: var(--muted);
  font-size: 13px; line-height: 1.45; padding: 5px 10px; border-radius: 6px; margin-bottom: 2px;
}
.toc a.l1 { font-weight: 800; color: var(--text); margin-top: 10px; font-size: 13.5px; }
.toc a.l2 { padding-left: 18px; }
.toc a:hover, .toc a.active { background: var(--accent-soft); color: var(--accent); }
.main {
  margin-left: 300px; flex: 1; padding: 34px 48px 100px;
  display: flex; justify-content: center;
}
article { width: 100%; max-width: 920px; }
article h1 {
  font-size: 32px; line-height: 1.28; margin: 48px 0 18px; padding-bottom: 12px;
  border-bottom: 2px solid var(--border); letter-spacing: -0.3px;
}
article h1:first-child { margin-top: 8px; }
article h2 { font-size: 23px; margin: 38px 0 14px; color: var(--text); }
article h3 { font-size: 18px; margin: 26px 0 10px; }
article p { margin: 12px 0; font-size: 15.5px; }
article ul, article ol { margin: 12px 0; padding-left: 24px; }
article li { margin: 5px 0; font-size: 15px; }
article li.task { list-style: none; margin-left: -18px; }
article a { color: var(--accent); text-decoration: none; border-bottom: 1px dotted var(--accent); }
article hr { border: none; border-top: 1px solid var(--border); margin: 32px 0; }
article blockquote {
  margin: 18px 0; padding: 14px 18px; border-left: 4px solid var(--bq-border);
  background: var(--bq-bg); border-radius: 0 10px 10px 0; font-size: 14.8px;
}
article code {
  font-family: "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace;
  font-size: 0.88em; background: var(--inline-code); color: var(--inline-fg);
  padding: 2px 6px; border-radius: 5px;
}
.code-wrap {
  margin: 18px 0; border-radius: 12px; overflow: hidden;
  border: 1px solid #334155; background: var(--code-bg);
}
.code-bar {
  display: flex; align-items: center; justify-content: space-between;
  padding: 7px 14px; background: #1E293B; color: #94A3B8; font-size: 12px;
}
.copy-btn {
  background: #334155; color: #F1F5F9; border: none; border-radius: 6px;
  padding: 3px 10px; font-size: 11.5px; cursor: pointer;
}
.copy-btn:hover { background: #2563EB; }
.code-wrap pre {
  margin: 0; padding: 16px 18px; overflow-x: auto; font-size: 13px; line-height: 1.6;
}
.code-wrap pre code { background: transparent; color: var(--code-fg); padding: 0; font-size: 13px; }
.tbl-wrap { overflow-x: auto; margin: 18px 0; border-radius: 10px; border: 1px solid var(--border); }
table { width: 100%; border-collapse: collapse; font-size: 13.8px; }
th { background: var(--surface-2); text-align: left; padding: 10px 13px; font-weight: 700; border-bottom: 1.5px solid var(--border); }
td { padding: 9px 13px; border-top: 1px solid var(--border); vertical-align: top; }
tr:nth-child(even) td { background: rgba(148,163,184,0.06); }
.fig { margin: 24px 0; background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 12px; box-shadow: 0 4px 18px rgba(15,23,42,0.05); }
.fig img { width: 100%; height: auto; display: block; border-radius: 8px; cursor: zoom-in; }
.fig figcaption { font-size: 12.5px; color: var(--muted); text-align: center; margin-top: 8px; }
.fig-hint { color: var(--accent); }
#lightbox {
  display: none; position: fixed; inset: 0; background: rgba(2,6,23,0.92);
  z-index: 1000; align-items: center; justify-content: center; flex-direction: column; padding: 24px;
}
#lightbox.open { display: flex; }
#lightbox img { max-width: 96vw; max-height: 88vh; border-radius: 10px; box-shadow: 0 10px 40px rgba(0,0,0,0.6); }
#lightbox p { color: #CBD5E1; font-size: 13px; margin-top: 12px; }
#search-results {
  display: none; position: fixed; top: 62px; right: 20px; width: 380px; max-height: 60vh;
  overflow-y: auto; background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; box-shadow: 0 12px 32px rgba(15,23,42,0.18); z-index: 200; padding: 8px;
}
#search-results a { display: block; padding: 8px 10px; border-radius: 7px; text-decoration: none; color: var(--text); font-size: 13px; border-bottom: 1px solid var(--border); }
#search-results a:hover { background: var(--accent-soft); }
#search-results small { display: block; color: var(--muted); font-size: 11.5px; margin-top: 2px; }
@media (max-width: 980px) {
  .sidebar { display: none; }
  .main { margin-left: 0; padding: 20px 18px 80px; }
  #search { width: 130px; }
  .brand span { display: none; }
}
</style>
</head>
<body>
<div id="progress"></div>
<header class="topbar">
  <div class="top-left">
    <a class="back-hub" href="../index.html">← 返回研习中心</a>
    <div class="brand">__BRAND__ <span>__SUBBRAND__</span></div>
  </div>
  <div class="top-tools">
    <input id="search" type="search" placeholder="搜索章节 / 关键词..." autocomplete="off">
    <a class="btn" href="__GITHUB_URL__" target="_blank" rel="noopener">GitHub ↗</a>
    <button class="btn" onclick="toggleTheme()" id="theme-btn">暗色模式</button>
  </div>
</header>
<div id="search-results"></div>
<div class="layout">
  <aside class="sidebar">
    <div class="sidebar-meta">__STATS_HTML__</div>
    <nav class="toc" id="toc">__TOC_HTML__</nav>
  </aside>
  <main class="main">
    <article id="content">__BODY_HTML__</article>
  </main>
</div>
<div id="lightbox" onclick="closeLightbox()">
  <img id="lb-img" src="" alt="">
  <p id="lb-cap"></p>
</div>
<script>
const SEARCH_INDEX = __SEARCH_JSON__;
function toggleTheme() {
  const root = document.documentElement;
  const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  root.setAttribute('data-theme', next);
  document.getElementById('theme-btn').textContent = next === 'dark' ? '亮色模式' : '暗色模式';
}
function openLightbox(src, alt) {
  document.getElementById('lb-img').src = src;
  document.getElementById('lb-cap').textContent = alt + '（点击任意处关闭）';
  document.getElementById('lightbox').classList.add('open');
}
function closeLightbox() { document.getElementById('lightbox').classList.remove('open'); }
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeLightbox(); });
function copyCode(btn) {
  const text = btn.closest('.code-wrap').querySelector('pre code').textContent;
  navigator.clipboard.writeText(text).then(() => {
    const old = btn.textContent;
    btn.textContent = '已复制 ✓';
    setTimeout(() => btn.textContent = old, 1400);
  });
}
window.addEventListener('scroll', () => {
  const h = document.documentElement;
  const pct = (h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight)) * 100;
  document.getElementById('progress').style.width = pct.toFixed(1) + '%';
  const heads = Array.from(document.querySelectorAll('article h1, article h2'));
  let cur = heads[0]?.id;
  for (const el of heads) {
    if (el.getBoundingClientRect().top <= 110) cur = el.id;
  }
  document.querySelectorAll('#toc a').forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + cur));
}, { passive: true });
const sInput = document.getElementById('search');
const sBox = document.getElementById('search-results');
sInput.addEventListener('input', () => {
  const q = sInput.value.trim().toLowerCase();
  if (!q) { sBox.style.display = 'none'; return; }
  const hits = SEARCH_INDEX.filter(it => (it.title + ' ' + it.snippet).toLowerCase().includes(q)).slice(0, 14);
  if (!hits.length) { sBox.innerHTML = '<div style="padding:10px;font-size:13px;color:var(--muted);">未找到匹配内容</div>'; }
  else {
    sBox.innerHTML = hits.map(it => `<a href="#${it.id}" onclick="sBox.style.display='none'"><strong>${it.title}</strong><small>${it.snippet}</small></a>`).join('');
  }
  sBox.style.display = 'block';
});
document.addEventListener('click', e => {
  if (!sBox.contains(e.target) && e.target !== sInput) sBox.style.display = 'none';
});
</script>
</body>
</html>
"""


def build_project(
    project_dir: Path,
    title: str,
    brand: str,
    subbrand: str,
    out_md: str,
    github_url: str,
    accent: str = "#2563EB",
    accent_soft: str = "#EFF6FF",
) -> int:
    chapters_dir = project_dir / "chapters"
    diagrams_dir = project_dir / "assets" / "diagrams"
    single_md_path = project_dir / out_md
    out_html_path = project_dir / "index.html"

    chapters = sorted(chapters_dir.glob("*.md"))
    if not chapters:
        raise RuntimeError(f"No chapters found in {chapters_dir}")

    combined_parts: list[str] = []
    single_toc_lines: list[str] = ["# 总目录", ""]
    all_raw = ""
    referenced_imgs: set[str] = set()

    for ch_path in chapters:
        raw = ch_path.read_text(encoding="utf-8")
        all_raw += raw + "\n"
        for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", raw):
            referenced_imgs.add(Path(m.group(1)).name)
        for line in raw.splitlines():
            hm = re.match(r"^(#{1,2})\s+(.+)$", line.strip())
            if hm:
                lvl = len(hm.group(1))
                htitle = hm.group(2).strip()
                indent = "" if lvl == 1 else "  "
                single_toc_lines.append(f"{indent}- [{htitle}](#{slugify(htitle)})")
        combined_parts.append(raw.replace("../assets/diagrams/", "assets/diagrams/").strip())

    full_md = "\n\n---\n\n".join([combined_parts[0], "\n".join(single_toc_lines), *combined_parts[1:]]) + "\n"
    single_md_path.write_text(full_md, encoding="utf-8")

    html_raw = "\n\n---\n\n".join(combined_parts)
    body_html, toc_items = md_to_html(html_raw, img_prefix="assets/diagrams/")
    toc_html = "\n".join(
        f'<a class="l{it["level"]}" href="#{it["id"]}">{html.escape(str(it["text"]))}</a>'
        for it in toc_items
        if it["level"] <= 2
    )

    search_index = [{"id": it["id"], "title": str(it["text"]), "snippet": f"章节大纲 L{it['level']}"} for it in toc_items]
    cur_id = str(toc_items[0]["id"]) if toc_items else "top"
    cur_title = str(toc_items[0]["text"]) if toc_items else "正文"
    for line in html_raw.splitlines():
        s = line.strip()
        hm = re.match(r"^(#{1,3})\s+(.+)$", s)
        if hm:
            t_clean = re.sub(r"[`*_]", "", hm.group(2).strip())
            match = next((x for x in toc_items if x["text"] == t_clean), None)
            if match:
                cur_id, cur_title = str(match["id"]), str(match["text"])
        elif len(s) > 36 and not s.startswith(("```", "|", "![", "<")):
            search_index.append({"id": cur_id, "title": cur_title, "snippet": re.sub(r"[`*_#]", "", s)[:90]})

    disk_imgs = {p.name for p in diagrams_dir.glob("*.png")}
    missing_on_disk = sorted(referenced_imgs - disk_imgs)
    unreferenced = sorted(disk_imgs - referenced_imgs)
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", all_raw))
    non_ws_chars = len(re.sub(r"\s+", "", all_raw))
    total_chars = len(all_raw)

    stats_html = (
        f"<strong>{len(chapters)}</strong> 篇文档 · "
        f"<strong>{len(disk_imgs)}</strong> 张 2x 架构图<br>"
        f"纯汉字：<strong>{cjk_chars:,}</strong> · 总字符：<strong>{total_chars:,}</strong>"
    )
    page_html = (
        HTML_TEMPLATE.replace("__TITLE__", html.escape(title))
        .replace("__BRAND__", html.escape(brand))
        .replace("__SUBBRAND__", html.escape(subbrand))
        .replace("__GITHUB_URL__", html.escape(github_url))
        .replace("__ACCENT__", accent)
        .replace("__ACCENT_SOFT__", accent_soft)
        .replace("__STATS_HTML__", stats_html)
        .replace("__TOC_HTML__", toc_html)
        .replace("__BODY_HTML__", body_html)
        .replace("__SEARCH_JSON__", json.dumps(search_index[:1200], ensure_ascii=False))
    )
    out_html_path.write_text(page_html, encoding="utf-8")

    # Verify zero broken image links & zero local paths
    broken = [s for s in re.findall(r'<img\s+src="([^"]+)"', page_html) if s and not (project_dir / s).exists()]
    local_leaks = [pat for pat in ("file:///", "/Users/lihan") if pat in full_md or pat in page_html]

    print(f"[{project_dir.name}] chapters={len(chapters)} | CJK={cjk_chars:,} | non_ws={non_ws_chars:,} | raw={total_chars:,}")
    print(f"[{project_dir.name}] diagrams: disk={len(disk_imgs)} ref={len(referenced_imgs)} missing={missing_on_disk} unref={unreferenced} broken_html={broken} local_leaks={local_leaks}")
    print(f"[{project_dir.name}] wrote {single_md_path.name} ({single_md_path.stat().st_size/1024:.1f} KB) & index.html ({out_html_path.stat().st_size/1024:.1f} KB)")
    return 1 if (missing_on_disk or unreferenced or broken or local_leaks) else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-dir", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--brand", required=True)
    ap.add_argument("--subbrand", default="深度拆解 & 实战")
    ap.add_argument("--out-md", required=True)
    ap.add_argument("--github-url", required=True)
    ap.add_argument("--accent", default="#2563EB")
    ap.add_argument("--accent-soft", default="#EFF6FF")
    args = ap.parse_args()
    return build_project(
        Path(args.project_dir).resolve(),
        args.title,
        args.brand,
        args.subbrand,
        args.out_md,
        args.github_url,
        args.accent,
        args.accent_soft,
    )


if __name__ == "__main__":
    raise SystemExit(main())
