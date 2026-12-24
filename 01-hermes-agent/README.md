# 一文读懂 Hermes Agent 架构设计：从源码拆解到亲手构建通用 & Code Agent（v2.0）

![封面横幅](assets/diagrams/00-cover.png)

> 🌐 **在线交互阅读站（推荐）**：**[https://lihan0421.github.io/agent-architecture-lab/01-hermes-agent/](https://lihan0421.github.io/agent-architecture-lab/01-hermes-agent/)**（含左侧目录、滚动高亮、实时搜索、点击放大 2x 高清架构图灯箱、代码一键复制、亮/暗主题切换）
> 📖 **GitHub 单页长文直读**：[`HERMES_AGENT_DEEP_DIVE.md`](HERMES_AGENT_DEEP_DIVE.md)

这是一套基于官方源码 [`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63)（`v1.0.6`，commit `04033c29c63`）编写的 **v2.0 深度易懂典藏版教程**：**12 章 + 导读 + 30 张 2x Retina 多样化高清配图 + 大量白话类比与真实消息 JSON 演变 + 纯标准库可运行的 `Mini-Hermes` 实战框架**。

## 快速导航

| 交付物 | 路径 | 说明 |
| :--- | :--- | :--- |
| **交互式网页阅读站（推荐）** | [在线浏览](https://lihan0421.github.io/agent-architecture-lab/01-hermes-agent/) / [`index.html`](index.html) / [`site/index.html`](site/index.html) | 零 CDN 依赖；左侧目录、滚动高亮、实时搜索、点击放大 2x 图灯箱、一键复制代码、亮/暗主题 |
| **一镜到底单页典藏版** | [`HERMES_AGENT_DEEP_DIVE.md`](HERMES_AGENT_DEEP_DIVE.md) | 全部 12 章 + 导读 + 总目录 + 30 张配图合并版 |
| **分章源文件** | [`chapters/`](chapters/) | `00-preface.md` ~ `12-build-your-own-mini-hermes.md`（共 13 篇） |
| **30 张高清架构图** | [`assets/diagrams/`](assets/diagrams/) | 2880px 宽 2x Retina PNG，含泳道时序图、消息压缩前后对比图、文件编辑流水线、双向 JSON-RPC 与 7 步演进图 |
| **可运行实战框架** | [`mini_hermes/`](mini_hermes/) | 8 模块零第三方依赖纯 Python 标准库实现 |
| **自动化契约测试** | [`tests/test_mini_hermes.py`](tests/test_mini_hermes.py) | 11 项行为不变量测试，秒级验证全链路 |

## 30 秒运行 `Mini-Hermes`

```bash
# 1. 运行全部 11 项行为契约测试
python3 -m unittest discover -s tests -v

# 2. 零 API Key 体验 Code Agent 完整剧本
python3 -m mini_hermes.cli --demo code

# 3. 零 API Key 体验通用 Agent 完整剧本
python3 -m mini_hermes.cli --demo general

# 4. 接任意 OpenAI 兼容模型开聊
export DEEPSEEK_API_KEY="sk-..."
python3 -m mini_hermes.cli --mode code --base-url "https://api.deepseek.com/v1" --model "deepseek-chat" --api-key-env DEEPSEEK_API_KEY
```

## 12 章完整目录

- [导读：为什么读完这篇，你就能亲手造出一个真正能用的 Agent？](chapters/00-preface.md)
- [第 1 章：全局架构全景与一次真实任务的 12 步之旅](chapters/01-architecture-panorama.md)（含 12 步泳道时序图）
- [第 2 章：模型接入与双路由协议层](chapters/02-providers-and-transports.md)
- [第 3 章：`AIAgent` 与 43 阶段 Turn Loop 执行内核](chapters/03-agent-core-and-turn-loop.md)
- [第 4 章：上下文工程、Prompt Cache 保鲜与两层压缩引擎](chapters/04-context-caching-and-compression.md)（含 `messages[]` 压缩前后对比图）
- [第 5 章：Code Agent 的两把手术刀 —— 文件精准编辑引擎与循环护栏](chapters/05-code-editing-and-tool-guardrails.md)（v2.0 新增）
- [第 6 章：工具生态、终端沙箱、`execute_code` RPC 与浏览器 / 桌面外延](chapters/06-tools-sandbox-and-code-exec.md)（含 Browser CDP / CUA / RL 图）
- [第 7 章：存储契约与闭环自学习引擎（SQLite FTS5 · Memory · Skills · Curator）](chapters/07-memory-skills-and-persistence.md)
- [第 8 章：多 Agent 编排与子代理委派](chapters/08-subagents-and-orchestration.md)
- [第 9 章：多端接入、消息网关双守卫与流式交付契约](chapters/09-surfaces-gateway-and-streaming.md)（v2.0 独立新章，含双向 JSON-RPC 图）
- [第 10 章：多租户隔离、Cron 定时、插件边界、Eval 与 RL 轨迹工程](chapters/10-isolation-cron-plugins-evals-rl.md)（v2.0 独立新章）
- [第 11 章：巅峰横评（Hermes v1.0.6 vs Pi v1.8.0）与 12 条黄金设计模式](chapters/11-hermes-vs-pi-and-design-patterns.md)
- [第 12 章：手把手从 30 行裸循环造出你的 `Mini-Hermes`](chapters/12-build-your-own-mini-hermes.md)（Stage 0 → Stage 7 渐进实战）

## 重新构建

```bash
python3 scripts/render_diagrams.py   # 重新渲染全部 30 张 2x Retina 架构图
python3 ../shared/build_book.py --project-dir . --title "Hermes Agent v1.0.6 深度拆解" --brand "☤ Hermes Agent v1.0.6" --out-md HERMES_AGENT_DEEP_DIVE.md --github-url https://github.com/lihan0421/agent-architecture-lab/tree/main/01-hermes-agent        # 重新编译单页 Markdown、根目录 index.html 与 site/index.html
```
