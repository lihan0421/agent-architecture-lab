"""MiniCodexEngine: async SQ/EQ consumer tying together Responses, Policy, Guardian, V4A & Rollout."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import subprocess
import threading
from typing import Any, Callable, Dict, List, Optional, Protocol, Sequence
import urllib.error
import urllib.request

from .apply_patch import PatchError, apply_patch_atomic, parse_patch
from .exec_policy import Decision, ExecPolicy
from .guardian import GuardianReviewer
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
from .rollout import RolloutStore


@dataclass
class ToolRequest:
    name: str  # "apply_patch" | "exec_command"
    arguments: Dict[str, Any]


@dataclass
class ModelTurnResponse:
    text: str = ""
    tool_calls: List[ToolRequest] = field(default_factory=list)


class ResponsesModel(Protocol):
    def next_turn(self, messages: List[Dict[str, Any]]) -> ModelTurnResponse:
        ...


class MockResponsesModel:
    """Deterministic zero-API-key model driver for demos and contract tests."""

    def __init__(self, script: Optional[Sequence[ModelTurnResponse]] = None) -> None:
        self._script = list(script) if script is not None else []
        self._index = 0

    def next_turn(self, messages: List[Dict[str, Any]]) -> ModelTurnResponse:
        if self._index < len(self._script):
            resp = self._script[self._index]
            self._index += 1
            return resp
        return ModelTurnResponse(text="Mock model finished: all scripted steps completed.")


class OpenAICompatResponsesModel:
    """Minimal pure-stdlib OpenAI-compatible Responses / Chat Completions client."""

    def __init__(self, base_url: str, api_key: str, model: str = "gpt-4.1-mini", timeout: int = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def next_turn(self, messages: List[Dict[str, Any]]) -> ModelTurnResponse:
        payload = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": 0.2,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            return ModelTurnResponse(text=f"[API error] {exc}")

        choice = (data.get("choices") or [{}])[0]
        content = ((choice.get("message") or {}).get("content")) or ""
        return ModelTurnResponse(text=content)


class MiniCodexEngine:
    """Background worker consuming SQ submissions and emitting EQ events + Rollout."""

    def __init__(
        self,
        workspace_root: Path,
        model: ResponsesModel,
        rollout_path: Optional[Path] = None,
        sandbox_mode: SandboxMode = SandboxMode.WORKSPACE_WRITE,
        approval_policy: ApprovalPolicy = ApprovalPolicy.ON_REQUEST,
        exec_policy: Optional[ExecPolicy] = None,
        guardian: Optional[GuardianReviewer] = None,
        approver: Optional[Callable[[str, str], bool]] = None,
        max_steps_per_turn: int = 6,
    ) -> None:
        self.workspace_root = workspace_root.resolve()
        self.model = model
        self.sandbox_mode = sandbox_mode
        self.approval_policy = approval_policy
        self.exec_policy = exec_policy or ExecPolicy()
        self.guardian = guardian or GuardianReviewer()
        self.approver = approver
        self.max_steps_per_turn = max_steps_per_turn

        self.sq = SubmissionQueue()
        self.eq = EventQueue()
        default_rollout = self.workspace_root / ".mini_codex" / "rollout.jsonl"
        self.rollout = RolloutStore(rollout_path or default_rollout)

        self._history: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are Mini-Codex. Prefer atomic V4A apply_patch edits and safe "
                    "workspace-scoped commands. Never exfiltrate secrets."
                ),
            }
        ]
        self._cancel_event = threading.Event()
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._worker and self._worker.is_alive():
            return
        self._stop_event.clear()
        self._worker = threading.Thread(target=self._loop, name="mini-codex-core", daemon=True)
        self._worker.start()

    def stop(self, timeout: float = 3.0) -> None:
        sub = Submission(op=OpKind.SHUTDOWN)
        self.sq.submit(sub)
        if self._worker:
            self._worker.join(timeout=timeout)

    def submit_prompt(self, prompt: str) -> str:
        return self.sq.submit(Submission(op=OpKind.USER_TURN, payload={"prompt": prompt}))

    def interrupt(self) -> str:
        self._cancel_event.set()
        return self.sq.submit(Submission(op=OpKind.INTERRUPT))

    def _emit(self, submission_id: str, kind: EventKind, data: Optional[Dict[str, Any]] = None) -> None:
        payload = data or {}
        evt = Event(submission_id=submission_id, kind=kind, data=payload)
        self.eq.emit(evt)
        self.rollout.append(kind=kind.value, submission_id=submission_id, payload=payload)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            sub = self.sq.get(timeout=0.05)
            if sub is None:
                continue
            self.rollout.append(kind=f"submission:{sub.op.value}", submission_id=sub.id, payload=sub.payload)

            if sub.op == OpKind.SHUTDOWN:
                self._stop_event.set()
                self._emit(sub.id, EventKind.SHUTDOWN_COMPLETE, {"reason": "requested"})
                return
            if sub.op == OpKind.INTERRUPT:
                self._cancel_event.set()
                self._emit(sub.id, EventKind.TURN_INTERRUPTED, {"reason": "user interrupt"})
                continue
            if sub.op == OpKind.USER_TURN:
                self._cancel_event.clear()
                prompt = str(sub.payload.get("prompt", ""))
                self._run_turn(sub.id, prompt)

    def _run_turn(self, sub_id: str, prompt: str) -> None:
        self._emit(sub_id, EventKind.TURN_STARTED, {"prompt": prompt, "sandbox": self.sandbox_mode.value})
        self._history.append({"role": "user", "content": prompt})

        for _ in range(self.max_steps_per_turn):
            if self._cancel_event.is_set():
                self._emit(sub_id, EventKind.TURN_INTERRUPTED, {"reason": "cancelled before model step"})
                return

            resp = self.model.next_turn(list(self._history))
            if resp.text:
                self._emit(sub_id, EventKind.ASSISTANT_DELTA, {"delta": resp.text})
                self._emit(sub_id, EventKind.ASSISTANT_MESSAGE, {"text": resp.text})
                self._history.append({"role": "assistant", "content": resp.text})

            if not resp.tool_calls:
                self._emit(sub_id, EventKind.TURN_COMPLETED, {"status": "ok"})
                return

            for call in resp.tool_calls:
                if self._cancel_event.is_set():
                    self._emit(sub_id, EventKind.TURN_INTERRUPTED, {"reason": "cancelled before tool execution"})
                    return
                self._emit(sub_id, EventKind.TOOL_CALL, {"name": call.name, "arguments": call.arguments})
                observation = self._execute_tool(sub_id, call, user_intent=prompt)
                self._history.append({"role": "tool", "name": call.name, "content": observation})

        self._emit(sub_id, EventKind.WARNING, {"message": "max_steps_per_turn reached"})
        self._emit(sub_id, EventKind.TURN_COMPLETED, {"status": "max_steps"})

    def _execute_tool(self, sub_id: str, call: ToolRequest, user_intent: str) -> str:
        if call.name == "apply_patch":
            return self._handle_apply_patch(sub_id, str(call.arguments.get("patch", "")), user_intent)
        if call.name == "exec_command":
            argv = [str(x) for x in call.arguments.get("argv", [])]
            return self._handle_exec_command(sub_id, argv, user_intent)
        err = f"Unknown tool: {call.name}"
        self._emit(sub_id, EventKind.ERROR, {"message": err})
        return err

    def _handle_apply_patch(self, sub_id: str, patch_text: str, user_intent: str) -> str:
        guard = self.guardian.review_patch(patch_text, user_intent=user_intent)
        if not guard.allowed and guard.verdict == "block":
            self._emit(sub_id, EventKind.GUARDIAN_BLOCKED, {"tool": "apply_patch", "risk": guard.risk.value, "rationale": guard.rationale})
            return f"GUARDIAN_BLOCKED: {guard.rationale}"

        try:
            hunks = parse_patch(patch_text)
        except PatchError as exc:
            self._emit(sub_id, EventKind.ERROR, {"tool": "apply_patch", "message": str(exc)})
            return f"PATCH_ERROR: {exc}"

        for hunk in hunks:
            paths = [hunk.path] + ([hunk.move_to] if hunk.move_to else [])
            for p in paths:
                pol = self.exec_policy.evaluate_write_path(self.workspace_root, p, self.sandbox_mode)
                if pol.decision != Decision.ALLOW:
                    self._emit(sub_id, EventKind.POLICY_BLOCKED, {"tool": "apply_patch", "path": p, "reason": pol.reason})
                    return f"POLICY_BLOCKED: {pol.reason}"

        try:
            result = apply_patch_atomic(self.workspace_root, patch_text)
        except PatchError as exc:
            self._emit(sub_id, EventKind.ERROR, {"tool": "apply_patch", "message": str(exc)})
            return f"PATCH_ERROR: {exc}"

        self._emit(
            sub_id,
            EventKind.PATCH_APPLIED,
            {
                "added": list(result.added),
                "updated": list(result.updated),
                "deleted": list(result.deleted),
                "moved": [list(pair) for pair in result.moved],
                "unified_diff": result.unified_diff,
            },
        )
        return f"PATCH_OK: changed={list(result.changed_files)}"

    def _handle_exec_command(self, sub_id: str, argv: List[str], user_intent: str) -> str:
        guard = self.guardian.review_command(argv, user_intent=user_intent)
        if not guard.allowed and guard.verdict == "block":
            self._emit(sub_id, EventKind.GUARDIAN_BLOCKED, {"tool": "exec_command", "argv": argv, "risk": guard.risk.value, "rationale": guard.rationale})
            return f"GUARDIAN_BLOCKED: {guard.rationale}"

        pol = self.exec_policy.evaluate_command(argv, self.sandbox_mode, self.approval_policy)
        if pol.decision == Decision.FORBIDDEN:
            self._emit(sub_id, EventKind.POLICY_BLOCKED, {"tool": "exec_command", "argv": argv, "reason": pol.reason})
            return f"POLICY_BLOCKED: {pol.reason}"

        if pol.decision == Decision.PROMPT or guard.verdict == "escalate":
            reason = guard.rationale if guard.verdict == "escalate" else pol.reason
            self._emit(sub_id, EventKind.APPROVAL_REQUIRED, {"argv": argv, "reason": reason})
            approved = bool(self.approver(f"exec {' '.join(argv)}", reason)) if self.approver else False
            if not approved:
                self._emit(sub_id, EventKind.POLICY_BLOCKED, {"tool": "exec_command", "argv": argv, "reason": "user denied approval"})
                return f"APPROVAL_DENIED: {reason}"

        try:
            completed = subprocess.run(
                argv,
                cwd=str(self.workspace_root),
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            self._emit(sub_id, EventKind.ERROR, {"tool": "exec_command", "argv": argv, "message": str(exc)})
            return f"EXEC_ERROR: {exc}"

        stdout_snip = completed.stdout[:2000]
        stderr_snip = completed.stderr[:1000]
        self._emit(
            sub_id,
            EventKind.EXEC_RESULT,
            {
                "argv": argv,
                "returncode": completed.returncode,
                "stdout": stdout_snip,
                "stderr": stderr_snip,
            },
        )
        return f"EXIT={completed.returncode}\nSTDOUT:\n{stdout_snip}\nSTDERR:\n{stderr_snip}"
