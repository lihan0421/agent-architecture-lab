# 第 1 章：全景图与端到端 12 步泳道 —— 告别“侧边栏聊天”，走进 Agent-First 多端平台

> **一句话心智模型**：**Antigravity 把“你干活的地方（App / CLI / Mobile / Web / IDE / SDK）”和“干活的大脑与规矩（Harness / 定制 / 沙箱）”彻底解耦——无论你在哪块屏幕上发指令，背后跑的都是同一套遵循 `Plan → Approve → Execute → Verify → Walkthrough` 的闭环引擎。**

---

## 一、一个真实的翻车故事：为什么“单一 IDE 插件”撑不起真正的智能体？

想象一个每个后端工程师都遇到过的周五下午：

你在 VS Code 侧边栏让 AI 帮你“把结账接口加上幂等键保护，补单测并验证前端结账页不重复扣款”。过了一分钟，你突然要赶地铁回家，但任务还没跑完；或者你在 SSH 远程 Linux 开发机上排查线上故障，根本没装桌面 IDE；又或者你想让 CI 流水线每晚自动跑一遍全仓库安全审查并出报告。

如果 AI 只是“绑死在某个编辑器里的侧边栏聊天框”，立刻就会撞上三堵墙：

1. **人不能离开屏幕**：编辑器关了任务就断，审批弹窗卡在公司电脑上，你在手机上干着急。
2. **日志淹没注意力**：AI 连续调了 40 次工具、改了 9 个文件，回来只给你甩一段 2,000 字的总结。你到底信不信它？还是得把 40 条日志从头翻一遍？
3. **跨端各写一套**：IDE 里配的规则、MCP、技能，切到终端 CLI 或者云端流水线全部失效，团队不得不维护三套分裂的提示词。

**Antigravity 的解法非常干脆：先抽象出共享的 Agent Harness 与开放定制标准，再在它上面长出六大各司其职的产品表层。**

![Google Antigravity 全景图：Agent-First 多端平台架构](../assets/diagrams/01-antigravity-panorama.png)

---

## 二、六大产品表层拆解：同一套内核，六种姿势

对照官方 [Choose your Antigravity](https://antigravity.google/docs/overview) 文档与 [`releases.json`](https://antigravity.google/api/releases.json)，平台由六个协同表层组成：

### 1. Antigravity App（桌面指挥中心，`v2.43.0`）

它由早期的 Agent Manager 进化而来，是功能最完整的主战场。打开界面就是一个经典三栏工作区：
- **左侧**：项目切换、并行对话线程、Automations（定时自动化）与 Plugins / Customizations 市场。
- **中间**：按时间线组织的消息与工具验证流，底部集成 `@` 文件引用、`/` 工作流指令、模型/Orchestrator 选择器与权限预设开关。
- **右侧**：统一的 **Overview 侧边栏**，把 `Review`（代码 Diff）、`Files`、`Terminal`、`Plugins`、`Artifacts` 以及**内置浏览器**全部收在一处。

### 2. Antigravity CLI（终端原生客户端，`agy v1.5.30`）

专为键盘党、SSH 远程开发机、tmux 与容器环境打造：
- 执行时可随时敲 `/btw` 提出**非阻塞侧边问题**（查某个函数定义而不打断正在跑的命令）。
- 内置终端版 Swarm 看板（`/swarm board` 或 `Alt+S`），实时追踪多个后台 Worker。
- 最巧妙的一招是 **`agy --hub`**：直接在本地二进制启动一个 `http://localhost:4400` 的可视化 Web 工作台——哪怕你在无桌面的 Linux 服务器或 `ssh -L` 转发环境下，也能零安装享受可视化 Diff 审阅与评论体验。

### 3. Antigravity IDE 与 7 大编辑器扩展（`IDE v2.10.0`）

对于习惯留在自己主力编辑器里的开发者，官方提供独立 **Antigravity IDE** 及 **7 款扩展**：
- **VS Code**（`v1.14.0`）、**Visual Studio**（`v1.0.261130.0`）、**Eclipse**（`v1.2.1`）
- **JetBrains**（`v1.5.0`）、**Zed**（`v1.5.0`）、**Xcode**（`v1.5.0`）以及 **Android Studio**（通过 **ACP, Agent Client Protocol** 接入原生 `Tools > AI > Agents` 面板）

这些扩展会自动共享你当前打开的标签页、光标选区与编译器诊断，并提供逐行 `Accept / Reject` 内联 Diff。

### 4. Antigravity Mobile（Android / iOS / iPadOS）

把“审批与验收”放进口袋：
- 首页直接按 **Needs you** 过滤出等待命令审批、插件授权或澄清问题的会话，并配有独立推送通道与 Android 悬浮气泡（Bubbles）。
- 在折叠屏（如 Pixel Fold / iPhone Duo）与 iPad 上自动切换为双栏分屏，左边看对话流，右边看交互式 HTML 预览与统一 Diff。
- 远程浏览器遇到登录页时，还能点 **Take control** 在手机上接管登录，完事点 **Hand back** 交回代理续跑。

### 5. Antigravity Web（`antigravity.google.com`）

零安装云端工作区。挂载 GitHub 仓库、Google Drive 或本地上传文件后，在 Google 托管的隔离云环境中跑 **Remote Agents** 与定时 **Automations**，并通过 Marketplace 一键连接 Gmail、Docs、Sheets、Firebase 等插件。

### 6. Antigravity Python SDK（`google-antigravity v0.1.24`）

开源（Apache-2.0）编程接口，打包了 Go 语言编写的 `localharness` 二进制，让你把同一套带策略护栏、上下文压缩、子代理与观测能力的 Agent Loop 直接嵌进 CI/CD、内部平台或评测流水线。

---

## 三、端到端 12 步泳道图：一次任务到底经历了什么？

光看静态表层还不够，我们用一条“把结账页年度账单 + `LAUNCH15` 折扣码修好并验证”的任务，顺着时间线把四大泳道（用户、Planner、Executor、安全与验证层）走一遍：

![Antigravity 端到端 12 步泳道图](../assets/diagrams/02-antigravity-e2e-swimlane.png)

可以把这 12 步压成六个清晰的阶段（Phase A → F）：

1. **Phase A（发现与理解）**：用户下发任务（第 1 步）→ 系统先过 **Workspace Trust** 受限模式检查，加载 5 层发现链上的规则与技能索引 → **Planner** 只读勘察仓库与依赖（第 2 步），绝不贸然写盘。
2. **Phase B（计划与审批）**：Planner 产出结构化 `implementation_plan.md`，同时列出 `replan_if` 重规划条件（第 3 步）→ 人类不用逐行猜它打算干嘛，直接在计划上划词评论或点击 **Proceed** 放行（第 4 步）。
3. **Phase C（实施与守护）**：权限移交给高速 **Executor**（第 5 步）→ 每一次工具调用都必须穿过 `PreToolUse` Hook 与 `Deny > Ask > Allow` 权限引擎（第 5b 步），确认安全才落盘改代码。
4. **Phase D（单测与重试）**：Executor 在 **OS 原生 Terminal Sandbox**（Seatbelt / Namespaces / AppContainer）里跑构建和单测（第 6、6b 步）→ 如果连续失败 2 次或碰上预期外接口行为，控制权**自动回交 Planner 修订计划**（第 7 步）→ 若命令必须出沙箱访问外网，才触发人类 `Ask` 审批（第 8 步）。
5. **Phase E（浏览器验证）**：涉及 UI 改动时，主代理派发**隔离上下文的 `browser` 子代理**（第 9 步）→ 在独立后台标签页打开 `http://localhost:5174/checkout` 点击、填码、抓控制台与网络报错、截图（第 10 步），遇到登录/支付页面硬阻断交人接管。
6. **Phase F（交付与复盘）**：Planner 把改动清单、真实测试输出与截图汇成 `walkthrough.md`（第 11 步）→ 人类只需打开 Diff 和 Walkthrough 验收，证据不够就划词批注追测（第 12 步）。

### 为什么这套泳道比“一镜到底的 While 循环”高级？

普通 Demo 级 Agent 的主循环只有三步：`调模型 → 调工具 → 把结果塞回模型`。它没有**施工前门禁**，所以改错方向要浪费十轮 Token；它没有**双模型分层**，所以用旗舰模型跑 `grep` 和格式化既慢又贵；它没有**浏览器与单测证据闭环**，所以经常“嘴上说修好了，打开页面白屏”。Antigravity 的 12 步泳道，本质上就是把软件工程里成熟的“设计评审 → 开发 → 安全门禁 → QA 实测 → 验收单”搬进了 Agent 运行时。

---

## 四、一份真实的官方配置锚点：看懂共享目录约定

无论你在 App、CLI 还是 IDE 扩展里启动任务，都可以用下面这个极简项目结构让所有表层自动共享同一套规矩：

```text
my-checkout-app/
├── AGENTS.md                        # 始终生效的仓库级工程铁律
├── .agents/
│   ├── rules/
│   │   └── rounding.md              # 按触发条件加载的模块化规则
│   ├── skills/
│   │   └── verify-checkout/
│   │       └── SKILL.md             # 按需激活的验收流程手册
│   ├── hooks.json                   # PreToolUse / PostToolUse 确定性脚本钩子
│   └── mcp_config.json              # 项目级 MCP 工具服务器
└── src/
```

这就是“一次配置，多端复用”的物理落地——切到 `agy` 终端、打开桌面 App、或者让云端 Remote Agent 拉取该 GitHub 仓库，规则与技能都跟着代码一起走。

### 一个完整的心智切换：从“同步监工”到“异步总指挥”

如果把前面六个产品表层和 12 步泳道图合起来看，你会发现 Antigravity 真正颠覆的是**工程师分配注意力的方式**。在传统编辑器插件时代，你一次只能开一个聊天框，发完问题就得双手离开键盘盯着光标一行行吐字——因为你不盯着，它可能五秒后就删错文件或者跑偏方向。而在 Antigravity 里，一套共享内核带来的直接变化是“并行度”和“接力感”：

- **早上在电脑前**：用 Antigravity App 同时开两个独立项目线程，一个跑 `/plan` 规划重构鉴权中间件，另一个派发 `browser` 子代理去巡检结账页移动端视口。你不用管中间的搜索和工具调用，等两边弹出 `implementation_plan.md` 卡片，花两分钟划词批注、点击 **Proceed**，就可以转身去开站会。
- **午休离开工位**：打开 Antigravity Mobile，切到 **Needs you** 过滤视图。如果某个远程代理因为需要访问外部域名暂停了，或者浏览器验证撞上了测试账号登录墙，你在手机上就能看清上下文摘要、放行或点 **Take control** 完成登录后交回继续跑。
- **下午连上远程 Linux 开发机**：在 SSH 会话里敲 `agy --hub`，通过端口转发直接把 CLI 里的任务流、多文件 Diff 视图和评论面板投影到本地浏览器里，完全不用为了远程机器折腾一整套桌面 IDE 同步插件。
- **晚上合并代码与巡检**：把验证好的审查流程做成 Python 脚本交给 `google-antigravity` SDK 嵌进 CI 流水线，或者挂成桌面 App 的定时 Automation sidecar，每天早上九点自动整理失败 PR 列表。

这就是为什么说“**Agent-First 平台**”不是营销词，而是实实在在的产品架构结果：只有当你把状态持久化、审批门禁、沙箱隔离、定制发现全部沉到共享 Harness 里，上层才能长出桌面、终端、移动端、网页、七大 IDE 与 SDK 这一整套无缝接力的工作台。

---

## 五、公开文档锚点

- 平台全景与六大表层：[Choose your Antigravity](https://antigravity.google/docs/overview)
- 版本与发布清单（JSON 公开接口）：[`https://antigravity.google/api/releases.json`](https://antigravity.google/api/releases.json)
- 代理基础工作原理：[How AI agents work](https://antigravity.google/docs/learn/how-agents-work)
- 计划与审批工作流：[Plan (`/plan`)](https://antigravity.google/docs/plan)
- 定制发现目录约定：[Customization discovery](https://antigravity.google/docs/customization-discovery)

---

## 六、常见问答（FAQ）

**Q1：如果我只习惯用 VS Code 或 JetBrains，必须下载独立的 Antigravity App 吗？**
不需要。VS Code、Visual Studio、Eclipse、JetBrains、Android Studio、Zed、Xcode 七大扩展都共享底层 Harness 与 `.agents/` 定制体系。只有想用免配置的**内置侧边栏浏览器**、**MCP Apps 富交互界面**或 **Sidecars 后台定时任务**时，才推荐使用桌面 App。

**Q2：`agy --hub` 和云端 `antigravity.google.com` 有什么区别？**
`agy --hub` 由你本机或远程 Linux 开发机上的 CLI 二进制直接起在 `localhost:4400`，数据不经过额外中转，适合无桌面容器与 SSH 开发机；而 `antigravity.google.com` 是 Google 托管的隔离云端工作区（Remote Agents），适合零本地安装场景。

**Q3：Antigravity 的“共用 Harness”意味着所有功能在每一端都完全一样吗？**
不是。文档非常坦诚地标注了差异——例如 `Auto` 权限预设依赖本地原生沙箱，在无沙箱环境或部分云端/企业模式中不可用；`ui://` MCP Apps 只在 App 渲染 iframe，在 CLI 自动回退纯文本 `content`。

---

## 七、直接抄作业检查单

- [ ] 把项目级 Agent 架构设计成“**共享 Harness + 多交互表层**”，不要把核心状态机写死在 UI 组件里。
- [ ] 在主循环中显式区分 **只读勘察阶段** 与 **写盘执行阶段**，并在高风险改动前插入人类可批注的计划门禁。
- [ ] 把验证（单元测试 + UI/浏览器核验）作为收尾的**一等公民阶段**，而不是靠模型口头承诺“应该没问题了”。
- [ ] 对代码库统一采用 `AGENTS.md` + `.agents/` 目录约定，让桌面、终端、CI 读到同一份规矩。
