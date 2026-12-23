# 第 5 章：工具系统、六大终端沙箱、`execute_code` RPC 与多模态预算

> **本章一句话心智模型**：**工具系统决定了 Agent 手脚能伸多远，沙箱与预算决定了它不会把你的电脑炸掉、也不会把你的钱包烧穿。**

如果说 Turn Loop 是大脑的思考节奏，那 `tools/`（300 个 Python 文件）和 `terminal_backends/`（53 个文件）就是 Hermes Agent 的双手与安全护具。这一章我们要拆解 5 个真正区分「玩具脚本」和「工业级 Code / 通用 Agent」的硬核设计。

---

## 5.1 声明式工具注册与双轨分发架构

![工具系统全链路：从声明式注册到 Inline / Registry 双轨分发](../assets/diagrams/10-tool-registry-and-discovery.png)

### 一、声明式注册 + 零漂移发现守卫

打开 [`tools/registry.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/registry.py)（1,200 行），Hermes 的工具注册链条刻意设计成 **无循环依赖的单向 DAG**：

- `tools/registry.py` 顶部不 import 任何具体工具文件。
- 每个工具文件（例如已重构为包结构的 `tools/builtin/files/tool.py`，含 `v4a.py` 补丁解析、`fuzzy.py` 模糊匹配、`guards.py` 写入守卫、`lint.py` 语法检查）在 import 时调用 `registry.register(...)`。
- `tools/registry.py::_TOOL_MODULES` 显式列出所有内置工具模块名，**CI 脚本 `scripts/check_tool_discovery.py` 会扫描全仓库**：只要有哪个 `tools/` 文件顶层调用了 `registry.register()` 却忘了登记进 `_TOOL_MODULES`，立刻红灯报错！
- **统一返回契约**：所有工具 handler 必须返回 JSON 字符串；唯一例外是多模态工具（看图/截图），允许返回标准信封：
  ```python
  {"_multimodal": True, "content": [text_part, image_url_part], "text_summary": "..."}
  ```
- **错误体长度封顶**：真实源码常量 `_MAX_TOOL_ERROR_CHARS = 2048`、`_MAX_LOGGED_ERROR_CHARS = 8192`。就算某个 C 扩展抛出了 50KB 的调用栈，塞回模型上下文的也永远不会超过 2,048 字符，完整版只落本地 DEBUG 日志。

### 二、动态 Schema 重写：彻底消灭「跨工具幻觉引用」

这是一个极其老辣的提示词工程细节！在 `tools/AGENTS.md` 中有一条硬规定：

> **工具 A 的静态 Schema `description` 严禁点名其他 toolset 里的工具 B！**
> （例如浏览器工具不准在描述里写 *"prefer `web_search` for simple queries"*。）

原因很简单：在某些平台或缺少 API Key 的环境下，`web_search` 根本没加载；如果模型在浏览器工具描述里读到了 "`web_search`"，它就会**幻觉调用一个不存在的工具**导致报错。Hermes 的优雅解法是在 `tools/schemas.py` 的 `get_tool_definitions()` 里通过 **`_DYNAMIC_SCHEMA_REWRITERS`**，只有在运行时确认工具 B 真的存在于当前可用集合时，才动态补上这句跨工具协同提示！

### 三、Inline vs Registry 双轨分发（消灭漂移的 if/elif 链）

打开 [`agent/inline_tool_executors.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/inline_tool_executors.py)（506 行），开篇注释直接点出了这次重构的历史教训：

> *These tools need live `AIAgent` state (stores, callbacks, session DB) and therefore bypass the tool registry. The table replaces two hand-maintained if/elif chains (`invoke_tool` and `execute_tool_calls_sequential`) that had drifted apart.*

原来顺序执行和并发执行各自维护了一套 `if name == "todo": ... elif name == "memory": ...` 链条，改了一个忘了改另一个，Bug 层出不穷！重构后全部收口成一张声明式派发表 `INLINE_TOOL_EXECUTORS`（含 `todo`、`memory`、`delegate_task`、`set_theme`、`tour`、`setup_mcp`、`video_read`），并统一套上 `_coerced()` 装饰器做参数强转、校验和 `hosted_tool_refusal()` 白名单检查：

```python
# 来源：agent/inline_tool_executors.py:434-446 (真实源码)
def _coerced(name: str, executor: InlineToolExecutor) -> InlineToolExecutor:
    def _exec(agent, args: dict, ctx: InlineToolContext) -> Any:
        from tools.context import hosted_tool_refusal
        if refusal := hosted_tool_refusal(name):  # 即使直调派发表也过同一套白名单
            return json.dumps({"error": refusal}, ensure_ascii=False)
        return call_with_arg_checks(
            registry.get_entry(name),
            coerce_tool_args(name, args),
            lambda checked: executor(agent, checked, ctx),
        )
    return _exec

INLINE_TOOL_EXECUTORS: dict[str, InlineToolExecutor] = {
    name: _coerced(name, executor) for name, executor in _RAW_INLINE_TOOL_EXECUTORS.items()
}
```

> **你自己的 Agent 也能立刻抄走的模式**：把工具分成两类——**① 需要活体 Agent 状态的工具**（内存、会话检索、子代理、UI 回调）走 Inline 派发表；**② 纯外部/可沙箱化工具**（文件、补丁、终端、搜索、MCP）走 ToolRegistry。双轨共用一套参数校验与 `on_tool_start` / `post_tool_call` 观察者钩子！

---

## 5.2 动态工具治理：BM25 检索、租户缓存与会话级门控

![动态工具治理：BM25 按需检索、多租户探测缓存与会话级门控](../assets/diagrams/11-tool-search-and-surface-gate.png)

随着工具数量突破 50 个、甚至挂载了多个外部 MCP Server，三个隐形问题会立刻爆发：

1. **Prompt 塞爆**：`tools/tool_search.py` 引入了基于 **Snowball Stemming + BM25** 的轻量工具检索引擎，平时只暴露最核心的窄腰工具，冷门或大批 MCP 工具按需搜索加载，保持冷启动上下文线性可控。
2. **多租户探测串号**：`tools/registry.py::_check_fn_cache` 的缓存 Key **不是简单的 `fn`**，而是 **`(fn, hermes_home_key())`**！而且所有 `check_fn` 必须通过 `agent.secret_scope.get_secret()` 读取密钥，严禁裸调 `os.getenv()`，防止 A 用户的密钥可用状态被误缓存给 B 用户。
3. **Surface 能力属于「会话」，绝不属于「环境变量」**：
   看图 11 右侧那张真值表——当用户在 Electron 桌面端通过 `URL + Token` 或 `Hermes Cloud` 连接远端后端时，远端进程里根本没有 `HERMES_DESKTOP=1`；反过来，用户在桌面端内嵌终端里跑 `hermes --tui` 时，进程里有 `HERMES_DESKTOP=1`，但它其实是个纯终端会话！所以 Hermes 把 `desktop_ui` / `project` 工具放进独立 Toolset，由 GUI Gateway 根据**会话来源**动态折叠注入，绝不猜环境变量！

---

## 5.3 六大终端执行沙箱与「父进程优先终止树」

![终端执行沙箱矩阵：7 种内置后端与父进程优先终止树](../assets/diagrams/12-terminal-backends-sandbox.png)

打开 [`terminal_backends/backends.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/terminal_backends/backends.py)，你会看到干净利落的表驱动分发，一行多余的 `elif` 都没有：

```python
# 来源：terminal_backends/backends.py:295-302 (真实源码)
_ENV_BUILDERS = {
    "local": _build_local_env,
    "docker": _build_docker_env,
    "modal": _build_modal_env,
    "daytona": _build_daytona_env,
    "vercel_sandbox": _build_vercel_env,
    "ssh": _build_ssh_env,
    "device": _build_device_env,
}
# device 属于强绑定后端：永不允许静默回退到配置好的默认后端，
# 否则本来想跑在用户个人电脑上的命令会被误执行到云端服务器上！
_BOUND_ENV_TYPES = frozenset({"device"})
```

除了支持本地、Docker、SSH、Modal、Daytona、Vercel Sandbox 与插件后端（如 Singularity/Apptainer）外，这里还有两个**血泪换来的生产级细节**：

### 细节 1：为什么终止进程必须「先杀父进程，再杀子进程」？

打开 [`terminal_backends/process_registry_termination.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/terminal_backends/process_registry_termination.py)（191 行）。很多开发者杀超时子进程时喜欢粗暴地把整个进程树从下往上先 `SIGTERM` 子进程——但在 Chromium / Electron 这类带监管器（supervisor）的程序上，**先杀 zygote 子进程会把一次正常的 `exit 0` 变成 `SIGTRAP` Core Dump 崩溃！**

Hermes 的 `_terminate_host_pid` 四步协议：
1. 快照记录完整后代 PID 树；
2. **只向记录的父进程发送 `SIGTERM`**；
3. 等待 `terminal.daemon_term_grace_seconds`，给父进程机会优雅关闭并回收自己的子进程；
4. 仅对忽略信号而存活的残留进程补发 `SIGTERM` → `SIGKILL`（最后才卸载 systemd scope）。

### 细节 2：子进程环境变量清洗（`served_profile_child_env`）

因为 Python 的 `contextvars` **不会跨越 `Popen` 进程边界**，所以任何为特定租户启动的终端命令、MCP stdio 子进程、`execute_code` 或子代理，都禁止直接 `os.environ.copy()`！必须经 `environments/local.py::served_profile_child_env()`：先用 `strip_launch_profile_env()` 剥离启动 Profile 的 `.env` 残留，再显式钉死目标 `HERMES_HOME` 与其专属密钥，最后经 `env_passthrough.py` 白名单透传。

---

## 5.4 `execute_code` RPC：折叠多步工具链的「零上下文膨胀」大杀器

![execute_code 零上下文膨胀机制：用 Python RPC 折叠多步流水线](../assets/diagrams/13-code-execution-rpc.png)

如果你只学一个「能把自研 Code Agent 效率瞬间拉升 3 倍」的技巧，那就是 **`execute_code` Python Kernel RPC**（源码见 [`tools/code_kernel.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/code_kernel.py)，1,255 行，以及远端版 `tools/code_kernel_remote.py`）。

对比一下同样一个任务——*「找出项目里 TODO 最多的前 5 个 Python 文件」*：

- **传统纯 JSON ReAct 模式**：搜索 → 返回 200 个路径 → 逐个 `read_file` → 20 个文件的全文全部塞进对话历史 → 5+ 次往返 RTT、20,000+ 中间 Token 账单，且垃圾文本永久污染上下文注意力！
- **Hermes `execute_code` RPC 模式**：模型只发 **1 次** 工具调用，写一段 6 行 Python 脚本，在持久 Python Kernel 里循环调用 `tools.search_files()` 与 `tools.read_file()`、在内存里完成计数排序，最后只 `print()` 出 5 行排行榜！**20 个文件的内容从未进入 LLM 上下文，节省 90%+ 中间 Token 与 3~5 倍延迟！**

同时，针对委派子代理启动的 Kernel，Hermes 用命名空间 `<parent-owner>::child::<child-session-id>` 进行隔离，在运行期间钉住以免被 `max_session_kernels` LRU 驱逐，退出时由 `shutdown_kernels_for_delegated_child()` 立即回收。

---

## 5.5 MCP 信任门控与多模态历史预算

![MCP 客户端信任门控与原生视觉嵌入历史预算](../assets/diagrams/14-mcp-and-multimodal-budget.png)

1. **MCP 客户端（`tools/mcp/`）**：拆分为 `models / manager / connection / transport / handlers / policy / schema / errors`。其中最关键的安全防线是 **`_record_scope_trust()` 与 `_trust_gate_check()`**：信任状态严格按 **Profile Home** 分桶存储，租户 B **绝不允许** 自动继承租户 A 对同名 MCP Server 的授权确认！
2. **原生视觉嵌入预算（[`tools/vision_tools_history_budget.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/vision_tools_history_budget.py)）**：
   很多做浏览器/GUI Agent 的人忽视了一个恐怖的事实：**只要把一张截图放进 `tool` 返回结果，它就永远躺在对话历史里，后续每一轮 API 调用都会把这张图再重传一遍！**
   Hermes 因此立下了两个全局闸门（浏览器截图与读图工具共用同一计数器，禁止各写一套）：
   - **体积目标钳制**：`_DEFAULT_EMBED_TARGET_BYTES = 256 * 1024`（256 KB），合法区间 `[64 KB, 4 MB]`。
   - **重复看图熔断**：Key 为 `(session_id, resolved_source)`（区域裁剪与原图共享计数！），防止子代理陷入「截图 → 看不清 → 再截图」的烧钱死循环。

---

## 5.6 可抄作业清单

- [ ] 工具出错时统一截断返回体（例如 `_MAX_TOOL_ERROR_CHARS = 2048`），绝不让巨型 Traceback 冲垮模型上下文。
- [ ] 把 **精准 `patch_file`** 做成默认编辑工具（要求 `target` 在文件中**恰好匹配 1 次**，匹配 0 次或多次直接拒绝），比整文件覆盖省 Token 且安全十倍。
- [ ] 终端工具务必加 `timeout` + `start_new_session=True` + **进程组先 `SIGTERM` 等待宽限期再 `SIGKILL`**（直接抄 `mini_hermes/tools.py`）。
- [ ] 准备做复杂 Code Agent 时，立刻加上 **`execute_code`（或 sandboxed QuickJS/Python RPC）**，让模型用代码编排多步检索与统计。
- [ ] 接入截图/视觉工具时，第一天就加上图片压缩目标字节上限（256 KB）与同源重复调用计数器。
