# 第 9 章：三强横评（Codex vs Hermes vs Pi）与 10 个黄金模式

> **一句话心智模型**：没有“唯一正确”的 Agent 架构——**Codex (Rust)** 赢在工业级安全与多端协议，**Hermes (Python)** 赢在闭环自进化与多平台网关，**Pi (TypeScript)** 赢在极简克制内核与秒级可扩展。

![三强横评：OpenAI Codex (Rust) vs Hermes (Python) vs Pi (TS)](../assets/diagrams/14-codex-vs-hermes-vs-pi.png)

## 一、跳出单一源码：看懂三种语言背后的架构必然性

只看一个项目的源码，很容易把“它适合自己的取舍”误以为“宇宙通用真理”。把当前最典型的三大开源 Agent 放到同一张桌子上横评，很多设计决策瞬间就豁然开朗了：

| 对比维度 | ⚡ OpenAI Codex CLI (Rust) | ☤ Hermes Agent v1.0.6 (Python) | π Pi Coding Agent v1.8.0 (TypeScript) |
| --- | --- | --- | --- |
| **定位与哲学** | 企业级编码代理堡垒、安全边界与全端统一底座 | 可自进化通用助手、IM 网关与长期记忆闭环 | 极客友好、极简内核、靠插件长出一切能力 |
| **核心并发与规模** | Rust Edition 2024、`177` Crates / `6,727` `.rs`、有界 SQ/EQ（`cap=512`） | Python **`43` 个 `turn_*.py` 阶段** + 异步网关 | TS Monorepo（`pi-ai`、`pi-agent-core`、`pi-coding-agent`、`pi-durable`、`pi-env`） |
| **代码编辑哲学** | V4A 无行号语义补丁 + 4 级 `seek_sequence` + 事务回滚 | 多工具文件编辑与补丁/终端灵活组合 | 极简 `read / write / edit / bash` + QuickJS/WASM `pi-codemode` |
| **安全防御层级** | **内核级原生 OS 沙箱**（内置 `bwrap`+seccomp BPF / Landlock 旧路径兼容、macOS Seatbelt `(deny default)`、Windows ACL）+ `.codex`/`.git` 只读子路径 + Starlark ExecPolicy + `guardian-v2/v3` + V8 `code-mode` | **`7` 大内置终端后端隔离**（`local / docker / ssh / modal / daytona / vercel_sandbox / device`） | 轻量工具钩子 + 宿主容器 + 用户确认 |
| **记忆与学习** | `ext/memories` 笔记 + `rollout` JSONL 回放 | **闭环极强**：SQLite WAL（Schema v35）+ FTS5 + `MEMORY.md`/`USER.md`/`SKILL.md` + `Curator` | JSONL 树形会话分支 + 简洁上下文压缩 |
| **多端与生态** | `app-server` 驱动 CLI / IDE / Desktop / Remote、`agent-message-board`、`14` 个 Hook 事件、`17` 个 `ext/` | **`37` 个模型 Provider 插件** + **`21` 个平台适配器** + `delegate_task`（`leaf`/`orchestrator`） | TypeScript 扩展 / Skill / Prompt 模板热加载 |

**怎么选型或借鉴？记住这三句话：**

1. **如果你要做一个发给几百万开发者跑在真实生产仓库里的 CLI / IDE / Desktop 底座**：重点抄 **Codex** —— 原生 OS 沙箱、V4A 原子补丁、SQ/EQ 解耦、Guardian 独立评审与 App-Server 单一协议真源。
2. **如果你要做一个 24 小时待命、接微信/Slack/Telegram、会越用越懂你的个人/团队助理**：重点抄 **Hermes** —— Prompt Cache 保鲜、FTS5 长期记忆检索、闭环 Skill 沉淀与多 Profile 网关隔离。
3. **如果你要做一个自己天天改、团队人人都能 10 分钟写个插件扩展的轻量 Coding 工具**：重点抄 **Pi** —— 克制的核心四件套、零过度抽象、丝滑的 TS 扩展心智模型。

## 二、可直接照抄的 10 个 Codex 黄金工程模式

![可直接照抄的 10 个 Codex 黄金工程模式](../assets/diagrams/15-codex-design-patterns.png)

不管你接下来是用 Python、TypeScript、Go 还是 Rust 写 Agent，下面这 10 条模式都是 `openai/codex` 用真实线上事故换来的结晶，**每一条都能单独拆出来直接落地**：

1. **SQ / EQ 有界双队列**：发意图与收事件彻底解耦，容量设为 `512` 这类合理上限提供背压，既防 OOM 又支持随时中断。
2. **唯一关联 `id` 贯通全链路**：并发流式 delta、警告、错误、审批恢复全部携带对应 `submission_id`，彻底杜绝前端竞态串台。
3. **V4A 无行号语义补丁**：针对 LLM 擅长语义上下文、不擅长计数行号的弱点重新设计 DSL，一次修改可覆盖增删改移动多个文件。
4. **4 级渐进 `seek_sequence`**：`exact → trim_end → trim → Unicode 归一化`，同时早退保护 `pattern.len() > lines.len()`，在严格与容错之间拿捏得恰到好处。
5. **OS 沙箱 + 只读子路径挖空**：即便开了 `workspace-write`，依然把 `.git`、`.git/hooks` 和配置目录锁为只读，堵死最隐蔽的间接提权漏洞。
6. **声明式 ExecPolicy（最严优先）**：把规则搬出业务代码，用 `ALLOW < PROMPT < FORBIDDEN` 有序枚举 + `max()` 判定，确保禁令永远盖过宽松通配规则。
7. **独立 Guardian 安全评审**：将“提议干活的主模型”与“审查风险的守卫模型”彻底隔离，专门捕获静态规则漏掉的语义绕过（如一行 Python 外传密钥）与 Prompt Injection。
8. **JSON Schema → TypeScript 签名生成**：`code-mode-protocol` 把工具声明转成模型最擅长的 TS 函数签名，大幅省 Token 并显著减少幻觉参数。
9. **稳定前缀保 KV Cache**：用 `split_prefix_updates` 把固定规则和每轮动态更新切开，绝不往 System Prompt 头部塞时间戳。
10. **Append-only JSONL + 倒序扫描 + 索引**：真相层只追加保安全，查询层倒序扫 + SQLite 索引保速度，配置和凭据各归其位（`config-schema` / `keyring-store`）。

## 三、常见误区与 FAQ

**Q1：Rust 一定比 Python/TS 更适合写 Agent 吗？**
不一定！大模型本身推理一次往往要 0.5~5 秒，语言执行差异在 LLM RTT 面前通常不是瓶颈。Rust 真正的不可替代优势在于：**极小的单二进制分发体积、极低常驻内存、严格的编译期状态机与协议约束，以及和 OS 沙箱/V8 FFI 的零摩擦集成**。如果你更看重业务迭代速度，Python 或 TypeScript 依然非常香。

**Q2：如果我只来得及先抄 3 条，该先抄哪 3 条？**
优先抄：**① SQ/EQ 唯一 id 双队列**（救交互）、**② V4A 原子补丁 + 边界保护**（救编辑成功率）、**③ ExecPolicy + `.git/hooks` 只读保护**（救机器安全）。

## 四、直接抄作业清单

- [ ] 明确自己产品的核心象限（安全底座 / 记忆网关 / 极简工具），不要把三个项目的复杂度全部叠在一起。
- [ ] 从 10 个黄金模式里勾选最痛的 3 个，写成团队的工程 RFC 规范。
- [ ] 在代码审查清单里加入一条硬规则：“任何新增工具调用路径，必须同时回答它的越界防御、审批档位和 Rollout 审计格式”。

## 五、一个实用的架构自检打分表：你的 Agent 现在处于哪个段位？

讲完横向对比和 10 个黄金模式，不如直接给自己手里的 Agent 项目做一次 3 分钟“体检”。每条满足得 1 分，满分 10 分：

| 自检维度 | 0 分（原型玩具） | 1 分（准生产/工业级） |
| --- | --- | --- |
| **1. 队列解耦** | UI 直接同步调用模型函数 | 有界 SQ/EQ 解耦 + 唯一 `id` 关联 + 随时可取消 |
| **2. 缓存保鲜** | System Prompt 头部含实时时间 | 前缀字节稳定 + 动态上下文沉底 + 会话级缓存键 |
| **3. 文件编辑** | 整文件覆写或脆弱行号 diff | V4A 语义补丁 + 模糊匹配 + 内存预演失败回滚 |
| **4. 边界防御** | 只做 `".." in path` 字符串检查 | `resolve()` 真实路径归属 + 封死 `.git/hooks` |
| **5. 命令策略** | 业务代码里写满正则 `if/else` | 声明式前缀规则 + 最严优先 + 无头 `never` 模式 |
| **6. 运行隔离** | 默认裸跑 `shell=True` | 原生 OS 沙箱（Seatbelt/bwrap/ACL）或容器隔离 |
| **7. 语义审查** | 完全依赖静态命令白名单 | 独立的 Guardian 审查层拦截外传/破坏/注入 |
| **8. 协议契约** | 前后端手写两套松散 JSON | 单一真源自动生成 TS / JSON Schema 夹具 |
| **9. 持久化** | 内存列表或全量覆写单 JSON | Append-only JSONL 流水 + 索引/倒序读取 |
| **10. 凭据安全** | API Key 明文写进配置和日志 | 系统钥匙串 / 环境变量托管 + 错误码脱敏 |

- **0–3 分（Hackathon 阶段）**：非常适合验证创意，但千万别把它接进带有生产密钥或未提交代码的真实仓库里。
- **4–7 分（团队内部可用阶段）**：已经具备不错的工程可靠度，把剩余薄弱项（尤其是 `.git/hooks`、回滚与 Rollout 审计）补齐即可放心给同事用。
- **8–10 分（工业级底座阶段）**：恭喜你，你手里这套 Harness 已经吸收了 `codex-rs` 最核心的工程智慧，不论底层模型怎么迭代更新，这套护城河都能稳稳接住它的每一次跃迁！

## 六、记住那个终极真相：模型在变，Harness 永恒

每隔几个月就会有更聪明、更快、更便宜的新模型发布，但下面这些物理与安全定律十年内都不会变：

- 操作系统文件系统依然没有自动后悔药，误删依旧惨痛。
- 网页、邮件和第三方 Issue 里依然可能藏着针对大模型的提示词注入。
- 长距离多轮对话里，Prefix Cache 依然是决定账单和延迟的头号杠杆。
- 多端产品里，逻辑复制粘贴三份依然会带来三倍的 Bug 与漂移。

**这正是我们花整整 9 章深度拆解 `openai/codex` 的终极理由——学会搭建一个配得上未来更强模型的工业级 Harness！** 接下来进入第 10 章，我们直接用纯标准库 Python 把这套骨架亲手敲出来并跑绿全部 14 项契约测试。

## 七、给准备亲自动手造 Agent 的你一条真心建议

很多朋友看完三大项目横评之后，容易陷入“我是不是得一口气把 Rust 的沙箱、Hermes 的记忆和 Pi 的热加载全抄齐”的焦虑。大可不必！真正聪明的路线是**先做对减法，再按痛点逐块加砖**：第 1 天先用你最熟的语言跑通一个极简核心循环；第 2 天补上 SQ/EQ 解耦与 JSONL 审计日志；第 3 天换上 V4A 语义补丁引擎和路径边界保护；第 4 天再把声明式策略墙和 Guardian 独立审查插进去。只要这四块地基打牢，你的 Agent 就已经击败了市面上绝大多数只会调 API 的演示玩具。至于更复杂的 V8 Code Mode、多端守护进程与跨机留言板，完全可以等真正撞上规模瓶颈的那一天再优雅地引入！
