# 第 9 章：巅峰横评（Hermes Agent v1.0.6 vs Pi v1.8.0）与 12 条黄金设计模式

> **本章一句话心智模型**：**底层原语惊人一致，产品目标塑造架构重心。** 读懂 Hermes 和 Pi 两位顶级开源 Harness 的共性与取舍，你就能在 10 分钟内为自己的 Agent 选对最省力的架构地基。

回到我们写这套教程的起点——参考文章拆解的 **Pi v1.8.0**（TypeScript Monorepo）与本教程拆解的 **Hermes Agent v1.0.6**（Python）。两者都是 2026 年最具工程代表性的开源 Agent Harness，把它们放在一张解剖台上对照，很多之前模糊的架构选择会瞬间变得无比通透。

---

## 9.1 全维度架构横评矩阵

![巅峰架构横评：Hermes Agent v1.0.6 vs Pi v1.8.0](../assets/diagrams/22-hermes-vs-pi-comparison.png)

除了图 22 的总表之外，我们再从 **「做产品时的真实选型痛点」** 深入拆解 5 个最关键的差异点：

### 差异 1：会话历史的本质 —— 「FTS5 关系库」vs「JSONL 树形日志」

- **Pi（`pi-coding-agent`）** 选择了类似 Git 的 **Append-only JSONL 树形会话**（`id` + `parentId` + `leaf` 指针）。它的强项是**极致的轻量与分支回溯体验**——开发者调试代码时随时 `/tree` 分叉试另一条修复路线，零数据库迁移负担，且分支摘要作为普通记录追加在日志里。
- **Hermes Agent** 选择了 **SQLite WAL（Schema v35）+ FTS5 全文检索**（配合谱系标记 `_branched_from` / `_delegate_from` / `_reset_from`）。它的强项是**跨会话回忆、多端并发读写、结构化统计（Token/Cost/回执）与 `system_prompts` 哈希去重**——当你每天在 Telegram、桌面端和 CLI 上累计跑了几百个会话后，能秒级 `session_search("上次怎么配 nginx SSL")` 的体验无可替代。

**怎么选？**
- 纯本地单人 Coding CLI → Pi 的 **JSONL 树** 极其优雅、人类可读可 diff。
- 多端常驻、多租户、需要跨会话长期回忆 → Hermes 的 **SQLite WAL + FTS5** 是唯一靠谱解。

### 差异 2：沙箱代码执行 —— 「QuickJS/WASM」vs「Python Kernel RPC」

- **Pi（`pi-codemode`）** 用 QuickJS / WASM 沙箱运行 JS 多工具编排脚本，**强隔离、启动极快、天然跨平台、宿主机逐个校验工具权限**。
- **Hermes（`execute_code`）** 用持久 Python Kernel（支持本地和远端）通过 RPC 编排工具，**天然契合数据分析/ML/科研/复杂脚本生态**，并配有 `parent::child::id` 的 LRU 保护生命周期。

**怎么选？**
- 面向不可信多租户或嵌入前端/Node 宿主 → 抄 Pi 的 **QuickJS/WASM 沙箱**。
- 面向开发者工作台、数据工程、自动化运维或已有 Docker/Modal 沙箱 → 抄 Hermes 的 **Python Kernel RPC**。

### 差异 3：自进化与长期记忆 —— Hermes 的绝对护城河

- **Pi** 更像一台纯粹的「精密发动机 + 赛车底盘」，上下文资源、规则文件、扩展钩子留给使用者按需组装，内核不强加自学习闭环。
- **Hermes** 把 **「用得越久越懂你」** 直接做成了原生一等公民：`MEMORY.md` / `USER.md` + `SKILL.md`（符合 `agentskills.io`）+ `.usage.json` + `Curator` 自动归档与回滚快照。

### 差异 4：可靠性路线 —— 「单主干强自愈」vs「双主线 Durable Harness」

- **Pi v1.8.0** 特意建了**第二条独立主线** `pi-durable` + `chord` + `pi-env`：串行 mutation line、group-commit、1 秒延迟流式进度、意图先于副作用日志（ToolTask replay policy），专门攻克「进程被杀掉后如何从第 10 步精准断点续跑」。
- **Hermes v1.0.6** 聚焦单主干极致的**运行期韧性**：43 个 `turn_*.py` 阶段（压缩自愈 + 重试冷却 + 重复熔断 + 宽限轮）+ `worker_executions`/`worker_receipts` 回执 + `cron` 持久化调度 + 7 种持久远程沙箱（Modal/Daytona 支持休眠唤醒）。

### 差异 5：评测体系 —— 「Docker A/B 文档增益」vs「50 子目录真模型探针矩阵」

- **Pi（`packages/evals`）** 在方法论上极其漂亮：用 Docker 容器隔离 + 随机顺序 A/B `Documentation-lift` 实验 + `Blocked Pair` 防偏差护栏 + `score === 1` 严格通过率。
- **Hermes（`evals/`）** 在广度上极其惊人：50 个子目录覆盖缓存断点、思考链回放、MCP OAuth、审批穿透、分批委派、并发扇出压测，并辅以 `boundary_lint` / `prompt_surface` / `check_tool_discovery` 静态 CI 防线。

---

## 9.2 从零打造你自己的 Agent：12 条黄金设计模式

无论你要做的是 **个人 Code Agent**、**垂直领域通用 Agent**，还是 **企业级多端助理**，把下面 12 条从 Hermes 与 Pi 共同提炼出来的黄金模式当成上线前检查表，就能避开 90% 的返工：

| # | 设计模式 | 核心做法 | 来源标杆 |
| :--- | :--- | :--- | :--- |
| **1** | **窄腰核心 + L2 优先** | 默认只给 5~8 个高内聚原语工具；90% 新能力用 CLI + `SKILL.md` 交付 | Hermes |
| **2** | **Byte-Stable 前缀锁** | System Prompt 启动后一字节不改，附 SHA-256 断言；动态内容走 `user`/`tool` 旁路 | Hermes |
| **3** | **声明式 ProviderProfile** | 协议差异收敛为插件 + `OMIT_TEMPERATURE` 哨兵 + `StreamFn` 依赖注入 | Hermes + Pi |
| **4** | **主/辅双模型路由** | 压缩、标题、摘要、审阅全走廉价辅模型，钩子事件与主循环严格隔离 | Hermes |
| **5** | **分阶段状态机循环** | 用统一 `action` 返回协议拆分 Loop；标配宽限轮、重复熔断与压缩超时硬刹车 | Hermes |
| **6** | **合法 `/steer` 与 Append-Only** | 用户中途纠偏攒到工具返回后作为独立 `user` 行注入，绝不篡改已落盘 `tool` 行 | Hermes + Pi |
| **7** | **四级上下文压缩漏斗** | 免费剪旧工具 → 不拆 `tool_call/tool` 切分 → 辅模型摘要 → 确定性回退 | Hermes |
| **8** | **双轨工具分发 + 动态重写** | 状态工具走 Inline 表，外部工具走 Registry；运行时按启用集合注入跨工具提示 | Hermes |
| **9** | **代码编排折叠 RPC** | 提供 `execute_code` / WASM 沙箱，把多步检索过滤留在内存，只回最终结论 | Hermes + Pi |
| **10** | **隔离上下文子代理** | 默认 `leaf` 剥离递归与写记忆工具；保留失败原文不丢弃成果 | Hermes |
| **11** | **网关双守卫 + 流式四契约** | 审批/控制指令穿透排队；流式输出严格前缀稳定、消费者定终态、Edit 优先对账 | Hermes |
| **12** | **Fail-Closed 隔离 + 契约测试** | 多租户未绑 Scope 立即抛错；测行为不变量而非脆弱文案快照；加 `boundary_lint` | Hermes + Pi |

> **最实用的一句选型忠告**：不要一上来就照抄 Hermes 的全部 3,000 个文件，也不要造一个连压缩和错误边界都没有的 30 行玩具。**最完美的起点，就是第 10 章我们为你准备好的 8 模块、纯标准库、自带 11 项契约测试的 `Mini-Hermes`！**
