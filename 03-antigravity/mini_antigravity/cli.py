"""Zero-API-key CLI demo for Mini-Antigravity (`python3 -m mini_antigravity.cli --demo`)."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from .artifacts import ArtifactStore
from .customizations import SkillItem, discover_customizations
from .hooks_policy import HookDecision, HookRegistry, PermissionEngine
from .orchestrator import OrchestratorEngine, Plan, PlanStep
from .workflow import SubagentRunner, SwarmBoard, parallel, pipeline


def _setup_demo_workspace(base: Path) -> tuple[Path, Path, Path]:
    ws = base / "repo" / "services" / "checkout"
    repo = base / "repo"
    (repo / ".git").mkdir(parents=True)
    ws.mkdir(parents=True)

    # Tier 2: workspace AGENTS.md & modular rules
    (repo / "AGENTS.md").write_text("# Repo Rules\nAlways preserve API compatibility.\n", encoding="utf-8")
    (ws / ".agents" / "rules").mkdir(parents=True)
    (ws / ".agents" / "rules" / "payments.md").write_text(
        "---\ntrigger: model_decision\ndescription: \"Apply when touching checkout totals or promo codes.\"\n---\nVerify rounding to 2 decimals.\n",
        encoding="utf-8",
    )
    # Tier 2: workspace skill overriding user_config skill of same name
    (ws / ".agents" / "skills" / "verify-checkout").mkdir(parents=True)
    (ws / ".agents" / "skills" / "verify-checkout" / "SKILL.md").write_text(
        "---\nname: verify-checkout\ndescription: Run checkout promo code assertions.\n---\nDetailed checklist body ONLY loaded when activated.\n",
        encoding="utf-8",
    )

    # Tier 3: user config (~/.gemini/config)
    user_cfg = base / "user_config"
    (user_cfg / "skills" / "verify-checkout").mkdir(parents=True)
    (user_cfg / "skills" / "verify-checkout" / "SKILL.md").write_text(
        "---\nname: verify-checkout\ndescription: Older global checkout check.\n---\nGlobal fallback body.\n",
        encoding="utf-8",
    )
    user_agents = base / "user_agents_skills"
    (user_agents / "lint-sql").mkdir(parents=True)
    (user_agents / "lint-sql" / "SKILL.md").write_text(
        "---\nname: lint-sql\ndescription: Static SQL query linter.\n---\nSQL lint body.\n",
        encoding="utf-8",
    )
    return ws, user_cfg, user_agents


def run_demo() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        ws, user_cfg, user_agents = _setup_demo_workspace(Path(tmp))
        print("=== Mini-Antigravity Zero-API-Key Demo ===")

        # 1. 5-tier customization discovery & progressive disclosure
        idx = discover_customizations(
            ws,
            user_config_dir=user_cfg,
            user_agents_skills_dir=user_agents,
            builtin_skills=[SkillItem("browser-check", Path("<builtin>/browser-check"), "builtin", "Built-in UI verifier", "body")],
        )
        ctx_before = idx.build_prompt_context(activated_skills=[])
        print(f"[1] Discovery: {len(idx.rules)} rules, {len(idx.skills)} skills (winning verify-checkout tier={idx.skills['verify-checkout'].tier})")
        print(f"    Progressive disclosure before activation: loaded_skill_bodies={list(ctx_before['activated_skill_bodies'].keys())}")

        # 2. Artifacts + Approval Gate
        store = ArtifactStore(Path(tmp) / "artifacts", require_plan_approval=True)

        # 3. Hooks & Permission Engine
        perms = PermissionEngine(default_decision="ask")
        perms.add_rule("read_file(/repo)", "allow")
        perms.add_rule("write_file(/repo)", "allow")
        perms.add_rule("command(pytest)", "allow")
        perms.add_rule("command(rm -rf)", "deny", reason="Destructive command blocked by policy")

        hooks = HookRegistry()
        hooks.register(
            "block-secret-dump",
            "PreToolUse",
            lambda tool, args, _: HookDecision(False, "Refusing to expose .env secrets")
            if ".env" in str(args.get("target", ""))
            else HookDecision(True),
            matcher="run_command|read_file",
        )
        hooks.register("audit-post-tool", "PostToolUse", lambda tool, args, res: None, matcher="*")

        # 4. Dual-model Orchestrator (Planner: gemini-4-neon, Executor: gemini-helium)
        orch = OrchestratorEngine(
            planner_model="gemini-4-neon",
            executor_model="gemini-helium",
            hooks=hooks,
            permissions=perms,
            artifacts=store,
            review_interval=2,
        )

        def planner(goal: str, prev: Plan | None, reason: str) -> Plan:
            if prev is None:
                return Plan(
                    title="Checkout Promo Rounding Fix",
                    goal=goal,
                    steps=[
                        PlanStep("S1", "Read checkout pricing module", "read_file", "/repo/checkout.py", "read_file"),
                        PlanStep("S2", "Inspect .env accidentally", "read_file", "/repo/.env", "read_file"),
                        PlanStep("S3", "Patch rounding helper", "write_file", "/repo/checkout.py", "write_file"),
                        PlanStep("S4", "Run checkout unit tests", "command", "pytest tests/test_checkout.py", "run_command"),
                    ],
                    replan_if=["Policy or hook blocks a step", "2 consecutive test failures"],
                )
            # Replace blocked step S2 with safe config read
            new_steps = [
                s if s.id != "S2" else PlanStep("S2b", "Read safe config.example.toml", "read_file", "/repo/config.example.toml", "read_file")
                for s in prev.steps
            ]
            return Plan(title=prev.title, goal=prev.goal, steps=new_steps, replan_if=prev.replan_if, version=prev.version)

        def executor(step: PlanStep) -> tuple[bool, str]:
            return True, f"Executed {step.id} ({step.action}:{step.target})"

        plan = orch.create_plan("Fix LAUNCH15 promo rounding bug and verify", planner)
        store.add_comment("implementation_plan.md", "S3", "Round half-up to 2 decimal places.")
        store.approve_plan("User clicked Proceed")
        print(f"[2] Plan artifact written & approved: {store.plan_path.name} ({len(plan.steps)} steps)")

        result = orch.run(plan.goal, plan, planner, executor)
        print(f"[3] Orchestrator finished: completed={result.completed}, plan_versions={result.plan_versions}, handbacks={len(result.handbacks)}")

        # 5. Parallel dynamic workflow + isolated subagents + SwarmBoard
        runner = SubagentRunner()
        modules = ["pricing.py", "promo.py", "tax.py"]
        reviews = parallel(
            modules,
            lambda m: runner.spawn(f"Audit {m}", f"Check {m}", lambda p, ctx: f"{m}: OK (ctx_len={len(ctx)})").output,
        )
        stages = pipeline(["unit", "browser"], lambda s: f"{s}: PASS")
        print(f"[4] Dynamic workflow parallel={len(reviews)} reviews, pipeline={stages}")

        board = SwarmBoard("checkout-fix-swarm")
        board.add_member("coordinator", "Coordinator", state="active")
        board.add_member("verifier", "Verifier", state="waiting")
        board.post("coordinator", "@verifier Please review rounding diff and test logs.")
        verifier_state = board.members["verifier"].state
        print(f"[5] SwarmBoard post #1 sent -> @verifier auto-woke to state='{verifier_state}'")

        # 6. Walkthrough artifact
        walk_path = store.write_walkthrough(
            title="Checkout Promo Fix Walkthrough",
            summary="Fixed promo rounding using dual-model Orchestrator, blocked .env access via PreToolUse hook, and verified via parallel audit.",
            changes=["checkout.py: applied 2-decimal rounding"],
            tests_run=["pytest tests/test_checkout.py", "parallel module audit (3 files)"],
            validation_output="tests 3 | pass 3 | fail 0",
        )
        print(f"[6] Walkthrough artifact created: {walk_path.name} ({walk_path.stat().st_size} bytes)")
        return {
            "winning_skill_tier": idx.skills["verify-checkout"].tier,
            "completed": result.completed,
            "plan_versions": result.plan_versions,
            "handbacks": len(result.handbacks),
            "parallel_reviews": len(reviews),
            "verifier_state": verifier_state,
            "walkthrough_exists": walk_path.exists(),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Mini-Antigravity runnable architecture harness")
    parser.add_argument("--demo", action="store_true", help="Run zero-API-key end-to-end architecture walkthrough")
    args = parser.parse_args()
    if args.demo:
        run_demo()
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
