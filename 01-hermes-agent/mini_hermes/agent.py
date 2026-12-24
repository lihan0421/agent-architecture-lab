"""MiniHermesAgent: Phased Turn Loop distilled from Hermes Agent v1.0.6.

Phases mirror ``agent/conversation_loop.py`` + ``agent/turn_*.py``:
1. ``preflight``        -> lock byte-stable System Prompt SHA-256 + ensure SQLite session
2. ``iteration_prep``   -> drain /steer queue legally after tool results, check repetition
3. ``request_assembly`` -> verify prompt cache digest unchanged; strip tools on grace call
4. ``api_call``         -> call ChatTransport (unified LLMResponse)
5. ``tool_dispatch``    -> inline table (memory/search/delegate) vs ToolRegistry
6. ``compaction``       -> two-stage ContextCompressor (zero-LLM prune -> aux summary)
7. ``finalize``         -> persist & return TurnResult with cache/usage telemetry
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from mini_hermes.context import CompressionReport, ContextCompressor, SystemPromptBuilder
from mini_hermes.memory_skills import MemoryStore, SkillRegistry
from mini_hermes.providers import AuxiliaryRouter, ChatTransport, ProviderProfile, UsageStats
from mini_hermes.storage import SessionStore
from mini_hermes.tools import INLINE_TOOL_NAMES, ToolContext, ToolRegistry, build_default_registry


@dataclass
class AgentConfig:
    mode: str = "code"  # "code" | "general" | "full" | "leaf_code" | "leaf_general"
    max_iterations: int = 12
    token_budget: int = 3_000
    repetition_limit: int = 3
    command_timeout: int = 30


@dataclass
class TurnResult:
    session_id: str
    final_response: str
    iterations: int
    grace_call_used: bool
    system_prompt_sha256: str
    cache_prefix_intact: bool
    messages: list[dict[str, Any]]
    tool_events: list[dict[str, Any]] = field(default_factory=list)
    compression_reports: list[CompressionReport] = field(default_factory=list)
    total_prompt_tokens: int = 0
    total_cached_tokens: int = 0
    total_completion_tokens: int = 0


def validate_role_alternation(messages: list[dict[str, Any]]) -> None:
    """Assert strict message-flow invariants (no duplicate user->user or orphan tool rows)."""
    for idx in range(1, len(messages)):
        prev_role = messages[idx - 1].get("role")
        cur_role = messages[idx].get("role")
        if prev_role == "user" and cur_role == "user":
            raise AssertionError(f"Illegal consecutive user messages at index {idx - 1}->{idx}")
        if cur_role == "tool" and prev_role not in ("assistant", "tool"):
            raise AssertionError(f"Orphan tool message at index {idx} following role={prev_role!r}")


class MiniHermesAgent:
    """Teaching-grade autonomous agent reproducing Hermes Agent's load-bearing invariants."""

    def __init__(
        self,
        *,
        workspace: Path | str,
        home_dir: Path | str,
        transport: ChatTransport,
        profile: ProviderProfile,
        config: Optional[AgentConfig] = None,
        registry: Optional[ToolRegistry] = None,
        session_store: Optional[SessionStore] = None,
        memory_store: Optional[MemoryStore] = None,
        skill_registry: Optional[SkillRegistry] = None,
        session_id: Optional[str] = None,
        parent_session_id: Optional[str] = None,
    ):
        self.workspace = Path(workspace).resolve()
        self.home_dir = Path(home_dir).resolve()
        self.home_dir.mkdir(parents=True, exist_ok=True)
        self.transport = transport
        self.profile = profile
        self.config = config or AgentConfig()
        self.registry = registry or build_default_registry()
        self.memory_store = memory_store or MemoryStore(self.home_dir)
        self.skill_registry = skill_registry or SkillRegistry(self.home_dir)
        self.store = session_store or SessionStore(self.home_dir / "state.db")
        self._owns_store = session_store is None
        self.aux_router = AuxiliaryRouter(transport, profile)
        self.prompt_builder = SystemPromptBuilder(self.memory_store, self.skill_registry)
        self.compressor = ContextCompressor(token_budget=self.config.token_budget)
        self._steer_queue: deque[str] = deque()
        self._recent_tool_sigs: deque[str] = deque(maxlen=self.config.repetition_limit)
        self.parent_session_id = parent_session_id

        built = self.prompt_builder.build(self.config.mode, self.workspace.name)
        self.system_prompt = built.text
        self.system_prompt_sha256 = built.sha256
        self.session_id = self.store.ensure_session(
            mode=self.config.mode,
            model=self.profile.default_model,
            system_prompt=self.system_prompt,
            session_id=session_id,
            parent_session_id=parent_session_id,
        )
        self.messages: list[dict[str, Any]] = [{"role": "system", "content": self.system_prompt}]
        self._store_append(self.messages[0])
        self._tool_ctx = ToolContext(
            workspace=self.workspace,
            skill_registry=self.skill_registry,
            command_timeout=self.config.command_timeout,
        )
        self._inline_executors = {
            "memory_manage": self._exec_memory_manage,
            "session_search": self._exec_session_search,
            "delegate_task": self._exec_delegate_task,
        }

    def close(self) -> None:
        if self._owns_store:
            self.store.close()

    def queue_steer(self, message: str) -> None:
        """Queue a mid-turn correction injected legally as a user row after tool results."""
        clean = message.strip()
        if clean:
            self._steer_queue.append(clean)

    def _store_append(self, msg: dict[str, Any], *, is_summary: bool = False) -> None:
        self.store.append_message(self.session_id, msg, is_summary=is_summary)

    def _verify_cache_prefix(self) -> bool:
        if not self.messages or self.messages[0].get("role") != "system":
            return False
        cur = hashlib.sha256(str(self.messages[0].get("content", "")).encode("utf-8")).hexdigest()
        return cur == self.system_prompt_sha256

    def _exec_memory_manage(self, args: dict[str, Any]) -> str:
        action = str(args.get("action", "read")).lower()
        target = str(args.get("target", "memory")).lower()
        if action == "read":
            return json.dumps({"target": target, "content": self.memory_store.read(target)}, ensure_ascii=False)
        if action == "append":
            return json.dumps(self.memory_store.append(target, str(args.get("entry", ""))), ensure_ascii=False)
        return json.dumps({"error": f"Unsupported memory action: {action!r}"}, ensure_ascii=False)

    def _exec_session_search(self, args: dict[str, Any]) -> str:
        query = str(args.get("query", ""))
        limit = min(int(args.get("limit") or 5), 20)
        return json.dumps({"query": query, "results": self.store.fts_search(query, limit=limit)}, ensure_ascii=False)

    def _exec_delegate_task(self, args: dict[str, Any]) -> str:
        goal = str(args.get("goal", "")).strip()
        extra_ctx = str(args.get("context", "")).strip()
        if not goal:
            return json.dumps({"error": "delegate_task requires a non-empty goal."}, ensure_ascii=False)
        leaf_mode = "leaf_code" if self.config.mode == "code" else "leaf_general"
        child = MiniHermesAgent(
            workspace=self.workspace,
            home_dir=self.home_dir,
            transport=self.transport,
            profile=self.profile,
            config=AgentConfig(
                mode=leaf_mode,
                max_iterations=min(self.config.max_iterations, 6),
                token_budget=self.config.token_budget,
                command_timeout=self.config.command_timeout,
            ),
            registry=self.registry,
            session_store=self.store,
            memory_store=self.memory_store,
            skill_registry=self.skill_registry,
            parent_session_id=self.session_id,
        )
        prompt = f"{goal}\n\nContext:\n{extra_ctx}" if extra_ctx else goal
        res = child.run_turn(prompt, purpose="subagent")
        return json.dumps(
            {
                "child_session_id": res.session_id,
                "mode": leaf_mode,
                "iterations": res.iterations,
                "summary": res.final_response,
                "allowed_tools": self.registry.resolve_names(leaf_mode),
            },
            ensure_ascii=False,
        )

    def _dispatch_tool(self, name: str, args: dict[str, Any]) -> str:
        if name in INLINE_TOOL_NAMES:
            fn = self._inline_executors.get(name)
            if fn is None:
                return json.dumps({"error": f"Inline executor missing for {name}"}, ensure_ascii=False)
            return fn(args)
        return self.registry.dispatch(name, args, self._tool_ctx)

    def run_turn(self, user_message: str, *, purpose: str = "main") -> TurnResult:
        user_msg = {"role": "user", "content": user_message}
        self.messages.append(user_msg)
        self._store_append(user_msg)

        iterations = 0
        grace_call_used = False
        budget_grace_pending = False
        final_response = ""
        tool_events: list[dict[str, Any]] = []
        comp_reports: list[CompressionReport] = []
        total_usage = UsageStats()
        cache_intact = True

        tool_schemas = self.registry.get_schemas(self.config.mode)

        while iterations < self.config.max_iterations or budget_grace_pending:
            is_grace = budget_grace_pending and iterations >= self.config.max_iterations
            if is_grace:
                grace_call_used = True
                budget_grace_pending = False

            # Phase: request_assembly -> assert byte-stable System Prompt cache prefix
            if not self._verify_cache_prefix():
                cache_intact = False
            validate_role_alternation(self.messages)

            active_tools = None if is_grace else (tool_schemas or None)
            prompt_msgs = list(self.messages)
            if is_grace:
                prompt_msgs.append(
                    {
                        "role": "user",
                        "content": "[System Notice] Iteration budget reached. Summarize your progress and provide the best final answer now without calling tools.",
                    }
                )

            # Phase: api_call
            iterations += 1
            resp = self.transport.complete(
                messages=prompt_msgs,
                tools=active_tools,
                model=self.profile.default_model,
                purpose=purpose,
            )
            total_usage = UsageStats(
                prompt_tokens=total_usage.prompt_tokens + resp.usage.prompt_tokens,
                completion_tokens=total_usage.completion_tokens + resp.usage.completion_tokens,
                cached_tokens=total_usage.cached_tokens + resp.usage.cached_tokens,
            )

            # Phase: branch (final text vs tool round)
            if not resp.tool_calls or is_grace:
                final_response = resp.content or "(empty response)"
                asst_msg = {"role": "assistant", "content": final_response}
                self.messages.append(asst_msg)
                self._store_append(asst_msg)
                break

            # Phase: tool_validation_and_dispatch
            asst_msg = {
                "role": "assistant",
                "content": resp.content or "",
                "tool_calls": [tc.to_openai_dict() for tc in resp.tool_calls],
            }
            self.messages.append(asst_msg)
            self._store_append(asst_msg)

            sig = json.dumps([(tc.name, tc.arguments) for tc in resp.tool_calls], sort_keys=True, ensure_ascii=False)
            if len(self._recent_tool_sigs) == self.config.repetition_limit and all(s == sig for s in self._recent_tool_sigs):
                final_response = "[Repetition Guard] Detected identical repeated tool calls; stopped safely to prevent a runaway loop."
                stop_msg = {"role": "assistant", "content": final_response}
                self.messages.append({"role": "tool", "tool_call_id": resp.tool_calls[0].id, "name": resp.tool_calls[0].name, "content": '{"error":"repetition_guard_triggered"}'})
                self.messages.append(stop_msg)
                self._store_append(stop_msg)
                break
            self._recent_tool_sigs.append(sig)

            for tc in resp.tool_calls:
                result_json = self._dispatch_tool(tc.name, tc.arguments)
                tool_msg = {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.name,
                    "content": result_json,
                }
                self.messages.append(tool_msg)
                self._store_append(tool_msg)
                tool_events.append({"iteration": iterations, "name": tc.name, "args": tc.arguments, "result": result_json})

            # Legal /steer injection point: AFTER all tool results, as a standalone user row.
            while self._steer_queue:
                steer_text = self._steer_queue.popleft()
                steer_msg = {"role": "user", "content": f"[User Steer] {steer_text}"}
                self.messages.append(steer_msg)
                self._store_append(steer_msg)

            # Phase: overflow_and_compaction
            self.messages, report = self.compressor.compress(self.messages, self.aux_router)
            if report.triggered:
                comp_reports.append(report)

            # Trigger 1-turn grace call if iteration budget is now exhausted.
            if iterations >= self.config.max_iterations and not grace_call_used:
                budget_grace_pending = True

        return TurnResult(
            session_id=self.session_id,
            final_response=final_response,
            iterations=iterations,
            grace_call_used=grace_call_used,
            system_prompt_sha256=self.system_prompt_sha256,
            cache_prefix_intact=cache_intact,
            messages=self.messages,
            tool_events=tool_events,
            compression_reports=comp_reports,
            total_prompt_tokens=total_usage.prompt_tokens,
            total_cached_tokens=total_usage.cached_tokens,
            total_completion_tokens=total_usage.completion_tokens,
        )

    def force_compress(self) -> CompressionReport:
        self.messages, report = self.compressor.compress(self.messages, self.aux_router, force=True)
        return report
