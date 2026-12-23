# 一文读懂 Hermes Agent 架构设计：从源码拆解到亲手构建通用 & Code Agent

![封面横幅](assets/diagrams/00-cover.png)

> 🌐 **在线交互阅读站（推荐）**：**[https://lihan0421.github.io/hermes-agent-tutorial/](https://lihan0421.github.io/hermes-agent-tutorial/)**（含左侧目录、滚动高亮、实时搜索、点击放大 2x 架构图灯箱、代码一键复制、亮/暗主题切换）
> 📖 **GitHub 单页长文直读**：[`HERMES_AGENT_DEEP_DIVE.md`](HERMES_AGENT_DEEP_DIVE.md)

这是一套基于官方源码 [`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63)（`v1.0.6`，commit `04033c29c63`）编写的**深度架构拆解与手搓实战教程**，旨在帮你从底层原理到工程细节彻底掌握现代 Agent Harness，并亲手跑通、扩展出属于自己的 **Code Agent** 或 **通用 Agent**。

## 快速导航

| 交付物 | 路径 | 说明 |
| :--- | :--- | :--- |
| **交互式网页阅读站（推荐）** | [在线浏览](https://lihan0421.github.io/hermes-agent-tutorial/) / [`index.html`](index.html) / [`site/index.html`](site/index.html) | 零 CDN 依赖；含左侧目录、滚动高亮、实时搜索、点击放大 2x 架构图、代码一键复制、亮/暗主题切换 |
| **一镜到底单页典藏版** | [`HERMES_AGENT_DEEP_DIVE.md`](HERMES_AGENT_DEEP_DIVE.md) | 全部 10 章 + 总目录 + 24 张配图合并为一份 Markdown |
| **分章源文件** | [`chapters/`](chapters/) | `00-preface.md` ~ `10-build-your-own-mini-hermes.md` |
| **24 张高清架构图** | [`assets/diagrams/`](assets/diagrams/) | 2880px 宽 2x Retina PNG（由 `scripts/render_diagrams.py` 调用 Headless Chrome 生成） |
| **可运行实战框架** | [`mini_hermes/`](mini_hermes/) | 8 模块零第三方依赖纯 Python 标准库实现，覆盖缓存锁定、双阶段压缩、FTS5、SKILLS、双模式工具集与隔离 `leaf` 子代理 |
| **自动化契约测试** | [`tests/test_mini_hermes.py`](tests/test_mini_hermes.py) | 11 项行为不变量测试，秒级验证全链路 |

## 30 秒运行 `Mini-Hermes`

```bash
# 1. 运行全部 11 项行为契约测试
python3 -m unittest discover -s tests -v

# 2. 零 API Key 体验 Code Agent 完整剧本（搜索 -> 读代码 -> 复现失败 -> Patch 修复 -> 复测通过 -> 沉淀 SKILL.md）
python3 -m mini_hermes.cli --demo code

# 3. 零 API Key 体验通用 Agent 完整剧本（USER.md -> FTS5 检索 -> 隔离 leaf 子代理 -> MEMORY.md）
python3 -m mini_hermes.cli --demo general

# 4. 接任意 OpenAI 兼容模型开聊
export DEEPSEEK_API_KEY="sk-..."
python3 -m mini_hermes.cli --mode code --base-url "https://api.deepseek.com/v1" --model "deepseek-chat" --api-key-env DEEPSEEK_API_KEY
```

## 章节目录

- [导读：为什么要拆解 Hermes Agent](chapters/00-preface.md)
- [第 1 章：全局架构全景与三大设计铁律](chapters/01-architecture-panorama.md)
- [第 2 章：模型接入与双路由协议层](chapters/02-providers-and-transports.md)
- [第 3 章：`AIAgent` 与 43 阶段 Turn Loop 执行内核](chapters/03-agent-core-and-turn-loop.md)
- [第 4 章：上下文工程、Prompt Cache 保鲜与两层压缩引擎](chapters/04-context-caching-and-compression.md)
- [第 5 章：工具系统、六大终端沙箱、`execute_code` RPC 与多模态预算](chapters/05-tools-sandbox-and-code-exec.md)
- [第 6 章：持久化存储契约与闭环自学习引擎](chapters/06-memory-skills-and-persistence.md)
- [第 7 章：多 Agent 编排与子代理委派](chapters/07-subagents-and-orchestration.md)
- [第 8 章：消息网关、流式契约、Cron 隔离、插件边界与 Eval 评测体系](chapters/08-surfaces-gateway-cron-isolation.md)
- [第 9 章：巅峰横评（Hermes v1.0.6 vs Pi v1.8.0）与 12 条黄金设计模式](chapters/09-hermes-vs-pi-and-design-patterns.md)
- [第 10 章：从零手搓 `Mini-Hermes` 完整实战指南](chapters/10-build-your-own-mini-hermes.md)

## 重新构建

```bash
python3 scripts/render_diagrams.py   # 重新渲染 24 张 2x Retina 架构图
python3 scripts/build_book.py        # 重新编译单页典藏版与交互网页站并校验图片引用
```
