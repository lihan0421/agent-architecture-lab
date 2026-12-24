"""Dual-model Orchestrator state machine (Planner + Executor with automatic re-planning).

Mirrors Antigravity's public Orchestrator contract:
- A stronger Planner model explores, drafts a structured `Plan` with `replan_if` conditions,
  and handles reviews / blockers.
- A faster Executor model executes tool steps through `HookRegistry` and `PermissionEngine`.
- On 2 consecutive failures, a hook/policy block, or a scheduled review interval, control
  hands back to the Planner to revise the plan and resume.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .artifacts import ArtifactStore, ChecklistItem
from .hooks_policy import HookRegistry, PermissionEngine


@dataclass
class PlanStep:
    id: str
    title: str
    action: str
    target: str
    tool_name: str = "run_command"
    args: dict[str, Any] = field(default_factory=dict)


@dataclass
class Plan:
    title: str
    goal: str
    steps: list[PlanStep]
    replan_if: list[str] = field(default_factory=list)
    version: int = 1


@dataclass
class StepOutcome:
    step_id: str
    status: str  # "done" | "failed" | "blocked" | "replanned"
    detail: str
    executor_model: str


@dataclass
class ExecutionResult:
    completed: bool
    outcomes: list[StepOutcome]
    handbacks: list[dict[str, str]]
    plan_versions: int


PlannerFn = Callable[[str, Optional[Plan], str], Plan]
ExecutorFn = Callable[[PlanStep], tuple[bool, str]]


class OrchestratorEngine:
    """Coordinates Planner (e.g., Neon/Carbon) and Executor (e.g., Helium/Hydrogen) in one loop."""

    def __init__(
        self,
        planner_model: str = "gemini-4-neon",
        executor_model: str = "gemini-helium",
        hooks: HookRegistry | None = None,
        permissions: PermissionEngine | None = None,
        artifacts: ArtifactStore | None = None,
        review_interval: int = 3,
        max_consecutive_failures: int = 2,
        max_handbacks: int = 3,
    ) -> None:
        self.planner_model = planner_model
        self.executor_model = executor_model
        self.hooks = hooks or HookRegistry()
        self.permissions = permissions or PermissionEngine()
        self.artifacts = artifacts
        self.review_interval = review_interval
        self.max_consecutive_failures = max_consecutive_failures
        self.max_handbacks = max_handbacks
        self.trace: list[dict[str, str]] = []

    def create_plan(self, goal: str, planner: PlannerFn) -> Plan:
        plan = planner(goal, None, "initial")
        self.trace.append({"role": "planner", "model": self.planner_model, "event": f"created plan v{plan.version}"})
        if self.artifacts is not None:
            items = [ChecklistItem(id=s.id, title=s.title) for s in plan.steps]
            self.artifacts.write_implementation_plan(
                title=plan.title,
                goal=plan.goal,
                steps=items,
                proposed_files=[s.target for s in plan.steps if s.action in ("read_file", "write_file")],
                replan_if=plan.replan_if,
            )
        return plan

    def _apply_replan(
        self,
        goal: str,
        current_plan: Plan,
        planner: PlannerFn,
        completed_ids: set[str],
        reason: str,
        label: str,
    ) -> tuple[Plan, list[PlanStep]]:
        new_plan = planner(goal, current_plan, reason)
        new_plan.version = current_plan.version + 1
        self.trace.append({"role": "planner", "model": self.planner_model, "event": f"replanned v{new_plan.version} after {label}"})
        if self.artifacts is not None:
            self.artifacts.write_implementation_plan(
                title=new_plan.title,
                goal=new_plan.goal,
                steps=[ChecklistItem(s.id, s.title, "done" if s.id in completed_ids else "pending") for s in new_plan.steps],
                replan_if=new_plan.replan_if,
            )
            self.artifacts.approve_plan("Replan auto-approved")
        return new_plan, [s for s in new_plan.steps if s.id not in completed_ids]

    def run(
        self,
        goal: str,
        plan: Plan,
        planner: PlannerFn,
        executor: ExecutorFn,
    ) -> ExecutionResult:
        if self.artifacts is not None:
            self.artifacts.ensure_plan_approved()

        outcomes: list[StepOutcome] = []
        handbacks: list[dict[str, str]] = []
        consecutive_failures = 0
        steps_since_review = 0
        current_plan = plan
        queue = list(current_plan.steps)
        completed_ids: set[str] = set()

        while queue:
            step = queue.pop(0)
            if self.artifacts is not None:
                self.artifacts.update_step(step.id, "in_progress")

            # 1) Permission gate (Deny > Ask > Allow)
            pol = self.permissions.evaluate(step.action, step.target)
            if pol.decision != "allow":
                reason = f"Policy {pol.decision}: {pol.reason}"
                self.trace.append({"role": "policy", "model": self.executor_model, "event": f"{step.id} blocked ({pol.decision})"})
                outcomes.append(StepOutcome(step.id, "blocked", reason, self.executor_model))
                if self.artifacts is not None:
                    self.artifacts.update_step(step.id, "blocked", reason)
                if len(handbacks) < self.max_handbacks:
                    handbacks.append({"step_id": step.id, "reason": reason})
                    current_plan, queue = self._apply_replan(goal, current_plan, planner, completed_ids, reason, "policy block")
                    consecutive_failures = 0
                    continue
                return ExecutionResult(False, outcomes, handbacks, current_plan.version)

            # 2) PreToolUse hook gate
            pre = self.hooks.run_pre_tool(step.tool_name, {"target": step.target, **step.args})
            if not pre.allowed:
                reason = f"Hook {pre.hook_name} blocked: {pre.reason}"
                self.trace.append({"role": "hook", "model": self.executor_model, "event": f"{step.id} blocked by {pre.hook_name}"})
                outcomes.append(StepOutcome(step.id, "blocked", reason, self.executor_model))
                if self.artifacts is not None:
                    self.artifacts.update_step(step.id, "blocked", reason)
                if len(handbacks) < self.max_handbacks:
                    handbacks.append({"step_id": step.id, "reason": reason})
                    current_plan, queue = self._apply_replan(goal, current_plan, planner, completed_ids, reason, "hook block")
                    consecutive_failures = 0
                    continue
                return ExecutionResult(False, outcomes, handbacks, current_plan.version)

            # 3) Fast Executor runs the step
            ok, detail = executor(step)
            self.hooks.run_post_tool(step.tool_name, {"target": step.target, **step.args}, detail)
            self.trace.append({"role": "executor", "model": self.executor_model, "event": f"{step.id} -> {'ok' if ok else 'fail'}"})

            if ok:
                consecutive_failures = 0
                steps_since_review += 1
                completed_ids.add(step.id)
                outcomes.append(StepOutcome(step.id, "done", detail, self.executor_model))
                if self.artifacts is not None:
                    self.artifacts.update_step(step.id, "done", detail)
                # Periodic progress review hand-back to Planner
                if queue and self.review_interval > 0 and steps_since_review >= self.review_interval:
                    steps_since_review = 0
                    handbacks.append({"step_id": step.id, "reason": "review_interval"})
                    self.trace.append({"role": "planner", "model": self.planner_model, "event": f"progress review after {step.id}"})
            else:
                consecutive_failures += 1
                outcomes.append(StepOutcome(step.id, "failed", detail, self.executor_model))
                if self.artifacts is not None:
                    self.artifacts.update_step(step.id, "blocked", detail)
                if consecutive_failures >= self.max_consecutive_failures:
                    reason = f"{consecutive_failures} consecutive failures (last: {detail})"
                    if len(handbacks) < self.max_handbacks:
                        handbacks.append({"step_id": step.id, "reason": reason})
                        current_plan, queue = self._apply_replan(goal, current_plan, planner, completed_ids, reason, "failure threshold")
                        consecutive_failures = 0
                        continue
                    return ExecutionResult(False, outcomes, handbacks, current_plan.version)

        return ExecutionResult(True, outcomes, handbacks, current_plan.version)
