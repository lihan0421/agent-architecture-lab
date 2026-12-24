# 第 8 章：开源 Python SDK 深度拆解 —— 把官方 Harness 嵌进你的应用、CI 与离线环境

> **一句话心智模型**：**`google-antigravity` Python SDK 不是一个“把 HTTP API 包了一层的薄客户端”，而是直接把打包在 wheel 里的 Go `localharness` 运行时拉起来，通过三层解耦架构给你交出一套自带安全底线、策略引擎、AST 工作流与 OpenTelemetry 观测的可编程智能体内核。**

---

## 一、生活类比：点外卖（托管 API） vs 把中央厨房搬进自家后院（Python SDK）

如果你需要把智能体塞进公司内部系统，通常有两条路：
- **纯云端托管 REST/gRPC API**：像点外卖，省心、免部署，但餐具和后厨动线全由平台定，没法直接读你内网受保护的代码库或挂接本地 Python 函数。
- **Antigravity Python SDK（`v0.1.24`，Apache-2.0 开源）**：像把整套经过实战打磨的标准化灶具搬进你自己的进程旁。它通过本地进程启动编译好的 **`localharness`（Go 二进制）**，你的 Python 代码掌控全部工具、钩子、审批弹窗、工作区隔离和观测上报，后端既可以连 Gemini / Vertex AI，也可以连本地 **Ollama / LM Studio / vLLM**，甚至能通过 **LiteRT** 在断网设备上离线跑 Gemma 4！

![Antigravity Python SDK 三层架构与核心能力](../assets/diagrams/13-antigravity-python-sdk.png)

---

## 二、三层解耦架构：从 10 行上手到底层传输全透明

对照公开文档 [Antigravity SDK overview](https://antigravity.google/docs/sdk/overview) 与开源仓库 [antigravity-sdk-python](https://github.com/google-antigravity/antigravity-sdk-python)，SDK 严格划分为三层：

```text
Your Python app (tools, hooks, policies, triggers)
  |
  v
Layer 1: Agent               Async lifecycle, runner wiring, safety defaults
  |
  v
Layer 2: Conversation        ChatResponse streams, Step history, usage, runners
  |
  v
Layer 3: Connection          ConnectionStrategy <-> localharness (Go binary)
                             over local WebSocket (JSON-serialized protobuf)
```

- **Layer 1（`Agent`）**：极简入口。通过 `async with Agent(config) as agent:` 自动完成启动、校验安全策略底线、挂载工具与清理会话资源。
- **Layer 2（`Conversation`）**：有状态会话引擎。管理 `ChatResponse` 独立流式游标、`Step` 执行轨迹、`ToolCall` / `ToolResult`、Token 统计、上下文压缩事件以及 `HookRunner` / `ToolRunner` / `TriggerRunner`。
- **Layer 3（`Connection`）**：传输与后端适配层。通过本地 WebSocket（JSON 序列化 protobuf）与 Go `localharness` 通讯。三种配置子类共享同一个 `Agent` 类：`LocalAgentConfig`（Gemini / Vertex）、`LiteRTAgentConfig`（端侧离线 Gemma 4）与 `LocalOpenAIAgentConfig`（OpenAI 兼容本地服务）。

### 最小安全可运行范例（Least-Privilege）

```python
import asyncio
from google.antigravity import Agent, LocalAgentConfig, policy


async def main() -> None:
    config = LocalAgentConfig(
        policies=[policy.deny_all(), policy.allow("view_file")],
    )
    async with Agent(config) as agent:
        response = await agent.chat(
            "Summarize README.md and highlight the main entry points."
        )
        print(await response.text())


if __name__ == "__main__":
    asyncio.run(main())
```

---

## 三、声明式策略引擎（`google.antigravity.policy`）：默认拒绝才是真安全

对照公开文档 [Policies and sandboxing](https://antigravity.google/docs/sdk/policies)，SDK 的默认安全姿态非常强硬：

1. **Shell 默认封锁**：不传 `policies` 时默认生效 `policy.confirm_run_command()`——直接拦截 `run_command`，放行其他已启用工具。
2. **启动安全闸（Startup Safety Guard）**：如果启用的能力里包含写工具或 MCP Server，而你手滑传了个空列表 **`policies=[]`** 且没挂 `PreToolCallDecideHook`，进入 `async with Agent(config)` 会**直接抛出 `ValueError` 拒绝启动**！
3. **子代理全继承**：根 Agent 上配的所有策略，自动约束它派生出的每一个 Subagent 和 Workflow。
4. **移除工具 vs 拒绝调用**：
   - `CapabilitiesConfig.enabled_tools` / `disabled_tools`：直接从 Prompt 里拿掉工具定义（模型根本看不见，省 Token 且杜绝误调）。
   - `policy.deny()` / `policy.ask_user()`：工具仍可见，但在每次调用时按 `when` 条件谓词动态裁决，可向模型返回精准的拒绝原因（例如 `"Destructive schema operations are blocked."`）。

### MCP 细粒度重载与 `when` 条件谓词

```python
from google.antigravity import LocalAgentConfig, policy, types

db_server = types.McpStdioServer(
    name="analytics_db",
    command="python3",
    args=["db_mcp_server.py"],
    force_all_tools_eager=True,
)

config = LocalAgentConfig(
    mcp_servers=[db_server],
    policies=[
        policy.deny_all(),
        policy.allow(db_server),  # 允许 analytics_db/*
        policy.deny(
            db_server,
            ["drop_table", "truncate_table"],
            reason="Destructive schema operations are blocked.",
        ),
    ],
)
```

因为**具体规则优先级高于服务器前缀规则**，所以 `analytics_db` 的其余查询工具照常放行，只有删表和清空表被精准拦下！更进一步，你可以给任意规则传 `when` 谓词（支持普通 `dict`、`pydantic.BaseModel` 强类型校验、或完整 `types.ToolCall` 三种签名）。

---

## 四、`@workflows.define`（Beta）：用 AST 编译把 Python 函数变工作流

对照 [SDK Workflows](https://antigravity.google/docs/sdk/workflows)，SDK 在 `google.antigravity.beta.workflows` 里玩出了一个极有创意的工程设计：

```python
from google.antigravity.beta import workflows

@workflows.define
async def security_audit() -> None:
    """Reads target files, audits them in parallel, and synthesizes findings."""
    workflows.phase("Read and audit files")

    async def audit_file(path: str):
        content = await workflows.call_tool("read_file", Path=path)
        return await workflows.agent(
            f"Identify the primary security issue in `{path}` in one sentence:\n{content}",
            schema={"type": "string"},
            role=f"Audit {path.rsplit('/', 1)[-1]}",
            type_name="file_auditor",
        )

    findings = await workflows.parallel(workflows.args["paths"], audit_file)
    workflows.log("\n".join(str(x) for x in findings))
```

**它底层是怎么工作的？**
装饰器在**导入期（Decoration Time）**提取函数体的 AST，剥离顶部 docstring，把 `workflows.<primitive>` 改写为独立工作流脚本里的顶层原语并校验语法！这样你在写代码时享有完整的 IDE 补全、mypy 类型检查和快速失败校验，而真正执行 `await agent.beta.run_workflow(security_audit, args={...})` 时，脚本会被放进隔离的子进程里运行（因此不能直接引用宿主模块全局变量，所有输入都必须显式通过 `args={...}` 传递）。

---

## 五、可观测性、Token 算术与 OpenTelemetry

在生产环境跑 Agent，最怕“账单爆炸却不知道哪个子代理烧光了 Token”。SDK 在 [Observability, evals, and errors](https://antigravity.google/docs/sdk/observability) 中给出了非常顺手的设计：

1. **三粒度 `UsageMetadata`**：
   - `response.usage_metadata`：单 Turn 快照（后续对话不会覆盖旧对象）
   - `agent.conversation.total_usage`：整个会话累计（含全部子代理）
   - `agent.conversation.trajectory_usages`：按 `trajectory_id` 拆分主代理与每个子代理各自的消耗
   - 原生支持算术运算符：`u1 + u2`、`u2 - u1`、`u * 1.2`（预留 20% 缓冲）、`sum(turn_usages, start=UsageMetadata())`！
2. **注意已废弃字段**：`Step.usage_metadata` 已标记弃用（因为单次模型调用可能产生多个 Step），务必改读上述三个属性。
3. **一行挂载 OpenTelemetry**：`pip install "google-antigravity[otel]"` 后把 `hooks=otel.get_otel_hooks(agent_name="ReleaseBot")` 传进配置，就会自动打出完整的父子 Span 树：
   - `antigravity.session` → `invoke_agent <name>` → `invoke_agent <subagent>` → `antigravity.step.<idx>` → `execute_tool <tool_name>`（同时提醒了 `v0.1.24` 当前版本里子代理 Span 尚未自动关闭等诚实限制，工程透明度满分）。

### 生产落地清单：把 SDK 塞进真实后端服务时别漏这 4 件事

用 Python SDK 跑通 Demo 只需要 10 行代码，但要把一个智能体接进团队的 CI/CD 或线上内部服务，下面四条工程细节决定你会不会半夜被报警叫醒：

1. **预算兜底（`BudgetConfig`）**：一定要给每次运行设硬上限——最大模型调用轮数、最大工具调用次数、以及总 Token 预算。线上遇到异常循环或脏输入仓库时，硬预算能第一时间止损，防止单次任务烧穿月度额度。
2. **明确区分“模型不可见”与“策略运行时拦截”**：只读审查机器人压根不该在系统提示里看到 `run_command` 或 `write_file`，直接用 `CapabilitiesConfig.enabled_tools` 剪掉最省 Token 也最安全；而对于“允许调用但不能删生产表”这种依赖参数的规则，才交给 `policy.deny(..., when=...)` 运行时精准拦截并给模型返回可读的拒绝理由。
3. **强制结构化契约（`response_schema`）**：只要下游程序要解析 Agent 的输出（比如自动给 PR 打标签、写入工单系统或触发发布闸门），就传入 Pydantic 模型或 JSON Schema，绝不要用脆弱的正则表达式去抠自然语言回复。
4. **把 `trajectory_usages` 和 OpenTelemetry 接进监控看板**：把 `response.usage_metadata` 的 `cached_content_token_count` 与 `thoughts_token_count` 分开打点——这样某天成本突然上涨时，你一眼就能分清是“上下文前缀变了导致缓存命中率掉崖”，还是“思考档位调太高导致内部推理 Token 暴涨”。

---

## 六、公开文档锚点

- Python SDK 总览与三层架构：[Antigravity SDK overview](https://antigravity.google/docs/sdk/overview)
- 开源仓库与官方示例：[google-antigravity/antigravity-sdk-python](https://github.com/google-antigravity/antigravity-sdk-python)
- 策略与沙箱 API：[Policies and sandboxing](https://antigravity.google/docs/sdk/policies)
- 编排工作流 API：[Workflows](https://antigravity.google/docs/sdk/workflows)
- Token 统计与 OpenTelemetry：[Observability, evals, and errors](https://antigravity.google/docs/sdk/observability)

---

## 七、常见问答（FAQ）

**Q1：什么时候用 `google-antigravity` Python SDK，什么时候用 `agy -p` 无头命令行？**
如果你只是在 CI 脚本里一次性跑一段自然语言任务，`agy -p` 零代码最快；如果你要往应用里嵌自定义 Python 工具、Pydantic 结构化输出、动态 `when` 策略函数、或 OpenTelemetry 链路追踪，选 Python SDK。

**Q2：为什么我写了 `policies=[policy.allow("view_file")]`，结果别的工具突然全被拒了？**
因为**一旦显式传入非空 `policies=[...]`，就会替换默认的 `confirm_run_command()`，且未匹配到的工具默认 fail-closed（拒绝）**。这是典型的最小权限安全设计，需要什么就显式 `allow` 什么。

**Q3：SDK 支持完全离线无网运行吗？**
支持！使用 `LiteRTAgentConfig` 可在本地跑 Gemma 4（含端侧视觉与 KV 前缀缓存），或者用 `LocalOpenAIAgentConfig` 直连本地 Ollama / LM Studio / vLLM 服务。

---

## 八、直接抄作业检查单

- [ ] 给你的 Agent SDK 加上**启动安全闸**：写工具配空策略直接抛错，杜绝线上裸奔。
- [ ] 把 `UsageMetadata` 做成支持加减乘求和的不可变值对象，并按 **`trajectory_id` 分账追踪每个子代理成本**。
- [ ] 用“**工具移除（省 Token） + 运行时策略（精准拦截）**”双层收口权限边界。
- [ ] 为会话、每轮调用、每个子代理、每个步骤、每次工具调用建立标准 **OpenTelemetry 父子 Span 树**。
