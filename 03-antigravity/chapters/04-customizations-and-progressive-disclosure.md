# 第 4 章：5 层定制发现与渐进披露 —— Rules / Skills / Plugins / Hooks / Sidecars 全拆解

> **一句话心智模型**：**定制系统的成败取决于两个工程问题：一是“放进目录的文件到底谁生效、同名听谁的”（5 层发现 + `realpath` 去重），二是“挂了 100 份规范怎么不把上下文窗口撑爆”（双独立 20K 预算池 + 渐进披露）。**

---

## 一、真实的翻车现场：规则越写越多，AI 反而越来越笨

几乎每个重度用过 AI 编程工具的团队，都会踩过这个经典的坑：

第一周，大家兴冲冲在仓库里建了一份 50 行 `AGENTS.md`，效果拔群。第三周，前端同学塞进 300 行 React 规范，后端同学塞进 400 行数据库迁移禁忌，安全同学又塞进 250 行密钥审查清单。到了第二个月，每次不管你只是改一个 README 错别字，还是问一行 CSS 居中的问题，系统都要先把这 20,000 字“圣经”全量塞进上下文。

结果就是三重灾难：
1. **注意力稀释**：模型被不相干的 SQL 规范分散注意力，反而忘了你眼前要求改的 CSS。
2. **配额与延迟双爆**：每轮对话白白烧掉几千上万输入 Token，响应慢如蜗牛。
3. **冲突变成玄学**：个人目录、公司共享配置、子项目 `.agents/` 里同时放了两个叫 `deploy` 的技能，加上软链接反复引用，没人知道到底加载了哪一份。

Antigravity 用一整套严密的**发现协议 + 预算隔离 + 渐进披露**机制，彻底根治了这些问题。

![5 层定制发现机制](../assets/diagrams/05-customization-discovery.png)

---

## 二、5 层定制发现机制：向上回溯、优先级覆盖与去重

对照公开文档 [Customization discovery](https://antigravity.google/docs/customization-discovery)，Antigravity 从 **Workspace（项目级）** 与 **Personal（个人级）** 两大范围读取定制内容，并严格按下面的顺序扫描和裁决冲突：

### 1. 同名冲突 5 层优先级（1 最高 → 5 最低）

| 优先级 | 来源位置 | 说明 |
| --- | --- | --- |
| **1** | 仓库内个人目录 | 若仓库根 `.gemini/config.json` 配置了 `"personal_customization_dir": "people/{user}"`，优先读取 `people/<user>/.agents/` |
| **2** | Workspace 向上回溯链 | 从当前工作目录（`services/api/`）逐级向上扫至仓库根（`.git` 或 `.jj`），绝不越过仓库根，**也不向下钻子目录** |
| **3** | 个人全局配置 `~/.gemini/config/` | Windows 下为 `%USERPROFILE%\.gemini\config\`，在 App 与 CLI 之间通用 |
| **4** | 跨工具 `~/.agents/skills/` | 仅用于开放标准 Agent Skills；同名时 `~/.gemini/config/skills/` 胜出 |
| **5** | Built-in 内置目录 | 平台内置技能与代理（如 `agy-customizations`、`run-workflow`、`research`、`browser`） |

> **CLI 补充说明**：Antigravity CLI 还会读取 `~/.gemini/antigravity-cli/skills/` 与 `~/.gemini/skills/`（App 不读），且在 CLI 里它们的优先级高于上述 5 层，Manifest 的 `exclude` 也无法隐藏它们。

### 2. 三条最容易踩坑的硬规则

1. **只做一级扁平扫描**：`.agents/rules/security/api-keys.md` 和 `.agents/skills/database/migrate-schema/` 默认会被**直接跳过**！要加载嵌套项，要么挪上一层，要么写进发现清单 JSON。
2. **Rules 累加，Skills / Agents 单胜出**：发现的所有 Rules 会合并在一起生效；而同名的 Skills 或 Custom Agents 只保留优先级最高的那一份。插件内的技能自动带 `<plugin>:<skill>` 命名空间，天然免冲突。
3. **Realpath 归一化去重**：解析符号链接后的真实绝对路径只计入一次，防止同一份规则或技能因为软链接被双倍加载和双倍扣预算。而且系统在**每一轮对话前自动热重读**（CLI 可手动 `/skills reload`）。

### 3. 用 Discovery Manifest 跨项目复用

对于不在标准目录、或嵌套更深的规则与技能，可以放在 `.agents/skills.json`（或 `rules.json` / `agents.json` / `plugins.json`）里显式挂载：

```json
{
  "inherits": [
    {
      "path": "/home/developer/team-config/.agents/skills.json",
      "include_only": ["fix-lint-errors"]
    }
  ],
  "entries": [
    {
      "path": "tools/agent-skills",
      "exclude": ["load-test"]
    },
    {
      "path": ".agents/skills",
      "include_only": ["database/migrate-schema"]
    }
  ]
}
```

注意：**Manifest 不支持通配符**（`load-*` 匹配不到 `load-test`），路径支持相对路径、绝对路径与 `~/` 家目录展开。

---

## 三、渐进披露与双独立 20,000-Token 预算池

解决“谁被发现”之后，下一个核心问题是“**怎么省 Token 又不丢能力**”。

![渐进披露与双 20K 预算池](../assets/diagrams/06-progressive-disclosure.png)

Antigravity 把常驻预算拆成**两个互不挤占的 20,000-Token 预算池**：

- **预算池 A（Rules Budget · 20,000 tokens）**：只计算全局与当前激活的 `always_on` 规则。超出后，体积最大的规则会被**自动降级为轻量指针**（`- <path>: <description>`），模型需要时再去读文件。单文件（展开 `@[label](path)` 引用后）上限 **24,000 字节**。
- **预算池 B（Customization Budget · 20,000 tokens）**：由所有用户 Skills、Custom Subagents、Workflows、MCP 工具共享（内置技能不占此预算）。每个用户 Skill 默认只计入 `name + path + description`；超出时先驱逐体积最大的条目（仅剩名称，去掉描述）。

### Rules 的四种 `trigger` 模式

独立文件 `AGENTS.md` 和 `GEMINI.md` 无需 Frontmatter，默认 `always_on`；而放在 `.agents/rules/*.md` 里的模块化规则**必须**在顶部声明合法的 YAML Frontmatter：

```markdown
---
trigger: model_decision
description: "Apply these guidelines whenever writing or reviewing database migrations or SQL schema changes."
---

# Database Migration Rules
1. Never drop or rename a column in a single deployment; use expand-and-contract.
2. Always add `CONCURRENTLY` when creating indexes on existing PostgreSQL tables.
```

四种合法触发值：
- `always_on`：每轮全量注入（慎用，只放全仓铁律）
- `model_decision`：平时只挂路径和 `description`，任务匹配时模型才读全文（**最推荐用于领域长文档**）
- `glob`：只有操作匹配 `globs: "*.proto, **/*.pb.go"` 的文件时才激活
- `manual`：仅在显式 `@` 提及时加载（适合发版检查单，App 支持）

> **静默丢弃陷阱**：`.agents/rules/*.md` 如果漏写 Frontmatter，或者把 `always_on` 误写成驼峰 `alwaysOn`，系统会**静默丢弃**该规则，不报错！写完记得用 App 的 `Settings > Projects > Customizations` 或 CLI 的 `/skills` 检查到底加载了没。

### Skills 的三阶段渐进披露与 Negative Triggers

Skills 遵循开放的 [Agent Skills](https://agentskills.io/home) 标准，生命周期严格分为三步：
1. **Discovery（发现）**：每轮只向模型展示 `name` + `description` + 路径。
2. **Activation（激活）**：任务相关或用户敲 `/<skill-name>` 时，才按需读取 `SKILL.md` 正文（单次文件读取上限 **800 行 / 45 KiB**；预加载模式正文截断上限 **24,000 字节**）。
3. **Execution（执行）**：大篇幅参考表挪进 `references/`，可重复脚本放进 `scripts/`（提示模型先跑 `--help` 当黑盒调用，别把整份源码读进上下文）。

**高手都在用的防误触发技巧——写 Negative Triggers**：

```yaml
---
name: database-migrations
description: >-
  Creates, validates, and applies PostgreSQL schema migrations using Prisma.
  Use when adding tables, altering columns, or writing migration scripts.
  Don't use for ad-hoc read queries, seed data, or ORM query debugging
  (use the database-query skill instead).
---
```

当技能库涨到三五十个时，一句简短的 `"Don't use for..."` 就能大幅降低语义路由误激活！

---

## 四、五大定制原语横向对比：Rules / Skills / Plugins / Hooks / Sidecars

除了 Rules 和 Skills，Antigravity 还提供了 Plugins、Hooks 与 Sidecars 三种原语。一张图看懂它们的分工：

![五大定制原语对比矩阵](../assets/diagrams/07-five-customization-types.png)

### 1. Hooks（确定性生命周期拦截器）
规则只能“劝”模型遵守；**Hooks 则是 100% 硬执行的 Shell 脚本安检门**。它支持六大事件：`SessionStart`、`PreToolUse`、`PostToolUse`、`PreInvocation`、`PostInvocation`、`Stop`，并用正则 `matcher` 精确绑定真实工具名（如 `read_file`、`write_file`、`run_command`、`call_mcp_tool|mcp_.*`、`browser_.*`）。

```json
{
  "my-linter-hook": {
    "PostToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          { "type": "command", "command": "./scripts/lint.sh", "timeout": 10 }
        ]
      }
    ]
  },
  "safety-gate": {
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          { "command": "./scripts/safety-check.sh" }
        ]
      }
    ]
  }
}
```

### 2. Sidecars（后台常驻进程与定时 Automations）
仅在 **Antigravity App**（全局 `~/.gemini/config/sidecars/` 或全局插件内）运行，**不从仓库级 `.agents/plugins/` 运行**以防偷跑。它既可以守护自定义脚本，也能用内置 `schedule` + cron 表达式（支持 `CRON_TZ=America/Los_Angeles 0 9 * * 1`）定时通过 `agentapi new-conversation` 拉起无人值守代理：

```json
{
  "display_name": "Weekly PR check",
  "description": "Lists open pull requests with failing checks every Monday at 9:00 AM.",
  "builtin": "schedule",
  "args": [
    "CRON_TZ=America/Los_Angeles 0 9 * * 1",
    "agentapi",
    "new-conversation",
    "--",
    "In ${repo_dir}, list my open pull requests with failing checks."
  ]
}
```

如果 Sidecar 声明了 `agent_permissions` 或 `arguments`，启用前会强制弹出权限审查对话框，并在 `~/.gemini/antigravity/sidecar_data/<sidecarId>/` 下隔离存储 `data/`、`logs/` 和 `events/`。

### 3. Plugins（版本化分发打包箱）
把 **Skills + MCP Server + Custom Agents + Rules + Hooks + Sidecars** 打成一个带 `plugin.json` 的版本化目录，用 `agy plugin validate <path> --strict` 校验，一键发布到 Marketplace 或跨项目安装（App 与 CLI 自动同步）。

### 实战排错手册：定制文件“明明放了却没生效”？按这 5 步查

在日常使用和团队推广过程中，80% 的“我的规则/技能失灵了”都能用下面五步在 30 秒内定位：

1. **查扫描深度**：是不是不小心建成了 `.agents/rules/backend/sql.md` 或 `.agents/skills/db/migrate/SKILL.md`？默认扫描只有**一层深度**，要么上移一级，要么登记到 `rules.json` / `skills.json` 的 `include_only` 字段里。
2. **查 Frontmatter 合法性**：`.agents/rules/*.md` 是否漏了顶部 `---`？是不是手误写成了驼峰 `alwaysOn` / `modelDecision`？只要不是四个精确枚举值（`always_on`、`model_decision`、`glob`、`manual`），规则会被**静默丢弃**。
3. **查所在目录层级**：是不是把 `AGENTS.md` 放在了工作区**下方**的子目录（比如打开仓库根，却把规则写在 `src/api/AGENTS.md`）？向上回溯链只往父目录走，绝不向下钻。
4. **查信任状态与预算溢出**：Hooks、MCP、Custom Agents 和可执行插件在**未信任仓库**里会被 Restricted Mode 拦截；而如果 `always_on` 规则塞太满超过了 20,000-Token 预算池，大文件会自动降级成轻量指针，别误以为“没加载”，去 App 的 `Settings > Projects > Customizations`（或 CLI `/skills`）里一眼就能看到当前实际生效的清单与 Token 占比。
5. **查同名覆盖与 App/CLI 差异**：如果你在 CLI 里把技能放进了 `~/.gemini/skills/`，桌面 App 是不会读这个目录的；想两端通用，务必统一放在 `~/.gemini/config/skills/`。另外别忘了 Manifest 里不支持 `load-*` 这种通配符，必须写完整名称或相对路径。

把这套五步排查清单贴在团队 Wiki 上，能省下无数次“是不是模型变笨了”的无效争吵。

---

## 五、公开文档锚点

- 5 层发现与 Manifest 语法：[Customization discovery](https://antigravity.google/docs/customization-discovery)
- Rules 触发模式与预算限制：[Rules](https://antigravity.google/docs/rules)
- Skills 开放标准与渐进披露：[Agent skills](https://antigravity.google/docs/skills)
- 插件体系与打包分发：[Plugins](https://antigravity.google/docs/plugins)
- 生命周期钩子与事件格式：[Hooks](https://antigravity.google/docs/hooks)
- 后台进程与定时自动化：[Sidecars](https://antigravity.google/docs/sidecars)
- 上下文与 Token 工程入门：[Context and tokens](https://antigravity.google/docs/learn/context-and-tokens)

---

## 六、常见问答（FAQ）

**Q1：什么时候该写 Rule，什么时候该写 Skill，什么时候必须上 Hook？**
- **不变的约束和禁忌**（“禁止直接导入 `internal/`”）→ **Rule**
- **可复用的多步工作流**（“如何执行数据库零停机迁移”）→ **Skill**
- **绝对不能靠模型自觉的安全/格式底线**（“拦截 `rm -rf` / 写完必跑 `prettier`”）→ **Hook**

**Q2：为什么我放在 `src/routes/AGENTS.md` 里的规则没有生效？**
因为发现扫描**只从工作区根目录向上回溯到仓库根（`.git` / `.jj`），绝不向下钻子目录**。如果工作区开在仓库根，子目录里的 `AGENTS.md` 不会被自动加载。

**Q3：把一大堆 Skill 全装上会不会让模型变慢？**
不会全量注入正文，但每条 Skill 的 `name + path + description` 依然会占用共享的 **20,000-Token Customization Budget**。保持 `description` 简洁并加上 Negative Triggers，才是长期维护的最佳实践。

---

## 七、直接抄作业检查单

- [ ] 实现 **5 层向上回溯发现 + `realpath` 去重**，并区分 `Rules` 累加与 `Skills/Agents` 覆盖语义。
- [ ] 为常驻文本与动态扩展工具设立**两个独立预算池**，溢出时优雅降级为轻量指针而非粗暴截断丢弃。
- [ ] 在 Skill 注册时强制只注入元数据索引，**正文必须在显式激活时懒加载**。
- [ ] 用 **Hook（硬拦截）** 兜住红线，绝不把安全底线全部押注在自然语言 Prompt 的“自觉性”上。
