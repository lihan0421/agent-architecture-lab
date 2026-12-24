"""5-tier hierarchical customization discovery, deduplication, and progressive disclosure.

Mirrors Antigravity's documented discovery rules:
1. Repository personal customization folder (`.gemini/config.json` -> `personal_customization_dir`).
2. Workspace folder (`.agents/` + `AGENTS.md`/`GEMINI.md`) walking upward to repo root (`.git`/`.jj`).
3. Personal Antigravity config (`~/.gemini/config/`).
4. Cross-tool global Agent Skills (`~/.agents/skills/`).
5. Built-in skills/agents catalog.

Also models:
- One-level flat directory scanning for `rules/` and `skills/`.
- Resolved-path deduplication so symlinks or repeated entries never duplicate items.
- Cumulative Rules with `always_on`, `model_decision`, `glob`, and `manual` triggers.
- Progressive disclosure for Skills: only `name`, `description`, and `path` enter prompt context until activated.
"""

from __future__ import annotations

import fnmatch
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

VALID_TRIGGERS = ("always_on", "model_decision", "glob", "manual")
ScopeTier = Literal["repo_personal", "workspace", "user_config", "user_agents", "builtin"]

# Lower number = higher precedence
TIER_PRIORITY: dict[str, int] = {
    "repo_personal": 1,
    "workspace": 2,
    "user_config": 3,
    "user_agents": 4,
    "builtin": 5,
}


@dataclass
class CustomizationItem:
    name: str
    path: Path
    tier: ScopeTier
    description: str = ""
    body: str = ""


@dataclass
class RuleItem(CustomizationItem):
    trigger: str = "always_on"
    globs: tuple[str, ...] = ()


@dataclass
class SkillItem(CustomizationItem):
    disable_slash_command: bool = False


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Minimal YAML frontmatter parser (pure stdlib, flat key: value pairs)."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text
    meta: dict[str, str] = {}
    for raw in lines[1:end_idx]:
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        val = v.strip().strip('"').strip("'")
        meta[k.strip()] = val
    body = "\n".join(lines[end_idx + 1 :]).lstrip()
    return meta, body


def find_repo_root(start: Path) -> Path | None:
    """Walk upward looking for `.git` or `.jj`."""
    cur = start.resolve()
    while True:
        if (cur / ".git").exists() or (cur / ".jj").exists():
            return cur
        if cur.parent == cur:
            return None
        cur = cur.parent


def _ancestors_to_root(workspace: Path, repo_root: Path | None) -> list[Path]:
    ws = workspace.resolve()
    if repo_root is None:
        return [ws]
    root = repo_root.resolve()
    chain: list[Path] = []
    cur = ws
    while True:
        chain.append(cur)
        if cur == root or cur.parent == cur:
            break
        cur = cur.parent
    return chain  # Nearest workspace first -> highest priority


def _estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


@dataclass
class CustomizationIndex:
    rules: list[RuleItem] = field(default_factory=list)
    skills: dict[str, SkillItem] = field(default_factory=dict)
    seen_realpaths: set[str] = field(default_factory=set)

    def build_prompt_context(
        self,
        *,
        active_files: list[str] | None = None,
        activated_skills: list[str] | None = None,
        mentioned_rules: list[str] | None = None,
        rules_token_budget: int = 20_000,
    ) -> dict[str, object]:
        """Apply progressive disclosure: keep skill bodies OUT unless explicitly activated."""
        active_files = active_files or []
        activated = set(activated_skills or [])
        mentioned = set(mentioned_rules or [])

        inline_rules: list[dict[str, str]] = []
        rule_pointers: list[dict[str, str]] = []
        used_rule_tokens = 0

        for rule in self.rules:
            should_inline = False
            if rule.trigger == "always_on":
                should_inline = True
            elif rule.trigger == "manual" and rule.name in mentioned:
                should_inline = True
            elif rule.trigger == "glob" and _matches_any_glob(active_files, rule.globs):
                should_inline = True

            if should_inline:
                cost = _estimate_tokens(rule.body)
                if used_rule_tokens + cost <= rules_token_budget:
                    inline_rules.append({"name": rule.name, "trigger": rule.trigger, "tier": rule.tier, "body": rule.body})
                    used_rule_tokens += cost
                else:
                    rule_pointers.append({"name": rule.name, "trigger": rule.trigger, "description": rule.description, "reason": "budget_demoted"})
            elif rule.trigger == "model_decision":
                rule_pointers.append({"name": rule.name, "trigger": rule.trigger, "description": rule.description, "path": str(rule.path)})

        skill_index = [
            {
                "name": sk.name,
                "tier": sk.tier,
                "description": sk.description,
                "path": str(sk.path),
            }
            for sk in sorted(self.skills.values(), key=lambda x: x.name)
        ]
        loaded_skill_bodies = {
            name: self.skills[name].body
            for name in sorted(activated)
            if name in self.skills
        }
        return {
            "inline_rules": inline_rules,
            "rule_pointers": rule_pointers,
            "skill_index": skill_index,
            "activated_skill_bodies": loaded_skill_bodies,
            "rules_tokens_used": used_rule_tokens,
        }


def _matches_any_glob(files: list[str], globs: tuple[str, ...]) -> bool:
    for f in files:
        fname = os.path.basename(f)
        for pat in globs:
            p = pat.strip()
            if not p:
                continue
            if fnmatch.fnmatch(f, p) or fnmatch.fnmatch(fname, p):
                return True
    return False


def _load_rule_file(path: Path, tier: ScopeTier, *, standalone: bool) -> RuleItem | None:
    raw = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw)
    if standalone:
        trigger = "always_on"
        desc = meta.get("description") or meta.get("summary") or f"Standalone rules from {path.name}"
        globs: tuple[str, ...] = ()
    else:
        trigger = meta.get("trigger", "")
        if trigger not in VALID_TRIGGERS:
            # Matches Antigravity docs: rules/*.md without valid trigger are discarded.
            return None
        desc = meta.get("description", "")
        raw_globs = meta.get("globs") or meta.get("glob") or ""
        globs = tuple(g.strip() for g in raw_globs.split(",") if g.strip())
    # Enforce 24,000 byte per-file truncation cap.
    encoded = body.encode("utf-8")
    if len(encoded) > 24_000:
        body = encoded[:24_000].decode("utf-8", errors="ignore")
    return RuleItem(
        name=path.stem,
        path=path.resolve(),
        tier=tier,
        description=desc,
        body=body,
        trigger=trigger,
        globs=globs,
    )


def _load_skill_file(skill_md: Path, tier: ScopeTier, fallback_name: str) -> SkillItem:
    raw = skill_md.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw)
    name = meta.get("name") or fallback_name
    encoded = body.encode("utf-8")
    if len(encoded) > 24_000:
        body = encoded[:24_000].decode("utf-8", errors="ignore")
    disable_slash = meta.get("disable-slash-command", "false").lower() == "true"
    return SkillItem(
        name=name,
        path=skill_md.resolve(),
        tier=tier,
        description=meta.get("description", ""),
        body=body,
        disable_slash_command=disable_slash,
    )


def discover_customizations(
    workspace_dir: Path,
    *,
    user_config_dir: Path | None = None,
    user_agents_skills_dir: Path | None = None,
    builtin_skills: list[SkillItem] | None = None,
    user_name: str | None = None,
) -> CustomizationIndex:
    """Discover rules & skills across all 5 tiers with deduplication and precedence."""
    index = CustomizationIndex()
    ws = Path(workspace_dir).resolve()
    repo_root = find_repo_root(ws)
    user = user_name or os.environ.get("USER") or os.environ.get("USERNAME") or "default"

    search_roots: list[tuple[ScopeTier, Path]] = []

    # Tier 1: personal folder inside shared repository (`.gemini/config.json`)
    if repo_root is not None:
        repo_cfg = repo_root / ".gemini" / "config.json"
        if repo_cfg.is_file():
            try:
                data = json.loads(repo_cfg.read_text(encoding="utf-8"))
                template = data.get("personal_customization_dir", "")
                if isinstance(template, str) and template.strip():
                    personal_dir = repo_root / template.replace("{user}", user)
                    if personal_dir.is_dir():
                        search_roots.append(("repo_personal", personal_dir))
            except (json.JSONDecodeError, OSError):
                pass

    # Tier 2: workspace folder upward to repository root
    for anc in _ancestors_to_root(ws, repo_root):
        search_roots.append(("workspace", anc))

    # Tier 3: user personal ~/.gemini/config
    if user_config_dir is not None and Path(user_config_dir).is_dir():
        search_roots.append(("user_config", Path(user_config_dir)))

    seen_rules: set[str] = set()
    for tier, root in search_roots:
        # Standalone AGENTS.md / GEMINI.md at root and inside .agents/
        standalone_candidates = [
            root / "AGENTS.md",
            root / "GEMINI.md",
            root / ".agents" / "AGENTS.md",
            root / ".agents" / "GEMINI.md",
        ]
        for cand in standalone_candidates:
            if cand.is_file():
                real = str(cand.resolve())
                if real not in seen_rules:
                    seen_rules.add(real)
                    index.seen_realpaths.add(real)
                    rule = _load_rule_file(cand, tier, standalone=True)
                    if rule is not None:
                        index.rules.append(rule)

        # Modular rules: one-level flat scan inside rules/
        rules_dirs = [root / ".agents" / "rules", root / "rules"]
        for rdir in rules_dirs:
            if not rdir.is_dir():
                continue
            if rdir.name == "rules" and rdir.parent == root and tier == "workspace":
                continue  # Only ~/.gemini/config/rules/ scans direct rules/
            for child in sorted(rdir.iterdir()):
                if child.is_file() and child.suffix == ".md":
                    real = str(child.resolve())
                    if real in seen_rules:
                        continue
                    seen_rules.add(real)
                    index.seen_realpaths.add(real)
                    rule = _load_rule_file(child, tier, standalone=False)
                    if rule is not None:
                        index.rules.append(rule)

        # Skills: one-level flat scan inside skills/
        skills_dirs = [root / ".agents" / "skills"]
        if tier == "user_config":
            skills_dirs.append(root / "skills")
        for sdir in skills_dirs:
            _scan_skills_dir(sdir, tier, index)

    # Tier 4: cross-tool ~/.agents/skills/
    if user_agents_skills_dir is not None:
        _scan_skills_dir(Path(user_agents_skills_dir), "user_agents", index)

    # Tier 5: built-in skills (lowest precedence)
    for sk in builtin_skills or []:
        _register_skill(index, sk)

    return index


def _scan_skills_dir(sdir: Path, tier: ScopeTier, index: CustomizationIndex) -> None:
    if not sdir.is_dir():
        return
    for child in sorted(sdir.iterdir()):
        if not child.is_dir():
            continue
        skill_md = child / "SKILL.md"
        if skill_md.is_file():
            real = str(skill_md.resolve())
            if real in index.seen_realpaths:
                continue
            index.seen_realpaths.add(real)
            sk = _load_skill_file(skill_md, tier, fallback_name=child.name)
            _register_skill(index, sk)


def _register_skill(index: CustomizationIndex, sk: SkillItem) -> None:
    existing = index.skills.get(sk.name)
    if existing is None:
        index.skills[sk.name] = sk
        return
    if TIER_PRIORITY[sk.tier] < TIER_PRIORITY[existing.tier]:
        index.skills[sk.name] = sk
