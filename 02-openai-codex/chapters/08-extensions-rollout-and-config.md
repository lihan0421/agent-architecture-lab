# 第 8 章：扩展体系、Rollout 持久化与配置/凭据安全

> **一句话心智模型**：**核心越小越长寿**——Codex 把 17 类易变业务全放进 `ext/`，用 Append-only JSONL 保住真相不丢，用反向扫描与 SQLite 保住历史秒开，用 `config-schema` 防配置写错，用 OS Keyring 防秘钥裸奔。

![扩展体系全景：Hooks / Skills / Memories / MCP / Connectors](../assets/diagrams/12-hooks-skills-memories-mcp.png)

## 一、14 个生命周期 Hooks：给外部世界留出精准“插针点”

在企业落地时，安全合规和工程团队总会提各种定制需求：“每次工具调用前帮我发一条审计日志”、“每次准备压缩历史前先存一份快照”、“每次模型完成回答自动跑一下公司内部 linter”。如果全往 `core` 里硬编码 `if/else`，核心代码三个月就会肿成大泥球。

[`codex-rs/hooks/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/hooks/src/lib.rs) 直接给出了 **14 个标准生命周期钩子**：

```rust
pub const HOOK_EVENT_NAMES: [&str; 14] = [
    "PreModelRequest",
    "PostModelRequest",
    "PreToolUse",
    "PermissionRequest",
    "PostToolUse",
    "PreCompact",
    "PostCompact",
    "SessionStart",
    "SessionEnd",
    "UserPromptSubmit",
    "SubagentStart",
    "SubagentStop",
    "Stop",
    "Interrupt",
];
```

这还不算完，它还专门配套了 `output_spill.rs`（钩子吐出超长输出时自动溢写到临时文件，不撑爆上下文）和 `engine/plugin_trust.rs`（防止来路不明的插件偷偷注册恶意钩子）。

## 二、Skills、Memories、MCP 与 Connectors 的清晰分工

在 17 个 `ext/` 扩展 crate 与基础 crate 之间，每个概念都有严格边界，毫不重叠：

- **Skills（[`skills/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/skills/src/lib.rs) + `ext/skills`）**：教 Agent “某类任务的标准操作手册（SOP）”。支持缓存技能根目录快照（`SkillRootSnapshotCache`）、检测命令中的隐式技能调用、解析 `$` 提及语法，并对技能附带脚本做独立 `skill_approval` 审批。
- **Memories（[`ext/memories/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/ext/memories/src/lib.rs)）**：跨会话记住团队偏好与项目经验。在 `memories` 命名空间下干净地暴露 4 个工具：`add_ad_hoc_note`、`list`（默认及上限 2,000 条）、`search`（默认及上限 200 条）、`read`（默认上限 20,000 tokens），并将开发指令里的记忆摘要严格控制在 **2,500 tokens** 以内，绝不让老记忆挤占当前任务上下文。
- **MCP（[`ext/mcp/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/ext/mcp/src/lib.rs)）**：连接外部工具生态的标准协议。通过 `McpServerContributor` 接口挂载托管插件运行时与 `McpEventStreamManager`。
- **Connectors 与 Web Search（`ext/connectors`、`ext/web-search`）**：分别封装插件应用声明加载（`PluginAppProvider`）与联网搜索的工具定义/输出格式化/历史记录。

## 三、Rollout 持久化、Config Schema 与 Keyring 凭据安全

![Rollout 持久化、Config Schema 与 Keyring 凭据安全](../assets/diagrams/13-rollout-and-config-schema.png)

再看支撑长期可靠运行的三大基础设施：

### 1. `rollout`：为什么选 Append-only JSONL 而不是只存一个大 JSON？

假设一次长会话已经跑了 200 轮，存了 15MB 历史。如果每次新消息都把整个 JSON 重新序列化覆盖写入，不仅写入越来越慢，只要写到一半断电或被 `kill -9`，**整份会话记录当场损坏归零**。

[`codex-rs/rollout/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/rollout/src/lib.rs) 采用工业界最经典组合：

- **真相源是只追加的 JSONL**：每行一条带递增序号 `ordinal` 的 `RolloutLine`，配合 `writer_lock.rs` 防多进程写花。崩溃最多丢最后半行，前面 199 轮完好无损。
- **毫秒级读取**：`reverse_jsonl_scanner.rs` 从文件末尾倒序扫描快速恢复最近状态；`seekable_reader.rs` 按偏移随机寻址，绝不一口气把 200MB 历史读进内存。
- **冷数据压缩 + SQLite 索引**：`compression.rs` 自动压缩历史文件；`state_db.rs` 与 `session_index.rs` 为跨会话搜索和列表提供秒级索引。
- **图片降级**：当历史里的本地图片文件已丢失时，优雅替换为 `UNAVAILABLE_IMAGE_TEXT` 占位符，确保整段会话依然能无报错回放。

### 2. `config-schema`：让配置文件告别“靠猜写错字段”

[`codex-rs/config-schema/src/main.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/config-schema/src/main.rs) 实现了一个专职小工具 `codex-write-config-schema`，直接从 Rust 配置结构体导出规范化的 **`core/config.schema.json`**。用户在 VS Code 里编辑 `config.toml` 时直接获得自动补全与红线报错，CI 也能自动验证文档和代码零漂移。

### 3. `keyring-store`：连报错日志都绝不沾染半个秘钥字符

打开 [`codex-rs/keyring-store/src/lib.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/keyring-store/src/lib.rs)，你会看到一段教科书级的安全注释：

```rust
/// Additional telemetry detail from typed errors only. Never inspect credential payloads.
pub fn failure_reason(&self) -> Option<&'static str> {
    // ...
    #[cfg(target_os = "macos")]
    match native.code() {
        -25299 => Some("duplicate_entry"),         // errSecDuplicateItem
        -25308 => Some("interaction_not_allowed"), // errSecInteractionNotAllowed
        -128 => Some("user_canceled"),             // errSecUserCanceled
        _ => None,
    }
}
```

它直接把 API Key 托管给操作系统原生钥匙串（macOS Keychain / Linux Secret Service），并且**遥测只允许读取类型化错误码，严禁检查或上报任何凭据载荷**。连异常排查路径都被锁死了，这才是真正把安全写进肌肉记忆的工程文化。

## 四、常见误区与 FAQ

**Q1：如果我用 SQLite 索引了所有会话，还需要留 JSONL 文件吗？**
建议保留！JSONL 是天然可读、易备份、可 `grep`、不怕数据库 Schema 升级崩坏的黄金真相源；SQLite 只是加速查询的派生物，丢了还能随时从 JSONL 重建。

**Q2：`ext/memories` 为什么给 `read` 和摘要分别设 20,000 和 2,500 tokens 上限？**
为了防止“记忆反噬”。如果一个项目攒了半年笔记全塞进提示词，不仅费钱，还会分散模型对当前真正 Bug 的注意力。有预算上限，才能逼系统做精选和按需检索。

**Q3：为什么 macOS Keychain 的 `-25308`（`interaction_not_allowed`）要单独映射？**
因为用户在 SSH 或无头 CI 环境下运行 CLI 时，系统钥匙串无法弹出密码授权框；提前映射成清晰的语义错误码，能立刻引导用户改用环境变量或重新解锁钥匙串。

## 五、直接抄作业清单

- [ ] 给你的 Agent 留出精简的生命周期 Hook 接口（至少包含 `PreToolUse`、`PostToolUse`、`PreCompact`、`SessionStart`、`SessionEnd`）。
- [ ] 会话持久化一律采用“Append-only JSONL 写真相 + 可重建索引加速查询”。
- [ ] 对记忆读取和历史回放设置硬 Token 预算，并处理图片/附件丢失时的优雅降级占位。
- [ ] 永远不要把 API Key 硬编码或打进调试日志；错误信息只记录类型化原因码。

## 六、深入拆解：`rollout` 大文件倒序扫描为什么是“用得越久越觉得真香”的设计？

很多团队刚做 Agent 时，会话历史通常只有十几 KB，`json.load(open("session.json"))` 瞬间就读完了，于是觉得“优化读取纯属过度设计”。但只要你的工具真正走进重度开发者的日常，很快就会出现长达数天、夹杂着大量代码 diff、测试日志和截图信封的超级会话文件（动辄几十到上百 MB）。

想象一下如果用户打开一个 120MB 的历史会话列表，程序为了展示“最近一句用户提问 + 时间戳 + 会话标题”，把磁盘上 50 个会话全部从头解析一遍——**光打开列表界面就要转圈 8 秒，内存瞬间飙升好几个 G**。

`codex-rs/rollout` 里的三个小模块完美演示了如何不靠重型外部基础设施就把体验做到毫秒级：

1. **`reverse_jsonl_scanner.rs`**：从文件**最后一个字节**往前按块扫描换行符，只需读取末尾几 KB 就能拿到最近几轮状态和收口摘要，时间复杂度从 $O(N)$ 直接降到 $O(1)$。
2. **`seekable_reader.rs`**：结合记录偏移索引实现按需随机寻址，用户往上滚动翻看历史时才去拉取对应片段。
3. **`compression.rs` + `image_envelope.rs`**：老会话自动压缩省磁盘；超大 base64 图片剥离成独立引用信封，防止一张 5MB 的报错截图让每次 JSONL 扫盘都跟着负重前行。

## 七、企业级配置管理的“多层覆盖栈”心智模型

在真实公司里，一个配置项往往同时有好几个“老板”想管它：公司安全部想全局锁死 `sandbox_mode = "workspace-write"`，个人想在自己的全局 `config.toml` 里配偏好的默认模型，某个开源仓库想在项目配置里启用专属的 MCP 服务器，你又想在临时跑一次命令时用 CLI 参数覆写一下模型名称。

如果代码里没有清晰的优先级与约束校验栈，结果一定是“谁后读谁覆盖”，安全红线随便一个仓库级配置就能悄悄关掉。`codex-rs` 通过多层配置栈 + `ConstraintResult` 强制校验解决了一切冲突：

- **最高层（不可逾越）**：企业/系统托管策略（Managed Requirements），定义绝对安全下限（比如禁用 `danger-full-access`）。
- **中间层（个人与项目偏好）**：用户全局 `config.toml`、命名 Profile（`ProfileV2Name`）与项目工作区配置，只能在托管策略允许的框架内做定制。
- **最底层（单次临时覆盖）**：当前命令行的 `--model`、`--sandbox` 等瞬时参数，同样要过策略约束校验——如果企业管理员禁止了某个模式，单次 CLI 参数也会被礼貌而坚定地拒绝。

再配合 `config-schema` 自动生成的 `core/config.schema.json`，从“开发者敲配置文件”到“CI 检查配置合规”再到“运行期安全约束”，整条链路严丝合缝。

## 八、为什么“可回放 + 可审计”是 Agent 真正走进生产的前提？

传统 Web 后端出 Bug，工程师可以看调用栈、看 SQL 参数、重放一条 HTTP 请求就能精准定位；而大模型驱动的 Agent 具有天然的随机性，如果缺少像 `rollout` 这样完整忠实的 append-only JSONL 流水，线上一旦出现“昨天明明修对了、今天却把测试全删了”的灵异事件，整个团队只能对着空气猜谜。把每一次用户提交、上下文快照、工具调用、策略拒绝理由、Guardian 评分以及最终输出都按单调递增 `ordinal` 老老实实落盘，你就拥有了一台专属的“黑匣子飞行记录仪”——既能随时向安全合规部门交出审计报告，也能把翻车样本一键转成回归测试集，推动整个系统越跑越稳。
