"""Mini-Hermes: A zero-dependency, pure-stdlib teaching implementation of Hermes Agent.

Distills Hermes Agent v1.0.6's core architectural invariants into 8 clean Python modules:
- Byte-stable System Prompt prefix (Prompt Caching SHA-256 lock)
- ProviderProfile protocol normalization & primary/auxiliary model routing
- Declarative ToolRegistry, Toolset mode gating (code vs general), & inline interception
- Two-stage ContextCompressor (zero-LLM tool pruning -> safe-boundary aux summary)
- SQLite WAL persistence + FTS5 cross-session full-text search
- Closed learning loop: MEMORY.md / USER.md + SKILL.md creation, full-read, & usage telemetry
- Strict role alternation, legal /steer injection, iteration budget grace call, & repetition guard
- Isolated-context subagent delegation (leaf restrictions prevent infinite recursion)
"""

from mini_hermes.agent import AgentConfig, MiniHermesAgent, TurnResult
from mini_hermes.providers import (
    AuxiliaryRouter,
    LLMResponse,
    MockScriptedProvider,
    OpenAICompatTransport,
    ProviderProfile,
    ToolCall,
    UsageStats,
)

__all__ = [
    "AgentConfig",
    "AuxiliaryRouter",
    "LLMResponse",
    "MiniHermesAgent",
    "MockScriptedProvider",
    "OpenAICompatTransport",
    "ProviderProfile",
    "ToolCall",
    "UsageStats",
    "TurnResult",
]
