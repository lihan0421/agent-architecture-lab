"""Lifecycle hooks (`PreToolUse` / `PostToolUse`) and `Deny > Ask > Allow` permission engine.

Models Antigravity's public security contracts:
- Hooks match tool names by regex and can block (`PreToolUse`) or audit (`PostToolUse`).
- Permission rules use `action(target)` syntax across `deny`, `ask`, and `allow`.
- Evaluation strictly obeys `Deny > Ask > Allow`.
- Implicit rules: allowing `write_file` implies `read_file`; denying `read_file` denies `write_file`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

HookEvent = Literal["SessionStart", "PreToolUse", "PostToolUse", "PreInvocation", "PostInvocation", "Stop"]
PolicyDecision = Literal["deny", "ask", "allow"]


@dataclass
class HookDecision:
    allowed: bool = True
    reason: str = ""
    hook_name: str = ""


@dataclass
class RegisteredHook:
    name: str
    event: HookEvent
    matcher: str
    callback: Callable[[str, dict[str, Any], Any], HookDecision | None]
    enabled: bool = True

    def matches(self, tool_name: str) -> bool:
        if self.event not in ("PreToolUse", "PostToolUse"):
            return True
        if self.matcher in ("", "*"):
            return True
        return re.fullmatch(self.matcher, tool_name) is not None


class HookRegistry:
    """Runs lifecycle hooks in registration order and records an audit log."""

    def __init__(self) -> None:
        self._hooks: list[RegisteredHook] = []
        self.audit_log: list[dict[str, Any]] = []

    def register(
        self,
        name: str,
        event: HookEvent,
        callback: Callable[[str, dict[str, Any], Any], HookDecision | None],
        matcher: str = "*",
        enabled: bool = True,
    ) -> None:
        self._hooks.append(RegisteredHook(name=name, event=event, matcher=matcher, callback=callback, enabled=enabled))

    def run_pre_tool(self, tool_name: str, args: dict[str, Any]) -> HookDecision:
        for hook in self._hooks:
            if not hook.enabled or hook.event != "PreToolUse" or not hook.matches(tool_name):
                continue
            res = hook.callback(tool_name, args, None)
            if res is not None and not res.allowed:
                self.audit_log.append(
                    {"event": "PreToolUse", "hook": hook.name, "tool": tool_name, "allowed": False, "reason": res.reason}
                )
                return HookDecision(allowed=False, reason=res.reason, hook_name=hook.name)
            self.audit_log.append({"event": "PreToolUse", "hook": hook.name, "tool": tool_name, "allowed": True})
        return HookDecision(allowed=True)

    def run_post_tool(self, tool_name: str, args: dict[str, Any], result: Any) -> None:
        for hook in self._hooks:
            if not hook.enabled or hook.event != "PostToolUse" or not hook.matches(tool_name):
                continue
            hook.callback(tool_name, args, result)
            self.audit_log.append({"event": "PostToolUse", "hook": hook.name, "tool": tool_name, "result_preview": str(result)[:80]})


@dataclass(frozen=True)
class PermissionRule:
    """Parsed `action(target)` rule."""

    action: str
    target: str
    decision: PolicyDecision
    reason: str = ""

    @classmethod
    def parse(cls, expr: str, decision: PolicyDecision, reason: str = "") -> "PermissionRule":
        m = re.fullmatch(r"([a-z_]+)\((.*)\)", expr.strip())
        if not m:
            raise ValueError(f"Invalid permission expression: {expr!r}")
        return cls(action=m.group(1), target=m.group(2).strip(), decision=decision, reason=reason)

    def matches(self, action: str, target: str) -> bool:
        if self.action != action:
            return False
        if self.target == "*":
            return True
        if action in ("read_file", "write_file"):
            base = self.target.rstrip("/")
            cand = target.rstrip("/")
            return cand == base or cand.startswith(base + "/")
        if action == "command":
            if self.target.startswith("regex:"):
                pattern = self.target[len("regex:") :].strip()
                return re.fullmatch(pattern, target.strip()) is not None
            return target.strip() == self.target or target.strip().startswith(self.target + " ")
        if action in ("read_url", "execute_url", "download_url"):
            t = target.lower()
            r = self.target.lower()
            return t == r or t.endswith("." + r)
        if action == "mcp":
            if self.target.endswith("/*"):
                return target.startswith(self.target[:-1])
            return target == self.target
        return target == self.target


@dataclass
class PolicyOutcome:
    decision: PolicyDecision
    matched_rule: PermissionRule | None = None
    reason: str = ""


class PermissionEngine:
    """Evaluates `action(target)` with strict precedence: Deny > Ask > Allow."""

    def __init__(self, rules: list[PermissionRule] | None = None, default_decision: PolicyDecision = "ask") -> None:
        self.rules: list[PermissionRule] = list(rules or [])
        self.default_decision: PolicyDecision = default_decision

    def add_rule(self, expr: str, decision: PolicyDecision, reason: str = "") -> None:
        self.rules.append(PermissionRule.parse(expr, decision, reason=reason))

    def evaluate(self, action: str, target: str) -> PolicyOutcome:
        matches: list[PermissionRule] = [r for r in self.rules if r.matches(action, target)]

        # Implicit rule 1: denying read_file also denies write_file on the same path.
        if action == "write_file":
            for r in self.rules:
                if r.decision == "deny" and r.matches("read_file", target):
                    return PolicyOutcome(
                        decision="deny",
                        matched_rule=r,
                        reason=r.reason or f"Implicit deny: read_file denied for {target}",
                    )

        # Implicit rule 2: allowing write_file implies allowing read_file on the same path.
        if action == "read_file":
            for r in self.rules:
                if r.decision == "allow" and r.matches("write_file", target):
                    matches.append(r)

        if not matches:
            return PolicyOutcome(decision=self.default_decision, reason=f"Default fallback: {self.default_decision}")

        # Strict precedence: Deny > Ask > Allow
        for level in ("deny", "ask", "allow"):
            for r in matches:
                if r.decision == level:
                    return PolicyOutcome(decision=level, matched_rule=r, reason=r.reason or f"Matched {level}: {r.action}({r.target})")
        return PolicyOutcome(decision=self.default_decision)
