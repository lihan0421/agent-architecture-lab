"""Unified model protocol layer, ProviderProfile plugins, and primary/auxiliary routing.

Mirrors Hermes Agent's ``providers/base.py`` and ``agent/auxiliary_client.py``:
- Single declarative ``ProviderProfile`` dataclass per inference backend.
- ``OMIT_TEMPERATURE`` sentinel distinguishing "use default" from "never send temperature".
- ``OpenAICompatTransport`` built purely on stdlib ``urllib.request`` with retry backoff.
- ``AuxiliaryRouter`` separating expensive main reasoning calls from cheap side-LLM work.
- ``MockScriptedProvider`` shipping realistic ``code`` and ``general`` end-to-end scripts.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Protocol

OMIT_TEMPERATURE = object()


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]

    def to_openai_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": json.dumps(self.arguments, ensure_ascii=False),
            },
        }


@dataclass(frozen=True)
class UsageStats:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class LLMResponse:
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    reasoning: str = ""
    finish_reason: str = "stop"
    usage: UsageStats = field(default_factory=UsageStats)
    model: str = ""


@dataclass
class ProviderProfile:
    """Declarative inference provider profile (analogous to Hermes ``providers/base.py``)."""

    name: str
    base_url: str
    api_key_env: str
    default_model: str
    aux_model: str = ""
    supports_reasoning: bool = False
    temperature: Any = 0.2
    extra_headers: dict[str, str] = field(default_factory=dict)
    prepare_messages_fn: Optional[Callable[[list[dict[str, Any]]], list[dict[str, Any]]]] = None

    def prepare_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if self.prepare_messages_fn is not None:
            return self.prepare_messages_fn(messages)
        return [dict(m) for m in messages]

    def resolve_api_key(self) -> str:
        return os.environ.get(self.api_key_env, "")

    def effective_aux_model(self) -> str:
        return self.aux_model or self.default_model


class ChatTransport(Protocol):
    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        purpose: str = "main",
    ) -> LLMResponse: ...


def _estimate_tokens(messages: list[dict[str, Any]], tools: Optional[list[dict[str, Any]]] = None) -> int:
    raw = json.dumps(messages, ensure_ascii=False)
    if tools:
        raw += json.dumps(tools, ensure_ascii=False)
    return max(1, len(raw) // 4)


class OpenAICompatTransport:
    """Zero-dependency OpenAI-compatible HTTP transport with exponential backoff."""

    def __init__(self, profile: ProviderProfile, timeout: float = 60.0, max_retries: int = 3):
        self.profile = profile
        self.timeout = timeout
        self.max_retries = max_retries

    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        purpose: str = "main",
    ) -> LLMResponse:
        del purpose  # Real endpoints route by ``model``.
        api_key = self.profile.resolve_api_key()
        if not api_key and "localhost" not in self.profile.base_url and "127.0.0.1" not in self.profile.base_url:
            raise RuntimeError(
                f"Missing API key in env var {self.profile.api_key_env!r} for provider {self.profile.name!r}."
            )

        prepared = self.profile.prepare_messages(messages)
        target_model = model or self.profile.default_model
        payload: dict[str, Any] = {
            "model": target_model,
            "messages": prepared,
            "max_tokens": max_tokens,
        }
        if self.profile.temperature is not OMIT_TEMPERATURE and self.profile.temperature is not None:
            payload["temperature"] = self.profile.temperature
        if tools:
            payload["tools"] = tools

        url = self.profile.base_url.rstrip("/") + "/chat/completions"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json", **self.profile.extra_headers}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries):
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                return self._parse_response(body, target_model)
            except urllib.error.HTTPError as exc:
                err_text = exc.read().decode("utf-8", errors="ignore")[:500]
                last_err = RuntimeError(f"HTTP {exc.code}: {err_text}")
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise last_err from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_err = exc
                if attempt + 1 < self.max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise RuntimeError(f"Transport error: {exc}") from exc
        raise RuntimeError(f"Request failed after retries: {last_err}")

    @staticmethod
    def _parse_response(body: dict[str, Any], model: str) -> LLMResponse:
        choice = (body.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        parsed_calls: list[ToolCall] = []
        for idx, raw_tc in enumerate(msg.get("tool_calls") or []):
            fn = raw_tc.get("function") or {}
            args_raw = fn.get("arguments") or "{}"
            try:
                args = json.loads(args_raw) if isinstance(args_raw, str) else dict(args_raw)
            except json.JSONDecodeError:
                args = {}
            parsed_calls.append(
                ToolCall(
                    id=raw_tc.get("id") or f"call_{idx}_{fn.get('name', 'tool')}",
                    name=fn.get("name", ""),
                    arguments=args if isinstance(args, dict) else {},
                )
            )
        usage_raw = body.get("usage") or {}
        details = usage_raw.get("prompt_tokens_details") or {}
        return LLMResponse(
            content=msg.get("content") or "",
            tool_calls=parsed_calls,
            reasoning=msg.get("reasoning_content") or msg.get("reasoning") or "",
            finish_reason=choice.get("finish_reason") or ("tool_calls" if parsed_calls else "stop"),
            usage=UsageStats(
                prompt_tokens=int(usage_raw.get("prompt_tokens") or 0),
                completion_tokens=int(usage_raw.get("completion_tokens") or 0),
                cached_tokens=int(details.get("cached_tokens") or 0),
            ),
            model=body.get("model") or model,
        )


class AuxiliaryRouter:
    """Separates side-LLM work (compression, title, memory extraction) from main turns."""

    def __init__(self, transport: ChatTransport, profile: ProviderProfile):
        self.transport = transport
        self.profile = profile
        self.call_count = 0

    def summarize(self, instruction: str, transcript: str, max_tokens: int = 512) -> str:
        self.call_count += 1
        resp = self.transport.complete(
            messages=[
                {"role": "system", "content": instruction},
                {"role": "user", "content": transcript},
            ],
            tools=None,
            model=self.profile.effective_aux_model(),
            max_tokens=max_tokens,
            purpose="aux_compression",
        )
        return resp.content.strip()


class MockScriptedProvider:
    """Deterministic zero-API-key provider driving real multi-step Code & General demos."""

    def __init__(self, scenario: str = "code"):
        self.scenario = scenario
        self.main_step = 0
        self.sub_step = 0
        self.calls: list[dict[str, Any]] = []

    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        model: Optional[str] = None,
        max_tokens: int = 2048,
        purpose: str = "main",
    ) -> LLMResponse:
        del max_tokens
        prompt_tok = _estimate_tokens(messages, tools)
        self.calls.append({"purpose": purpose, "model": model, "msg_count": len(messages), "has_tools": bool(tools)})

        if purpose == "aux_compression":
            return LLMResponse(
                content=(
                    "[压缩摘要]\n"
                    "- 目标：完成多步任务并保留关键上下文。\n"
                    "- 已执行动作：已检视历史工具结果并完成阶段性调研。\n"
                    "- 下一步：基于最新信息继续收口并向用户输出结构化结论。"
                ),
                model=model or "mock-aux-mini",
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=56),
            )

        if purpose == "subagent":
            return self._subagent_reply(prompt_tok, model or "mock-subagent")

        if self.scenario == "code":
            return self._code_demo_reply(messages, prompt_tok, model or "mock-main")
        if self.scenario == "general":
            return self._general_demo_reply(messages, prompt_tok, model or "mock-main")
        raise ValueError(f"Unknown mock scenario: {self.scenario!r}")

    def _subagent_reply(self, prompt_tok: int, model: str) -> LLMResponse:
        self.sub_step += 1
        if self.sub_step == 1:
            return LLMResponse(
                reasoning="先检索工作区文档以收集客观证据。",
                tool_calls=[ToolCall(id="sub_call_1", name="search_files", arguments={"pattern": "Mini-Hermes|Prompt Cache|FTS5"})],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=28),
            )
        return LLMResponse(
            content="子代理调研结论：已核验目标目录，核心架构包含字节稳定 Prompt Cache、SQLite FTS5 全文检索、双阶段上下文压缩与 SKILL.md 自进化闭环。",
            model=model,
            usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=48, cached_tokens=int(prompt_tok * 0.7)),
        )

    def _code_demo_reply(self, messages: list[dict[str, Any]], prompt_tok: int, model: str) -> LLMResponse:
        self.main_step += 1
        s = self.main_step
        if s == 1:
            return LLMResponse(
                reasoning="第一步：搜索代码库定位折扣计算相关文件。",
                tool_calls=[ToolCall(id="code_1", name="search_files", arguments={"pattern": "apply_discount"})],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=24),
            )
        if s == 2:
            return LLMResponse(
                reasoning="读取 pricing.py 检查实现细节。",
                tool_calls=[ToolCall(id="code_2", name="read_file", arguments={"path": "pricing.py", "start_line": 1, "end_line": 80})],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=22, cached_tokens=int(prompt_tok * 0.7)),
            )
        if s == 3:
            return LLMResponse(
                reasoning="运行单元测试确认复现 Bug。",
                tool_calls=[ToolCall(id="code_3", name="run_terminal", arguments={"command": "python3 -m unittest test_pricing.py -v"})],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=24, cached_tokens=int(prompt_tok * 0.8)),
            )
        if s == 4:
            return LLMResponse(
                reasoning="发现根因：discount_rate 被加到价格上而不是减去，且未钳制 [0, 1]。使用 patch_file 精准修复。",
                tool_calls=[
                    ToolCall(
                        id="code_4",
                        name="patch_file",
                        arguments={
                            "path": "pricing.py",
                            "target": "    return round(price * (1 + discount_rate), 2)",
                            "replacement": (
                                "    clamped = min(max(discount_rate, 0.0), 1.0)\n"
                                "    return round(price * (1.0 - clamped), 2)"
                            ),
                        },
                    )
                ],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=42, cached_tokens=int(prompt_tok * 0.82)),
            )
        if s == 5:
            return LLMResponse(
                reasoning="重新跑测试验证修复是否彻底通过。",
                tool_calls=[ToolCall(id="code_5", name="run_terminal", arguments={"command": "python3 -m unittest test_pricing.py -v"})],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=24, cached_tokens=int(prompt_tok * 0.85)),
            )
        if s == 6:
            return LLMResponse(
                reasoning="将本次修复折扣边界的规范沉淀为可复用 SKILL.md。",
                tool_calls=[
                    ToolCall(
                        id="code_6",
                        name="skill_manage",
                        arguments={
                            "action": "create",
                            "name": "fix-pricing-discount",
                            "description": "Fix and verify discount clamping bugs in pricing code.",
                            "content": (
                                "# Fix Pricing Discount Skill\n\n"
                                "## Procedure\n"
                                "1. Use `search_files` to locate `apply_discount`.\n"
                                "2. Read implementation via `read_file` and reproduce with `run_terminal`.\n"
                                "3. Clamp `discount_rate` to `[0.0, 1.0]` and subtract from `1.0` via `patch_file`.\n"
                                "4. Re-run unit tests until all pass.\n"
                            ),
                        },
                    )
                ],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=60, cached_tokens=int(prompt_tok * 0.85)),
            )
        last_tool_ok = any("OK" in str(m.get("content", "")) for m in messages if m.get("role") == "tool")
        return LLMResponse(
            content=(
                "已完成 Bug 排查、精准修复与技能沉淀：\n"
                "1. 定位问题：`pricing.py` 中 `apply_discount` 误将 `1 + discount_rate` 写反且缺少边界钳制。\n"
                "2. 精准补丁：通过 `patch_file` 将 `discount_rate` 钳制在 `[0.0, 1.0]` 并改为 `1.0 - clamped`。\n"
                f"3. 测试验证：单元测试已{'全部通过 (OK)' if last_tool_ok else '完成执行'}。\n"
                "4. 经验沉淀：已生成可复用技能 `fix-pricing-discount` (`SKILL.md`)。"
            ),
            model=model,
            usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=72, cached_tokens=int(prompt_tok * 0.86)),
        )

    def _general_demo_reply(self, messages: list[dict[str, Any]], prompt_tok: int, model: str) -> LLMResponse:
        del messages
        self.main_step += 1
        s = self.main_step
        if s == 1:
            return LLMResponse(
                reasoning="先记录用户的长期输出偏好到 USER.md。",
                tool_calls=[
                    ToolCall(
                        id="gen_1",
                        name="memory_manage",
                        arguments={"action": "append", "target": "user", "entry": "用户偏好简洁中文结论，重点突出可验证事实与行动项。"},
                    )
                ],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=30),
            )
        if s == 2:
            return LLMResponse(
                reasoning="通过 FTS5 跨会话检索历史决策记录。",
                tool_calls=[ToolCall(id="gen_2", name="session_search", arguments={"query": "Prompt Cache"})],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=22, cached_tokens=int(prompt_tok * 0.72)),
            )
        if s == 3:
            return LLMResponse(
                reasoning="派发隔离上下文子代理完成工作区调研，主对话保持干净。",
                tool_calls=[
                    ToolCall(
                        id="gen_3",
                        name="delegate_task",
                        arguments={"goal": "检索工作区中与 Mini-Hermes 和 FTS5 相关的架构要点，返回 3 句话以内的摘要。"},
                    )
                ],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=32, cached_tokens=int(prompt_tok * 0.78)),
            )
        if s == 4:
            return LLMResponse(
                reasoning="把本次跨会话调研结论沉淀到 MEMORY.md。",
                tool_calls=[
                    ToolCall(
                        id="gen_4",
                        name="memory_manage",
                        arguments={"action": "append", "target": "memory", "entry": "团队 Agent 底座采用字节稳定 Prompt Cache + SQLite FTS5 + SKILL.md 闭环。"},
                    )
                ],
                finish_reason="tool_calls",
                model=model,
                usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=28, cached_tokens=int(prompt_tok * 0.82)),
            )
        return LLMResponse(
            content=(
                "已完成通用 Agent 综合任务：\n"
                "- **偏好记忆**：已将您的中文输出偏好持久化至 `USER.md`。\n"
                "- **历史检索**：已通过 SQLite FTS5 回溯历史会话中的 Prompt Cache 决策。\n"
                "- **隔离调研**：子代理在独立上下文中完成调研，仅向主会话返回精炼摘要。\n"
                "- **长期记忆**：已将核心架构结论更新至 `MEMORY.md`（将在下次会话生效，不破坏当前 Prompt Cache）。"
            ),
            model=model,
            usage=UsageStats(prompt_tokens=prompt_tok, completion_tokens=76, cached_tokens=int(prompt_tok * 0.84)),
        )
