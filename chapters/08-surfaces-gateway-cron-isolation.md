# 第 8 章：消息网关、流式契约、Cron 隔离、插件边界与 Eval 评测体系

> **本章一句话心智模型**：决定一个 Agent 能不能从「本地极客玩具」变成「7×24 小时在线服务」的，往往不是推理循环本身，而是**双重守卫防死锁、流式交付防重复、多租户 Fail-Closed 防串密、以及用 CI/Eval 守住边界**。

前面 7 章我们拆解了一颗强大的单机 Agent 大脑。这一章我们拉远镜头，看 Hermes Agent 怎么把这颗大脑安全地放进真实世界：连接 **21 个聊天平台**（`gateway/`，483 个文件）、承受流式消息轰炸、支持单进程多租户隔离、7×24 定时自启动，并在 3,000+ 文件的高频迭代中靠 `boundary_lint` 与 `evals/` 不崩盘。

---

## 8.1 消息网关双重守卫：彻底根治 `/approve` 死锁

![消息网关核心：双重消息守卫与审批指令直通路径](../assets/diagrams/18-gateway-double-guard.png)

想象一下一个所有聊天机器人开发者都会遇到的经典灾难场景：

1. 用户在 Telegram 里让 Agent 清理一个目录。
2. Agent 准备执行 `rm -rf ...`，触发安全审批门，发消息问用户：「请回复 `/approve` 确认执行」，然后**阻塞等待**。
3. 用户回复了 `/approve`。
4. 网关一看：「咦，这个会话正在忙（`_active_sessions`）！先把 `/approve` 塞进待处理队列等当前任务跑完再说吧！」
5. **死锁达成。** 任务永远等不到 `/approve`，`/approve` 永远等不到任务结束！

打开 `gateway/AGENTS.md`，Hermes 明确揭示了入站消息必经的 **两道顺序守卫（Two Sequential Guards）**：

1. **第一道守卫：Base Adapter（`gateway/platforms/base.py`）**
   当 `session_key in self._active_sessions` 时，把普通消息压入 `_pending_messages` 队列等待当前回合结束后消费。
2. **第二道守卫：Runner（`gateway/run.py` / `gateway/run_busy.py`）**
   通过声明式派发表 `_command_handler_table`（严禁写 `if canonical == ...` 链！），将命令明确划分为 `_IDLE_COMMANDS` 和 `_PLAIN_COMMANDS`（允许运行中执行），在消息触达 `running_agent.interrupt()` 之前拦截 `/stop`、`/new`、`/queue`、`/status`、`/approve`、`/deny`。

> **硬性架构规则**：任何必须在 Agent 阻塞等待期间生效的新控制/审批指令，**必须同时穿透这两道守卫并内联派发（inline dispatch）**——绝不允许丢给 `_process_message_background()` 去跟会话生命周期赛跑！

### 两个同样致命的网关陷阱

1. **隐私日志红线（`HX017`）**：因为运行日志会进入 `hermes debug share` 排障上传包，**`INFO` 及以上级别严禁打印任何用户正文、主题、昵称、邮箱或手机号**。只允许打印 `len(text)`、会话 ID、`hash_for_log(chat_id)` 或 `redact_phone(...)`；原文严格限制在 `DEBUG`。
2. **三套配置加载器的「幽灵差异」**：
   - `load_cli_config()`（CLI）：`load_config()` + `_CLI_DEFAULTS`
   - `load_config()`（`hermes tools/setup`）：用户配置深合并 `DEFAULT_CONFIG`
   - `load_user_config_effective()`（Gateway / TUI Gateway / Cron / Doctor）：用户文件 + managed overlay + `${VAR}` 展开，**不合并默认值**（用于对键是否存在敏感的读取方！）
   - *踩坑提示*：如果出现「CLI 里明明认这个配置项，Gateway 却完全没反应」，99% 是你在写读取逻辑时用错了 Loader 或忘了在 `DEFAULT_CONFIG` 注册！

---

## 8.2 流式交付四大契约：源自真实 Slack 重复消息事故

![流式交付四大契约：为什么聊天机器人的流式输出总是重复或冻结？](../assets/diagrams/19-streaming-delivery-contract.png)

对于 Slack 原生流式输出（`chat.startStream` / `chat.appendStream` / `chat.stopStream`）这类 **`draft_stream_is_message = True`** 的适配器，核心特征是「**流本身就是最终消息**」。Hermes 团队在经历了真实的线上重复消息与流冻结事故（`NS-658` / `hermes#85796` / `gateway-gateway#210`）后，提炼出了 **4 条必须被变异测试守护的铁律**：

| # | 契约名称 | 违反后果 | 正确做法 |
| :--- | :--- | :--- | :--- |
| **1** | **草稿帧前缀稳定（Prefix-Stable）** | 整段快照被重复追加，形成「堆叠双胞胎消息」 | Frame N 必须是 Frame N+1 的严格字符串前缀！严禁每 tick 临时闭合代码块（`ensure_closed_code_fences`）、加闪烁光标后缀、在工具边界重置状态或实时转 `mrkdwn` |
| **2** | **终态由消费者宣告，Adapter 不猜测** | 触发 `delivered_final_matches` 不一致，补发一条重复终态消息 | `finish(final_text)` 一次性携带完整终态（含 verifier 页脚与完成说明）；流封口（seal）后绝不再改 `final_response` |
| **3** | **临时发送必带 `_interim_send = True`** | 进度播报或分段尾巴把实时流提前用半截文字封死 | 任何非回合终态的 `adapter.send()` 必须设 `metadata["_interim_send"] = True`；`send()` 与 `send_for_platform()` 两个出口门同时做封口拦截 |
| **4** | **对账优先 Edit，万不得已才 plain send** | 附带媒体的终态消息导致一屏两条几乎一样的回复 | 已封口的原生流本质上是普通消息（`chat.update` 可用）；先尝试 `edit_message(message_id)` 原地修正，仅在没有可编辑消息时退回 `send()` |

还有一个特别接地气的工程防坑：在检查适配器标志时必须写 **`draft_stream_is_message is True`**，而不能写 `if adapter.draft_stream_is_message:` —— 因为老单测里的 `MagicMock` 会把任意未定义的属性自动当成 truthy！

---

## 8.3 多 Profile 隔离、Cron 定时与配置安全接缝

![多 Profile 进程隔离与 Cron / 后台进程异步唤醒闭环](../assets/diagrams/20-cron-profile-isolation.png)

### 一、`secret_scope.py`：Fail-Closed 的单进程多租户防火墙

当一个 Gateway / Cron / `serve` 进程同时托管多个 Profile（比如「个人工作」和「客户项目」）时，最大的安全梦魇是**静默的默认 Profile 凭据泄漏**。打开 [`agent/secret_scope.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/secret_scope.py)（355 行），看它的 `get_secret()` 是如何做到 **Fail-Closed（失败关闭）** 的：

```python
# 来源：agent/secret_scope.py:245-276 (真实源码)
def get_secret(name: str, default: Optional[str] = None) -> Optional[str]:
    if profile_env.is_global_env(name):
        return _environ_or(name, default)
    bound = _bound_secrets()
    if bound is not None:
        val = bound.mapping.get(name)
        if val is not None:
            return val
        # 多路复用路由下未命中直接返回 default，绝不回落 os.environ 偷读别的租户的 Key！
        return default if serves_routed_profile() else _environ_or(name, default)
    if is_multiplex_active():
        launch_scope = _LAUNCH_BODY_SCOPE.get()
        if launch_scope is not None:
            return launch_scope().get(name, default)
        # 只要开了多路复用却忘了绑 Scope，立刻抛异常炸出 Bug，绝不默默放行！
        raise UnscopedSecretError(
            name,
            f"get_secret({name!r}) called with no profile secret scope active "
            f"while multiplexing is on. Reading os.environ here would risk leaking "
            f"another profile's value.",
        )
    return _environ_or(name, default)
```

配套还有三条配套纪律：
- **新建多租户宿主时必调 `set_multiplex_active(True)`**，否则上面所有防线都处于静默关闭状态！
- **跨线程**：必须用 `spawn_context_thread()`（复制 `contextvars`），禁用裸 `threading.Thread`。
- **跨进程**：必须用 `served_profile_child_env()` 清洗并注入目标 `.env`。

### 二、Cron 无人值守与后台长任务唤醒

- **Cron（`cron/`，71 个文件）**：基于 `croniter==6.2.4` 支持自然语言定时的日报/巡检/备份。关键隔离设计：**默认 `skip_memory=True` 且运行在独立会话**，防止凌晨 3 点的自动巡检把噪声塞进你白天聊天的记忆和上下文交替结构里。
- **后台进程通知（`run_notifications.py::arm_process_watcher`）**：执行 `terminal(background=true, notify_on_complete=true)` 后，Gateway 会挂一个 watcher；编译/测试跑完自动唤醒一轮新 Turn 汇报结果！支持 `heartbeat=N` 发送增量心跳。且所有注入必须取得明确的 **`admit_internal_event` 回执**（返回 `None` 不算成功），被拒时整批兄弟通知全部退回队列且**不消耗重试次数**。

### 三、配置文件的「单一写入接缝」与 `SystemExit` 坑

- **只写 `config.yaml` 用 `atomic_config_write` / `atomic_config_replace`**（底层 `ruamel.yaml` round-trip）：**完整保留用户手写注释**，且拒绝因遗漏字段造成的静默删键！任何直接调 `yaml.dump` / `yaml.safe_dump` 写配置的行为会被 CI 脚本 `scripts/check_config_yaml_writers.py` 拦截。
- **冷知识大坑**：读取配置的 `config_backend.py` 在不可用时会抛出 `ConfigBackendUnavailable`，**它继承自 `SystemExit` 而不是 `Exception`！** 所以守护进程、RPC 与 ticker 代码必须显式捕获它，普通的 `except Exception:` 根本拦不住！

---

## 8.4 插件生态边界守护与 Eval 评测工程体系

![插件生态边界守护与 Eval 评测工程体系](../assets/diagrams/21-plugins-boundary-and-evals.png)

### 一、Core 与插件之间的单向防火墙（`scripts/boundary_lint.py`）

Hermes 的 `plugins/` 下有 **314 个 Python 文件、18 类子插件**（Model Providers 37 个、Platforms 21 个、Memory、Context Engine、Delegation、Browser、Computer Use、Web 等）。如果没有依赖边界约束，Core 很快就会到处 `from plugins.xxx import yyy`，彻底退化成大泥球。

`scripts/boundary_lint.py`（218 行）锁死两条红线：
1. **Core 绝不 import 任何具体的捆绑插件**（就连默认子代理策略也是以插件形式放在 `plugins/delegation/default/`，核心零特判！）。
2. **插件只能调用官方发布的 `hermes_cli/data/plugin_api.json` 与 `ctx` 对象**。
存量交叉被冻结在基线文件中，任何**新增越界**都会立刻让测试套件变红。

### 二、`evals/` 与反脆弱测试哲学

打开 `evals/`（**178 个文件、50 个子目录**），你会看到 Hermes 不是靠「肉眼聊两句觉得还行」来验收改动的，而是为每个高风险子系统都准备了真模型探针和 A/B 评测：
- `compaction`（压缩保真度）
- `child_cache_marker`（子代理缓存断点验证）
- `core_tool_deferral`（工具延迟加载）
- `delegation_grouping`（分批 `group` 交付）
- `anthropic_proxy_thinking_replay`（思考链回放兼容性）
- `approval_deny_dispatch`（审批拒绝穿透测试）
- `fanout_resource_bench`（扇出并发压测）

而在日常单元测试（`tests/AGENTS.md`）中，Hermes 明确禁止 **change-detector（变化探测器）测试**——不要去快照一段容易微调的提示词文案，而要去断言 **行为不变量**：
- 「每个已注册工具都属于至少一个 Toolset」
- 「没有工具的静态 Schema 描述点名了其他 Toolset 的工具」
- 「多轮交互中角色严格交替、System Prompt 字节不变」
- 用 **Hypothesis** 对状态机与边界输入做属性测试！
- OS 专属逻辑用 `@pytest.mark.platforms(...)` 跑在真实对应系统上，禁止伪造 `sys.platform`。

---

## 8.5 可抄作业清单

- [ ] 如果你要做聊天机器人 Agent，第一天就把 **控制/审批指令直通穿透** 和 **流式四契约（Prefix-Stable、消费者定终态、临时打标、Edit 优先）** 写进适配器测试。
- [ ] **日志脱敏**：INFO+ 日志绝不打用户正文与敏感信息，只打长度、ID 和哈希。
- [ ] 一旦准备支持多用户/多 Profile，立刻引入 **`ContextVar` + Fail-Closed `get_secret()`**，并用 `copy_context()` 包装所有子线程。
- [ ] 用 **`just check` / CI 脚本** 锁死工具发现、Core/插件边界和 Prompt 面积快照——机器比文档靠谱十倍。
