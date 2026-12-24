"""Mini-Codex: zero-dependency Python educational replica of OpenAI Codex CLI (codex-rs).

Demonstrates five core invariants from openai/codex @ 968b740:
1. Bounded SQ/EQ asynchronous queue decoupling (protocol.py)
2. V4A apply-patch parser, 4-tier fuzzy matching, boundary check & atomic rollback (apply_patch.py)
3. Declarative ExecPolicy + SandboxMode enforcement including .git/hooks protection (exec_policy.py)
4. Independent pre-execution Guardian safety reviewer (guardian.py)
5. Append-only JSONL Rollout persistence & full replay (rollout.py)
"""

from __future__ import annotations

from .apply_patch import Hunk, PatchError, apply_patch_atomic, parse_patch
from .engine import MiniCodexEngine, MockResponsesModel, OpenAICompatResponsesModel
from .exec_policy import Decision, ExecPolicy, PolicyEvaluation, PrefixRule
from .guardian import GuardianAssessment, GuardianReviewer, RiskLevel
from .protocol import (
    ApprovalPolicy,
    Event,
    EventKind,
    EventQueue,
    OpKind,
    SandboxMode,
    Submission,
    SubmissionQueue,
)
from .rollout import RolloutRecord, RolloutStore

__all__ = [
    "ApprovalPolicy",
    "Decision",
    "Event",
    "EventKind",
    "EventQueue",
    "ExecPolicy",
    "GuardianAssessment",
    "GuardianReviewer",
    "Hunk",
    "MiniCodexEngine",
    "MockResponsesModel",
    "OpKind",
    "OpenAICompatResponsesModel",
    "PatchError",
    "PolicyEvaluation",
    "PrefixRule",
    "RiskLevel",
    "RolloutRecord",
    "RolloutStore",
    "SandboxMode",
    "Submission",
    "SubmissionQueue",
    "apply_patch_atomic",
    "parse_patch",
]
