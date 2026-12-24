"""Byte-stable SystemPromptBuilder & two-stage ContextCompressor.

Mirrors Hermes Agent's ``agent/prompt_builder.py``, ``agent/prompt_caching.py``,
and ``agent/conversation_compression.py``:
- System prompt is built ONCE per session and fingerprinted with SHA-256.
- Context compression is the ONLY sanctioned operation allowed to rewrite history:
  Stage 1: Zero-LLM pruning of old bulky ``tool`` outputs.
  Stage 2: Safe-boundary selection (NEVER splitting assistant(tool_calls) -> tool)
           followed by an AuxiliaryRouter summary with deterministic fallback.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from mini_hermes.memory_skills import MemoryStore, SkillRegistry
from mini_hermes.providers import AuxiliaryRouter


def estimate_messages_tokens(messages: list[dict[str, Any]]) -> int:
    return max(1, len(json.dumps(messages, ensure_ascii=False)) // 4)


@dataclass(frozen=True)
class BuiltPrompt:
    text: str
    sha256: str


class SystemPromptBuilder:
    """Assembles a byte-stable System Prompt locked for the entire session lifetime."""

    def __init__(self, memory_store: MemoryStore, skill_registry: SkillRegistry):
        self.memory_store = memory_store
        self.skill_registry = skill_registry

    def build(self, mode: str, workspace_name: str, extra_instruction: str = "") -> BuiltPrompt:
        if mode.startswith("leaf"):
            persona = (
                "You are a focused Mini-Hermes leaf subagent. "
                "Complete the assigned goal using your tools and return a concise factual summary."
            )
        elif mode == "code":
            persona = (
                "You are Mini-Hermes (Code Agent mode), a careful software engineering assistant. "
                "Locate root causes before editing, make exact minimal patches, and verify changes with tests."
            )
        else:
            persona = (
                "You are Mini-Hermes (General Agent mode), a self-improving autonomous assistant. "
                "Preserve durable facts in memory, reuse skills, recall past sessions via FTS5, and delegate noisy research."
            )

        sections = [
            f"# Identity\n{persona}",
            f"# Workspace\nActive workspace: `{workspace_name}`.",
            (
                "# Invariants\n"
                "- Never fabricate tool outputs or test results.\n"
                "- When reading a skill, read its full content without pagination.\n"
                "- Keep responses concise, structured, and grounded in observed evidence."
            ),
        ]
        if extra_instruction.strip():
            sections.append(f"# Additional Instructions\n{extra_instruction.strip()}")

        mem_snap = self.memory_store.snapshot_for_prompt()
        if mem_snap:
            sections.append(f"# Persistent Memory Snapshot (Session-Locked)\n{mem_snap}")

        skill_idx = self.skill_registry.format_index_for_prompt()
        if skill_idx:
            sections.append(f"# Available Skills Index\n{skill_idx}")

        full_text = "\n\n".join(sections)
        digest = hashlib.sha256(full_text.encode("utf-8")).hexdigest()
        return BuiltPrompt(text=full_text, sha256=digest)


@dataclass
class CompressionReport:
    triggered: bool
    stage_used: str  # "none" | "prune_only" | "prune_and_summary" | "fallback_summary"
    tokens_before: int
    tokens_after: int
    pruned_tool_msgs: int
    summarized_msgs: int


class ContextCompressor:
    """Two-stage context compressor respecting atomic assistant(tool_calls)->tool pairs."""

    def __init__(
        self,
        *,
        token_budget: int = 3_000,
        keep_recent_tools: int = 2,
        keep_recent_messages: int = 4,
        max_pruned_tool_chars: int = 160,
    ):
        self.token_budget = token_budget
        self.keep_recent_tools = keep_recent_tools
        self.keep_recent_messages = keep_recent_messages
        self.max_pruned_tool_chars = max_pruned_tool_chars

    @staticmethod
    def _is_safe_split_index(messages: list[dict[str, Any]], idx: int) -> bool:
        """Never split directly inside an assistant(tool_calls) -> tool transaction."""
        if idx <= 1 or idx >= len(messages):
            return False
        if messages[idx].get("role") == "tool":
            return False
        prev = messages[idx - 1]
        if prev.get("role") == "assistant" and prev.get("tool_calls"):
            return False
        return True

    def compress(
        self,
        messages: list[dict[str, Any]],
        aux_router: AuxiliaryRouter | None = None,
        *,
        force: bool = False,
    ) -> tuple[list[dict[str, Any]], CompressionReport]:
        tokens_before = estimate_messages_tokens(messages)
        if not force and tokens_before <= self.token_budget:
            return messages, CompressionReport(False, "none", tokens_before, tokens_before, 0, 0)

        # Stage 1: Zero-LLM pruning of old bulky tool outputs (keep latest N tool results intact).
        working = [dict(m) for m in messages]
        tool_indices = [i for i, m in enumerate(working) if m.get("role") == "tool"]
        pruned = 0
        for idx in tool_indices[: max(0, len(tool_indices) - self.keep_recent_tools)]:
            content = str(working[idx].get("content", ""))
            if len(content) > self.max_pruned_tool_chars and "[pruned tool output" not in content:
                working[idx]["content"] = (
                    f"[pruned tool output: {len(content)} chars omitted; "
                    f"preview={content[:80].replace(chr(10), ' ')}…]"
                )
                pruned += 1

        tokens_after_prune = estimate_messages_tokens(working)
        if not force and tokens_after_prune <= self.token_budget:
            return working, CompressionReport(True, "prune_only", tokens_before, tokens_after_prune, pruned, 0)

        # Stage 2: Safe-boundary selection + AuxiliaryRouter summary (with deterministic fallback).
        if not working or working[0].get("role") != "system":
            return working, CompressionReport(pruned > 0, "prune_only", tokens_before, tokens_after_prune, pruned, 0)

        target_split = max(2, len(working) - self.keep_recent_messages)
        split_idx = target_split
        while split_idx > 1 and not self._is_safe_split_index(working, split_idx):
            split_idx -= 1
        if not self._is_safe_split_index(working, split_idx):
            # Walk forward if walking backward hit system message.
            split_idx = target_split
            while split_idx < len(working) and not self._is_safe_split_index(working, split_idx):
                split_idx += 1
        if not self._is_safe_split_index(working, split_idx):
            return working, CompressionReport(pruned > 0, "prune_only", tokens_before, tokens_after_prune, pruned, 0)

        middle = working[1:split_idx]
        tail = working[split_idx:]
        transcript = "\n".join(
            f"[{m.get('role')}] {str(m.get('content', ''))[:300]}" for m in middle
        )
        stage_used = "prune_and_summary"
        summary_text = ""
        if aux_router is not None:
            try:
                summary_text = aux_router.summarize(
                    "Summarize the conversation history concisely. Preserve goals, edited files, decisions, and pending work.",
                    transcript,
                )
            except Exception:
                summary_text = ""
        if not summary_text:
            stage_used = "fallback_summary"
            summary_text = (
                f"[确定性回退摘要：已折叠 {len(middle)} 条历史消息；"
                f"关键预览={transcript[:240].replace(chr(10), ' | ')}]"
            )

        summary_msg = {
            "role": "user",
            "content": f"<compressed_context>\n{summary_text}\n</compressed_context>",
        }
        # Avoid two consecutive user messages after summary_msg if tail[0] is also user.
        if tail and tail[0].get("role") == "user":
            merged = dict(tail[0])
            merged["content"] = f"{summary_msg['content']}\n\n{merged.get('content', '')}"
            rebuilt = [working[0], merged, *tail[1:]]
        else:
            rebuilt = [working[0], summary_msg, *tail]

        tokens_after = estimate_messages_tokens(rebuilt)
        return rebuilt, CompressionReport(True, stage_used, tokens_before, tokens_after, pruned, len(middle))
