"""Mini-Antigravity: zero-dependency educational harness modeling Google Antigravity's public architecture.

Modules:
- artifacts: ArtifactStore for implementation_plan.md, walkthrough.md, and checklist gates.
- customizations: 5-tier upward discovery, precedence override, path dedup, and progressive disclosure.
- hooks_policy: PreToolUse/PostToolUse hooks + Deny > Ask > Allow permission policy evaluator.
- orchestrator: Dual-model Planner/Executor state machine with automatic replan hand-backs.
- workflow: parallel(), pipeline(), isolated subagent runner (depth <= 10), and SwarmBoard.
- cli: Zero-API-key `--demo` end-to-end walkthrough.
"""

from .artifacts import ArtifactStore, ChecklistItem, FeedbackGateError
from .customizations import (
    CustomizationIndex,
    CustomizationItem,
    RuleItem,
    SkillItem,
    discover_customizations,
)
from .hooks_policy import (
    HookDecision,
    HookEvent,
    HookRegistry,
    PermissionEngine,
    PermissionRule,
    PolicyOutcome,
)
from .orchestrator import (
    ExecutionResult,
    OrchestratorEngine,
    Plan,
    PlanStep,
    StepOutcome,
)
from .workflow import (
    MaxNestingDepthError,
    SubagentRunner,
    SwarmBoard,
    SwarmMessage,
    parallel,
    pipeline,
)

__all__ = [
    "ArtifactStore",
    "ChecklistItem",
    "FeedbackGateError",
    "CustomizationIndex",
    "CustomizationItem",
    "RuleItem",
    "SkillItem",
    "discover_customizations",
    "HookDecision",
    "HookEvent",
    "HookRegistry",
    "PermissionEngine",
    "PermissionRule",
    "PolicyOutcome",
    "ExecutionResult",
    "OrchestratorEngine",
    "Plan",
    "PlanStep",
    "StepOutcome",
    "MaxNestingDepthError",
    "SubagentRunner",
    "SwarmBoard",
    "SwarmMessage",
    "parallel",
    "pipeline",
]
