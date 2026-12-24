"""Artifact transparency layer: Implementation Plan, Checklist, Walkthrough, and feedback gates.

Models Antigravity's public artifact workflow:
- Planning mode creates `implementation_plan.md` with proposed changes and a review gate.
- Users can leave inline comments or approve with `proceed()`.
- Execution tracks live checklist transitions (`pending` -> `in_progress` -> `done` | `blocked`).
- Completion produces `walkthrough.md` summarizing changes, checks, and validation output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

ChecklistStatus = Literal["pending", "in_progress", "done", "blocked"]


class FeedbackGateError(RuntimeError):
    """Raised when execution tries to bypass an unapproved implementation plan gate."""


@dataclass
class ChecklistItem:
    id: str
    title: str
    status: ChecklistStatus = "pending"
    note: str = ""

    def marker(self) -> str:
        return {
            "pending": "[ ]",
            "in_progress": "[/]",
            "done": "[x]",
            "blocked": "[!]",
        }[self.status]


@dataclass
class ArtifactComment:
    artifact_name: str
    section: str
    body: str


@dataclass
class ArtifactStore:
    """Stores structured Markdown artifacts and enforces optional human review gates."""

    artifact_dir: Path
    require_plan_approval: bool = True
    plan_approved: bool = False
    checklist: list[ChecklistItem] = field(default_factory=list)
    comments: list[ArtifactComment] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.artifact_dir = Path(self.artifact_dir)
        self.artifact_dir.mkdir(parents=True, exist_ok=True)

    @property
    def plan_path(self) -> Path:
        return self.artifact_dir / "implementation_plan.md"

    @property
    def walkthrough_path(self) -> Path:
        return self.artifact_dir / "walkthrough.md"

    def write_implementation_plan(
        self,
        title: str,
        goal: str,
        steps: list[ChecklistItem],
        proposed_files: list[str] | None = None,
        replan_if: list[str] | None = None,
    ) -> Path:
        self.checklist = [ChecklistItem(s.id, s.title, s.status, s.note) for s in steps]
        self.plan_approved = not self.require_plan_approval
        lines = [
            f"# {title}",
            "",
            "## Goal",
            goal,
            "",
        ]
        if proposed_files:
            lines.extend(["## Proposed Changes", *[f"- `{p}`" for p in proposed_files], ""])
        lines.extend(["## Task Checklist", *[f"- {item.marker()} **{item.id}**: {item.title}" for item in self.checklist], ""])
        if replan_if:
            lines.extend(["## Re-planning Triggers", *[f"- {cond}" for cond in replan_if], ""])
        if self.comments:
            lines.extend(
                [
                    "## Inline Comments",
                    *[f"- [{c.section}] {c.body}" for c in self.comments if c.artifact_name == "implementation_plan.md"],
                    "",
                ]
            )
        lines.append(f"> Approval status: {'APPROVED' if self.plan_approved else 'PENDING_REVIEW'}")
        self.plan_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.plan_path

    def add_comment(self, artifact_name: str, section: str, body: str) -> ArtifactComment:
        comment = ArtifactComment(artifact_name=artifact_name, section=section, body=body)
        self.comments.append(comment)
        return comment

    def approve_plan(self, note: str = "Proceed") -> None:
        self.plan_approved = True
        if self.plan_path.exists():
            text = self.plan_path.read_text(encoding="utf-8")
            text = text.replace("PENDING_REVIEW", f"APPROVED ({note})")
            self.plan_path.write_text(text, encoding="utf-8")

    def ensure_plan_approved(self) -> None:
        if self.require_plan_approval and not self.plan_approved:
            raise FeedbackGateError("Implementation plan requires approval before execution.")

    def update_step(self, step_id: str, status: ChecklistStatus, note: str = "") -> ChecklistItem:
        for item in self.checklist:
            if item.id == step_id:
                item.status = status
                if note:
                    item.note = note
                self._sync_checklist_in_plan()
                return item
        raise KeyError(f"Unknown checklist step: {step_id}")

    def _sync_checklist_in_plan(self) -> None:
        if not self.plan_path.exists():
            return
        lines = self.plan_path.read_text(encoding="utf-8").splitlines()
        out: list[str] = []
        in_checklist = False
        for line in lines:
            if line.strip() == "## Task Checklist":
                in_checklist = True
                out.append(line)
                for item in self.checklist:
                    suffix = f" — {item.note}" if item.note else ""
                    out.append(f"- {item.marker()} **{item.id}**: {item.title}{suffix}")
                continue
            if in_checklist and line.startswith("## "):
                in_checklist = False
            if in_checklist and line.startswith("- ["):
                continue
            out.append(line)
        self.plan_path.write_text("\n".join(out) + "\n", encoding="utf-8")

    def write_walkthrough(
        self,
        title: str,
        summary: str,
        changes: list[str],
        tests_run: list[str],
        validation_output: str,
        media: list[str] | None = None,
    ) -> Path:
        lines = [
            f"# {title}",
            "",
            "## Summary",
            summary,
            "",
            "## Changes Made",
            *[f"- {c}" for c in changes],
            "",
            "## Checklist Outcome",
            *[f"- {i.marker()} **{i.id}**: {i.title}" + (f" — {i.note}" if i.note else "") for i in self.checklist],
            "",
            "## What Was Tested",
            *[f"- {t}" for t in tests_run],
            "",
            "## Validation Results",
            "```text",
            validation_output.strip(),
            "```",
            "",
        ]
        if media:
            lines.extend(["## Evidence & Media", *[f"![{Path(m).stem}]({m})" for m in media], ""])
        walk_comments = [c for c in self.comments if c.artifact_name == "walkthrough.md"]
        if walk_comments:
            lines.extend(["## Review Comments", *[f"- [{c.section}] {c.body}" for c in walk_comments], ""])
        self.walkthrough_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.walkthrough_path
