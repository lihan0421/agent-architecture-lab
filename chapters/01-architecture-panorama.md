# 第 1 章：全局架构全景与三大设计铁律

> **本章一句话心智模型**：Hermes Agent 不是「一个大模型 + 几个脚本工具」的玩具，而是一套围绕 **「窄腰核心、字节稳定缓存、闭环自进化、一核多端」** 建造的通用 Agent 操作系统。

很多开发者在读一个超过 3,000 个文件的开源项目时，最大的恐惧是「迷失在目录树里」。这一章我们不钻任何函数细节，先用三张高清全景图建立你的 **上帝视角**：它由哪几层拼成？是什么纪律让它越长越大却没有烂掉？同一颗大脑又是怎么同时驱动 6 类完全不同的交互界面的？

---

## 1.1 Hermes Agent v1.0.6 全局架构全景

![Hermes Agent v1.0.6 全局架构全景与 10 章学习路线图](../assets/diagrams/01-hermes-panorama.png)

如图 01 所示，整个 Hermes Agent 可以清晰地拆为 **「一条主链路脊柱（A）」** 和 **「三个纵向/横向支撑域（B/C/D）」**：

### A. 主链路运行时脊柱（Ch.1 ~ Ch.5）

这是用户发出一条消息后，请求垂直穿透的 5 层主干：

1. **交互入口与多端外壳（第 8 章）**：包括本地命令行 REPL（`cli.py`，1,852 行）、终端全屏 UI（`ui-tui/` + `tui_gateway/`）、Electron 桌面应用（`apps/desktop/`）、Web 控制台（`web/`，直接内嵌真实 TUI）、IDE 编辑器协议服务（`acp_adapter/`），以及连接 21 个聊天平台的消息网关（`gateway/`）。所有外壳都非常「薄」——它们只负责收消息、鉴权、渲染输出。
2. **执行内核（第 3 章）**：以 `run_agent.py`（1,644 行）作为对外门面（Facade），以 `agent/conversation_loop.py`（2,000 行）和 **43 个单职责 `agent/turn_*.py` 阶段模块** 作为核心引擎，控制预检、装配、调用重试、工具派发、压缩、终止门控与宽限轮收尾。
3. **上下文与缓存引擎（第 4 章）**：围绕 `agent/prompt_builder.py`、`agent/prompt_caching.py` 与 `agent/conversation_compression.py` 构建。它的核心任务是一对矛盾体——**平时拼命锁死前缀保住 KV-Cache，快爆窗时又必须安全无损地折叠历史**。
4. **工具与沙箱执行面（第 5 章）**：由 `tools/registry.py`（1,200 行）和 `tools/toolsets.py`（1,178 行）统管 300 个工具模块，向上连接 BM25 `tool_search` 与动态 Schema 重写器，向下接入 7 种终端后端（local/docker/ssh/modal/daytona/vercel_sandbox/device）、Python Kernel RPC（`execute_code`）、MCP 客户端以及视觉历史预算控制。
5. **模型协议与双路由层（第 2 章）**：通过 `providers/base.py` 的 `ProviderProfile` 声明式插件（37 个内置模型插件），把 OpenAI Chat Completions、Responses API（Codex）、Anthropic 原生协议、Bedrock、Vertex 全部归一化；并通过 `agent/auxiliary_client.py` 把昂贵的主推理模型与廉价的辅任务模型（压缩、标题、视觉、Curator）彻底分开。

### B. 存储与闭环自学习引擎（Ch.6）

Hermes 最不同于「一次性会话工具」的护城河就在这里：

- **持久化层**：`persistence/`（189 个文件）用领域 `Protocol` 契约隔离开 SQLite 驱动；生产后端采用 WAL 模式（`SCHEMA_VERSION = 35`），支持 `system_prompts` 哈希去重与 **SQLite FTS5 跨会话全文检索**。
- **自学习闭环**：长期事实与用户偏好写入 `MEMORY.md` / `USER.md`，可复用的操作规程（SOP）由 Agent 自主写成 `SKILL.md`（遵循 `agentskills.io` 规范），并由后台 `agent/curator.py` 跟踪 `.usage.json` 使用度，执行「活跃 → 陈旧 → 归档」的生命周期治理与快照回滚。

### C. 多 Agent 编排与定时调度（Ch.7 ~ Ch.8）

- **子代理委派（`agent/subagents/`）**：主 Agent 可通过 `delegate_task` 派出隔离上下文的 `leaf`（叶子工人）或受深度限制的 `orchestrator`（嵌套主管），把探索噪音消化在子会话里，只回收高密度摘要。
- **无人值守与租户隔离**：`cron/`（71 个文件）负责定时日报与巡检；`agent/secret_scope.py` 用 Python `ContextVars` 实现 Fail-Closed 的多 Profile 密钥隔离。

### D. 护城河与质量验证（Ch.8 ~ Ch.10）

- 靠 `scripts/boundary_lint.py` 锁死 Core 与插件的依赖边界；靠 `tests/ci/test_prompt_surface.py` 锁死默认 Prompt 面积不偷涨；靠 `evals/`（178 个文件、50 个子目录）运行真模型探针和 A/B 回归。
- 而在本教程的第 9~10 章，我们会把 Hermes 与 Pi v1.8.0 横向对比，并亲手跑通浓缩精华后的 `mini_hermes/`。

---

## 1.2 三大架构铁律：为什么 Hermes 不会越改越烂？

很多自研 Agent 在做到 1 万行代码后就陷入「修一个 Bug 冒出三个、改一条 Prompt 成本翻倍」的泥潭。Hermes 在根目录 `AGENTS.md` 中把三条顶层架构纪律写成了 **可被 CI 自动拒绝合并的硬规则**。

![Hermes Agent 三大架构铁律与静态护栏](../assets/diagrams/02-design-principles.png)

### 铁律一：窄腰核心（The core is a narrow waist; capability lives at the edges）

为什么不能把每个好用的新工具都直接塞进 Core？Hermes 的源码注释说得极其直白：

> *Every model tool is sent on every API call, so the bar for a new core tool is high. New capability should arrive as a CLI command + skill, a service-gated tool, or a plugin — not as core surface.*

我们来算一笔工程账：假设一个工具的 JSON Schema 占 250 Tokens，而你的 Agent 默认带了 30 个核心工具，那么 **用户甚至还没说「你好」，每轮 API 请求就已经背负了 7,500 Tokens 的固定税收**。更糟的是，工具越多，模型选错工具或产生参数幻觉的概率呈超线性上升。

因此 Hermes 采取了类似互联网 TCP/IP 的「沙漏架构」——**腰部极窄（只放最基本的文件、补丁、搜索、终端、技能、委派原语），边缘极宽（通过 CLI、Skill、插件、MCP 无限扩展）**。为了防止开发者「顺手塞一个工具」，Hermes 甚至写了一个快照守卫测试 `tests/ci/test_prompt_surface.py`：任何修改默认 System Prompt 或 `tools[]` 的 PR，只要没重新生成并提交 `tests/fixtures/prompt_surface/` 快照（且获得 `hermes-agent-core` 批准），CI 直接亮红灯。

### 铁律二：Prompt Cache 神圣不可破坏（Per-conversation prompt caching is sacred）

这是从 Demo 跨入生产级 Agent 最容易忽略的成本生死线。现代大模型（Anthropic / OpenAI / DeepSeek / Qwen 等）都提供了 Prefix KV-Cache：只要你请求开头的字节序列与上一轮完全一致，缓存命中的输入 Token 价格通常会降到原价的 **1/10 ~ 1/5**，首字延迟（TTFT）也大幅下降。

反过来，**如果你在会话第 15 轮往 System Prompt 里悄悄塞了一句「当前时间：15:42:10」或重新加载了一次 `MEMORY.md`，前面 15 轮积累的 60,000 个 Token 缓存会瞬间全部作废！**

Hermes 对此立下了三条铁血规则：

1. **System Prompt 在整场会话生命周期内字节级稳定**（我们会在第 4 章看到它连子目录的 `AGENTS.md` 都宁愿附在 `tool` 返回体里，也不肯碰 System Prompt 一根寒毛）。
2. **任何改变 System Prompt 状态的斜杠命令（如安装新技能）默认延迟到下一会话生效**；只有用户显式传入 `--now`（如 `/skills install --now`）才允许当场重建。
3. **唯一被官方特许打破前缀缓存的操作只有上下文压缩（Compaction）**——因为不压缩就会直接爆窗报错，两害相权取其轻。

### 铁律三：Footprint Ladder（扩展足迹阶梯）

当你想给 Agent 加一个新能力时，Hermes 强制要求评审者按 **从 L1 到 L6 的阶梯** 逐级往下问「能不能在更外层解决？」：

| 层级 | 扩展手段 | 对 Core 的侵入度 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **L1** | 扩展现有代码 / 已有工具参数 | 几乎为 0 | 已有能力的小幅增强 |
| **L2** | **CLI 命令 + `SKILL.md` 技能** | **0（零核心 Schema 增长）** | 90% 的垂直领域工作流（如部署、查询、PDF 处理） |
| **L3** | Service-Gated 工具（`check_fn`） | 极低（未配置时不可见） | 需要特定服务密钥或本地守护进程的能力 |
| **L4** | 独立 Plugin（`ctx.register_tool`） | 0（边界受 `boundary_lint` 保护） | 第三方集成、团队私有工具 |
| **L5** | Catalog MCP Server | 0（进程/协议隔离） | 已有成熟 MCP 生态的外部系统 |
| **L6** | **新增 Core Tool** | **最高（需 core 批准快照）** | 基础性、广谱刚需、无法由终端+文件+技能组合实现 |

> **给自研开发者的避坑建议**：如果你正在自己做 Code Agent 或通用 Agent，第一天就把 **L2（CLI + `SKILL.md`）** 当成默认扩展方式！你会惊讶地发现，模型读懂一个写好的 CLI 工具帮助文档 + 50 行 `SKILL.md` 的成功率，往往比你手写 15 个细碎的 JSON Tool Schema 更高，而且几乎零固定 Token 税。

### 把纪律变成 CI 规则，而不是口号

光靠文档里的「请大家注意」是管不住大型开源项目的。Hermes 把架构纪律直接写进了静态检查脚本（运行 `python scripts/check` 或 `just check`）：

- **`HX001`**：严禁硬编码 `~/.hermes` 路径，必须统一调用 `get_hermes_home()`（代码路径）或 `display_hermes_home()`（展示文本），确保多 Profile 互不干扰。
- **`HX002 / HX004 / HX005 / HX012`**：回合外回调、定时器、后台线程、RPC 方法必须显式绑定所属 Profile Scope，杜绝隐式读取启动进程的 `os.environ`。
- **`HX003`**：严禁通过 `argv` 子串猜进程身份，必须调用 `gateway.status.looks_like_gateway_command_line` 等标准判定函数。
- **`HX017`**：INFO 及以上日志严禁打印用户正文、邮箱、手机号、昵称（因为日志会随 `hermes debug share` 上传排障）。
- **`scripts/boundary_lint.py`**：禁止 Core 代码 import 任何具体的捆绑插件，插件也只能依赖发布的 `hermes_cli/data/plugin_api.json`。

---

## 1.3 一核多端拓扑：One Core, Many Surfaces

![一核多端拓扑：One Core, Many Surfaces](../assets/diagrams/03-one-core-many-surfaces.png)

如果一个 Agent 最开始只写了 CLI 版本，后来想加桌面端和微信/Telegram 机器人，新手最容易犯的架构错误就是「在 CLI 里调一次 LLM、在 Bot 里再复制粘贴一套 Agent Loop」。三个月后，两边对 `/compress`、工具权限、流式回调、记忆写入的理解就彻底分裂了。

Hermes 的做法是 **「一核多端（One Core, Many Surfaces）」**：

- **唯一大脑**：CLI、TUI、Electron Desktop、Web Dashboard、IDE ACP、以及 21 个聊天平台，底层全部实例化同一个 `AIAgent` 核心，只是传入不同的 `platform` 标识（如 `"cli"`、`"telegram"`、`"desktop"`、`"cron"`）和表面适配器。
- **共享业务解析器**：例如 `/compress` 全部收敛到 `agent/conversation_compression_manual.py::compress_now()`；`/goal` 全部收敛到 `hermes_cli/goal_command.py::dispatch_goal_command()`。前端各端只负责解析自己的命令行参数、鉴权和渲染最终文本，**绝不允许再写第二套解析器**。
- **Web 面板直接内嵌真实 TUI**：非常有意思的工程克制——Hermes 的 `web/` 控制台并没有重新用 React 写一套聊天气泡去同步所有斜杠命令和审批状态，而是直接内嵌了真实的 TUI 终端体验，从根源上消灭了 UI 特性漂移。
- **Client 与 Backend 彻底解耦**：Hermes Desktop 可以连接四种后端——① 本地拉起子进程、② SSH 远端主机、③ URL + Token 直连、④ Hermes Cloud。因此，**不要假设「后端进程里有 `HERMES_DESKTOP=1` 环境变量就等于用户在用桌面 GUI」**（详情见第 5 章的 Session-Scoped Surface Gate）。

---

## 1.4 真实目录导览：打开源码该从哪 6 个文件看起？

如果你打算跟着本教程直接打开 [`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63) 读源码，下面是最省力的「黄金阅读顺序」：

```text
hermes-agent/
├── run_agent.py                      # ① 入口门面：AIAgent 类组装与对外接口
├── agent/conversation_loop.py        # ② 执行心脏：run_conversation() 主循环骨架
├── agent/prompt_caching.py           # ③ 成本防线：KV-Cache 断点规划与 Copy-on-Write
├── providers/base.py                 # ④ 模型协议：ProviderProfile 声明式插件基类
├── tools/registry.py                 # ⑤ 工具中枢：注册、check_fn 租户缓存与错误截断
├── persistence/sqlite/_schema_ddl.py # ⑥ 状态账本：SQLite Schema v35 与谱系 SQL
└── gateway/platforms/base.py         # ⑦ 网关防线：双重守卫与多平台适配器基类
```

---

## 1.5 本章架构边界与可抄作业清单

### 架构边界（Hermes 明确「不做」的事）

- **不在 Core 里内置具体第三方产品**：独立产品能力一律以外部插件仓库发布，不污染核心树。
- **不把非密钥配置放进 `.env`**：`.env` 只存放 API Key / Token / 密码；所有行为开关必须进 `config.yaml`。
- **不静默吞掉架构腐化**：通过 `just check`、工具发现检查、边界 Lint 与 Prompt 面积快照将违规扼杀在 PR 阶段。

### 可抄作业清单（做自己的 Agent 时立刻能用）

- [ ] 第一天就确定你的 **窄腰工具集**（Code Agent 核心 5 件套：`read_file`、`patch_file`、`write_file`、`search_files`、`run_terminal`），不要一上来堆 30 个工具。
- [ ] 把 **System Prompt 字节稳定** 写进第一条单元测试（直接校验多轮间 SHA-256 不变）。
- [ ] 用 **L2（CLI + `SKILL.md`）** 替代「动不动加新 Tool」。
- [ ] 如果未来计划支持 2 个以上入口（例如 CLI + 飞书/Telegram），把 Loop 和斜杠指令解析放在无 UI 依赖的核心包里，UI 只做薄壳。
