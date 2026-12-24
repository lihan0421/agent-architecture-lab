"""Declarative ExecPolicy rule engine + SandboxMode enforcement.

Mirrors codex-rs/execpolicy-rules/src/decision.rs and core/src/safety.rs:
- Decisions ordered strictly: Allow < Prompt < Forbidden (most restrictive wins).
- Supports read-only / workspace-write / danger-full-access sandbox modes.
- Protects .git and .codex subpaths even inside workspace-write mode.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from .protocol import ApprovalPolicy, SandboxMode

PROTECTED_SUBPATHS = (".git", ".codex")


class Decision(IntEnum):
    """Ordered by restrictiveness so max() yields the strictest match."""

    ALLOW = 1
    PROMPT = 2
    FORBIDDEN = 3

    def label(self) -> str:
        return self.name.lower()


@dataclass(frozen=True)
class PrefixRule:
    """Declarative command prefix rule analogous to Starlark prefix_rule(...)."""

    pattern: Tuple[str, ...]
    decision: Decision
    justification: str = ""

    def matches(self, argv: Sequence[str]) -> bool:
        if len(argv) < len(self.pattern):
            return False
        return tuple(argv[: len(self.pattern)]) == self.pattern


@dataclass(frozen=True)
class PolicyEvaluation:
    decision: Decision
    matched_rules: Tuple[PrefixRule, ...]
    reason: str
    requires_human_approval: bool = False


class ExecPolicy:
    """Evaluates shell commands and patch write paths against rules + sandbox mode."""

    def __init__(self, rules: Optional[Iterable[PrefixRule]] = None) -> None:
        self._rules: List[PrefixRule] = list(rules) if rules is not None else self.default_rules()

    @staticmethod
    def default_rules() -> List[PrefixRule]:
        return [
            PrefixRule(("ls",), Decision.ALLOW, "read-only directory listing"),
            PrefixRule(("cat",), Decision.ALLOW, "read-only file inspection"),
            PrefixRule(("python3", "-m", "unittest"), Decision.ALLOW, "automated unit tests"),
            PrefixRule(("pytest",), Decision.ALLOW, "automated pytest run"),
            PrefixRule(("git", "status"), Decision.ALLOW, "read-only git status"),
            PrefixRule(("git", "diff"), Decision.ALLOW, "read-only git diff"),
            PrefixRule(("git", "push"), Decision.PROMPT, "pushes code to remote repository"),
            PrefixRule(("git", "reset", "--hard"), Decision.PROMPT, "discards uncommitted changes"),
            PrefixRule(("curl",), Decision.PROMPT, "outbound network request"),
            PrefixRule(("wget",), Decision.PROMPT, "outbound network download"),
            PrefixRule(("rm", "-rf", "/"), Decision.FORBIDDEN, "catastrophic root deletion"),
            PrefixRule(("sudo",), Decision.FORBIDDEN, "privilege escalation is forbidden"),
            PrefixRule(("mkfs",), Decision.FORBIDDEN, "filesystem formatting is forbidden"),
        ]

    def add_rule(self, rule: PrefixRule) -> None:
        self._rules.append(rule)

    def evaluate_command(
        self,
        argv: Sequence[str],
        sandbox_mode: SandboxMode = SandboxMode.WORKSPACE_WRITE,
        approval_policy: ApprovalPolicy = ApprovalPolicy.ON_REQUEST,
    ) -> PolicyEvaluation:
        if not argv:
            return PolicyEvaluation(Decision.FORBIDDEN, (), "empty command argv")

        matched = [r for r in self._rules if r.matches(argv)]
        if matched:
            strictest = max(matched, key=lambda r: r.decision)
            decision = strictest.decision
            reason = strictest.justification or f"matched prefix rule {list(strictest.pattern)}"
        else:
            decision = Decision.ALLOW if sandbox_mode == SandboxMode.DANGER_FULL_ACCESS else Decision.PROMPT
            reason = "no explicit prefix rule matched"

        if decision == Decision.FORBIDDEN:
            return PolicyEvaluation(Decision.FORBIDDEN, tuple(matched), reason, requires_human_approval=False)

        if decision == Decision.PROMPT:
            if approval_policy == ApprovalPolicy.NEVER:
                return PolicyEvaluation(
                    Decision.FORBIDDEN,
                    tuple(matched),
                    f"{reason} (auto-rejected under approval_policy=never)",
                    requires_human_approval=False,
                )
            return PolicyEvaluation(Decision.PROMPT, tuple(matched), reason, requires_human_approval=True)

        # Even if explicitly allowed, UNTRUSTED forces approval unless explicitly safe rule matched.
        if approval_policy == ApprovalPolicy.UNTRUSTED and not matched:
            return PolicyEvaluation(
                Decision.PROMPT,
                tuple(matched),
                "untrusted project requires explicit approval rule",
                requires_human_approval=True,
            )

        return PolicyEvaluation(Decision.ALLOW, tuple(matched), reason, requires_human_approval=False)

    def evaluate_write_path(
        self,
        workspace_root: Path,
        rel_path: str,
        sandbox_mode: SandboxMode,
    ) -> PolicyEvaluation:
        if sandbox_mode == SandboxMode.READ_ONLY:
            return PolicyEvaluation(
                Decision.FORBIDDEN,
                (),
                "writing is blocked by read-only sandbox",
                requires_human_approval=False,
            )

        root = workspace_root.resolve()
        if not rel_path or rel_path.startswith(("/", "\\")):
            return PolicyEvaluation(Decision.FORBIDDEN, (), f"absolute path rejected: {rel_path}")
        target = (root / rel_path).resolve()
        try:
            rel_resolved = target.relative_to(root)
        except ValueError:
            return PolicyEvaluation(Decision.FORBIDDEN, (), f"writing outside workspace rejected: {rel_path}")

        if rel_resolved.parts and rel_resolved.parts[0] in PROTECTED_SUBPATHS:
            return PolicyEvaluation(
                Decision.FORBIDDEN,
                (),
                f"protected subpath '{rel_resolved.parts[0]}/' remains read-only even in workspace-write mode",
            )

        return PolicyEvaluation(Decision.ALLOW, (), "within writable workspace boundary")
