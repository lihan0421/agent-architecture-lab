# ⚡ OpenAI Codex CLI (`codex-rs`) 架构深度拆解与手搓实战

本子项目基于公开仓库 [`openai/codex`](https://github.com/openai/codex/tree/968b740)（验证快照 **`968b740`**，2026-12-24，Rust Edition 2024，**177 个 Cargo Workspace Crate**，**6,727 个 `.rs` 文件**）完成一线源码拆解，并配套 **18 张 2x Retina 高清架构图** 与 **零第三方依赖可运行的 `mini_codex/` Python 实战框架**。

## 目录结构

- `chapters/`：前言 + 10 章深度中文教程（`00-preface.md` ~ `10-build-your-own-mini-codex.md`）
- `assets/diagrams/`：18 张 2x Retina 高清 PNG 架构信息图（由 `scripts/render_diagrams.py` 调用 `../shared/diagram_kit.py` 生成）
- `mini_codex/`：7 模块纯标准库 Python 实现，复刻 SQ/EQ、V4A 原子补丁、ExecPolicy、Guardian 与 JSONL Rollout
- `tests/test_mini_codex.py`：14 项行为契约单元测试
- `CODEX_DEEP_DIVE.md` / `index.html`：由 `../shared/build_book.py` 编译的单页合集与零 CDN 交互式电子书

## 快速体验

```bash
cd 02-openai-codex

# 1. 运行 14 项行为契约测试
python3 -m unittest discover -s tests -q

# 2. 运行零 API Key 端到端演示
python3 -m mini_codex.cli --demo

# 3. 接 OpenAI 兼容端点启动交互 REPL
OPENAI_API_KEY="sk-..." python3 -m mini_codex.cli --workspace /path/to/repo
```

## 核心源码验证锚点

- Workspace 与 17 个扩展包：[`codex-rs/Cargo.toml`](https://github.com/openai/codex/blob/968b740/codex-rs/Cargo.toml)
- SQ/EQ 队列与核心协议：[`core/src/session/submission.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/core/src/session/submission.rs)、[`protocol/src/protocol.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/protocol/src/protocol.rs)
- V4A 补丁与 4 级匹配：[`apply-patch/src/parser.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/apply-patch/src/parser.rs)、[`seek_sequence.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/apply-patch/src/seek_sequence.rs)
- 原生沙箱与策略：[`sandboxing/src/seatbelt_base_policy.sbpl`](https://github.com/openai/codex/blob/968b740/codex-rs/sandboxing/src/seatbelt_base_policy.sbpl)、[`linux-sandbox/src/seccomp.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/linux-sandbox/src/seccomp.rs)、[`execpolicy-rules/src/decision.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/execpolicy-rules/src/decision.rs)
- Code Mode 与 Guardian：[`code-mode-runtime/src/v8_init.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/code-mode-runtime/src/v8_init.rs)、[`guardian-context/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/guardian-context/src/lib.rs)、[`ext/guardian-v3/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/ext/guardian-v3/src/lib.rs)
- App-Server 与多智能体：[`app-server-protocol/src/rpc.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/app-server-protocol/src/rpc.rs)、[`agent-graph-store/src/store.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/agent-graph-store/src/store.rs)、[`agent-message-board-host/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/agent-message-board-host/src/lib.rs)
- 扩展、持久化与凭据：[`hooks/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/hooks/src/lib.rs)、[`ext/memories/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/ext/memories/src/lib.rs)、[`rollout/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/rollout/src/lib.rs)、[`keyring-store/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/keyring-store/src/lib.rs)
