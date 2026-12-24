# 第 6 章：多智能体编排四象限 —— Subagents、Dynamic Workflows 与 Swarm 怎么选

> **一句话心智模型**：**不要用“航母舰队”去送一封信，也不要指望一条长对话独自扛下整仓重构。Antigravity 按问题形状铺出清晰梯度：单任务小活留在 `Single Thread`；支线调研派 `Subagent`；固定批处理写 `Dynamic Workflows`（`/run-workflow`）；横向需动态对齐上 `Swarm`（`/swarm`）；纵向极难 Bug 上 `/boost`；多日大工程上 `/teamwork`。**

---

## 一、生活类比：什么时候需要“一个人”，什么时候需要“流水线”，什么时候需要“作战室”？

用软件团队干活打比方，一秒就能记住所有模式：

- **写一个小工具函数** → 一个人埋头敲完最快（**Single Thread**）。
- **边写代码边让实习生去翻文档** → 派个助手去查，查完把 5 行结论递回来，别把 500 页文档堆我桌上（**Subagent**）。
- **把公司 50 个微服务仓库全部按同一张安全清单扫一遍** → 写个脚本并发派 50 个质检员，互不聊天，每人只交一张固定格式的 JSON 体检单（**Dynamic Workflows · `/run-workflow`**）。
- **前后端 + 测试一起开发一个耦合紧密的新模块** → 进作战室拉块白板，每人领一块不冲突的文件，接口变了就在白板上 `@verifier` `@api` 对齐（**Swarm · `/swarm`**）。
- **线上偶发的诡异死锁 Bug** → 组个红蓝对抗小组，一人写修复方案、一人拼命挑刺找漏洞、反复复验直到无懈可击（**Boost · `/boost`**）。

![多智能体编排四象限](../assets/diagrams/10-multi-agent-patterns.png)

---

## 二、Custom Subagents：上下文隔离与 10 层递归红线

对照官方 [Custom subagents](https://antigravity.google/docs/subagents) 文档，主代理通过 `invoke_subagent` 派生并发后台子代理，它的核心工程不变量有四条：

1. **干净白板启动（Context Isolation）**：子代理**不继承**主代理的聊天历史，彻底避免主会话记忆污染；同样，它的搜索和工具噪音也不会挤爆主会话。
2. **三种工作区模式**：`inherit`（共用当前工作区）、`branch`（创建**隔离 Git worktree**，最适合并行改代码防冲突）、`share`（新建工作副本但共享底层仓库存储）。
3. **内置专业角色开箱即用**：`research`（只读探索）、`browser`（网页验真）、`image-generator`（按需求生图并自检最多 3 次）、`self`（主代理克隆体）。
4. **生命周期与防失控红线**：状态只有 `Running` / `Idle`（收发消息可自动唤醒并保留其先前的上下文）/ `Killed`（彻底终止并清理临时 worktree）。**严格强制最大嵌套深度 10 层**，防止无限递归耗尽资源。同时子代理自动继承父代理的沙箱与权限范围，遇到越权审批自动冒泡回主界面（CLI 按 `Alt+J` 跳转、`Ctrl+K` 就地放行）。

### 用一份 Markdown 定义自己的专业子代理

在 `.agents/agents/code-auditor.md`（或 `~/.gemini/config/agents/`）放一份带 Frontmatter 的文件即可复用：

```markdown
---
name: code-auditor
description: Specialized subagent for security audits, static analysis, and code quality reviews.
tools:
  - read_file
  - run_command
  - send_message
subagent: true
mainAgent: false
model: pro
commandExecutionPolicy: sandbox
skills:
  - skills/security-checklist
---

# System Prompt
You are an expert security auditor and code reviewer.
1. Perform thorough static analysis without altering files unless explicitly asked.
2. Flag injection flaws, unvalidated inputs, or hardcoded secrets.
```

> **官方文档已知提醒**：在自定义子代理的 `tools` 列表里填错或填了不存在的工具名，可能导致子代理启动挂起，配置时务必核对精确工具名（如 `read_file`、`edit_file`、`run_command`）。

---

## 三、Dynamic Workflows（`/run-workflow`）：把控制流还给确定性 Python 代码

很多团队做多代理工作流时，喜欢让一堆 LLM 自由“相互发消息决定下一步”。结果经常是：第 3 个代理聊跑偏了，第 7 个漏审了一个文件，整个流程不可预测、不可复现。

Antigravity 的 [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows) 走了一条极其清醒的路线：**确定性的循环、并发扇出、串行阶段和汇总全交给 Python 代码，LLM 只负责在干净沙箱里干好单个子任务并按 JSON Schema 填表交卷。**

![Dynamic Workflows 代码化编排流水线](../assets/diagrams/11-dynamic-workflows-pipeline.png)

看一段官方文档给出的典型生成脚本：

```python
phase("Discover")
files = await agent(
    "List the Python files changed since main. Paths only.",
    schema={"type": "array", "items": {"type": "string"}},
)

phase("Review")
# parallel() runs one agent per file at the same time and preserves order.
reviews = await parallel(
    files,
    lambda f: agent(
        f"Review {f} for unhandled exceptions. Reply with a one-line verdict.",
        schema={"type": "string"},
        role=f"Review {f}",
        model="flash",
    ),
)
for r in reviews:
    log(r)
```

这段 17 行代码凝聚了四个非常漂亮的架构设计：
1. **结构化契约（`finish` 工具 + JSON Schema）**：子代理不能自由散文发挥，必须通过带 Schema 校验的 `finish` 工具把合法 JSON 值交回脚本。
2. **模型分级降本**：外层规划可以用旗舰模型，里层 30 个文件并发快审直接指定 `model="flash"`，速度飞快且省配额。
3. **两类控制流原语**：`parallel(items, fn)` 并发扇出并**严格按原序**返回（任一失败则取消其余）；`pipeline(items, fn)` 顺序流水线推进。还支持创建跨多轮保留记忆的持久实例（`a = agent(...)` 然后多次 `await a(...)`）。
4. **安全与可复用**：运行前会弹出 **Allow running this workflow script?** 供人工审阅脚本源码；验证好用的脚本可以保存成 `.py` 文件反复复用。

---

## 四、Swarm（`/swarm`）：共享白板上的“闲置零消耗”协作团队

当任务**横向很宽、而且子任务之间需要互相沟通对齐接口**时，固定脚本的 Workflow 就不够灵活了——这时候轮到 [Swarm (`/swarm`)](https://antigravity.google/docs/swarm) 登场。

当你输入 `/swarm <task>`，当前对话自动升格为 **Coordinator（协调员）**：
1. **拆分不冲突的边界**：按文件或包分派命名工人（如 `@parser`、`@api-tests`），或编号池（`@fix-1` 到 `@fix-4`）。**Coordinator 自己不写业务代码**，始终保持空闲以便随时响应用户指令！
2. **公共 Brief 上板**：每位工人的职责范围、“禁止碰什么”和完成标准都公开贴在共享看板上，全队透明可见。
3. **配齐 `@verifier` 与 `@monitor`**：通常每 2～4 个工人配一个独立 `@verifier`（还可以要求用**另一个模型家族**担任验证者，降低同源盲区！）；同时系统附带一个 `@monitor` 守望者，平时休眠，只有全队陷入静默却尚未完工时才会跳出来叫醒卡住的成员。
4. **闲置即休眠，0 Token 消耗**：成员有三种状态——`Active`（干活中）、`Waiting`（**在看板上休眠，不消耗任何 Token**，一旦有人 `@name` 或 `@all` 提及就自动唤醒！）、`Killed`（永久退休，清理独立副本）。
5. **全公开通信（禁止私聊）**：成员之间不私信，全部交流按顺序留在 Board 上，Desktop 端甚至提供带回放滑块的 **Graph 关系图**（谁 `@` 了谁、往来几条消息），CLI 端按 `Alt+S` 或 `/swarm board` 就能开全屏三栏 TUI 看板。

> **配额提示**：Swarm 里每个 Worker 都是独立代理，消耗配额比单对话快得多。如果某个成员触发配额耗尽，它会**直接暂停而不会死循环重试**，等看板出现新消息、切换模型或你发指令后再恢复。

### 避坑指南：多智能体翻车的三种典型姿势

多智能体听起来很炫，但工程实践中如果边界没划清，反而比单对话更慢更贵。下面三个反模式一定要绕开：

1. **反模式一：两个工人同时改同一个文件**。如果把两个 Swarm Worker 都派去编辑 `src/server.py`，轻则互相覆盖、重则合并冲突连环炸锅。正确做法是**严格按文件或模块切片**，或者在 `invoke_subagent` / Workflow 中显式指定 `workspace="branch"`，让每个并行工人各占一份隔离 Git worktree，完工再逐一合入并由 `@verifier` 跑集成测试。
2. **反模式二：让“写代码的人”兼任“验收的人”**。单一模型自己刚写完的假设，回头自查时极易产生确认偏误（Confirmation Bias）。无论是 `/swarm` 里的专职 `@verifier`，还是 `/run-workflow` 里独立的审校阶段，**把“实现者”和“独立验证者”拆成两个互不共享偏见的干净上下文**（甚至不同模型家族），找 Bug 的命中率会肉眼可见地飙升。
3. **反模式三：把本该用 15 行 Python 写死的控制流交给自由群聊**。如果你已经明确知道“先列所有变更文件 → 逐个按同一检查单审计 → 汇总成表格”，就老老实实用 `/run-workflow` 的 `parallel()` + JSON Schema，不要强行开 `/swarm` 让五六个代理互相寒暄协调，既慢又容易漏项。

记住：**多智能体不是越多越好，而是“隔离噪音 + 独立验证 + 按形状选拓扑”。**

---

## 五、三秒选型口诀（直接背下来）

| 你的问题长什么样 | 首选模式 | 一句话理由 |
| --- | --- | --- |
| 边界清楚的小改动 / 修 typo | **Single Thread** | 最快最省配额，别过度编排 |
| 跨几处联动的常规功能开发 | **Orchestrator** | 单会话双模型，免多代理协作开销 |
| 单独丢出去调研或验网页 | **Subagents** | 隔离开关噪音，不污主会话 |
| 对 N 个文件跑相同检查表 / 固定阶段 | **`/run-workflow`** | 代码控流 + Schema 交接，稳定可复用 |
| 宽任务拆分 + 成员间需对齐接口 | **`/swarm`** | 公共白板 `@mention` + 休眠零消耗 |
| 极难且耦合极紧的竞态/算法 Bug | **`/boost`** | 构建 → 挑刺 → 修复 → 复验多轮对抗 |
| 多天多里程碑的大型仓库迁移 | **`/teamwork`** | 前期访谈定范围 + 里程碑审计门 |

---

## 六、公开文档锚点

- 五大模式总览与选型决策：[Choosing an agent pattern](https://antigravity.google/docs/learn/choosing-an-agent-pattern)
- 自定义子代理与生命周期：[Custom subagents](https://antigravity.google/docs/subagents)
- 动态工作流 Python DSL：[Dynamic Workflows (`/run-workflow`)](https://antigravity.google/docs/dynamic-workflows)
- 共享看板智能体集群：[Swarm (`/swarm`)](https://antigravity.google/docs/swarm)

---

## 七、常见问答（FAQ）

**Q1：`/run-workflow` 里的子代理能互相 `@` 聊天吗？**
不能，这是刻意的设计边界。Workflow 子代理彼此隔离、也看不到脚本源码，只向脚本返回符合 JSON Schema 的结构化结果。如果需要成员之间动态对齐接口，请改用 `/swarm`。

**Q2：电脑没装 Python，能跑 `/run-workflow` 吗？**
可以。Antigravity 自带内置 Python 运行时（首次使用自动解压），也可以通过环境变量 `ANTIGRAVITY_PYTHON` 指定你自己的 Python 3.8+ 解释器。

**Q3：Swarm 里的 `@verifier` 一定要和干活的 Worker 用同一个模型吗？**
不一定！你可以在提示词里直接说“让 verifier 用和 workers 不同的模型”，实现跨模型交叉复核，大幅减少单一模型的盲区。

---

## 八、直接抄作业检查单

- [ ] 给子代理强制加上**独立空上下文（Context Isolation）**和**硬性最大嵌套深度（例如 10 层）**。
- [ ] 可确定化的批量任务优先用 **`parallel()` / `pipeline()` 代码编排 + JSON Schema 校验输出**，别让 LLM 自由群聊决定流程。
- [ ] 协作型多代理采用**公共消息板 + `@mention` 休眠唤醒机制**，消灭“空转轮询烧 Token”。
- [ ] 始终保留一名不写业务代码的 **Coordinator** 与一名专职挑刺的 **Verifier**。
