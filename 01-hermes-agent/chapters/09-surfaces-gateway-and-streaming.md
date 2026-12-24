# 第 9 章：多端接入、消息网关双守卫与流式交付契约

> **本章一句话心智模型**：**本地 CLI 只是热身，把 Agent 接到桌面端、编辑器和 21 个聊天软件里才是真正的修罗场**——只要你守住「双向 JSON-RPC 契约」「审批指令穿透双重守卫」和「流式前缀稳定不重贴」这三道关，就能避开 95% 的诡异线上事故。

在 v1.0 中，我们把网关、隔离、Cron、插件和 Eval 全塞进了同一章，显得有点挤。现在 v2.0 正式把它们拆成清爽的两章：**第 9 章专讲「如何把 Agent 安全优雅地接进各种界面与聊天工具」**；第 10 章专讲「隔离、定时自动化、插件边界、Eval 与 RL 轨迹工程」。

---

## 9.1 一核三端双向 JSON-RPC：`tui_gateway/` 的精巧设计

![一核三端双向 JSON-RPC 架构：tui_gateway/ 如何统一驱动 TUI、Desktop 与 Web](../assets/diagrams/28-tui-jsonrpc-bidirectional.png)

打开 [`tui_gateway/AGENTS.md`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tui_gateway/AGENTS.md)（237 行），你会发现 Hermes 并没有为 Terminal TUI、Electron 桌面端和 Web `/chat` 各写一套后端——**三张皮全部连在同一个 `hermes gateway run` 宿主进程上，说的都是同一门语言：WebSocket 上的 JSON-RPC（`hermes-gateway-v1`）！**

而且里面有 **3 个一般教程根本不会提、但做多端产品时能救命的设计**：

### 1. 反向请求（Server → Client）：Agent 怎么在后台「弹窗问你」？
普通的 RPC 都是客户端问、服务端答；但 Agent 跑一半准备执行一条敏感命令时，角色反过来了——**服务端（Python Agent）必须主动发一条带 `srq-<n>` 编号的反向请求给前端（`approval` / `clarify` / `sudo` / `secret`），然后阻塞线程等你点「同意」或「拒绝」**！
- **断线重连不丢弹窗**：如果刚好这时候你的笔记本合盖休眠了，重连时 `session.resume` 会调用 `open_requests(sid)`，把所有还没得到回答的 `srq-<n>` 弹窗原样重新弹出来！
- **握手协商防干等**：客户端连接时必须先自报家门 `{server_requests: true}`；如果连上来的是个不支持反向请求的旧版本 App，`send()` 会**立刻快速失败**，绝不会傻傻把 Agent 卡死到超时！

### 2. Python Pydantic 声明 → 自动生成 TypeScript 类型
前端是 TypeScript，后端是 Python，最怕的就是「后端改了个字段名，前端没同步，上线直接白屏」。Hermes 把所有方法参数、返回值、反向请求和事件全部定义在 `tui_gateway/contracts/` 的 **Pydantic 模型（默认 `extra="forbid"`）** 里：
- 谁传了个拼错的未知字段，立刻返回 `4000` 错误码 + 精确字段路径；
- TypeScript 类型直接由同一份 Python 声明自动生成，**两边永远严丝合缝！**

### 3. IDE 编辑器协议：`acp_adapter/`（21 个文件）
除了自家的 TUI / Desktop / Web，Hermes 还单独用 21 个文件实现了 **ACP（Agent Client Protocol）** 适配器，把同一套会话历史、模型目录、编辑审批（`edit_approval.py`）和权限控制直接暴露给外部编辑器——依然遵循「只做薄翻译层，核心逻辑零复制」。

---

## 9.2 真实死锁故事还原：消息网关为什么要「双重守卫」？

![消息网关核心：双重消息守卫与审批指令直通路径](../assets/diagrams/18-gateway-double-guard.png)

想象这样一个让人哭笑不得的线上死锁场景：

1. 你在 Telegram 里发消息让机器人「帮我清理构建缓存」。
2. 机器人准备执行一条高危删除命令，于是给你发了条消息：*「请回复 `/approve` 确认执行」*——然后**卡在原地等你回复**。
3. 你乖乖回复了 `/approve`。
4. 网关适配器一看：「哟，这个用户上一条任务还没结束呢（`session_key in _active_sessions`）！先把这条 `/approve` **放进排队队列 `_pending_messages`** 等上个任务完事再处理吧！」
5. **恭喜，永久死锁达成！** 任务在等 `/approve` 解锁，`/approve` 在等任务结束出队。

这就是为什么 Hermes 明确梳理出了入站消息必经的 **两道顺序守卫**（图 18）：
1. **第一道守卫（Base Adapter，`gateway/platforms/base.py`）**：正在忙的会话，普通聊天消息进 `_pending_messages` 排队；
2. **第二道守卫（Runner，`gateway/run_busy.py`）**：通过声明式派发表 **`_command_handler_table`**（无 `if/elif` 阶梯），提前区分只能空闲跑的 `_IDLE_COMMANDS` 和运行中也能插队的 `_PLAIN_COMMANDS`。

> **硬性架构规则**：任何必须在 Agent 阻塞期间生效的控制或审批命令（`/stop`、`/new`、`/queue`、`/status`、`/approve`、`/deny`），**必须同时穿透这两道守卫并内联直达执行（inline dispatch）**——绝不允许丢给后台协程去跟会话生命周期赛跑！

### 两个顺手避开的大坑

1. **隐私日志红线（`HX017`）**：排障时日志可能会上传到 `hermes debug share`，所以 **`INFO` 以上级别绝不打印用户正文、主题、昵称、邮箱、手机号**！只准记 `len(text)`、ID、`hash_for_log(chat_id)` 和脱敏号码。
2. **三套配置加载器的「幽灵差异」**：CLI 用 `load_cli_config()`（合并默认值），`hermes tools/setup` 用 `load_config()`，而 Gateway / TUI / Cron / Doctor 用 `load_user_config_effective()`（原始 YAML + overlay + `${VAR}` 展开，**不合并默认值**）。遇到「CLI 认这个配置、网关却假装没看见」，第一时间查是不是用错了 Loader！

---

## 9.3 流式交付四大契约：为什么机器人总爱「刷两遍一样的话」？

![流式交付四大契约：为什么聊天机器人的流式输出总是重复或冻结？](../assets/diagrams/19-streaming-delivery-contract.png)

用过 AI 聊天机器人的朋友一定见过这种尴尬 bug：回复一边流式往外蹦，蹦完之后突然「咣」地又整段重贴了一遍，屏幕上躺着**两份一模一样的回答**！

在 Slack 原生流式输出（`chat.startStream` / `appendStream` / `stopStream`）这类 **`draft_stream_is_message = True`** 的平台上，「流本身就是最终那条消息」。Hermes 在踩过真实线上重复发送事故（`hermes#85796` / `gateway-gateway#210`）后，总结出了 **4 条必须写进契约测试的铁律**：

1. **草稿帧必须严格「前缀稳定」（Prefix-Stable）**：
   第 N+1 帧的前半段必须和第 N 帧**一字不差**！**严禁**每 tick 好心地自动补全反引号闭合代码块（`ensure_closed_code_fences`）、严禁加闪烁光标 `▌` 后缀、严禁在工具边界清空分段状态或实时转 `mrkdwn`——只要前面改了一个字，平台就会认为「内容变了」而整段重贴！
2. **终态由消费者说了算，适配器别瞎猜**：
   `finish(final_text)` 必须一次性携带完整成型的终态文本（包含核验页脚与说明）。封口（seal）之后严禁再往 `final_response` 里偷偷追加文字，否则触发一致性校验不一致 → 补发双胞胎消息！
3. **临时进度消息必须打标 `_interim_send = True`**：
   任何非最终答案的中间播报（比如「正在运行测试…」）必须携带 `metadata["_interim_send"] = True`，并且 `send()` 和 `send_for_platform()` **两个出口门**都要做封口拦截，漏标就会提前把实时流用半截废话封死。
4. **对账优先 `edit_message`，实在不行才新建 `send()`**：
   已经封口的原生流本质上就是一条普通消息（Slack 的 `chat.update` 完全改得动）。当需要补发带附件的终态时，先原地编辑修正，绝不盲目新建第二条！

> 💡 **线上踩坑深水区**：检查流式开关时一定要写 **`draft_stream_is_message is True`**，而别偷懒写 `if adapter.draft_stream_is_message:`——因为老单测里的 `MagicMock` 会让任何没定义过的属性自动变成真值！

---

## 9.4 本章可抄作业清单

- [ ] 如果同时做 Web / 桌面 / 终端多端，用 **单一共享 Gateway + 双向 JSON-RPC** 统管状态，并从一份强类型契约生成两端代码。
- [ ] 做聊天机器人第一天，就给 `/stop`、`/approve`、`/deny` 写死「穿透排队、内联直达」的单元测试，彻底消灭审批死锁。
- [ ] 做流式输出时，严禁每 tick 改写已发出的前缀（不加闪烁光标、不临时闭合代码块）；终态一次性封口，临时消息显式打标 `_interim_send=True`。
- [ ] 把 `INFO` 日志脱敏（只打长度/哈希/ID）写进 Lint 检查。

---

## 9.5 眼见为实：用 10 行伪消息看懂「流式前缀稳定」有多重要

下面对比 Slack 原生流式输出中，**两个只差 1 个字符的发送序列**——左边会让屏幕叠出 3 份重复消息，右边却丝滑得像原生打字机：

```text
❌ 非前缀稳定（每 tick 善意自动补全闭合代码块 ```）：
  Frame 1: "答案如下：\n```python\nprint(1)\n```"
  Frame 2: "答案如下：\n```python\nprint(1)\nprint(2)\n```"
           ↑ 平台检查：Frame 1 是 Frame 2 的前缀吗？不是！（多了结尾 ```）
           → 判定快照改写，整段重贴 → 屏幕出现堆叠双胞胎消息！

✅ 严格前缀稳定（只做纯追加，封口时才一次性完整定稿）：
  Frame 1: "答案如下：\n```python\nprint(1)"
  Frame 2: "答案如下：\n```python\nprint(1)\nprint(2)"
  Final:   finish("答案如下：\n```python\nprint(1)\nprint(2)\n```")
           ↑ 每一帧都是下一帧的严格前缀，零重贴、零冻结！
```

---

## 9.6 初学者最容易问的 4 个问题（FAQ）

**问 1：我只是做个自己用的 Telegram 机器人，也需要搞「双重守卫」这么复杂吗？**
答：需要，但其实只要 15 行代码！只要你的机器人有可能「卡在等用户回复 `/approve` 或 `/stop`」，你就一定会踩进「控制命令被排在正在执行的消息后面」的死锁里。**最省事的写法就是在 Adapter 的入口函数第一行先查一个白名单集合 `PRIORITY_COMMANDS = {"/stop", "/approve", "/deny", "/status"}`**——命中立刻直通分发，绝不进队列！

**问 2：为什么 Hermes 的 Web 控制台直接内嵌真实 TUI，而不是重新用 React 写套漂亮的聊天气泡？**
答：这是非常现实的工程ROI考量！终端 TUI 已经打磨好了完整的斜杠补全、权限弹窗、流式 diff 和状态栏；重新用 React 抄一套意味着每次加个新命令都要同时改三端、测试三端。**先保证体验 100% 一致不掉队，远比花哨动效更值钱。**

**问 3：`server_requests`（服务端反向请求）如果用户一直不点同意，线程会永远卡死吗？**
答：不会！`send()` 带明确超时 deadline，且支持 `cancel*` 主动发出 `request.cancel` 事件撤回过期弹窗；更重要的是，如果客户端握手时没声明 `{server_requests: true}`，服务端连等都不等，立刻快速失败返回明确提示！

**问 4：怎么在本地不连真 Slack 的情况下测出「流式重复消息」Bug？**
答：学 Hermes 的 `tests/gateway/test_stream_final_contract.py`！写一个 40 行的假适配器 `FakeStreamAdapter`，在 `append(frame)` 里直接写一句断言：
```python
assert frame.startswith(self.last_frame), f"Non-prefix stream frame detected!"
```
再加上变异测试确认把 `ensure_closed_code_fences` 打开时测试确实会变红——以后再也没有人能偷偷把流式刷屏 Bug 合进主分支了！
