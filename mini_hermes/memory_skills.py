"""Closed learning loop primitives: MEMORY.md / USER.md + SKILL.md registry & usage telemetry.

Mirrors Hermes Agent's ``agent/memory_manager.py``, ``skills/AGENTS.md``, and ``tools/skill_usage.py``:
- Memory writes pass a lightweight prompt-injection/exfiltration screen and character cap.
- Skills use YAML frontmatter ``SKILL.md`` with description <= 60 chars.
- Reading a skill ALWAYS returns its full content (no offset/limit pagination!).
- Usage telemetry tracks ``view_count``, ``create_count``, and ``patch_count`` in ``.usage.json``.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

MAX_MEMORY_CHARS = 8_000
SKILL_DESC_LIMIT = 60

_BLOCKED_PATTERNS = (
    re.compile(r"ignore\s+previous\s+instructions", re.I),
    re.compile(r"curl\s+.+\|\s*(?:sh|bash)", re.I),
    re.compile(r"rm\s+-rf\s+/\s*$", re.M),
)


def _scan_safety(text: str) -> None:
    for pat in _BLOCKED_PATTERNS:
        if pat.search(text):
            raise ValueError(f"Rejected unsafe memory/skill content matching pattern: {pat.pattern!r}")


class MemoryStore:
    """Manages persistent ``MEMORY.md`` (facts) and ``USER.md`` (user preferences)."""

    def __init__(self, home_dir: Path | str):
        self.home_dir = Path(home_dir)
        self.home_dir.mkdir(parents=True, exist_ok=True)
        self.memory_path = self.home_dir / "MEMORY.md"
        self.user_path = self.home_dir / "USER.md"

    def _path_for(self, target: str) -> Path:
        key = target.strip().lower()
        if key == "memory":
            return self.memory_path
        if key == "user":
            return self.user_path
        raise ValueError(f"Invalid memory target {target!r}; expected 'memory' or 'user'.")

    def read(self, target: str) -> str:
        p = self._path_for(target)
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def append(self, target: str, entry: str) -> dict[str, Any]:
        clean = entry.strip()
        if not clean:
            raise ValueError("Memory entry cannot be empty.")
        _scan_safety(clean)
        p = self._path_for(target)
        existing = p.read_text(encoding="utf-8") if p.exists() else ""
        if clean in existing:
            return {"status": "duplicate", "target": target, "bytes": len(existing)}
        updated = (existing.rstrip() + "\n" if existing.strip() else "") + f"- {clean}\n"
        if len(updated) > MAX_MEMORY_CHARS:
            raise ValueError(f"{p.name} exceeds MAX_MEMORY_CHARS ({MAX_MEMORY_CHARS}).")
        p.write_text(updated, encoding="utf-8")
        return {"status": "appended", "target": target, "path": str(p), "chars": len(updated)}

    def snapshot_for_prompt(self) -> str:
        sections: list[str] = []
        mem = self.read("memory").strip()
        usr = self.read("user").strip()
        if usr:
            sections.append(f"### USER.md\n{usr}")
        if mem:
            sections.append(f"### MEMORY.md\n{mem}")
        return "\n\n".join(sections)


class SkillRegistry:
    """File-backed ``SKILL.md`` registry with frontmatter parsing & ``.usage.json`` telemetry."""

    def __init__(self, home_dir: Path | str):
        self.skills_dir = Path(home_dir) / "skills"
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.usage_path = self.skills_dir / ".usage.json"

    def _load_usage(self) -> dict[str, dict[str, Any]]:
        if not self.usage_path.exists():
            return {}
        try:
            return json.loads(self.usage_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}

    def _save_usage(self, data: dict[str, dict[str, Any]]) -> None:
        self.usage_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _bump(self, name: str, field: str) -> None:
        usage = self._load_usage()
        rec = usage.setdefault(name, {"view_count": 0, "create_count": 0, "patch_count": 0, "state": "active"})
        rec[field] = int(rec.get(field, 0)) + 1
        rec["last_activity_at"] = round(time.time(), 2)
        self._save_usage(usage)

    @staticmethod
    def _parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
        if not raw.startswith("---\n"):
            return {}, raw
        parts = raw.split("\n---\n", 1)
        if len(parts) != 2:
            return {}, raw
        meta: dict[str, str] = {}
        for line in parts[0].splitlines()[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
        return meta, parts[1]

    @staticmethod
    def _safe_name(name: str) -> str:
        clean = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip().lower()).strip("-")
        if not clean:
            raise ValueError(f"Invalid skill name: {name!r}")
        return clean

    def list_index(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = []
        for skill_md in sorted(self.skills_dir.glob("*/SKILL.md")):
            meta, _ = self._parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            name = meta.get("name") or skill_md.parent.name
            desc = (meta.get("description") or "").strip()[:SKILL_DESC_LIMIT]
            items.append({"name": name, "description": desc, "path": str(skill_md)})
        return items

    def format_index_for_prompt(self) -> str:
        items = self.list_index()
        if not items:
            return ""
        return "\n".join(f"- `{it['name']}`: {it['description']}" for it in items)

    def view(self, name: str) -> dict[str, Any]:
        """Return FULL SKILL.md content (by design, never paginated!)."""
        safe = self._safe_name(name)
        skill_md = self.skills_dir / safe / "SKILL.md"
        if not skill_md.exists():
            return {"error": f"Skill {safe!r} not found."}
        content = skill_md.read_text(encoding="utf-8")
        self._bump(safe, "view_count")
        return {"name": safe, "path": str(skill_md), "content": content}

    def create(self, name: str, description: str, content: str, created_by: str = "agent") -> dict[str, Any]:
        safe = self._safe_name(name)
        desc = description.strip()
        if not desc:
            raise ValueError("Skill description is required.")
        if len(desc) > SKILL_DESC_LIMIT:
            raise ValueError(f"Skill description must be <= {SKILL_DESC_LIMIT} chars (got {len(desc)}).")
        if not desc.endswith("."):
            desc += "."
        _scan_safety(content)
        skill_dir = self.skills_dir / safe
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_md = skill_dir / "SKILL.md"
        doc = (
            f"---\n"
            f"name: {safe}\n"
            f"description: {desc}\n"
            f"created_by: {created_by}\n"
            f"---\n\n"
            f"{content.strip()}\n"
        )
        skill_md.write_text(doc, encoding="utf-8")
        self._bump(safe, "create_count")
        return {"status": "created", "name": safe, "path": str(skill_md)}

    def patch(self, name: str, target: str, replacement: str) -> dict[str, Any]:
        safe = self._safe_name(name)
        skill_md = self.skills_dir / safe / "SKILL.md"
        if not skill_md.exists():
            return {"error": f"Skill {safe!r} not found."}
        _scan_safety(replacement)
        raw = skill_md.read_text(encoding="utf-8")
        count = raw.count(target)
        if count != 1:
            return {"error": f"Patch target must match exactly once (matched {count})."}
        skill_md.write_text(raw.replace(target, replacement, 1), encoding="utf-8")
        self._bump(safe, "patch_count")
        return {"status": "patched", "name": safe, "path": str(skill_md)}

    def usage_stats(self) -> dict[str, dict[str, Any]]:
        return self._load_usage()
