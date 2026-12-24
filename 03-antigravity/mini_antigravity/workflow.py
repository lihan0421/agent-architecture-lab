"""Lightweight workflow orchestration: parallel(), pipeline(), SubagentRunner, and SwarmBoard.

Models Antigravity's multi-agent primitives:
- Dynamic Workflows: `parallel(items, fn)` fan-out & `pipeline(items, fn)` sequential chaining.
- Custom Subagents: isolated clean context per child + enforced max nesting depth of 10.
- Swarm (`/swarm`): named workers coordinating on one shared message board via `@name` / `@all`.
"""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal, Sequence, TypeVar

T = TypeVar("T")
R = TypeVar("R")

MAX_SUBAGENT_NESTING_DEPTH = 10
MemberState = Literal["active", "waiting", "killed"]


class MaxNestingDepthError(RuntimeError):
    """Raised when subagent nesting exceeds Antigravity's documented depth limit (10)."""


def parallel(items: Sequence[T], fn: Callable[[T], R], *, max_workers: int | None = None) -> list[R]:
    """Run `fn(item)` concurrently and return results strictly in original item order."""
    if not items:
        return []
    workers = max_workers or min(len(items), 8)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fn, item) for item in items]
        return [f.result() for f in futures]


def pipeline(items: Iterable[T], fn: Callable[[T], R]) -> list[R]:
    """Run `fn(item)` sequentially in order and collect structured outputs."""
    return [fn(item) for item in items]


@dataclass
class SubagentResult:
    agent_id: str
    role: str
    depth: int
    workspace_mode: str
    output: Any
    isolated_context: bool = True


class SubagentRunner:
    """Spawns isolated child subagents with strict nesting depth enforcement (<= 10)."""

    def __init__(self, max_depth: int = MAX_SUBAGENT_NESTING_DEPTH) -> None:
        self.max_depth = max_depth
        self.history: list[SubagentResult] = []
        self._counter = 0

    def spawn(
        self,
        role: str,
        prompt: str,
        worker: Callable[[str, list[dict[str, str]]], Any],
        *,
        depth: int = 1,
        workspace_mode: Literal["inherit", "branch", "share"] = "inherit",
    ) -> SubagentResult:
        if depth > self.max_depth:
            raise MaxNestingDepthError(
                f"Subagent nesting depth {depth} exceeds maximum allowed limit ({self.max_depth})."
            )
        self._counter += 1
        agent_id = f"subagent-{self._counter}"
        # Context isolation: child always receives a fresh empty history list.
        clean_context: list[dict[str, str]] = []
        out = worker(prompt, clean_context)
        res = SubagentResult(
            agent_id=agent_id,
            role=role,
            depth=depth,
            workspace_mode=workspace_mode,
            output=out,
            isolated_context=True,
        )
        self.history.append(res)
        return res


@dataclass
class SwarmMessage:
    seq: int
    sender: str
    recipients: list[str]
    body: str


@dataclass
class SwarmMember:
    name: str
    role: str
    state: MemberState = "waiting"
    inbox: list[SwarmMessage] = field(default_factory=list)


class SwarmBoard:
    """Shared message board for `/swarm` coordination with `@name` / `@all` auto-wake."""

    def __init__(self, title: str) -> None:
        self.title = title
        self.members: dict[str, SwarmMember] = {}
        self.posts: list[SwarmMessage] = []

    def add_member(self, name: str, role: str, state: MemberState = "waiting") -> SwarmMember:
        member = SwarmMember(name=name, role=role, state=state)
        self.members[name] = member
        return member

    def kill_member(self, name: str) -> None:
        if name in self.members:
            self.members[name].state = "killed"

    def post(self, sender: str, body: str) -> SwarmMessage:
        mentions = re.findall(r"@([a-zA-Z0-9_-]+)", body)
        recipients: list[str] = []
        if "all" in mentions:
            recipients = [n for n in self.members if n != sender]
        else:
            for m in mentions:
                if m in self.members and m not in recipients:
                    recipients.append(m)

        msg = SwarmMessage(seq=len(self.posts) + 1, sender=sender, recipients=recipients, body=body)
        self.posts.append(msg)

        for r in recipients:
            member = self.members[r]
            if member.state == "killed":
                continue
            member.inbox.append(msg)
            # Waiting members automatically wake up when mentioned on the board.
            if member.state == "waiting":
                member.state = "active"
        return msg

    def mark_waiting(self, name: str) -> None:
        if name in self.members and self.members[name].state != "killed":
            self.members[name].state = "waiting"

    def unread_for(self, name: str) -> list[SwarmMessage]:
        return list(self.members[name].inbox) if name in self.members else []
