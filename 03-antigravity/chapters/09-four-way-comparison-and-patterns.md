# 第 9 章：四大架构横向对比与 10 条黄金设计模式 —— Antigravity vs Hermes vs Codex vs Pi

> **一句话心智模型**：**没有“通吃一切场景”的唯一银弹——四套顶级 Agent Harness 各自盯死了一个最痛的核心矛盾：Google Antigravity 解决“平台化多端透明协作”，Hermes Agent 解决“全天候自进化与缓存保鲜”，OpenAI Codex 解决“强沙箱工程化编码”，Pi 解决“极简克制与绝对掌控”。**

---

## 一、生活类比：航空母舰、全能房车、装甲施工车与手摇咖啡机

把四套系统放在一起评“谁最强”，其实就像问“航母和摩托车谁更好”一样没意义。真正懂行的架构师会问：**它们各自把工程预算砸在了哪条刀刃上？**

- **Google Antigravity**：像一座配备指挥大厅、无人机甲板、手机遥控终端和门禁安检的**现代化多端协作平台**——它默认假设你要同时指挥多个任务、需要给人类看计划与验收单、还要把插件/浏览器/权限管得井井有条。
- **Hermes Agent**：像一辆带太阳能板、大容量记忆仓库、能自己总结路书、还能同时接 21 个对讲机频道的**长续航通用自进化房车**——它在 Prompt Cache 保鲜、双层压缩、闭环自学习 Skills 和多消息平台网关上卷到了极致。
- **OpenAI Codex**：像一台封闭式、默认断网、专攻精准焊接与测试验收的**装甲工程施工车**——每一行改动走确定性 Patch 与严格沙箱容器，极擅长高强度异步编码任务。
- **Pi**：像一台没有任何多余按钮、拆开就能看清每一个齿轮的**极简手摇磨豆机**——刻意压低内置工具与提示词复杂度，把全部扩展权交还给开发者自己。

![四大 Agent 架构横向对比](../assets/diagrams/14-four-way-comparison.png)

---

## 二、六个关键维度的深度工程权衡

### 1. 推理与模型调度策略
- **Antigravity**：主推 **Orchestrator 单 Turn 双模型协作**（Neon/Carbon 负责规划与遇阻救火，Helium/Hydrogen 吞掉高速执行步骤），兼顾智商、速度与配额。
- **Hermes**：支持 37 个 Provider 插件，将 **Prompt Caching 前缀稳定性** 视为“神圣铁律”，宁可延后修改也要守住高缓存命中率。
- **Codex**：围绕高推理编码模型构建简洁主循环与多档 reasoning effort 控制。
- **Pi**：完全不绑定特定厂商，保持透明直连循环，让开发者亲自决定何时换模型、何时压上下文。

### 2. 人机协作与透明度设计
- **Antigravity** 把 UX 做到了目前行业最完整的高度：**`implementation_plan.md` 阻断门 + 行内划词评论打包 Chip + `walkthrough.md` 验收报告 + 内置浏览器实时光标 + MCP Apps 交互 UI + 手机 Needs you 队列**。
- **Hermes** 强在**多平台异步触达**（21 个消息网关适配 + 多 Profile 隔离），人在 Telegram/Slack 里就能指挥长程任务。
- **Codex** 强在**异步任务卡与标准 Git Diff / PR 审查流**，天然契合经典代码评审心智。
- **Pi** 选择**零界面噪音的纯净终端流**，最受喜欢完全掌控每一条工具调用的硬核极客偏爱。

### 3. 记忆、规范与扩展体系
- **Antigravity**：重工程秩序——**5 层发现 + `realpath` 去重 + 双独立 20K 预算池 + Rules/Skills/Plugins/Hooks/Sidecars 五大原语**，适合中大型团队和企业级治理。
- **Hermes**：重长期自进化——**SQLite WAL + FTS5 全文检索 + `MEMORY.md` + Curator 自动策展与自学习 Skills 闭环**，越用越懂你。
- **Codex**：重轻量约定——以分层 `AGENTS.md` 为主轴，贴合仓库自身脚本与容器环境。
- **Pi**：重克制组合——极简文件系统指令与小巧插件，坚决反对“把一切塞进核心二进制”。

### 4. 多智能体编排与安全隔离
- **Antigravity** 提供了最细腻的编排阶梯：`Single → Orchestrator → Subagents(深≤10) → /run-workflow → /swarm → /boost → /teamwork`；安全层则用 **Workspace Trust + 原生 OS 沙箱 + `Deny > Ask > Allow` 编译入沙箱 + Trusted CLIs** 织出严密防线。
- **Hermes** 提供多 Profile 隔离网关与 6 大终端沙箱后端，主打个人助理与多角色长期常驻。
- **Codex** 主打每任务独立容器化、默认断网沙箱与强确定性执行。
- **Pi** 默认单线程透明执行，把隔离交给开发者外部的 Docker/容器环境。

---

## 三、从 Google Antigravity 提炼的 10 条黄金设计模式

无论你明天是打算给公司做内部 AI Code Reviewer、SRE 排障机器人，还是垂直业务 Agent，下面这 **10 条可以直接抄作业的黄金设计模式** 都能立刻提升系统下限：

![从 Google Antigravity 提炼的 10 条黄金 Agent 平台设计模式](../assets/diagrams/15-antigravity-design-patterns.png)

1. **双模型协作而非入口路由**：把切换时机放进 **Turn 内部**——强模型规划定调，快模型执行，遇阻（例如连续失败 2 次）立刻回交，远胜于在入口瞎猜难度。
2. **Artifacts 里程碑异步审阅**：将黑盒工具调用流收敛为 **Plan 阻断门 + Walkthrough 验收单**，把人类带宽用在最高杠杆的决策点上。
3. **5 层发现 + `realpath` 去重**：清晰规定个人/仓库/全局/跨工具/内置优先级，**Rules 累加、Skills 单胜出**，并在加载前统一解析真实路径杜绝双倍加载。
4. **双独立 20K 预算渐进披露**：常驻规则与工具/技能索引各记各的账，平时只挂轻量摘要，正文与大手册按需翻开；超额先降级为指针而不是粗暴截断。
5. **Negative Triggers 防误触发**：在每条 Skill `description` 末尾写一句 `"Don't use for..."`，技能库膨胀到几十个后依然路由精准。
6. **`Deny > Ask > Allow` + 隐含规则**：策略冲突永远偏安全；允许写隐含允许读，拒绝读隐含拒绝写；把策略直接编译为沙箱挂载与网络白名单。
7. **Workspace Trust 仓库信任门**：静态规范可以先读，可执行 Hooks / MCP / Custom Agents / Python Workflows 必须先经人工显式信任。
8. **确定性流程交还代码**：批处理和固定阶段用 `parallel()` / `pipeline()` Python 脚本驱动，模型只负责按 **JSON Schema** 填表交卷，主会话永不脏。
9. **Swarm 闲置休眠零消耗**：多角色协作走**公共看板 + `@mention` 自动唤醒**，无事成员处于 `waiting` 状态耗费 0 Token，并常备 `@verifier` 与 `@monitor`。
10. **认证与支付权永留人类**：浏览器代理撞上 SSO / MFA / CAPTCHA / 支付页一律主动停下交人接管，上传和危险下载即便在 `Turbo` 模式下也硬拦截。

---

## 四、选型决策速查：你该学谁、抄哪一段？

| 你的真实目标 | 最值得重点借鉴的架构 |
| --- | --- |
| 打造面向全公司研发/产品的多端协作平台 | **Antigravity**（Artifacts + 双模型 + 5 层定制 + 权限编译沙箱） |
| 打造个人 7×24 常驻数字分身与跨聊天工具助手 | **Hermes Agent**（Prompt Cache 保鲜 + 记忆策展 + 21 平台网关） |
| 打造自动化修 PR、跑 CI 任务的容器化编码 Worker | **OpenAI Codex**（精简主循环 + 强断网沙箱 + 高确定性补丁） |
| 打造教学内核、研究原型或高可控终端黑客工具 | **Pi**（极简核心 + 显式工具 + 零隐藏魔法） |

### 给自研团队的“分阶段演进建议”：别第一天就抄全套

看完四套顶级系统的对比，很多团队容易犯的错误是立项第一天就喊出“我们要做双模型 + Swarm + MCP Apps + 自学习记忆 + 21 平台网关”。结果半年过去了，连最基础的任务成功率还没摸稳。更靠谱的演进顺序其实分四步：

- **第一步（第 1～2 周 · 稳住单循环）**：先学 **Pi 与 Codex** 的克制哲学——把最小工具集、工作区隔离、清晰报错和单元测试验证跑通，确保单线程任务的端到端闭环足够可靠。
- **第二步（第 3～4 周 · 建立信任与安全）**：引入 **Antigravity** 的三件核心护栏——`implementation_plan.md` 施工前审批门、唯一的 `walkthrough.md` 证据报告，以及 `Deny > Ask > Allow` + `PreToolUse` 硬拦截。这一步做完，团队才敢真正把任务放心丢给 AI。
- **第三步（第 2 个月 · 控成本与提效率）**：叠加 **Antigravity 渐进披露**（双独立预算池 + 按需加载 `SKILL.md`）与 **Hermes 缓存保鲜铁律**（稳定前缀、合理压缩），把单任务平均 Token 开销压下来；同时把高频跨文件任务升级为 **Orchestrator 双模型协作**。
- **第四步（第 3 个月起 · 按需横向扩展）**：等单机场景已经顺滑，再针对明确的批处理痛点上 `parallel()` / `pipeline()` 动态工作流，针对需要跨模块协同的大改动引入公共看板 Swarm，或者针对个人长期助手场景补充记忆策展与消息网关。

架构之美不在于堆砌多少名词，而在于**每引入一层抽象，都精准消灭一个当下最痛的真实瓶颈**。

---

## 五、公开文档锚点

- 代理模式选型指南：[Choosing an agent pattern](https://antigravity.google/docs/learn/choosing-an-agent-pattern)
- 平台扩展全景指南：[Extending Antigravity](https://antigravity.google/docs/learn/extending-antigravity)
- 验证与护栏工程观：[Verification and guardrails](https://antigravity.google/docs/learn/verification-and-guardrails)
- 同系列兄弟教程入口：[Agent Architecture Lab 研习中心](https://github.com/lihan0421/agent-architecture-lab)

---

## 六、常见问答（FAQ）

**Q1：把 Antigravity 的所有机制全堆进一个小项目里好不好？**
不好！这是初学者最容易犯的过度工程化错误。如果你的工具只有一个固定任务、10 个用户，老老实实从 **Single Thread + 清晰工具 + 单测验证 + 基础策略** 起步。等遇到痛点了再按顺序引入渐进披露、双模型协作和 Swarm。

**Q2：Antigravity 的“双独立 20K 预算”和 Hermes 的“Prompt Cache 保鲜铁律”冲突吗？**
完全不冲突，甚至可以完美叠加！先用渐进披露控制**常驻前缀体积小**，再尽量保持该前缀结构稳定（不随便重排技能列表、不在中途改写规则顺序），就能同时拿满“低 Token 开销”和“高缓存命中率”双重红利。

**Q3：为什么 10 条黄金模式里反复强调“把流程交还给代码”？**
因为概率模型擅长处理模糊语义、生成候选方案、总结异常原因；确定性代码擅长循环不漏项、并发保序、硬权限拦截和状态机转移。把两者各自放回最擅长的边界，系统才真正进得了生产环境。

---

## 七、直接抄作业检查单

- [ ] 画一张自己系统的“**概率推理 vs 确定性代码**”边界图，把所有循环、权限、预算、重试红线移出 Prompt。
- [ ] 在自研 Harness 中优先落地前三件套：**Artifacts 计划门禁 + 渐进披露索引 + `Deny > Ask > Allow` 硬拦截**。
- [ ] 定期对比 Hermes / Codex / Pi / Antigravity 四条路线，防止团队思路陷入单一工具的局部最优。
