# 第 6 章：持久化存储契约与闭环自学习引擎（Memory · Skills · Curator）

> **本章一句话心智模型**：真正的「越用越聪明」不是靠在线微调大模型权重，而是把对话事实放进 **SQLite WAL + FTS5 账本**、把用户偏好放进 **`USER.md` / `MEMORY.md`**、把可复用 SOP 沉淀成 **可完整读取、可修补、可回滚归档的 `SKILL.md`**。

大多数 AI 工具都有「金鱼记忆」——关掉窗口重新开一轮，昨天花了半小时才教会它的部署命令、代码风格偏好和踩坑记录全部归零。Hermes Agent 最让人上瘾的体验，是它用**非常朴素、透明、人类也能直接用 VS Code 打开审阅的文件与数据库**，构建出了一套扎实的**闭环自学习系统**。

---

## 6.1 持久化架构：领域 `Protocol` 契约 + SQLite WAL

![持久化架构：Protocol 契约、SQLite WAL 读写分离与谱系建模](../assets/diagrams/15-persistence-architecture.png)

### 一、为什么业务代码禁止直接 `import sqlite3`？

打开 [`persistence/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/persistence/)（189 个文件），Hermes 把存储层拆成两半：

- **上半层（纯契约，零驱动依赖）**：`persistence/core/`（包含类型化错误体系 `core/errors.py` 和 `StoreAdmin`）以及 5 个领域包：`conversation/`、`authority/`、`gateway/`、`housekeeping/`、`workers/`。它们只定义 `Protocol` 接口和数据记录类。
- **下半层（双实现）**：
  - 生产实现：`persistence/sqlite/`（SQLite WAL 模式，当前 **`SCHEMA_VERSION = 35`**）。
  - 测试实现：`tests/contracts/_reference/`（纯内存参考实现！同一套契约测试在 `backend` fixture 下同时跑 SQLite 和内存两端，既快又防语义漂移）。

上层所有调用方**只能通过 [`persistence_assembly.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/persistence_assembly.py)**（429 行）拿连接，而且按场景严格区分三扇门：

| 入口函数 | 使用场景 | 关键安全语义 |
| :--- | :--- | :--- |
| `open_persistence(profile_scope)` | 本进程管理自家 Profile 的库 | 可读写、可建库与执行 Schema 迁移 |
| `open_persistence_reader(target, patience_s)` | 跨进程或读取其他 Profile 的库 | **只读！绝不创建、迁移或修复**（注意保留 `-wal/-shm`，严禁用危险的 `immutable=1`） |
| `open_store_admin(path, read_only=True)` | 对无活体 Owner 的库做离线检查/快照 | 若后端不支持物理管理则显式返回 `AdminUnsupported` |

更狠的是，CI 守卫 `scripts/check --only backend-imports` 会扫描全仓库：只要业务文件绕过 `persistence_assembly.py` 偷偷 `import persistence.sqlite` 或直接调 `sqlite3`，立刻报错！

### 二、Schema v35 的四个绝妙表设计

打开 [`persistence/sqlite/_schema_ddl.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/persistence/sqlite/_schema_ddl.py)（1,215 行），下面这几张表非常值得做 Agent 的开发者直接抄作业：

```sql
-- 来源：persistence/sqlite/_schema_ddl.py:187-215 (真实源码节选)
-- 巧思 1：System Prompt 哈希去重，避免上万条会话重复存储同一份 10KB 提示词！
CREATE TABLE IF NOT EXISTS system_prompts (
    hash TEXT PRIMARY KEY,
    prompt TEXT NOT NULL
);

-- 巧思 2：sessions 表内置谱系字段（支持 branch / delegate / reset / compression 延续）
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    runtime_revision INTEGER NOT NULL DEFAULT 0,
    runtime_generation INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL,
    session_key TEXT,
    model TEXT,
    model_config TEXT,           -- JSON 内保存 _branched_from / _delegate_from / _reset_from 谱系标记
    system_prompt_hash TEXT,
    parent_session_id TEXT,
    started_at REAL NOT NULL,
    ended_at REAL,
    end_reason TEXT,             -- 'compression' / 'branched' / 'session_reset' / 'idle' ...
    message_count INTEGER DEFAULT 0,
    tool_call_count INTEGER DEFAULT 0
);
```

- **巧思 3**：`messages` 表同时保存 `active`、`compacted`、`_compressed_summary`、`reasoning_details`、`api_content`、`display_metadata`、`tool_call_uid` —— 这样 UI 渲染、模型回放、压缩审计、轨迹导出共享同一份单一事实源，却互不干扰！
- **巧思 4**：`session_admissions`、`worker_executions`、`worker_receipts` 把后台异步执行与准入回执落盘，为重启后对账和幂等保护打牢地基。
- **巧思 5（防误删 SQL 谓词）**：`_non_continuation_child_sql()` 用递归 CTE 精确区分「真正的压缩续篇」与「分支/子代理/重置会话」，防止一次清理任务误删用户分叉出来的珍贵历史！

---

## 6.2 闭环自学习引擎：`MEMORY.md` · `SKILL.md` · `Curator`

![闭环自学习引擎：MEMORY + SKILL.md + Curator 生命周期](../assets/diagrams/16-closed-learning-loop.png)

Hermes 把 Agent 的「长期知识」干净地切成了 **两层正交轨道**，绝不混为一谈：

| 轨道 | 载体 | 存什么 | 加载时机 |
| :--- | :--- | :--- | :--- |
| **事实与偏好（Memory）** | `MEMORY.md` / `USER.md` | 用户习惯、项目约定、环境路径、长期事实 | 启动时快照注入 System Prompt 静态区（会话中更新**下一会话生效**，保住 Prompt Cache！） |
| **过程与规程（Skills）** | `skills/<name>/SKILL.md` + `scripts/` | 多步排障 SOP、工具编排规范、领域操作手册（兼容 `agentskills.io`） | 启动时只放 **≤60 字符简介索引**；真正需要时通过 `skill_view` 按需加载**全文** |

> **为什么还要保留 SQLite FTS5 `session_search`？**
> 因为不可能把过去半年的 1,000 次对话全塞进 `MEMORY.md`！**`MEMORY.md` 存高密度结论，FTS5 存海量原始证据，辅模型负责总结召回**——这三者凑齐，才是真正实用的长期记忆架构。

### 为什么 `SKILL.md` 有 5 条看似苛刻的硬规范？

打开 [`skills/AGENTS.md`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/skills/AGENTS.md)，每条规范都是用真实模型犯过的蠢错换来的：

1. **`description` ≤ 60 字符、单句、句号结尾**：索引表里几十上百个技能排成列表，写得像小作文会严重稀释模型注意力、拉高每轮固定 Token 税。
2. **严禁在 `skill_view` 上加 `offset` / `limit` 分页！**
   这是全仓库重复强调了至少三次的铁律：**只要你给说明书类工具加了分页参数，大模型十有八九只读第 1 页就自信满满开始干活，直接跳过第 2 页里的安全警告和回滚步骤！** 宁可控制单个技能精炼在 ~100~200 行，也必须一次读完。
3. **正文引用原生工具名（反引号包裹）**：比如写 `search_files` / `patch` / `read_file`，而不是让模型退回到脆弱的 `grep` / `sed` / `cat` 管道。
4. **把复杂解析逻辑放进 `scripts/`**：不要让模型每次照着文字重新手写一遍正则解析器——给它一个稳定脚本路径，既省 Token 又稳 10 倍。
5. **严格审计 `platforms:` 声明**：脚本里凡是出现 `/tmp`、`fcntl`、`termios`、`osascript`、`systemctl` 等平台强绑定原语，必须在 frontmatter 里声明 OS 门控，优先用跨平台方案（`pathlib.Path`、`tempfile.gettempdir()`）。

### `Curator`（`agent/curator.py`）：给自进化加上「垃圾回收与回滚」

如果允许 Agent 无限制地往磁盘里写新 `SKILL.md`，半年后你的技能目录就会变成充斥着过期垃圾、重名冲突的坟场。Hermes 用 **`agent/curator.py`**（1,220 行）+ **`agent/curator_backup.py`** + **`tools/skill_usage.py`**（维护 `.usage.json`）实现了优雅的生命周期治理：

- **三态流转**：`active` →（超过 `stale_after_days` 无活动）→ `stale` →（超过 `archive_after_days`）→ `archived`（移入 `~/.hermes/skills/.archive/`）。
- **四大安全不变量**：
  1. **绝不物理删除**——归档（archive）是最高惩罚，随时可以 `hermes curator restore` 恢复。
  2. **仅管理 `created_by: "agent"` 技能**——人类写的内置技能和 Hub 安装的技能不在 LLM 自动评审范围内。
  3. **`pinned` 技能绝对免疫**——置顶技能豁免一切自动流转和 `delete`，但仍允许 Agent 通过 `patch` 继续改进它！
  4. **先快照再动刀**——每次运行前先用 `curator_backup.py` 打一份 `tar.gz` 备份，支持一键 `hermes curator rollback`；且 LLM 评审严格走 `auxiliary` 便宜模型。

---

## 6.3 外部记忆引擎插件接口（`memory_provider.py` + `context_engine.py`）

除了内置的 Markdown 记忆和 SQLite FTS5，Hermes 还抽象出了可插拔的 `MemoryProvider` ABC（`agent/memory_provider.py` + `agent/memory_manager.py`）和 `ContextEngine`（`agent/context_engine.py`），可无缝接入如 Honcho 等辩证式用户建模后端。

**关键生命周期细节**：会话结束时的记忆抽取回调 `on_session_end` 可能发生在回合结束、空闲驱逐、进程关闭或 `tui_gateway` 销毁等任意时刻；调用方**必须先显式绑定该会话所属的 Profile Scope**，而绝不能从 `os.environ` 猜测！记忆存储路径的唯一真相源永远是 `Path(_session_db.db_path).parent`。此外，记忆插件开后台线程必须使用 `spawn_context_thread()`（复制 `contextvars`），禁止裸 `threading.Thread()`。

---

## 6.4 可抄作业清单

- [ ] SQLite 必开 **`PRAGMA journal_mode=WAL;`**，并建一张 `system_prompts` 哈希去重表 + `messages_fts`（FTS5 + insert/update/delete 触发器）。
- [ ] 把长期知识分成 **`USER.md` / `MEMORY.md`（事实）** 和 **`SKILL.md`（过程）**，且会话中途写入默认下一会话才加载进 System Prompt（守住 KV-Cache！）。
- [ ] 技能读取工具 **`skill_manage(action="view")` 严禁分页**，一次性返回完整内容。
- [ ] 对 Agent 自动写入的记忆和技能加上基础安全扫描（拦截注入/危险命令）与字符上限，并记录 `.usage.json` 使用频次。
