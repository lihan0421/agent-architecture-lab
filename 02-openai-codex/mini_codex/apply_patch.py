"""V4A apply-patch parser, 4-tier fuzzy matcher, boundary guard & atomic applier.

Mirrors codex-rs/apply-patch/src/{parser.rs, seek_sequence.rs, file_update.rs}:
- Official markers: "*** Begin Patch", "*** Add File: ", "*** Update File: ",
  "*** Move to: ", "*** Delete File: ", "@@", "*** End of File", "*** End Patch".
- 4-tier seek_sequence matching: exact -> rstrip -> strip -> unicode normalize.
- Atomic application: computes every file result in memory first, checks
  workspace boundary and protected subpaths (.git, .codex), and rolls back
  every touched file if any write step fails.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import difflib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

BEGIN_PATCH = "*** Begin Patch"
END_PATCH = "*** End Patch"
ADD_FILE = "*** Add File: "
DELETE_FILE = "*** Delete File: "
UPDATE_FILE = "*** Update File: "
MOVE_TO = "*** Move to: "
EOF_MARKER = "*** End of File"

DEFAULT_PROTECTED_SUBPATHS = (".git", ".codex")

_UNICODE_TRANSLATION = str.maketrans(
    {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2015": "-",
        "\u2212": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201a": "'",
        "\u201b": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
        "\u201f": '"',
        "\u00a0": " ",
        "\u2002": " ",
        "\u2003": " ",
    }
)


class PatchError(ValueError):
    """Raised when a V4A patch fails parsing, boundary checks, or hunk matching."""


@dataclass(frozen=True)
class UpdateChunk:
    change_context: Optional[str] = None
    old_lines: Tuple[str, ...] = ()
    new_lines: Tuple[str, ...] = ()
    is_eof: bool = False


@dataclass(frozen=True)
class Hunk:
    kind: str  # "add" | "delete" | "update"
    path: str
    contents: str = ""
    move_to: Optional[str] = None
    chunks: Tuple[UpdateChunk, ...] = ()


@dataclass(frozen=True)
class PatchResult:
    added: Tuple[str, ...] = ()
    updated: Tuple[str, ...] = ()
    deleted: Tuple[str, ...] = ()
    moved: Tuple[Tuple[str, str], ...] = ()
    unified_diff: str = ""
    changed_files: Tuple[str, ...] = field(default_factory=tuple)


def _normalize_line(line: str) -> str:
    return line.strip().translate(_UNICODE_TRANSLATION)


def seek_sequence(
    lines: List[str],
    pattern: List[str],
    start: int = 0,
    eof: bool = False,
) -> Optional[int]:
    """4-tier fuzzy sequence search mirroring apply-patch/src/seek_sequence.rs."""
    if not pattern:
        return start
    if len(pattern) > len(lines) or start > len(lines) - len(pattern):
        return None

    search_start = max(start, len(lines) - len(pattern)) if eof else start
    end_limit = len(lines) - len(pattern)

    # Tier 1: exact match
    for idx in range(search_start, end_limit + 1):
        if lines[idx : idx + len(pattern)] == pattern:
            return idx

    # Tier 2: ignore trailing whitespace
    pat_r = [p.rstrip() for p in pattern]
    for idx in range(search_start, end_limit + 1):
        if [ln.rstrip() for ln in lines[idx : idx + len(pattern)]] == pat_r:
            return idx

    # Tier 3: ignore leading and trailing whitespace
    pat_s = [p.strip() for p in pattern]
    for idx in range(search_start, end_limit + 1):
        if [ln.strip() for ln in lines[idx : idx + len(pattern)]] == pat_s:
            return idx

    # Tier 4: unicode punctuation normalization
    pat_n = [_normalize_line(p) for p in pattern]
    for idx in range(search_start, end_limit + 1):
        if [_normalize_line(ln) for ln in lines[idx : idx + len(pattern)]] == pat_n:
            return idx

    return None


def parse_patch(patch_text: str) -> List[Hunk]:
    """Parse V4A patch text into typed Hunk records."""
    raw_lines = patch_text.replace("\r\n", "\n").splitlines()
    # Trim blank lines outside markers
    while raw_lines and not raw_lines[0].strip():
        raw_lines.pop(0)
    while raw_lines and not raw_lines[-1].strip():
        raw_lines.pop()

    if not raw_lines or raw_lines[0].strip() != BEGIN_PATCH:
        raise PatchError("invalid patch: missing '*** Begin Patch' header")
    if raw_lines[-1].strip() != END_PATCH:
        raise PatchError("invalid patch: missing '*** End Patch' footer")

    body = raw_lines[1:-1]
    hunks: List[Hunk] = []
    i = 0
    while i < len(body):
        line = body[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith(ADD_FILE):
            rel_path = stripped[len(ADD_FILE) :].strip()
            if not rel_path:
                raise PatchError(f"invalid hunk at line {i + 2}: empty Add File path")
            i += 1
            added_lines: List[str] = []
            while i < len(body) and not body[i].strip().startswith("*** "):
                cur = body[i]
                if not cur.startswith("+"):
                    raise PatchError(f"invalid hunk at line {i + 2}: Add File line must start with '+'")
                added_lines.append(cur[1:])
                i += 1
            contents = ("\n".join(added_lines) + "\n") if added_lines else ""
            hunks.append(Hunk(kind="add", path=rel_path, contents=contents))
            continue

        if stripped.startswith(DELETE_FILE):
            rel_path = stripped[len(DELETE_FILE) :].strip()
            if not rel_path:
                raise PatchError(f"invalid hunk at line {i + 2}: empty Delete File path")
            hunks.append(Hunk(kind="delete", path=rel_path))
            i += 1
            continue

        if stripped.startswith(UPDATE_FILE):
            rel_path = stripped[len(UPDATE_FILE) :].strip()
            if not rel_path:
                raise PatchError(f"invalid hunk at line {i + 2}: empty Update File path")
            i += 1
            move_target: Optional[str] = None
            if i < len(body) and body[i].strip().startswith(MOVE_TO):
                move_target = body[i].strip()[len(MOVE_TO) :].strip()
                if not move_target:
                    raise PatchError(f"invalid hunk at line {i + 2}: empty Move to path")
                i += 1

            chunks: List[UpdateChunk] = []
            while i < len(body):
                cur_s = body[i].strip()
                if cur_s.startswith((ADD_FILE, DELETE_FILE, UPDATE_FILE)):
                    break
                if cur_s == "@@" or cur_s.startswith("@@ "):
                    ctx = cur_s[3:].strip() if cur_s.startswith("@@ ") else None
                    i += 1
                    old_lines: List[str] = []
                    new_lines: List[str] = []
                    is_eof = False
                    while i < len(body):
                        cl = body[i]
                        cs = cl.strip()
                        if cs == EOF_MARKER:
                            is_eof = True
                            i += 1
                            break
                        if cs == "@@" or cs.startswith("@@ ") or cs.startswith((ADD_FILE, DELETE_FILE, UPDATE_FILE)):
                            break
                        if cl.startswith("+"):
                            new_lines.append(cl[1:])
                        elif cl.startswith("-"):
                            old_lines.append(cl[1:])
                        elif cl.startswith(" "):
                            old_lines.append(cl[1:])
                            new_lines.append(cl[1:])
                        else:
                            raise PatchError(f"invalid hunk at line {i + 2}: unexpected line prefix in update chunk: {cl!r}")
                        i += 1
                    chunks.append(
                        UpdateChunk(
                            change_context=ctx,
                            old_lines=tuple(old_lines),
                            new_lines=tuple(new_lines),
                            is_eof=is_eof,
                        )
                    )
                else:
                    raise PatchError(f"invalid hunk at line {i + 2}: expected '@@' context header, got {body[i]!r}")
            hunks.append(Hunk(kind="update", path=rel_path, move_to=move_target, chunks=tuple(chunks)))
            continue

        raise PatchError(f"invalid hunk at line {i + 2}: unknown directive {stripped!r}")

    if not hunks:
        raise PatchError("invalid patch: no hunks found")
    return hunks


def resolve_safe_path(
    workspace_root: Path,
    rel_path: str,
    protected_subpaths: Tuple[str, ...] = DEFAULT_PROTECTED_SUBPATHS,
) -> Path:
    """Resolve a path strictly inside workspace_root and deny protected subpaths."""
    if not rel_path or rel_path.startswith(("/", "\\")):
        raise PatchError(f"workspace escape rejected: absolute path {rel_path!r}")
    root = workspace_root.resolve()
    candidate = (root / rel_path).resolve()
    try:
        rel_resolved = candidate.relative_to(root)
    except ValueError as exc:
        raise PatchError(f"workspace escape rejected: {rel_path!r} escapes {root}") from exc

    parts = rel_resolved.parts
    for protected in protected_subpaths:
        if parts and parts[0] == protected:
            raise PatchError(f"protected subpath rejected: {rel_path!r} is inside read-only {protected}/")
    return candidate


def _derive_updated_contents(original: str, chunks: Tuple[UpdateChunk, ...], label: str) -> str:
    ends_with_nl = original.endswith("\n") or original == ""
    lines = original.splitlines()
    cursor = 0

    for chunk_idx, chunk in enumerate(chunks):
        if chunk.change_context:
            ctx_idx = seek_sequence(lines, [chunk.change_context], start=cursor, eof=False)
            if ctx_idx is None:
                raise PatchError(f"{label}: hunk #{chunk_idx + 1} context not found: {chunk.change_context!r}")
            cursor = ctx_idx + 1

        old_pat = list(chunk.old_lines)
        new_rep = list(chunk.new_lines)
        if not old_pat:
            lines[cursor:cursor] = new_rep
            cursor += len(new_rep)
            continue

        pos = seek_sequence(lines, old_pat, start=cursor, eof=chunk.is_eof)
        if pos is None:
            raise PatchError(f"{label}: hunk #{chunk_idx + 1} old lines not found starting at line {cursor + 1}")
        lines[pos : pos + len(old_pat)] = new_rep
        cursor = pos + len(new_rep)

    if not lines:
        return ""
    return "\n".join(lines) + ("\n" if ends_with_nl else "")


def apply_patch_atomic(
    workspace_root: Path,
    patch_text: str,
    protected_subpaths: Tuple[str, ...] = DEFAULT_PROTECTED_SUBPATHS,
) -> PatchResult:
    """Validate, stage in memory, and atomically apply a V4A patch with rollback."""
    root = workspace_root.resolve()
    hunks = parse_patch(patch_text)

    # Phase 1: Stage every single change in memory BEFORE mutating the disk.
    # Keyed by resolved target Path -> Optional[str] (None means delete).
    staged_writes: Dict[Path, Optional[str]] = {}
    original_snapshots: Dict[Path, Optional[str]] = {}
    diff_parts: List[str] = []
    added: List[str] = []
    updated: List[str] = []
    deleted: List[str] = []
    moved: List[Tuple[str, str]] = []
    changed_rel: List[str] = []

    def snapshot(path: Path) -> Optional[str]:
        if path not in original_snapshots:
            original_snapshots[path] = path.read_text(encoding="utf-8") if path.exists() else None
        return original_snapshots[path]

    def current_text(path: Path) -> Optional[str]:
        if path in staged_writes:
            return staged_writes[path]
        return snapshot(path)

    for hunk in hunks:
        src = resolve_safe_path(root, hunk.path, protected_subpaths)
        if hunk.kind == "add":
            if current_text(src) is not None:
                raise PatchError(f"cannot add file that already exists: {hunk.path}")
            staged_writes[src] = hunk.contents
            added.append(hunk.path)
            changed_rel.append(hunk.path)
            diff_parts.extend(
                difflib.unified_diff(
                    [],
                    hunk.contents.splitlines(keepends=True),
                    fromfile="/dev/null",
                    tofile=f"b/{hunk.path}",
                )
            )
        elif hunk.kind == "delete":
            old_content = current_text(src)
            if old_content is None:
                raise PatchError(f"cannot delete missing file: {hunk.path}")
            staged_writes[src] = None
            deleted.append(hunk.path)
            changed_rel.append(hunk.path)
            diff_parts.extend(
                difflib.unified_diff(
                    old_content.splitlines(keepends=True),
                    [],
                    fromfile=f"a/{hunk.path}",
                    tofile="/dev/null",
                )
            )
        elif hunk.kind == "update":
            old_content = current_text(src)
            if old_content is None:
                raise PatchError(f"cannot update missing file: {hunk.path}")
            new_content = _derive_updated_contents(old_content, hunk.chunks, hunk.path)
            if hunk.move_to:
                dst = resolve_safe_path(root, hunk.move_to, protected_subpaths)
                snapshot(dst)
                staged_writes[src] = None
                staged_writes[dst] = new_content
                moved.append((hunk.path, hunk.move_to))
                changed_rel.extend([hunk.path, hunk.move_to])
                to_label = f"b/{hunk.move_to}"
            else:
                staged_writes[src] = new_content
                updated.append(hunk.path)
                changed_rel.append(hunk.path)
                to_label = f"b/{hunk.path}"
            diff_parts.extend(
                difflib.unified_diff(
                    old_content.splitlines(keepends=True),
                    new_content.splitlines(keepends=True),
                    fromfile=f"a/{hunk.path}",
                    tofile=to_label,
                )
            )

    # Phase 2: Commit staged writes with guaranteed rollback on any OS failure.
    applied_paths: List[Path] = []
    created_dirs: List[Path] = []
    try:
        for path, content in staged_writes.items():
            applied_paths.append(path)
            if content is None:
                if path.exists():
                    path.unlink()
            else:
                parent = path.parent
                missing_parents: List[Path] = []
                cur = parent
                while not cur.exists() and cur != root:
                    missing_parents.append(cur)
                    cur = cur.parent
                parent.mkdir(parents=True, exist_ok=True)
                created_dirs.extend(missing_parents)
                path.write_text(content, encoding="utf-8")
    except OSError as exc:
        for path in reversed(applied_paths):
            orig = original_snapshots.get(path)
            if orig is None:
                if path.exists():
                    path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(orig, encoding="utf-8")
        for d in created_dirs:
            try:
                d.rmdir()
            except OSError:
                pass
        raise PatchError(f"atomic commit failed and rolled back cleanly: {exc}") from exc

    return PatchResult(
        added=tuple(added),
        updated=tuple(updated),
        deleted=tuple(deleted),
        moved=tuple(moved),
        unified_diff="".join(diff_parts),
        changed_files=tuple(dict.fromkeys(changed_rel)),
    )
