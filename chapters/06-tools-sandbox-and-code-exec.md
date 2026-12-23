# 第 6 章：工具生态、终端沙箱、`execute_code` RPC 与浏览器 / 桌面外延

> **本章一句话心智模型**：**工具决定了 Agent 的手脚能伸多远，沙箱与预算决定了它不会把你的电脑搞崩、也不会把你的钱包烧穿；而最厉害的提效秘诀，是让模型「写一段 Python 脚本批量调工具」，而不是傻乎乎一轮调一个。**

前一章我们精读了 Code Agent 最核心的「改代码 + 循环护栏」。这一章我们把整个 `tools/`（300 个 `.py` 文件）和 `terminal_backends/`（53 个 `.py` 文件）的其余王牌全部拆开：**注册分发、动态治理、7 种终端沙箱、Python Kernel RPC、MCP 信任与视觉预算，以及 v2.0 新增的浏览器 CDP 路由和 `computer_use` 桌面操控！**

---

## 6.1 声明式工具注册与双轨分发：消灭会漂移的 `if/elif` 链

![工具系统全链路：从声明式注册到 Inline / Registry 双轨分发](../assets/diagrams/10-tool-registry-and-discovery.png)

想象一下，如果你的工具系统里同时有「顺序执行」和「并发执行」两条代码路径，每条里面都手写了一串 200 行的 `if name == "todo": ... elif name == "memory": ...` —— 用不了两周，这两串逻辑肯定会改漏一边，产生极其诡异的 Bug。

**这正是 Hermes 源码里发生过的真实重构**（见 [`agent/inline_tool_executors.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/inline_tool_executors.py) 开篇注释）：

> *The table replaces two hand-maintained if/elif chains (`invoke_tool` and `execute_tool_calls_sequential`) that had drifted apart.*

Hermes 用三招把整个工具系统理得像钟表一样整齐：

1. **单向无环注册表（[`tools/registry.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/registry.py)）**：
   - 注册表文件本身不 import 任何具体工具文件，彻底消灭循环依赖；
   - 每个工具在自己的模块顶层调 `registry.register(name, toolset, schema, handler, check_fn, requires_env)`；
   - CI 脚本 `scripts/check_tool_discovery.py` 自动扫描全仓库，只要哪个文件注册了工具却忘了列进 `_TOOL_MODULES`，立刻红灯报错！
   - 所有 handler 统一返回 JSON 字符串（多模态返回图片时例外，用 `{"_multimodal": True, "content": [...], "text_summary": ...}` 信封）。
   - **错误体长度封顶**：`_MAX_TOOL_ERROR_CHARS = 2048`（本地 DEBUG 日志留 `8192`），绝不让一段失控的 50KB 异常栈炸穿上下文。
2. **双轨分发（Inline vs Registry）**：
   - **Inline 轨道（`INLINE_TOOL_EXECUTORS` 表）**：那些需要直接摸到活体 `AIAgent` 内部状态的工具（`todo`、`memory`、`delegate_task`、`set_theme`、`tour`、`setup_mcp`、`video_read`），拦截在普通注册表之前直通派发表，并统一套上 `_coerced()` 装饰器做参数强转、校验和 `hosted_tool_refusal()` 白名单检查。
   - **Registry 轨道（`handle_function_call()`）**：无状态或可丢进远程沙箱的工具（`read_file`、`patch`、`terminal`、`execute_code`、`browser_exec`、MCP 工具）。
3. **动态 Schema 重写（消灭「跨工具幻觉引用」）**：
   **这条技巧太实用了！** Hermes 严禁工具 A 的静态说明文案里点名另一个 toolset 里的工具 B（例如不许在浏览器工具描述里写「简单查询优先用 `web_search`」）。为什么？因为一旦某个用户的环境里没配 `web_search` 的 Key，模型读到这个名字就会**幻觉调用一个不存在的工具**！正确解法是在运行时由 `tools/schemas.py` 的 `_DYNAMIC_SCHEMA_REWRITERS` 检查——**只有 `web_search` 此刻真的可用，才动态把这句协作提示拼进描述里！**

---

## 6.2 动态工具治理：BM25 按需搜索、租户缓存与会话级门控

![动态工具治理：BM25 按需检索、多租户探测缓存与会话级门控](../assets/diagrams/11-tool-search-and-surface-gate.png)

工具一多（比如接了 5 个外部 MCP Server，多出 80 个新工具），就会冒出 3 个棘手问题，图 11 给出了一揽子解法：

1. **Prompt 肥到爆 → `tool_search` 按需捞工具**：[`tools/tool_search.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/tool_search.py) 用 **Snowball Stemming + BM25** 算法，平时只把窄腰核心工具塞进每轮请求，冷门或大批 MCP 工具先藏在目录里，等模型真觉得需要时搜关键词按需加载！
2. **多用户探测状态串号 → `(check_fn, hermes_home_key())`**：判断某个工具能不能用（比如「有没有填 `GITHUB_TOKEN`？」），结果会被 TTL 缓存起来避免每轮重复探测。Hermes 的缓存键强制带上 `hermes_home_key()`，而且 `check_fn` 里必须调 `get_secret()` 而非裸 `os.getenv()`，防止 A 用户的 Key 让 B 用户也误以为自己能用！
3. **GUI 能力判定踩大坑 → Session-Scoped Surface Gate**：
   看图 11 右侧那张真值表，特别反直觉：
   - 用户用 Mac 桌面端连远程云端后端时，**远程进程里压根没有 `HERMES_DESKTOP=1` 环境变量**，但用户确实在看桌面 GUI！
   - 反过来，用户在桌面端内嵌的纯黑终端框里跑 `hermes --tui` 时，**进程里带着 `HERMES_DESKTOP=1`**，但它其实是个纯终端！
   - **结论**：工具能不能用只取决于「**谁在会话另一端**」（由 GUI Gateway 按会话平台折叠 `desktop_ui` / `project` toolset），**绝不靠猜进程环境变量！**

---

## 6.3 七大终端执行沙箱与「先杀父进程」的血泪教训

![终端执行沙箱矩阵：7 种内置后端与父进程优先终止树](../assets/diagrams/12-terminal-backends-sandbox.png)

打开 [`terminal_backends/backends.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/terminal_backends/backends.py)，7 种内置执行后端全靠一张 `_ENV_BUILDERS` 字典表驱动分发，没有一行啰嗦的 `elif`：

```python
# 来源：terminal_backends/backends.py:295-302 (真实源码)
_ENV_BUILDERS = {
    "local": _build_local_env,              # 本机直接执行
    "docker": _build_docker_env,            # 本地 Docker 容器隔离
    "modal": _build_modal_env,              # Serverless 持久沙箱（空闲休眠零成本！）
    "daytona": _build_daytona_env,          # Serverless 持久沙箱
    "vercel_sandbox": _build_vercel_env,    # 云端轻量沙箱
    "ssh": _build_ssh_env,                  # 你的 $5 VPS 或远端 GPU 服务器
    "device": _build_device_env,            # 用户个人设备强绑定
}
# 注意这个极重要的安全标记：device 永不允许回退到默认后端，
# 否则原本想在用户自己电脑上跑的命令，会神不知鬼不觉跑在云端服务器上！
_BOUND_ENV_TYPES = frozenset({"device"})
```

### 两个真正在线上救过命的底层细节

1. **终止复杂进程树：先杀父进程，再杀子进程！**
   很多新手杀超时命令时，喜欢从叶子往上先 `SIGTERM` 所有子进程。但对于 Chromium / Electron 这类自带监管器的程序，**你先杀它的 zygote 子进程，监管器会误以为发生致命故障，把一次本来好好的 `exit 0` 直接变成 `SIGTRAP` Core Dump 崩溃！**
   Hermes 在 [`terminal_backends/process_registry_termination.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/terminal_backends/process_registry_termination.py) 里严格执行四步：① 先拍完整后代 PID 快照 → ② 只给父进程发 `SIGTERM` → ③ 等 `daemon_term_grace_seconds` 让父进程自己优雅收拾孩子 → ④ 只对装聋作哑的幸存者补发 `SIGTERM` → `SIGKILL`（最后才撤 systemd scope）。
2. **绝不直接 `os.environ.copy()` 拉子进程！**
   Python 的 `contextvars` **不会跨进程边界传到子进程里**。所以所有为某用户启动的终端命令、MCP stdio 子进程或子代理，必须经 `served_profile_child_env()`：先剥光启动 Profile 的 `.env` 和 `TERMINAL_*` 残留，再显式钉死目标 `HERMES_HOME` 与其专属密钥，最后经白名单透传。

---

## 6.4 `execute_code` RPC：把 5 轮慢循环折叠成 1 次调用的效率核武器

![execute_code 零上下文膨胀机制：用 Python RPC 折叠多步流水线](../assets/diagrams/13-code-execution-rpc.png)

**如果你读完本章只想立刻抄走一个「最显威力」的技巧，那就是 `execute_code`！**

看一个日常开发里最常见的任务：*「找出项目里 `TODO` 最多的前 5 个 Python 文件。」*

- **笨办法（传统逐轮 JSON Tool Calling）**：第 1 轮搜出 200 个文件名全塞进历史 → 第 2~4 轮逐个 `read_file` 把几千行源码全塞进历史 → 第 5 轮模型人工数个数。结果：**来回 5 趟网络延迟 + 白烧 20,000+ Token + 一堆垃圾源码永远霸占上下文窗口！**
- **聪明办法（Hermes `execute_code` Python Kernel RPC）**：模型只发 **1 次** 工具调用，写 6 行 Python 脚本，在持久 Python Kernel（[`tools/code_kernel.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/code_kernel.py)，1,255 行）里直接 `for` 循环调用 `tools.search_files()` 和 `tools.read_file()`、在内存里算好排行榜，最后只 `print()` 出 5 行结果！**那 20 个文件的全文压根没进过大模型的眼睛，省掉 90%+ 中间 Token，快 3~5 倍！**

> 💡 **线上踩坑深水区**：当子代理也使用 `execute_code` 时，它的 Kernel 键名会被命名空间隔离为 `<parent>::child::<child_session_id>`。子代理运行期间这个 Kernel 会被钉住以免被 `max_session_kernels` LRU 驱逐；但子代理一结束，`cleanup` 就会立刻调用 `shutdown_kernels_for_delegated_child()` 回收内存，绝不让僵尸子 Kernel 霸占坑位！

---

## 6.5 MCP 信任门控与「历史截图隐形计费炸弹」

![MCP 客户端信任门控与原生视觉嵌入历史预算](../assets/diagrams/14-mcp-and-multimodal-budget.png)

1. **MCP 客户端（`tools/mcp/`）**：拆分为 `models / manager / connection / transport / handlers / policy / schema / errors`。最值得抄的安全设计是 **`_record_scope_trust()` 与 `_trust_gate_check()`** —— **信任状态严格按 Profile Home 分桶！** 租户 A 确认信任了一个叫 `filesystem` 的 MCP Server，绝不允许租户 B 自动跟着信任一个同名的 MCP Server！
2. **原生视觉嵌入预算（[`tools/vision_tools_history_budget.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/vision_tools_history_budget.py)）**：
   做浏览器/GUI Agent 时最容易被忽略的账单炸弹就是：**一张 4MB 的高清截图只要进了 `tool` 返回结果，它就会永远留在历史里，后面 20 轮每次发包都要把它再传一遍（白烧 80MB 流量 + 巨额视觉 Token）！**
   所以 Hermes 把浏览器截图和读图工具统一收口到同一套双闸门下：
   - **体积目标**：`_DEFAULT_EMBED_TARGET_BYTES = 256 * 1024`（256 KB，合法范围 `[64 KB, 4 MB]`）；
   - **重复看图熔断**：Key 是 `(session_id, resolved_source)`（哪怕裁剪局部区域，也和原图共享计数！），防止子代理卡在「截图 → 看不清 → 再截图」里把预算烧光。

---

## 6.6 v2.0 新增外延：浏览器 CDP 路由、`computer_use` 与 RL 轨迹工程

![生态三大外延：浏览器 CDP 路由、Computer Use 与 RL 轨迹工程](../assets/diagrams/27-browser-cua-and-rl-pipeline.png)

除了文件和终端，Hermes 还有三块极富特色的外延能力，帮你看清一个「通用型 Agent 操作系统」的边界有多宽：

1. **浏览器运行时（[`tools/browser_use_cli.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/browser_use_cli.py)，1,325 行）**：
   通过 5 级清晰的优先级解析 CDP 调试端口（运维 `BU_CDP_*` > 显式 `/browser connect` 覆盖 > 混合 `::local` 边车 > 云端浏览器[失败自动降级本地并打标] > 本地 Chromium 或显式 Lightpanda）。**更贴心的是「崩溃孤儿浏览器收割机」**：每次启动 Chromium 都记录 `pid + start_time + --user-data-dir` 落盘，下次启动自动清理上一任崩溃留下的僵尸浏览器，杜绝服务器内存被吃爆！
2. **原生桌面操控（[`tools/computer_use/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/tools/computer_use)，20 个文件）**：
   比起「截图 → 让大模型盲猜点击像素坐标 (x=412, y=689)」，Hermes 优先结合 **`native_ax.py`（操作系统原生无障碍树）** 拿到按钮和输入框的结构化信息——既省下巨额视觉 Token，又大幅提高了点击准确率，同时用 `permissions.py` 严管桌面操控授权。
3. **反哺下一代模型训练（`batch_runner.py` + `trajectory_compressor.py`）**：
   Hermes 不只是用模型，它还能**大规模并发生产带工具调用的训练数据**！`batch_runner.py`（1,028 行）支持带断点续跑批量跑任务并导出 ShareGPT 格式；`trajectory_compressor.py`（868 行）则专门压缩超长多轮轨迹以塞进训练窗口，并无缝衔接 Nous 自研的 **Atropos** 强化学习框架（第 10 章还会再聊它的闭环价值）。

---

## 6.7 本章可抄作业清单

- [ ] 把工具分成 **Inline（需要摸 Agent 内存状态）** 和 **Registry（外部/可沙箱化）** 两张派发表，消灭重复 `if/elif`。
- [ ] 工具静态描述里绝不点名其他 toolset 里的工具；跨工具协同提示一律在运行时动态注入。
- [ ] 终端工具必配 **超时 + 独立进程组 + 先 `SIGTERM` 等宽限期再 `SIGKILL`**。
- [ ] 准备做复杂数据分析或大仓库检索的 Code Agent，强烈建议尽早加上 **`execute_code`**。
- [ ] 接入截图/视觉工具第一天，就给图片压缩目标字节上限（如 256 KB）与同源重复计数。

---

## 6.8 初学者最容易问的 4 个问题（FAQ）

**问 1：为什么工具 handler 一定要统一返回 JSON 字符串，而不是 Python 字典或抛异常？**
答：两个非常现实的好处：① 大模型 API 的 `role: tool` 消息协议要求 `content` 必须是字符串（少数多模态例外除外），统一序列化能防止某些边缘类型（如 `datetime`、`Path`、`bytes`）在发包时突然炸出 `TypeError: Object is not JSON serializable`；② **把工具异常转成 `{"error": "FileNotFoundError: ..."}` 塞回给模型**，模型自己看到报错往往就能立刻修正路径重试，而直接抛出异常会把整场对话炸死！

**问 2：`execute_code` 让模型随便写 Python 代码在本地跑，不会很危险吗？**
答：问到了点子上！**绝对不要在不信任的生产多租户环境里，把 `execute_code` 裸跑在宿主机上。** 个人本地开发机可以靠用户确认审批门控；对外提供服务的 SaaS 或跑不可信代码时，必须把 Python Kernel 关进 **Docker、Modal、Daytona、Vercel Sandbox** 这类强隔离沙箱里，或者像 Pi `pi-codemode` 那样关进 **QuickJS/WASM 内存沙箱**，并由宿主机逐条校验每次 RPC 调用权限！

**问 3：我已经接了 10 个 MCP Server，工具总数突破 120 个，冷启动全发给模型贵疯了怎么办？**
答：立刻上两招组合拳：① **按任务模式分组 Toolset**（例如 `code` 模式不挂日历/邮件工具，聊天模式不挂编译工具）；② **引入 Hermes 的 BM25 `tool_search` 延迟加载**——平时只给模型看 5 个核心工具 + 1 个 `tool_search` 工具，模型想查 Notion 时先搜 `tool_search("notion page")`，下一轮再动态把那 2 个工具暴露出来！

**问 4：浏览器截图为什么不直接存成 PNG 路径，只把文件路径告诉模型？**
答：如果模型自己没长「眼睛」（纯文本模型），那确实没法看图；如果接的是多模态模型，你把图片放进 `content` 里，它就能一眼看见网页按钮长什么样、排版有没有错位——**代价就是这张图会留在历史里每一轮重复计费**。所以最聪明的平衡就是 Hermes 的 `vision_tools_history_budget.py`：压缩到 256 KB 目标大小、限制同一张图的重复嵌入次数，并且优先配合无障碍树（DOM / `native_ax`）用文字读懂页面，**能用文字看清绝不狂拍截图！**

---

## 6.9 动手小思考：如果你要做一个「自动查财报 + 画图」的通用 Agent

试着按本章学到的思路选工具：
- 你会给它 15 个细碎的 `calc_mean`、`calc_ratio`、`filter_rows` JSON 工具吗？**千万别！**
- 正确姿势是只给 **3 个核心原语**：① `fetch_financial_data`（数据入口）、② `execute_code`（让模型写几行 pandas/matplotlib 在 Kernel 里自己算指标画图）、③ `read_file` / `write_file`（读写结果报告），再配一篇 60 行的 `SKILL.md` 说明数据源字段含义——又快、又准、又省 90% 上下文！
