"""Typed protocol contracts & bounded thread-safe SQ/EQ queues.

Mirrors codex-rs/protocol/src/protocol.rs, config_types.rs, and
codex-rs/core/src/session/mod.rs (SUBMISSION_CHANNEL_CAPACITY = 512).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import queue
import time
from typing import Any, Dict, Optional
import uuid

SUBMISSION_CHANNEL_CAPACITY = 512
EVENT_CHANNEL_CAPACITY = 2048


class SandboxMode(str, Enum):
    """Mirrors codex_protocol::config_types::SandboxMode."""

    READ_ONLY = "read-only"
    WORKSPACE_WRITE = "workspace-write"
    DANGER_FULL_ACCESS = "danger-full-access"


class ApprovalPolicy(str, Enum):
    """Mirrors codex_protocol::protocol::AskForApproval."""

    UNTRUSTED = "untrusted"
    ON_REQUEST = "on-request"
    NEVER = "never"


class OpKind(str, Enum):
    """Core operations pushed onto the Submission Queue (SQ)."""

    USER_TURN = "user_turn"
    APPROVAL_DECISION = "approval_decision"
    INTERRUPT = "interrupt"
    SHUTDOWN = "shutdown"


class EventKind(str, Enum):
    """Typed events emitted onto the Event Queue (EQ)."""

    TURN_STARTED = "turn_started"
    ASSISTANT_DELTA = "assistant_delta"
    ASSISTANT_MESSAGE = "assistant_message"
    TOOL_CALL = "tool_call"
    APPROVAL_REQUIRED = "approval_required"
    POLICY_BLOCKED = "policy_blocked"
    GUARDIAN_BLOCKED = "guardian_blocked"
    PATCH_APPLIED = "patch_applied"
    EXEC_RESULT = "exec_result"
    WARNING = "warning"
    ERROR = "error"
    TURN_INTERRUPTED = "turn_interrupted"
    TURN_COMPLETED = "turn_completed"
    SHUTDOWN_COMPLETE = "shutdown_complete"


@dataclass(frozen=True)
class Submission:
    """Single item placed on SQ, always carrying a correlation id."""

    op: OpKind
    payload: Dict[str, Any] = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "op": self.op.value,
            "payload": self.payload,
            "timestamp": self.timestamp,
        }


@dataclass(frozen=True)
class Event:
    """Single item emitted on EQ, correlated back to a Submission id."""

    submission_id: str
    kind: EventKind
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "submission_id": self.submission_id,
            "kind": self.kind.value,
            "data": self.data,
            "timestamp": self.timestamp,
        }


class SubmissionQueue:
    """Bounded thread-safe Submission Queue with explicit backpressure."""

    def __init__(self, maxsize: int = SUBMISSION_CHANNEL_CAPACITY) -> None:
        if maxsize <= 0:
            raise ValueError("SubmissionQueue maxsize must be positive")
        self._q: "queue.Queue[Submission]" = queue.Queue(maxsize=maxsize)

    def submit(self, item: Submission, timeout: Optional[float] = 2.0) -> str:
        self._q.put(item, block=True, timeout=timeout)
        return item.id

    def get(self, timeout: Optional[float] = 0.05) -> Optional[Submission]:
        try:
            return self._q.get(block=True, timeout=timeout)
        except queue.Empty:
            return None

    def qsize(self) -> int:
        return self._q.qsize()


class EventQueue:
    """Bounded thread-safe Event Queue for decoupled UI / client consumption."""

    def __init__(self, maxsize: int = EVENT_CHANNEL_CAPACITY) -> None:
        if maxsize <= 0:
            raise ValueError("EventQueue maxsize must be positive")
        self._q: "queue.Queue[Event]" = queue.Queue(maxsize=maxsize)

    def emit(self, event: Event, timeout: Optional[float] = 2.0) -> None:
        self._q.put(event, block=True, timeout=timeout)

    def get(self, timeout: Optional[float] = 0.2) -> Optional[Event]:
        try:
            return self._q.get(block=True, timeout=timeout)
        except queue.Empty:
            return None

    def drain(self, limit: int = 1024) -> list[Event]:
        out: list[Event] = []
        while len(out) < limit:
            try:
                out.append(self._q.get_nowait())
            except queue.Empty:
                break
        return out
