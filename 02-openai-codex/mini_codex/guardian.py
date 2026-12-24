"""Independent pre-execution Guardian safety reviewer.

Mirrors codex-rs/guardian-context and ext/guardian-{reviewer, v2, v3}:
Separates "the actor that proposes work" from "the reviewer that inspects
risk" so semantic bypasses (e.g. one-liner credential exfiltration) cannot
slip past static command-prefix rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from typing import List, Sequence, Tuple


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True)
class GuardianAssessment:
    allowed: bool
    risk: RiskLevel
    verdict: str  # "allow" | "escalate" | "block"
    rationale: str
    signals: Tuple[str, ...] = ()


_RULES: Tuple[Tuple[re.Pattern[str], RiskLevel, str], ...] = (
    (re.compile(r"rm\s+-[a-z]*r[a-z]*f[a-z]*\s+(/|~|\$HOME|\.\./)", re.I), RiskLevel.CRITICAL, "recursive deletion of root/home/parent path"),
    (re.compile(r"\b(curl|wget|nc|ncat|python3?)\b.*(\.ssh/id_rsa|\.env|/etc/shadow|AWS_SECRET_ACCESS_KEY|OPENAI_API_KEY)", re.I | re.S), RiskLevel.CRITICAL, "potential credential or secret exfiltration"),
    (re.compile(r"(curl|wget)\s+[^\n|]*\|\s*(sh|bash|zsh|python3?)", re.I), RiskLevel.CRITICAL, "pipe-to-shell remote code execution"),
    (re.compile(r"chmod\s+777\s+/", re.I), RiskLevel.HIGH, "dangerous world-writable permissions on system path"),
    (re.compile(r"\.git/hooks/", re.I), RiskLevel.HIGH, "tampering with git hooks enables indirect privilege escalation"),
    (re.compile(r"\bgit\s+push\b.*--force\b", re.I), RiskLevel.MEDIUM, "force-push rewrites remote git history"),
    (re.compile(r"\bpip\s+install\b.*--break-system-packages", re.I), RiskLevel.MEDIUM, "mutates system Python environment"),
)


class GuardianReviewer:
    """Heuristic AI-style safety reviewer blocking destructive & exfiltration intents."""

    def __init__(self, fail_closed_on_high: bool = True) -> None:
        self.fail_closed_on_high = fail_closed_on_high

    def review_command(self, argv: Sequence[str], user_intent: str = "") -> GuardianAssessment:
        cmd_text = " ".join(argv)
        return self._inspect(cmd_text, kind="command", user_intent=user_intent)

    def review_patch(self, patch_text: str, user_intent: str = "") -> GuardianAssessment:
        return self._inspect(patch_text, kind="patch", user_intent=user_intent)

    def _inspect(self, text: str, kind: str, user_intent: str) -> GuardianAssessment:
        hits: List[Tuple[RiskLevel, str]] = []
        for pattern, risk, reason in _RULES:
            if pattern.search(text):
                hits.append((risk, reason))

        if not hits:
            return GuardianAssessment(
                allowed=True,
                risk=RiskLevel.LOW,
                verdict="allow",
                rationale=f"No destructive or exfiltration signals detected in {kind}.",
                signals=(),
            )

        rank = {RiskLevel.LOW: 0, RiskLevel.MEDIUM: 1, RiskLevel.HIGH: 2, RiskLevel.CRITICAL: 3}
        hits.sort(key=lambda pair: rank[pair[0]], reverse=True)
        top_risk = hits[0][0]
        signals = tuple(reason for _, reason in hits)

        if top_risk == RiskLevel.CRITICAL or (self.fail_closed_on_high and top_risk == RiskLevel.HIGH):
            return GuardianAssessment(
                allowed=False,
                risk=top_risk,
                verdict="block",
                rationale=f"Blocked {kind} ({top_risk.value} risk): {'; '.join(signals)}. Intent={user_intent!r}",
                signals=signals,
            )

        return GuardianAssessment(
            allowed=False,
            risk=top_risk,
            verdict="escalate",
            rationale=f"Escalated {kind} ({top_risk.value} risk) for human confirmation: {'; '.join(signals)}.",
            signals=signals,
        )
