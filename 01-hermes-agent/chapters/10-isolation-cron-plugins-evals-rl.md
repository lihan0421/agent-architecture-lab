# 第 10 章：多租户隔离、Cron 定时、插件边界、Eval 与 RL 轨迹工程

> **本章一句话心智模型**：这一章聊的是「把 Agent 从能用推进到**放心托管、越跑越强**」的四道工程护城河：**密钥失败关闭不串户、定时任务独立唤醒不捣乱、CI 防火墙守住架构边界、真评测与轨迹数据反哺下一代模型。**

---

## 10.1 单进程多租户防火墙：`secret_scope.py` 的「失败关闭」哲学

![多 Profile 进程隔离与 Cron / 后台进程异步唤醒闭环](../assets/diagrams/20-cron-profile-isolation.png)

想象这样一个场景：你在公司服务器上只跑了一个 Hermes 网关进程，同时服务「财务部 Profile」和「研发部 Profile」两个账号。突然有一天，研发部的某个工具想读取 `OPENAI_API_KEY`，如果程序员偷懒写了一句 `os.getenv("OPENAI_API_KEY")` —— **完蛋！它会静默读到启动进程时加载的财务部密钥，账单串户、数据越权，而且平时完全不报错，根本没人发现！**

Hermes 在 [`agent/secret_scope.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/secret_scope.py)（355 行）里用了一招非常狠、非常正确的工程原则——**Fail-Closed（失败关闭：宁可当场炸异常暴露 Bug，绝不悄悄回落默认值！）**：

```python
# 来源：agent/secret_scope.py:245-276 (真实源码精简注释)
def get_secret(name: str, default: Optional[str] = None) -> Optional[str]:
    # 1) 明确声明为进程全局的变量才读 os.environ
    if profile_env.is_global_env(name):
        return _environ_or(name, default)

    bound = _bound_secrets()
    if bound is not None:
        val = bound.mapping.get(name)
        if val is not None:
            return val
        # 2) 多路复用模式下未命中 → 返回 default，严禁偷偷回落到 os.environ 偷别人家的 Key！
        return default if serves_routed_profile() else _environ_or(name, default)

    if is_multiplex_active():
        launch_scope = _LAUNCH_BODY_SCOPE.get()
        if launch_scope is not None:
            return launch_scope().get(name, default)
        # 3) 开了多租户却忘了绑 Scope → 立刻抛 UnscopedSecretError 抓出调用点 Bug！
        raise UnscopedSecretError(
            name,
            f"get_secret({name!r}) called with no profile secret scope active while multiplexing is on.",
        )
    return _environ_or(name, default)
```

配套还有 **两条传播铁律**：
- **跨线程**：必须用 `spawn_context_thread()`（内部调用 `copy_context()`），禁止裸 `threading.Thread()`（否则子线程里 `ContextVar` 会变成空，直接触发 `UnscopedSecretError`！）；
- **跨进程**：因为 `contextvars` 不跨进程，启动任何子进程前必须用 `served_profile_child_env()` 剥光启动环境残留、只装目标租户自己的密钥！

---

## 10.2 Cron 定时自动化与后台长任务唤醒

让 Agent 从「你不问它就不动」变成「每天早上 8 点自己把日报发给你」，靠的是两套异步唤醒机制（图 20 右侧）：

1. **Cron 无人值守调度（`cron/`，71 个文件）**：底层用 `croniter==6.2.4`，支持用自然语言创建每日报告、夜间备份、每周安全审计并投递到任意聊天平台。
   - **关键防污染设计**：Cron 任务默认 **`skip_memory=True`** 并且跑在**完全独立的会话**里！这样凌晨 3 点的自动巡检日志绝不会污染你白天主对话的记忆库和角色交替结构。
2. **后台长任务自动唤醒（`run_notifications.py::arm_process_watcher`）**：
   当你让 Agent 跑一个耗时 10 分钟的构建或训练时，只需调 `terminal(background=true, notify_on_complete=true)`，网关会挂载一个监听器——命令一跑完，自动唤醒一轮新 Turn 给你汇报结果！还能配 `heartbeat=N` 定期发增量心跳。
   - **严谨的准入回执**：注入唤醒事件必须拿到明确的 `admit_internal_event` 回执（返回 `None` 不算接收成功！）；如果当下会话拒收，整批兄弟通知全部退回队列且**不扣减重试次数**。

> 💡 **线上踩坑深水区（配置写入与 `SystemExit` 陷阱）**：
> - **写 `config.yaml` 不丢用户注释**：Hermes 强制所有写入走 `atomic_config_write` / `atomic_config_replace`（底层 `ruamel.yaml` round-trip），拒绝静默删键；任何偷调 `yaml.dump` 的代码会被 `scripts/check_config_yaml_writers.py` 拦下。
> - **小心 `ConfigBackendUnavailable`**：读取配置后端不可用时抛出的这个异常**继承自 `SystemExit`，而不是 `Exception`！** 所以后台守护进程和 RPC 必须显式捕获它，普通的 `except Exception:` 根本抓不住，进程会直接静默退出！

---

## 10.3 插件边界防火墙与反脆弱 Eval 评测体系

![插件生态边界守护与 Eval 评测工程体系](../assets/diagrams/21-plugins-boundary-and-evals.png)

随着 `plugins/` 膨胀到 **314 个文件、18 类子插件**（37 家模型、21 个平台、记忆、上下文引擎、委派、浏览器、Web 等），如果靠「大家互相口头提醒别乱 import」，不出两个月依赖关系就会变成纠缠不清的毛线球。

### 一、单向防火墙：`scripts/boundary_lint.py`（218 行）

- **Core 不准 import 任何具体的捆绑插件**（就连默认的子代理策略也是以插件形式放在 `plugins/delegation/default/` 里，核心零特判！）；
- **插件只能调用官方发布的 `hermes_cli/data/plugin_api.json` 和 `ctx` 对象**；
- 历史存量越界冻结在基线文件里，**任何新增越界直接让测试变红！**

### 二、反脆弱测试 + 50 子目录真模型 Eval 矩阵

打开 `tests/AGENTS.md`，Hermes 对测试有一句特别清醒的要求：**只测「行为不变量」，严禁写「变化探测器（change-detector）」！**
- ❌ 坏测试：把 System Prompt 原文拷贝一份做字符串全等断言（每次润色一句提示词就红灯，毫无价值）。
- ✅ 好测试：「每个已注册工具必有所属 Toolset」「没有任何工具的静态描述点名其他 Toolset 的工具」「多轮对话角色严格交替且 System Prompt 字节不变」「用 Hypothesis 随机生成状态序列压测状态机」。

而在 [`evals/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/evals)（**178 个文件、50 个子目录**）里，针对最容易隐形退化的高风险链路配备了真模型探针：`compaction`（压缩保真）、`child_cache_marker`（子代理缓存断点）、`core_tool_deferral`（延迟加载）、`delegation_grouping`（分批交付）、`anthropic_proxy_thinking_replay`（思考链回放）、`approval_deny_dispatch`（审批拒绝穿透）、`fanout_resource_bench`（扇出压测）等。

---

## 10.4 终极飞轮：`batch_runner.py` + `trajectory_compressor.py`

绝大多数开源 Agent 框架只停留在「**消费大模型**」；但 Nous Research 本身是做开源大模型训练的研究机构，所以 Hermes 还自带了一整套 **「生产训练数据 → 反哺下一代模型」** 的 MLOps 闭环：

1. **[`batch_runner.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/batch_runner.py)（1,028 行）**：大规模并发运行带工具调用的任务批次，自带断点续跑（checkpointing），直接导出 ShareGPT 等标准微调格式。
2. **[`trajectory_compressor.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/trajectory_compressor.py)（868 行）**：专门把动辄 50 轮的超长执行轨迹进行智能压缩清洗，塞进开源模型的训练上下文窗口，并无缝衔接 Nous 的 **Atropos** 强化学习（RL）训练框架。

这意味着，**你今天用 Hermes 修好的每一个 Bug、跑通的每一次复杂任务，本质上都在沉淀未来属于你自己的专属微调数据集！**

---

## 10.5 本章可抄作业清单

- [ ] 准备支持多账号/多项目时，第一天就把密钥读取收口到 `get_secret()` 并开启 Fail-Closed 报错。
- [ ] 定时任务（Cron）务必跑在**独立会话**里，别污染主聊天记忆。
- [ ] 给你的仓库加 3 个超值 CI 守卫脚本：① 工具注册零遗漏检查、② 核心/插件依赖边界检查、③ 默认 Prompt 面积快照。
- [ ] 把每次修好的线上经典翻车 Case 固化成回归 Eval——改模型、调 Prompt 时一键对比得分，告别「全凭感觉」。

---

## 10.6 初学者最容易问的 4 个问题（FAQ）

**问 1：我是个人开发者，电脑上只有一个默认账号，还需要看 `secret_scope.py` 吗？**
答：现阶段你不用马上写完整的 `SecretScope`！但有一个 **0 成本好习惯** 从第一天就能养成：**别在业务工具函数里随手写 `os.environ["XXX"]`，而是统一经过一个 5 行的 `get_secret("XXX")` 小函数**，并且绝不把 `~/.hermes` 写死成字符串而是用 `get_home_dir()`。将来哪天你想同时跑「工作号」和「私人号」，只需要改这一个函数的内部实现，全项目一行不用搬！

**问 2：为什么 Cron 定时任务要默认 `skip_memory=True`？我难道不想让它记住早报结果吗？**
答：想象一下你每天早上 8 点跑一次定时任务查天气和 20 条行业新闻——如果允许定时任务自动总结并塞进 `MEMORY.md`，一个月后你的长期记忆里就全塞满了「3月12日北京多云」「3月13日小雨」这种毫无长期价值的瞬时垃圾，反而把你真正重要的工作约定挤掉了！早报历史老老实实留在 Cron 自己的独立 SQLite 会话里，真需要回忆某天的新闻时用 `session_search` 查即可。

**问 3：`boundary_lint.py` 这种「自己写的架构检查脚本」真的比代码评审管用吗？**
答：管用十倍！人工 Review 会累、会漏看、而且容易因为不好意思提意见放过一次「图省事 cross-import」；而一个 100 行的 AST 检查脚本永远冷静无情——它只花 0.5 秒就能扫完 3,000 个文件，在 PR 刚提交的那一刻就精准指出「第 42 行违背了 Core 不得依赖具体插件的铁律」。

**问 4：普通开发者怎么低成本搭建自己的 Agent Eval（评测集）？**
答：完全不需要一上来就上千题 benchmark！从 **10 个你亲身踩过的真实任务** 起步就行（比如 5 个修 Bug + 5 个信息整理任务）：每个用例写好「初始环境 + 用户提问 + 自动判定函数（如单元测试是否全绿 / 关键字段是否命中）」。每次换新模型、改 System Prompt、升级压缩逻辑后跑一遍这 10 个用例，看通过率、平均轮数、总 Token 成本——**你立刻从「玄学炼丹」进化成「数据驱动工程师」！**
