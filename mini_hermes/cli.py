"""Command-line entry point for Mini-Hermes (zero-key demos + live OpenAI-compat REPL).

Usage:
    python3 -m mini_hermes.cli --demo code
    python3 -m mini_hermes.cli --demo general
    OPENAI_API_KEY=... python3 -m mini_hermes.cli --mode code --model gpt-4.1-mini
"""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

from mini_hermes.agent import AgentConfig, MiniHermesAgent
from mini_hermes.providers import MockScriptedProvider, OpenAICompatTransport, ProviderProfile


def _seed_code_sandbox(ws: Path) -> None:
    (ws / "pricing.py").write_text(
        "def apply_discount(price: float, discount_rate: float) -> float:\n"
        "    \"\"\"Return discounted price for discount_rate in [0.0, 1.0].\"\"\"\n"
        "    return round(price * (1 + discount_rate), 2)\n",
        encoding="utf-8",
    )
    (ws / "test_pricing.py").write_text(
        "import unittest\n"
        "from pricing import apply_discount\n\n"
        "class TestPricing(unittest.TestCase):\n"
        "    def test_twenty_percent_off(self):\n"
        "        self.assertEqual(apply_discount(100.0, 0.2), 80.0)\n"
        "    def test_clamps_high_rate(self):\n"
        "        self.assertEqual(apply_discount(100.0, 1.5), 0.0)\n"
        "    def test_clamps_negative_rate(self):\n"
        "        self.assertEqual(apply_discount(100.0, -0.3), 100.0)\n\n"
        "if __name__ == '__main__':\n"
        "    unittest.main()\n",
        encoding="utf-8",
    )


def run_demo(kind: str) -> int:
    with tempfile.TemporaryDirectory(prefix=f"mini_hermes_{kind}_") as tmp:
        root = Path(tmp)
        ws = root / "workspace"
        home = root / "home"
        ws.mkdir()
        home.mkdir()

        profile = ProviderProfile(
            name="mock",
            base_url="http://localhost",
            api_key_env="MOCK_KEY",
            default_model="mock-main",
            aux_model="mock-aux-mini",
        )
        provider = MockScriptedProvider(scenario=kind)

        if kind == "code":
            _seed_code_sandbox(ws)
            prompt = "pricing.py 的折扣计算测试挂了，请排查修复、跑测试验证，并把修复流程沉淀为 SKILL.md。"
            cfg = AgentConfig(mode="code", max_iterations=10, token_budget=4000)
        else:
            (ws / "architecture_notes.md").write_text(
                "Mini-Hermes adopts byte-stable Prompt Cache, SQLite FTS5 search, two-stage compression, and SKILL.md learning.\n",
                encoding="utf-8",
            )
            prompt = "请记住我的回答偏好，检索历史关于 Prompt Cache 的结论，派子代理调研工作区后总结并写入长期记忆。"
            cfg = AgentConfig(mode="general", max_iterations=10, token_budget=4000)

        agent = MiniHermesAgent(workspace=ws, home_dir=home, transport=provider, profile=profile, config=cfg)
        try:
            if kind == "general":
                # Seed an earlier session so FTS5 cross-session search hits real data.
                prev_sid = agent.store.ensure_session(mode="general", model="mock-main", system_prompt=agent.system_prompt)
                agent.store.append_message(
                    prev_sid,
                    {"role": "assistant", "content": "历史决策：Prompt Cache 前缀在会话全程字节锁定，只有压缩可以打破。"},
                )
            res = agent.run_turn(prompt)
            print(f"\n=== Mini-Hermes Demo: {kind.upper()} ===")
            print(f"Session: {res.session_id} | Iterations: {res.iterations} | Cache Intact: {res.cache_prefix_intact}")
            print(f"System SHA-256: {res.system_prompt_sha256[:16]}…")
            print(f"Tokens: prompt={res.total_prompt_tokens}, cached={res.total_cached_tokens}, completion={res.total_completion_tokens}")
            print("\n--- Tool Trajectory ---")
            for ev in res.tool_events:
                snippet = ev["result"].replace("\n", " ")[:120]
                print(f"  [Iter {ev['iteration']}] {ev['name']} -> {snippet}")
            print("\n--- Final Response ---")
            print(res.final_response)
            if kind == "code":
                print("\n--- Created Skills ---")
                print(agent.skill_registry.list_index())
            else:
                print("\n--- Saved USER.md & MEMORY.md ---")
                print(agent.memory_store.snapshot_for_prompt())
            return 0
        finally:
            agent.close()


def run_repl(mode: str, base_url: str, model: str, aux_model: str, api_key_env: str) -> int:
    home = Path(os.environ.get("MINI_HERMES_HOME", Path.cwd() / ".mini_hermes"))
    profile = ProviderProfile(
        name="openai-compat",
        base_url=base_url,
        api_key_env=api_key_env,
        default_model=model,
        aux_model=aux_model,
    )
    transport = OpenAICompatTransport(profile)
    agent = MiniHermesAgent(
        workspace=Path.cwd(),
        home_dir=home,
        transport=transport,
        profile=profile,
        config=AgentConfig(mode=mode),
    )
    print(f"Mini-Hermes REPL (mode={mode}, model={model}, home={home}). Type /help or /quit.")
    try:
        while True:
            try:
                line = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not line:
                continue
            if line == "/quit":
                break
            if line == "/help":
                print("Commands: /mode code|general | /compress | /skills | /memory | /search <q> | /steer <msg> | /stats | /quit")
                continue
            if line.startswith("/mode "):
                new_mode = line.split(None, 1)[1].strip()
                if new_mode in ("code", "general", "full"):
                    agent.config.mode = new_mode
                    print(f"Mode switched to {new_mode} (applies to next turn).")
                else:
                    print("Valid modes: code, general, full")
                continue
            if line == "/compress":
                print(agent.force_compress())
                continue
            if line == "/skills":
                print(agent.skill_registry.list_index())
                continue
            if line == "/memory":
                print(agent.memory_store.snapshot_for_prompt() or "(empty)")
                continue
            if line.startswith("/search "):
                print(agent.store.fts_search(line.split(None, 1)[1]))
                continue
            if line.startswith("/steer "):
                agent.queue_steer(line.split(None, 1)[1])
                print("Queued /steer message for next tool boundary.")
                continue
            if line == "/stats":
                print(f"session={agent.session_id} sha256={agent.system_prompt_sha256[:16]} messages={len(agent.messages)}")
                continue
            res = agent.run_turn(line)
            print(f"\n{res.final_response}")
            print(f"\n[iters={res.iterations} cache_ok={res.cache_prefix_intact} prompt_tok={res.total_prompt_tokens}]")
        return 0
    finally:
        agent.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Mini-Hermes CLI & Teaching Demos")
    parser.add_argument("--demo", choices=["code", "general"], help="Run deterministic zero-API-key demo")
    parser.add_argument("--mode", choices=["code", "general", "full"], default="code")
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    parser.add_argument("--model", default=os.environ.get("MINI_HERMES_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--aux-model", default=os.environ.get("MINI_HERMES_AUX_MODEL", ""))
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    args = parser.parse_args()

    if args.demo:
        return run_demo(args.demo)
    return run_repl(args.mode, args.base_url, args.model, args.aux_model, args.api_key_env)


if __name__ == "__main__":
    raise SystemExit(main())
