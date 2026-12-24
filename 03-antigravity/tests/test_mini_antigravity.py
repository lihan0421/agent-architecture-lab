"""Behaviour-contract unit tests for Mini-Antigravity (zero third-party dependencies)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from mini_antigravity.artifacts import ArtifactStore, ChecklistItem, FeedbackGateError
from mini_antigravity.cli import run_demo
from mini_antigravity.customizations import SkillItem, discover_customizations
from mini_antigravity.hooks_policy import HookDecision, HookRegistry, PermissionEngine
from mini_antigravity.orchestrator import OrchestratorEngine, Plan, PlanStep
from mini_antigravity.workflow import MaxNestingDepthError, SubagentRunner, SwarmBoard, parallel, pipeline


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class TestMiniAntigravityContracts(unittest.TestCase):
    def test_01_five_tier_precedence_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            ws = root / "services" / "api"
            (root / ".git").mkdir(parents=True)
            ws.mkdir(parents=True)

            # Shared repo personal folder config (Tier 1)
            _write(root / ".gemini" / "config.json", '{"personal_customization_dir": "people/{user}"}')
            _write(root / "people" / "alice" / ".agents" / "skills" / "deploy" / "SKILL.md", "---\nname: deploy\ndescription: alice\n---\nT1")
            _write(ws / ".agents" / "skills" / "deploy" / "SKILL.md", "---\nname: deploy\ndescription: ws\n---\nT2")
            user_cfg = Path(tmp) / "user_cfg"
            _write(user_cfg / "skills" / "deploy" / "SKILL.md", "---\nname: deploy\ndescription: cfg\n---\nT3")
            user_agents = Path(tmp) / "user_agents"
            _write(user_agents / "deploy" / "SKILL.md", "---\nname: deploy\ndescription: agents\n---\nT4")
            builtin = [SkillItem("deploy", Path("<builtin>/deploy"), "builtin", "builtin", "T5")]

            idx_alice = discover_customizations(
                ws, user_config_dir=user_cfg, user_agents_skills_dir=user_agents, builtin_skills=builtin, user_name="alice"
            )
            self.assertEqual(idx_alice.skills["deploy"].tier, "repo_personal")
            self.assertEqual(idx_alice.skills["deploy"].body, "T1")

            idx_bob = discover_customizations(
                ws, user_config_dir=user_cfg, user_agents_skills_dir=user_agents, builtin_skills=builtin, user_name="bob"
            )
            self.assertEqual(idx_bob.skills["deploy"].tier, "workspace")
            self.assertEqual(idx_bob.skills["deploy"].body, "T2")

    def test_02_resolved_path_deduplication_via_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / ".git").mkdir(parents=True)
            real_rule = root / "AGENTS.md"
            _write(real_rule, "# Shared Rule\nNever break contracts.\n")
            alias_dir = root / ".agents"
            alias_dir.mkdir(parents=True)
            symlink_path = alias_dir / "AGENTS.md"
            os.symlink(real_rule, symlink_path)

            idx = discover_customizations(root)
            self.assertEqual(len(idx.rules), 1)
            self.assertEqual(idx.rules[0].path, real_rule.resolve())

    def test_03_progressive_disclosure_skill_body_lazy_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / ".git").mkdir(parents=True)
            secret_body = "VERY_LONG_SKILL_BODY_SHOULD_NOT_LOAD_EARLY"
            _write(root / ".agents" / "skills" / "migrate" / "SKILL.md", f"---\nname: migrate\ndescription: Run DB migrations.\n---\n{secret_body}\n")

            idx = discover_customizations(root)
            ctx_idle = idx.build_prompt_context(activated_skills=[])
            self.assertEqual(len(ctx_idle["skill_index"]), 1)
            self.assertEqual(ctx_idle["activated_skill_bodies"], {})

            ctx_active = idx.build_prompt_context(activated_skills=["migrate"])
            self.assertIn("migrate", ctx_active["activated_skill_bodies"])
            self.assertIn(secret_body, ctx_active["activated_skill_bodies"]["migrate"])

    def test_04_rules_always_on_vs_model_decision_glob_manual(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / ".git").mkdir(parents=True)
            rdir = root / ".agents" / "rules"
            _write(rdir / "always.md", "---\ntrigger: always_on\ndescription: always\n---\nAlways body")
            _write(rdir / "model.md", "---\ntrigger: model_decision\ndescription: SQL rule\n---\nSQL body")
            _write(rdir / "proto.md", "---\ntrigger: glob\nglobs: \"*.proto\"\ndescription: Proto rule\n---\nProto body")
            _write(rdir / "release.md", "---\ntrigger: manual\ndescription: Release checklist\n---\nManual body")
            _write(rdir / "invalid.md", "---\ntrigger: camelCaseInvalid\n---\nShould be discarded")

            idx = discover_customizations(root)
            names = {r.name for r in idx.rules}
            self.assertNotIn("invalid", names)

            ctx = idx.build_prompt_context(active_files=["api/user.proto"], mentioned_rules=[])
            inline_names = {r["name"] for r in ctx["inline_rules"]}
            pointer_names = {r["name"] for r in ctx["rule_pointers"]}
            self.assertEqual(inline_names, {"always", "proto"})
            self.assertEqual(pointer_names, {"model"})

            ctx_manual = idx.build_prompt_context(active_files=[], mentioned_rules=["release"])
            self.assertIn("release", {r["name"] for r in ctx_manual["inline_rules"]})

    def test_05_rules_budget_demotes_overflow_to_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / ".git").mkdir(parents=True)
            _write(root / "AGENTS.md", "A" * 400)
            _write(root / ".agents" / "rules" / "huge.md", "---\ntrigger: always_on\ndescription: Big doc\n---\n" + ("B" * 400))
            idx = discover_customizations(root)
            ctx = idx.build_prompt_context(rules_token_budget=120)
            self.assertEqual(len(ctx["inline_rules"]), 1)
            self.assertEqual(len(ctx["rule_pointers"]), 1)
            self.assertEqual(ctx["rule_pointers"][0]["reason"], "budget_demoted")

    def test_06_dual_model_orchestrator_replan_on_two_failures(self) -> None:
        perms = PermissionEngine(default_decision="allow")
        orch = OrchestratorEngine(
            planner_model="gemini-4-neon",
            executor_model="gemini-helium",
            permissions=perms,
            review_interval=0,
            max_consecutive_failures=2,
        )
        attempts = {"S1": 0}

        def planner(goal: str, prev: Plan | None, reason: str) -> Plan:
            if prev is None:
                return Plan(
                    title="Test Plan",
                    goal=goal,
                    steps=[
                        PlanStep("S1", "Flaky step", "command", "make test", "run_command"),
                        PlanStep("S2", "Finish", "command", "echo ok", "run_command"),
                    ],
                )
            return Plan(
                title=prev.title,
                goal=prev.goal,
                steps=[
                    PlanStep("S1-fixed", "Fixed step 1", "command", "echo fixed1", "run_command"),
                    PlanStep("S2-fixed", "Fixed step 2", "command", "echo fixed2", "run_command"),
                ],
                version=prev.version,
            )

        def executor(step: PlanStep) -> tuple[bool, str]:
            if step.id in ("S1", "S2"):
                attempts[step.id] = attempts.get(step.id, 0) + 1
                return False, "AssertionError"
            return True, "ok"

        p = orch.create_plan("Fix build", planner)
        res = orch.run("Fix build", p, planner, executor)
        self.assertTrue(res.completed)
        self.assertGreaterEqual(res.plan_versions, 2)
        self.assertEqual(len(res.handbacks), 1)
        self.assertIn("2 consecutive failures", res.handbacks[0]["reason"])

    def test_07_hook_pre_tool_blocking_and_post_tool_auditing(self) -> None:
        hooks = HookRegistry()
        audited: list[str] = []
        hooks.register(
            "deny-rm",
            "PreToolUse",
            lambda tool, args, _: HookDecision(False, "Dangerous command") if "rm -rf" in args.get("cmd", "") else HookDecision(True),
            matcher="run_command",
        )
        hooks.register("audit", "PostToolUse", lambda tool, args, res: audited.append(f"{tool}:{res}"), matcher="*")

        blocked = hooks.run_pre_tool("run_command", {"cmd": "rm -rf /"})
        self.assertFalse(blocked.allowed)
        self.assertEqual(blocked.hook_name, "deny-rm")

        allowed = hooks.run_pre_tool("run_command", {"cmd": "pytest -q"})
        self.assertTrue(allowed.allowed)
        hooks.run_post_tool("run_command", {"cmd": "pytest -q"}, "PASS")
        self.assertEqual(audited, ["run_command:PASS"])

    def test_08_permission_engine_precedence_and_implicit_rules(self) -> None:
        engine = PermissionEngine(default_decision="ask")
        engine.add_rule("command(*)", "ask")
        engine.add_rule("command(git)", "allow")
        engine.add_rule("command(git push --force)", "deny")
        engine.add_rule("write_file(/repo/src)", "allow")
        engine.add_rule("read_file(/repo/src/secrets)", "deny")

        # Precedence: Deny > Ask > Allow
        self.assertEqual(engine.evaluate("command", "git status").decision, "ask")
        self.assertEqual(engine.evaluate("command", "git push --force").decision, "deny")
        # Implicit: allow write_file implies read_file
        self.assertEqual(engine.evaluate("read_file", "/repo/src/app.py").decision, "allow")
        # Implicit: deny read_file implies deny write_file
        self.assertEqual(engine.evaluate("write_file", "/repo/src/secrets/key.pem").decision, "deny")

    def test_09_artifact_store_approval_gate_and_checklist_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ArtifactStore(Path(tmp), require_plan_approval=True)
            store.write_implementation_plan(
                title="Add Endpoint",
                goal="Expose GET /health",
                steps=[ChecklistItem("T1", "Write route"), ChecklistItem("T2", "Add test")],
            )
            with self.assertRaises(FeedbackGateError):
                store.ensure_plan_approved()

            store.add_comment("implementation_plan.md", "T1", "Return JSON status ok")
            store.approve_plan("LGTM")
            store.ensure_plan_approved()

            store.update_step("T1", "done", "Added /health")
            plan_text = store.plan_path.read_text(encoding="utf-8")
            self.assertIn("APPROVED (LGTM)", plan_text)
            self.assertIn("[x] **T1**: Write route — Added /health", plan_text)

            walk = store.write_walkthrough(
                title="Walkthrough",
                summary="Added /health endpoint",
                changes=["app.py: added route"],
                tests_run=["unittest"],
                validation_output="OK",
            )
            self.assertTrue(walk.exists())
            self.assertIn("Validation Results", walk.read_text(encoding="utf-8"))

    def test_10_parallel_preserves_order_and_pipeline_runs_sequentially(self) -> None:
        nums = [3, 1, 4, 1, 5]
        out = parallel(nums, lambda x: x * 10)
        self.assertEqual(out, [30, 10, 40, 10, 50])

        order: list[int] = []
        seq_out = pipeline([1, 2, 3], lambda x: (order.append(x), x + 100)[1])
        self.assertEqual(order, [1, 2, 3])
        self.assertEqual(seq_out, [101, 102, 103])

    def test_11_subagent_context_isolation_and_depth_limit(self) -> None:
        runner = SubagentRunner(max_depth=10)
        res = runner.spawn("research", "find main", lambda p, ctx: len(ctx), depth=10)
        self.assertEqual(res.output, 0)
        self.assertTrue(res.isolated_context)
        with self.assertRaises(MaxNestingDepthError):
            runner.spawn("overflow", "too deep", lambda p, ctx: None, depth=11)

    def test_12_swarm_board_mentions_auto_wake_and_kill(self) -> None:
        board = SwarmBoard("refactor-swarm")
        board.add_member("coord", "Coordinator", state="active")
        board.add_member("parser", "Parser", state="waiting")
        board.add_member("verifier", "Verifier", state="waiting")
        board.add_member("retired", "Old", state="killed")

        msg = board.post("coord", "@parser @verifier @retired Start phase 1")
        self.assertEqual(board.members["parser"].state, "active")
        self.assertEqual(board.members["verifier"].state, "active")
        self.assertEqual(board.members["retired"].state, "killed")
        self.assertEqual(len(board.unread_for("parser")), 1)
        self.assertEqual(len(board.unread_for("retired")), 0)
        self.assertEqual(msg.seq, 1)

    def test_13_cli_demo_end_to_end(self) -> None:
        summary = run_demo()
        self.assertEqual(summary["winning_skill_tier"], "workspace")
        self.assertTrue(summary["completed"])
        self.assertGreaterEqual(summary["plan_versions"], 2)
        self.assertEqual(summary["parallel_reviews"], 3)
        self.assertEqual(summary["verifier_state"], "active")
        self.assertTrue(summary["walkthrough_exists"])


if __name__ == "__main__":
    unittest.main()
