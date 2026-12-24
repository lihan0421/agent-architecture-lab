# 第 2 章：SQ / EQ 异步双队列与 Core 会话循环

> **一句话心智模型**：把“前端提交意图（SQ）”和“内核广播事件（EQ）”拆成两条单向有界管道，每条消息带上唯一 `id`，就能在流式输出、并发审批与随时打断之间做到零死锁、零串台。

![SQ / EQ 异步双队列解耦架构](../assets/diagrams/03-sq-eq-queue-architecture.png)

## 一、一次真实翻车现场：为什么“同步调模型”一定会在真实终端里炸锅？

假设你写了一个非常直觉的 Agent 函数：

```python
def handle_user_input(prompt: str) -> str:
    resp = call_llm_streaming(prompt)  # 阻塞 25 秒
    result = run_shell_command(resp.cmd)  # 阻塞 60 秒
    return summarize(result)
```

在单元测试里它跑得欢快无比，可一放到真实交互场景就立刻原形毕露：

1. **按 `Ctrl+C` 或 `Esc` 打不断**：主线程死死卡在 HTTP 读取或子进程等待里，界面连光标都不闪了。
2. **不能中途插话纠偏（Steer）**：你看到模型第 3 秒就开始往错误目录搜文件，想赶紧补一句“搜 `src/` 就行，别扫 `node_modules/`”，但输入框根本不收消息。
3. **审批弹窗把状态锁死**：工具等人类点“允许”，人类点“允许”又想发事件通知 UI 刷新进度，如果共享同一把大锁，直接喜提死锁。
4. **没法同时接多端**：你想在手机上远程查看进度条、在电脑终端点批准，同步函数返回前外部世界什么都看不见。

Codex 给出的标准解法是 **Actor 化 + SQ / EQ 双队列**——就像医院检验科的“双窗口”：左窗是 **提交口（Submission Queue，SQ）**，你扔一张带编号的检验单进去就转身走人；右窗是 **报告口（Event Queue，EQ）**，仪器每出一点结果就贴上同一张编号吐出来。两个窗口互不阻塞，你随时可以再递一张“加急取消单”进去。

## 二、真实源码拆解：容量 512 的有界通道与 `SubmissionOp`

在 [`codex-rs/core/src/session/mod.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/core/src/session/mod.rs) 中，SQ 的创建非常干脆利落：

```rust
pub(crate) const SUBMISSION_CHANNEL_CAPACITY: usize = 512;

let (tx_sub, rx_sub) = async_channel::bounded(SUBMISSION_CHANNEL_CAPACITY);
```

注意这个 **`bounded(512)`**——很多初学者图省事会用无界队列（unbounded channel），但在高并发服务端或失控脚本疯狂往里塞请求时，内存会被无限吃光直到 OOM 崩溃。**有界容量就是最廉价、最有效的背压（Backpressure）安全阀**。

再看 [`codex-rs/core/src/session/submission.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/core/src/session/submission.rs) 里，穿过 SQ 的内部操作枚举 `SubmissionOp`：

```rust
/// Turn input crosses this queue only after the submitting host has resolved its attachments.
pub(crate) enum SubmissionOp {
    AttachEnvironment(Box<super::environment_attach::EnvironmentAttach>),
    Protocol(Box<Op>),
    Answer(Box<super::prompts::QueuedAnswer>),
    StopWorker(oneshot::Sender<std::sync::Arc<super::worker_stop::WorkerSlots>>),
    TurnInput {
        request: Box<TurnInputRequest<ResolvedUserInput>>,
        mode: TurnInputMode,
        reply: oneshot::Sender<CodexResult<TurnInputSubmission>>,
    },
}
```

这里面藏着三个老司机级的设计巧思：

- **附件先在宿主层解析完毕再入队**：文档注释明确指出，只有提交宿主解析完附件后 `TurnInput` 才会跨队列，避免 Core 线程卡在慢速 IO 上读取本地大图片。
- **使用 `oneshot::Sender` 模拟“请求-应答”**：`TurnInput` 和 `StopWorker` 自带一条一次性回信通道，既保留了单写者状态机不加锁的纯粹性，又让调用方能立刻得知“这一轮是新启动了、被排队了还是被拒绝了”。
- **独立的 `Answer(Box<QueuedAnswer>)` 变体**：当 Core 正在等用户审批危险命令时，用户的点击动作会以 `Answer` 的身份穿过队列唤醒对应挂起点，不会和普通用户新提问混淆。

## 三、EQ 事件信封：`Event { id, msg: EventMsg }`

另一侧的 [`codex-rs/protocol/src/protocol.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/protocol/src/protocol.rs) 定义了事件队列里的每一条信封：

```rust
/// Event Queue Entry - events from agent
#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct Event {
    /// Submission `id` that this event is correlated with.
    pub id: String,
    /// Payload
    pub msg: EventMsg,
}

#[derive(Debug, Clone, Deserialize, Serialize, Display, JsonSchema, TS)]
#[serde(tag = "type", rename_all = "snake_case")]
#[ts(tag = "type")]
#[strum(serialize_all = "snake_case")]
pub enum EventMsg {
    Error(ErrorEvent),
    Warning(WarningEvent),
    AuthRecoveryStarted(AuthRecoveryEvent),
    // ... 其余流式增量、审批请求、Diff 更新、Turn 生命周期事件
}
```

看到 `#[serde(tag = "type", rename_all = "snake_case")]` 和 `#[ts(tag = "type")]` 了吗？**Rust 侧定义的每一个事件，在 JSON 线上都有自描述的 `"type"` 字段，还能一键导出为 TypeScript 类型**。举个真实的 JSON 线缆例子：

```json
{
  "id": "sub_8d64d5663b35",
  "msg": {
    "type": "warning",
    "message": "max_steps_per_turn reached; pausing for user confirmation"
  }
}
```

不管消费者是 Rust 写的 TUI、TypeScript 写的 VS Code 插件，还是 Python 写的测试脚本，只要看 `id` 就知道这条事件属于哪次提交，看 `msg.type` 就能精确分发渲染逻辑。

## 四、Core 的“子代理桥接”也复用同一套 SQ/EQ

特别有意思的是，在 [`codex-rs/core/src/codex_delegate.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/core/src/codex_delegate.rs) 中，父 Agent 调用子 Agent（delegate）时，用的居然是**完全相同**的 `tx_sub` / `rx_event` 通道契约，甚至在一次性调用场景里故意返回一个已关闭的 `tx_sub`，在编译与运行期从根源杜绝调用方误往已结束的子会话里继续塞消息。这就叫 **“一套抽象打天下”**。

## 五、常见误区与 FAQ

**Q1：把所有队列容量改成 `1000000` 是不是更不容易阻塞？**
恰恰相反。大容量会把问题藏起来，等到 OOM 才炸；`512` 对人类或正常客户端来说绰绰有余，一旦发生死循环疯狂投递请求，背压会立刻把问题暴露在源头。

**Q2：如果用户连发两条 `USER_TURN`，Core 怎么处理？**
Codex 显式区分了 `TurnInputMode`（例如 `StartIfIdleSubmission`、`SteerSubmission` 等）：空闲时直接开新 Turn；忙碌时可以作为“纠偏指令（Steer）”安全注入当前执行上下文，或者排队等待，绝不会并发启动两个写线程把同一个工作区改烂。

**Q3：如果 EQ 的消费者（比如慢速 UI 终端）卡住了怎么办？**
关键持久化和审计（Rollout）不能只依赖 UI 消费完才落盘，Core 会旁路直接写入存储；同时 UI 侧应把耗时渲染放进异步刷新周期，保持快速排空 `rx_event`。

## 六、直接抄作业清单

- [ ] 给你的 Agent 引擎建两个显式队列：`SubmissionQueue(maxsize=512)` 和 `EventQueue(maxsize=2048)`。
- [ ] 强制每条 `Submission` 自动生成唯一 `id`，并且每条发出的 `Event` 必须原样携带对应 `submission_id`。
- [ ] 把 `INTERRUPT` 和 `SHUTDOWN` 设计成独立的高优先级操作枚举，配合线程级 `cancel_event` 检查点，在每个模型请求和工具调用前检查取消信号。
- [ ] 写一条不用真实 LLM 的单元测试：往 SQ 塞入一个 Mock Turn，断言 EQ 收到的事件全部带同一个 `id` 且以 `TURN_COMPLETED` 收尾。

## 七、实战演练：手动走查一次“审批挂起 → 用户放行 → 打断恢复”的事件时间线

光看队列结构体定义可能还有点抽象，我们把真实会话里一连串 **按时间排序的 SQ / EQ 流水** 摆在桌面上逐行读一遍，你会瞬间豁然开朗：

```text
t=0.00s  [SQ → Core]  Submission(id="s1", op=USER_TURN, prompt="把修复推送到远程分支")
t=0.01s  [Core → EQ]  Event(id="s1", msg=TURN_STARTED)
t=0.42s  [Core → EQ]  Event(id="s1", msg=ASSISTANT_DELTA, delta="我先检查状态，然后准备执行推送。")
t=1.05s  [Core → EQ]  Event(id="s1", msg=TOOL_CALL, name="exec_command", argv=["git","push"])
t=1.06s  [Core → EQ]  Event(id="s1", msg=APPROVAL_REQUIRED, reason="pushes code to remote")
   --- 注意！此时 Core 绝不阻塞死等，而是等待 Answer 消息投递 ---
t=4.20s  [SQ → Core]  Submission(id="s2", op=APPROVAL_DECISION, ref="s1", decision="allow_once")
t=4.21s  [Core → EQ]  Event(id="s1", msg=EXEC_RESULT, returncode=0, stdout="Everything up-to-date")
t=5.10s  [Core → EQ]  Event(id="s1", msg=ASSISTANT_MESSAGE, text="推送完成。")
t=5.11s  [Core → EQ]  Event(id="s1", msg=TURN_COMPLETED, status="ok")
```

请仔细品味 `t=1.06s` 到 `t=4.20s` 这整整 3 秒多的空窗期：

- **如果用户在 `t=2.5s` 突然反悔，连敲两次 `Esc` 取消怎么办？**
  UI 直接向 SQ 投入一条 `INTERRUPT`，Core 在几毫秒内把审批等待槽位清理掉，发射 `TURN_INTERRUPTED`，然后安心迎接下一条指令，**不会留下任何“半夜突然自己跑起来”的幽灵推送命令**。
- **如果同一秒内用户同时开了两个标签页分别跑两个会话怎么办？**
  每条事件都严格带着自己的 `submission_id`（以及上层会话的 `thread_id`），前端按 ID 分发到各自的渲染视图，哪怕网络包乱序到达也不会把 A 项目的 diff 贴到 B 项目的终端里。
- **如果这是无头自动化测试呢？**
  测试脚本只要扮演“虚拟前端”——往 SQ 扔 `s1`，监听到 `APPROVAL_REQUIRED` 后自动往 SQ 扔 `allow_once` 或 `deny`，最后断言 `EXEC_RESULT` 或 `POLICY_BLOCKED` 即可。**整个审批状态机可以在 50 毫秒内跑完几百次边界验证，完全不需要启动终端界面或真实大模型。**

## 八、高频排障：异步队列最容易踩的 3 个隐藏陷阱

1. **陷阱一：忘了在长循环里检查取消令牌（`cancel_event`）**。用户敲了 `INTERRUPT`，SQ 队列确实收到了，但如果引擎线程正在傻跑 10 轮工具循环而从不检查取消标志位，直到第 10 轮跑完它才看见中断消息——用户体验等于“取消按钮失灵”。正确姿势是在 **每次调用模型前、每次执行工具前、以及流式读取每个数据块时** 都做一次无锁取消检查。
2. **陷阱二：把慢速磁盘或网络阻塞放进 `submit()` 持锁路径**。如果 UI 线程在投递消息时同步等磁盘 flush 或网络 DNS 解析，界面还是会卡帧。记住 SQ 的黄金职责：**只负责极速入队，不负责办业务**。
3. **陷阱三：退出时没发优雅关闭（`SHUTDOWN`）信号**。直接把后台消费线程强杀掉，会导致 Rollout JSONL 最后一行写一半变成非法 JSON，子进程变成孤儿进程一直占着端口。永远保留显式的 `SHUTDOWN` 操作，等后台线程收口完毕发射 `SHUTDOWN_COMPLETE` 后再退出进程。

## 九、设计权衡笔记：单写者状态机为什么比“处处加互斥锁”更稳？

不少工程师刚接触多线程并发时，第一反应是给会话对象里的每个字段——`history`、`active_turn`、`pending_approval`、`token_usage`——都包上一层 `Mutex` 或 `RwLock`。短期看确实能编译通过，但只要工具回调里又顺手更新了一次 `token_usage`、同时取消线程又尝试拿 `active_turn` 锁，经典 AB-BA 死锁就会在凌晨三点准时上门拜访。`codex-rs` 坚持把会话核心收敛为“单个消费循环从 `rx_sub` 逐条取事件推进状态”的 Actor 风格，所有外界并发请求都被强制排队变成有序输入。结果不仅死锁概率断崖式下降，而且每一次状态迁移都能和 Rollout JSONL 的序号严格一一对应——出了任何奇怪问题，只要把提交序列原样重放一遍，就能 100% 复现现场！
