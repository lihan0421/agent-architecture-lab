# 第 2 章：Orchestrator 双模型协作与推理模型矩阵 —— 把旗舰脑力花在刀刃上

> **一句话心智模型**：**Orchestrator 不是在对话入口猜难度的“分诊台（Prompt Router）”，而是在同一个 Turn 内运作的“总工程师 + 熟练施工队”——总工负责看图定方案和关键节点救火，施工队以几倍速度扫掉 80% 的搜索、改码与跑测步骤。**

---

## 一、生活类比与真实翻车现场

装修一套房子，有两种极端做法，都会让你肉疼：

- **极端 A：请建筑大师亲自刷墙贴砖**。图纸确实无可挑剔，但刷完一面墙要等三天，预算直接爆表——这就好比全程开着旗舰推理模型加 `Extra` 思考档去跑 `grep`、改拼写、修一个明显的导入路径。
- **极端 B：只雇一个手脚麻利的学徒，不给图纸**。刷墙飞快，但碰到承重墙改线或者水电接口对不上，学徒不敢停下来，只会在错误方向上反复砸墙补灰——这就好比全程单跑轻快小模型，面对跨文件重构或复杂并发 Bug 时原地打转。

很多团队为了省钱做过**第三种尝试：Prompt 路由器（Router）**。在用户发消息那一秒，让一个分类器猜“这题难还是简单”，然后整轮对话死锁在某一个模型上。但真实软件工程的坑在于：**你永远不知道一道“看起来简单”的任务，会在第 7 个工具调用里突然撞上一个反直觉的框架 Bug。** 一旦入口猜错，小模型就彻底死胡同了。

Google Antigravity 给出的第四种解法，叫做 **Orchestrator**。

![Orchestrator 双模型协作机制](../assets/diagrams/03-orchestrator-dual-model.png)

---

## 二、官方模型矩阵与思考预算（Thinking Level）

根据公开官方文档 [Choose a model](https://antigravity.google/docs/models)（2026 年 12 月快照），Antigravity 支持来自 Google DeepMind 及合作伙伴的多代前沿推理模型：

| 模型 | 定位与特点 | 上下文窗口 | 思考档位 | 典型角色 |
| --- | --- | --- | --- | --- |
| **Gemini Neon** | 付费套餐默认主力，复杂规划与架构主力 | 512K | `Low` / `Medium` / `High`(默认) / `Extra`(`xhigh`) | Orchestrator 默认 **Planner**（也可选作 Executor） |
| **Gemini Carbon** | 高阶深度推理、跨库迁移与疑难排障 | 多档支持 | `Low` / `Medium` / `High` | Orchestrator 可选 **Planner** |
| **Gemini Argon** | Enterprise 专属企业级旗舰（GCP/Platform API） | 企业目录 | `Low` / `Medium` / `High` | 企业环境 **Planner** |
| **Gemini Helium** | 全套餐可用的高速高能效执行主力 | 512K | `Low` / `Medium` / `High`(默认) / `Extra`(`xhigh`) | Orchestrator 默认 **Executor** |
| **Gemini Hydrogen** | 全套餐可用的快速模型（Helium 不可用时兜底） | 全套餐 | 含 `Extra` | Executor 兜底 / 日常轻量编码 |
| **Claude Opus 5.5 (thinking)** | 合作伙伴旗舰推理模型（付费非试用/企业） | 伙伴档 | thinking | 可选独立模型或 **Planner** |
| **Claude Sonnet 5.5 (thinking)** | 合作伙伴均衡执行模型（付费非试用/企业） | 伙伴档 | thinking | 可选独立模型或 **Executor** |

另外，文档还提到了两个容易被忽略但很有意思的工程细节：
1. **CLI 思考档参数**：在 `agy` 中，`Extra` 档位对应 `xhigh`（例如 `--model gemini-4-neon-xhigh` 或 `--model gemini-helium-xhigh`）。但在选中 Orchestrator 时，因为 Planner 与 Executor 各有独立档位，独立的 `/effort` 命令不会生效，而是直接在 `/model` 菜单里分别调节两侧角色与思考深度。
2. **专用非可配辅助模型**：例如生成 UI mockup、页面配图与架构图时，工具链会调用 **Nano Banana 2**，不需要用户手动切换主模型。

---

## 三、深入拆解 Orchestrator 的四大协作合同

为什么 Orchestrator 在同一个 Turn 内就能无缝配合？它的核心不是魔法，而是四条非常清晰的**状态机移交规则**：

### 合同 1：Planner 先行，纯问答零交接
当请求进来时，**Planner（默认 Gemini Neon）** 先以只读模式探索代码库、查清依赖边界，并产出一份带 **`replan_if`（重规划触发条件）** 的具体方案。
如果用户只是问“解释一下这个中间件为什么会死锁”或者“帮我做一次纯代码评审”，Planner 会直接回答完事，**根本不触发向 Executor 的交接**，避免画蛇添足。

### 合同 2：Executor 接手高频施工
一旦需要搜索、多文件编辑、运行构建与跑单测，控制权交给 **Executor（默认 Gemini Helium，不可用时回退 Gemini Hydrogen）**。它拿着明确的步骤和验收标准一路快跑，把原本耗费大量高阶配额的机械 I/O 操作全部吃掉。

### 合同 3：遇阻自动回交重规划（Automatic Re-planning on Friction）
这是 Orchestrator 和静态 Router 最根本的分水岭。只要满足以下任意一条摩擦信号，执行权**立刻交回 Planner**：
- 验证或测试**连续失败 2 次**（避免小模型死磕同一条报错）
- 某个接口行为、数据结构或依赖返回值**与预期不符**
- 碰到计划阶段未决的**设计分叉**

Planner 接手后不会从零瞎重来，而是带着已经完成的进度和最新报错证据修订计划，再把修正后的步骤发回 Executor。

### 合同 4：定期进度复核与中途插话
在较长任务中，或者用户在执行半途发来一条补充指令（Steering）时，Executor 会向 Planner 汇报当前状态，由 Planner 决定“继续执行、收尾总结，还是改道重规划”。

### 一个超干净的边界优化：同模型同档免交接
在 App `v2.36.0+` / CLI `v1.5.17+` 中，如果你把 Planner 和 Executor 都设成 **Gemini Neon**，但思考档不同（例如 `High` 规划 + `Low` 执行），交接照常发生；如果你把两边的模型**和思考档**设成完全一致，系统会自动跳过交接协议，直接按单模型运行，零额外开销！

---

## 四、用 JSON 视角看懂“规划 → 交接 → 回交”的数据契约

虽然官方不公开内部线上报文，但我们可以用等价的公开语义 JSON，直观理解双模型之间到底在传递什么结构化契约（第 10 章的 `mini_antigravity/orchestrator.py` 就是按这个结构实现的）：

```json
{
  "plan_version": 1,
  "planner_model": "gemini-4-neon (high)",
  "executor_model": "gemini-helium (high)",
  "goal": "Fix LAUNCH15 promo rounding bug and verify checkout total",
  "steps": [
    { "id": "S1", "action": "read_file", "target": "src/pricing.py" },
    { "id": "S2", "action": "write_file", "target": "src/pricing.py", "summary": "Round half-up to 2 decimals" },
    { "id": "S3", "action": "command", "target": "pytest tests/test_checkout.py" }
  ],
  "replan_if": [
    "Verification fails 2 consecutive times",
    "Policy or PreToolUse hook blocks a step",
    "Interface contract differs from assumptions"
  ]
}
```

当 `S3` 连续两次报错时，交接回去的不是一整锅混沌聊天记录，而是一条清晰的回交事件：`{ "step_id": "S3", "reason": "2 consecutive failures", "last_error": "Decimal vs float mismatch" }`。

---

## 五、CLI 启动实战与 BYOK 计费优先级

在终端里直接启用 Orchestrator 非常直观：

```bash
# 查看当前账号可用的所有模型标识符
agy models

# 交互式启动（配合 /model 面板用 ←/→ 分别选 Planner 与 Executor 及思考档）
agy --model gemini-pro-orchestrator

# 无头 CI/脚本模式直接调用
agy -p "Add input validation to the signup form and run the tests." \
    --model gemini-pro-orchestrator
```

此外，桌面 App `v2.38.0+` 面向个人 Google 账号开放了 **BYOK（Bring Your Own Gemini API Key）**：
- Key 保存在系统钥匙串（macOS/Windows 的 `antigravity.byok` 服务，或 Linux `0600` 权限的 `~/.config/antigravity/byok-secrets.json`）。
- **没有隐式回退（No Automatic Fallback）**：一旦启用个人 API Key，本地推理与 Commit Message 生成**总是**走你的 Key，即便 Key 超限或报错也不会偷偷扣你的套餐配额——避免账单错乱，这是非常严谨的工程决策。
- 云端 Remote Agents 和语音功能仍继续使用 Antigravity 套餐配额。

### 真实排障演练：看看一次“双模型救火”是怎么省下 60% 配额的

我们来走一个真实感十足的排障场景：假设你要把一个老旧 Python 服务的 HTTP 客户端从 `requests` 迁移到异步 `httpx`，涉及 14 个调用文件和对应的 mock 测试。

1. **第 1 步（Planner：Gemini Neon `High`）**：先只读扫完目录和 `pyproject.toml`，识别出其中 2 个文件在同步上下文里被外部回调调用、不能强行改成 `async def`，于是写下带边界条件的计划与 `replan_if`——“如果异步边界感染到对外公开接口，立刻停止并回交重新设计”。这一步只花了一轮高阶推理，就把最容易踩翻车的架构地雷提前排掉了。
2. **第 2～8 步（Executor：Gemini Helium `High`）**：拿着清晰清单高速推进，搜索导入语句、逐文件改写 `client.get` 为 `await client.get`、同步更新 `pytest` 异步标记、跑完整单测。这些机械而高频的编辑步骤对代码理解精度要求适中，快模型既稳又便宜，几秒钟就推进了大半。
3. **第 9 步（遇阻触发自动回交）**：测试突然在 `retry_middleware.py` 连续两次报错——因为 `httpx` 的连接超时异常层级和 `requests` 不一样，导致重试拦截器漏抓了异常。按照合同 3，Executor 绝不盲目乱改第三个补丁，而是打包失败摘要立刻交回 Planner。
4. **第 10 步（Planner 修订并收尾）**：Gemini Neon 只看了那一份报错和中间件片段，迅速定位出应统一捕获 `httpx.TimeoutException` 及其基类 `httpx.TransportError`，更新计划步骤后再次交回 Executor 执行并通过全量测试。

对比“全程单跑旗舰模型”，这个流程把 70% 以上的工具往返都卸给了高速执行模型；对比“全程单跑快模型”，它又在架构划分和异常层级陷阱这两个最致命的节点上有顶配大脑兜底。这就是工程界梦寐以求的“**帕累托最优折中**”。

---

## 六、公开文档锚点

- 模型矩阵、Orchestrator 设置与 BYOK 规则：[Choose a model](https://antigravity.google/docs/models)
- CLI 思考档位说明：[`/effort` command](https://antigravity.google/docs/cli/commands/effort)
- 五种模式选型对比：[Choosing an agent pattern](https://antigravity.google/docs/learn/choosing-an-agent-pattern)

---

## 七、常见问答（FAQ）

**Q1：什么时候应该用 Orchestrator，什么时候干脆单选 Gemini Neon 或 Gemini Helium？**
- **日常 80% 的功能开发、修 Bug、跨文件调试** → 选 **Orchestrator**。
- **每一步都需要极限深度推理**（从零设计分布式共识、追踪微妙竞态条件、跨仓库迁移）→ 单选 **Gemini Neon / Carbon**，避免来回交接切碎上下文。
- **边界极其清晰的快活**（升级依赖、删重、写模板代码、给纯函数补单测）→ 单选 **Gemini Helium / Hydrogen**，省掉规划步骤更快落地。

**Q2：如果我在任务跑到一半时手动切换了模型，会不会当场打断执行？**
不会。文档明确说明：运行中切换模型时，当前 Turn 会继续用原模型把当前步骤跑完，直到下一轮（或你手动取消）才切换到新模型。

**Q3：Orchestrator 是多智能体（Multi-Agent）吗？**
严格说是**单会话双模型协作**（只有一个对话主线和一个代理角色，只是 Turn 内切换模型）。如果你需要多个独立上下文的代理并行干活或彼此挑刺，请看第 6 章的 Subagents、`/run-workflow`、`/swarm` 与 `/boost`。

---

## 八、直接抄作业检查单

- [ ] 如果你的平台要省钱提速，**优先做 Turn 内 Planner/Executor 交接**，而不是只做入口一次性分类的 Prompt Router。
- [ ] 在计划数据结构里强制加上 **`replan_if` 显式触发器**，并将“连续验证失败 N 次（例如 2 次）”写死为回交红线。
- [ ] 允许纯问答和只读评审跳过交接，**别让双模型协作给简单问题增加无谓延迟**。
- [ ] 对 BYOK API Key 遵循“**显式失败、绝不静默回退扣套餐配额**”的透明计费契约。
