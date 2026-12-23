"""Declarative ToolRegistry, mode-gated TOOLSETS, dynamic schema rewriters, and core tools.

Mirrors Hermes Agent's ``tools/registry.py``, ``tools/toolsets.py``, and ``tools/schemas.py``:
- ``_MAX_TOOL_ERROR_CHARS = 2048`` prevents runaway stack traces from poisoning model context.
- ``TOOLSETS`` cleanly separates ``code`` mode, ``general`` mode, and ``subagent_leaf`` roles.
- Dynamic schema rewriter injects cross-tool hints ONLY when the target tool is active.
- ``patch_file`` enforces exact single-match replacement (atomic safety).
- ``run_terminal`` enforces timeout, working directory, and parent-first SIGTERM -> SIGKILL teardown.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

_MAX_TOOL_ERROR_CHARS = 2048
_MAX_TOOL_OUTPUT_CHARS = 12_000


def bound_error_text(text: str) -> str:
    if len(text) <= _MAX_TOOL_ERROR_CHARS:
        return text
    return text[:_MAX_TOOL_ERROR_CHARS] + "… [truncated]"


def bound_output_text(text: str, limit: int = _MAX_TOOL_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    omitted = len(text) - limit
    return f"{text[:half]}\n… [{omitted} chars omitted] …\n{text[-half:]}"


TOOLSETS: dict[str, list[str]] = {
    "code": ["read_file", "patch_file", "write_file", "search_files", "run_terminal", "skill_manage"],
    "general": ["search_files", "read_file", "memory_manage", "skill_manage", "session_search", "delegate_task"],
    "full": [
        "read_file", "patch_file", "write_file", "search_files", "run_terminal",
        "memory_manage", "skill_manage", "session_search", "delegate_task",
    ],
    # Subagent leaf role strips delegate_task and memory_manage to prevent recursion / state races.
    "leaf_code": ["read_file", "patch_file", "write_file", "search_files", "run_terminal"],
    "leaf_general": ["search_files", "read_file"],
}

# Tools that need live MiniHermesAgent state are intercepted inline before registry lookup.
INLINE_TOOL_NAMES = frozenset({"memory_manage", "session_search", "delegate_task"})


@dataclass
class ToolEntry:
    name: str
    toolset: str
    description: str
    parameters: dict[str, Any]
    handler: Optional[Callable[[dict[str, Any], "ToolContext"], Any]] = None
    check_fn: Optional[Callable[[], bool]] = None
    inline: bool = False

    def to_openai_schema(self, active_names: set[str]) -> dict[str, Any]:
        desc = self.description
        # Dynamic cross-tool hint injection (never hardcode unavailable tool names statically).
        if self.name == "search_files" and "read_file" in active_names:
            desc += " Follow up with `read_file` to inspect specific line ranges."
        if self.name == "patch_file" and "run_terminal" in active_names:
            desc += " Verify edits afterwards with `run_terminal` tests."
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": desc,
                "parameters": self.parameters,
            },
        }


@dataclass
class ToolContext:
    workspace: Path
    skill_registry: Any
    command_timeout: int = 30
    extra: dict[str, Any] = field(default_factory=dict)

    def resolve_safe_path(self, rel_path: str) -> Path:
        root = self.workspace.resolve()
        candidate = (root / rel_path).resolve()
        if candidate != root and root not in candidate.parents:
            raise ValueError(f"Path {rel_path!r} escapes workspace root {root}.")
        return candidate


class ToolRegistry:
    """Declarative registry with availability checks and bounded JSON error envelopes."""

    def __init__(self) -> None:
        self._entries: dict[str, ToolEntry] = {}

    def register(
        self,
        *,
        name: str,
        toolset: str,
        description: str,
        parameters: dict[str, Any],
        handler: Optional[Callable[[dict[str, Any], ToolContext], Any]] = None,
        check_fn: Optional[Callable[[], bool]] = None,
        inline: bool = False,
    ) -> None:
        self._entries[name] = ToolEntry(
            name=name,
            toolset=toolset,
            description=description,
            parameters=parameters,
            handler=handler,
            check_fn=check_fn,
            inline=inline,
        )

    def get(self, name: str) -> Optional[ToolEntry]:
        return self._entries.get(name)

    def names(self) -> list[str]:
        return sorted(self._entries.keys())

    def resolve_names(self, mode: str) -> list[str]:
        wanted = TOOLSETS.get(mode)
        if wanted is None:
            raise ValueError(f"Unknown toolset mode {mode!r}; expected one of {sorted(TOOLSETS)}.")
        active: list[str] = []
        for n in wanted:
            entry = self._entries.get(n)
            if entry is None:
                continue
            if entry.check_fn is not None:
                try:
                    if not entry.check_fn():
                        continue
                except Exception:
                    continue
            active.append(n)
        return active

    def get_schemas(self, mode: str) -> list[dict[str, Any]]:
        active = self.resolve_names(mode)
        active_set = set(active)
        return [self._entries[n].to_openai_schema(active_set) for n in active]

    def dispatch(self, name: str, args: dict[str, Any], ctx: ToolContext) -> str:
        entry = self._entries.get(name)
        if entry is None:
            return json.dumps({"error": f"Unknown tool: {name}"}, ensure_ascii=False)
        if entry.handler is None:
            return json.dumps({"error": f"Tool {name} must be handled via inline executor."}, ensure_ascii=False)
        try:
            result = entry.handler(args, ctx)
            if isinstance(result, str):
                return bound_output_text(result)
            return bound_output_text(json.dumps(result, ensure_ascii=False))
        except Exception as exc:
            return json.dumps({"error": bound_error_text(f"{type(exc).__name__}: {exc}")}, ensure_ascii=False)


# ── Core Tool Implementations ────────────────────────────────────────────────

def _tool_read_file(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    path = ctx.resolve_safe_path(str(args.get("path", "")))
    if not path.is_file():
        return {"error": f"File not found: {args.get('path')}"}
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = max(1, int(args.get("start_line") or 1))
    end = min(len(lines), int(args.get("end_line") or min(len(lines), start + 199)))
    numbered = [f"{i:4d}: {lines[i - 1]}" for i in range(start, end + 1)]
    return {
        "path": str(args.get("path")),
        "start_line": start,
        "end_line": end,
        "total_lines": len(lines),
        "content": "\n".join(numbered),
    }


def _tool_write_file(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    path = ctx.resolve_safe_path(str(args.get("path", "")))
    content = str(args.get("content", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return {"status": "written", "path": str(args.get("path")), "bytes": len(content.encode("utf-8"))}


def _tool_patch_file(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    path = ctx.resolve_safe_path(str(args.get("path", "")))
    if not path.is_file():
        return {"error": f"File not found: {args.get('path')}"}
    target = str(args.get("target", ""))
    replacement = str(args.get("replacement", ""))
    if not target:
        return {"error": "Patch target cannot be empty."}
    original = path.read_text(encoding="utf-8")
    matches = original.count(target)
    if matches != 1:
        return {"error": f"Patch target must match exactly once (matched {matches})."}
    updated = original.replace(target, replacement, 1)
    path.write_text(updated, encoding="utf-8")
    return {"status": "patched", "path": str(args.get("path")), "delta_chars": len(replacement) - len(target)}


_SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}


def _tool_search_files(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    pattern = str(args.get("pattern", "")).strip()
    if not pattern:
        return {"error": "Search pattern cannot be empty."}
    max_hits = min(int(args.get("max_hits") or 40), 100)
    regex = re.compile(pattern, re.I)
    hits: list[dict[str, Any]] = []
    root = ctx.workspace.resolve()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in sorted(dirnames) if d not in _SKIP_DIRS]
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.stat().st_size > 512 * 1024:
                continue
            rel = str(fpath.relative_to(root))
            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for idx, line in enumerate(text.splitlines(), start=1):
                if regex.search(line):
                    hits.append({"path": rel, "line": idx, "text": line[:180]})
                    if len(hits) >= max_hits:
                        return {"pattern": pattern, "hits": hits, "truncated": True}
    return {"pattern": pattern, "hits": hits, "truncated": False}


def _terminate_parent_first(proc: subprocess.Popen[str], grace_seconds: float = 1.5) -> None:
    """Signal process group / parent first, wait briefly, then SIGKILL survivors."""
    if proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except (OSError, ProcessLookupError):
        try:
            proc.terminate()
        except OSError:
            return
    deadline = time.time() + grace_seconds
    while time.time() < deadline:
        if proc.poll() is not None:
            return
        time.sleep(0.05)
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (OSError, ProcessLookupError):
        try:
            proc.kill()
        except OSError:
            pass


def _tool_run_terminal(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    command = str(args.get("command", "")).strip()
    if not command:
        return {"error": "Command cannot be empty."}
    timeout = min(int(args.get("timeout") or ctx.command_timeout), 60)
    proc = subprocess.Popen(
        command,
        shell=True,
        cwd=str(ctx.workspace.resolve()),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return {
            "exit_code": proc.returncode,
            "stdout": bound_output_text(stdout, 6000),
            "stderr": bound_output_text(stderr, 4000),
        }
    except subprocess.TimeoutExpired:
        _terminate_parent_first(proc)
        return {"error": f"Command timed out after {timeout}s and was terminated safely."}


def _tool_skill_manage(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    action = str(args.get("action", "list")).strip().lower()
    reg = ctx.skill_registry
    if action == "list":
        return {"skills": reg.list_index()}
    if action == "view":
        return reg.view(str(args.get("name", "")))
    if action == "create":
        return reg.create(
            name=str(args.get("name", "")),
            description=str(args.get("description", "")),
            content=str(args.get("content", "")),
        )
    if action == "patch":
        return reg.patch(
            name=str(args.get("name", "")),
            target=str(args.get("target", "")),
            replacement=str(args.get("replacement", "")),
        )
    return {"error": f"Unsupported skill_manage action: {action!r}"}


def build_default_registry() -> ToolRegistry:
    """Create and populate the standard Mini-Hermes ToolRegistry."""
    reg = ToolRegistry()
    reg.register(
        name="read_file",
        toolset="file",
        description="Read a UTF-8 text file with 1-based line numbers.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "start_line": {"type": "integer"},
                "end_line": {"type": "integer"},
            },
            "required": ["path"],
        },
        handler=_tool_read_file,
    )
    reg.register(
        name="write_file",
        toolset="file",
        description="Create or overwrite a UTF-8 text file inside the workspace.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
        },
        handler=_tool_write_file,
    )
    reg.register(
        name="patch_file",
        toolset="file",
        description="Apply an exact single-match string replacement inside a workspace file.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "target": {"type": "string"},
                "replacement": {"type": "string"},
            },
            "required": ["path", "target", "replacement"],
        },
        handler=_tool_patch_file,
    )
    reg.register(
        name="search_files",
        toolset="search",
        description="Search workspace files with a case-insensitive regex pattern.",
        parameters={
            "type": "object",
            "properties": {
                "pattern": {"type": "string"},
                "max_hits": {"type": "integer"},
            },
            "required": ["pattern"],
        },
        handler=_tool_search_files,
    )
    reg.register(
        name="run_terminal",
        toolset="terminal",
        description="Execute a shell command inside the workspace with timeout protection.",
        parameters={
            "type": "object",
            "properties": {
                "command": {"type": "string"},
                "timeout": {"type": "integer"},
            },
            "required": ["command"],
        },
        handler=_tool_run_terminal,
    )
    reg.register(
        name="skill_manage",
        toolset="skills",
        description="List, view FULL content (no pagination), create, or patch reusable SKILL.md files.",
        parameters={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "view", "create", "patch"]},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "content": {"type": "string"},
                "target": {"type": "string"},
                "replacement": {"type": "string"},
            },
            "required": ["action"],
        },
        handler=_tool_skill_manage,
    )
    reg.register(
        name="memory_manage",
        toolset="memory",
        description="Read or append durable facts to MEMORY.md or user preferences to USER.md.",
        parameters={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["read", "append"]},
                "target": {"type": "string", "enum": ["memory", "user"]},
                "entry": {"type": "string"},
            },
            "required": ["action", "target"],
        },
        inline=True,
    )
    reg.register(
        name="session_search",
        toolset="session_search",
        description="Search past conversations using SQLite FTS5 BM25 ranking.",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer"},
            },
            "required": ["query"],
        },
        inline=True,
    )
    reg.register(
        name="delegate_task",
        toolset="delegation",
        description="Spawn an isolated leaf subagent to explore noisier subtasks and return a summary.",
        parameters={
            "type": "object",
            "properties": {
                "goal": {"type": "string"},
                "context": {"type": "string"},
            },
            "required": ["goal"],
        },
        inline=True,
    )
    return reg
