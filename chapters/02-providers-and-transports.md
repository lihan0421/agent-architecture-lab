# 第 2 章：模型接入与双路由协议层（`providers/` + `auxiliary_client`）

> **本章一句话心智模型**：不要在业务逻辑里散落 `if provider == "qwen": ... elif provider == "kimi": ...`；用声明式 **`ProviderProfile`** 把厂商差异收敛成插件，并把**昂贵的主推理模型**和**廉价的辅任务模型**彻底拆成两条路由。

几乎所有新手写的第一个 Agent 脚本，都直接 `from openai import OpenAI` 一把梭。刚开始一切美好，直到你同时想接入 Anthropic 原生 Prompt Caching、OpenAI Codex Responses API、Gemini 思考预算、DeepSeek/Kimi 推理强度参数、以及本地 Ollama/LM Studio —— 你的调用函数会迅速腐烂成 800 行的 `if/elif` 怪兽，而且每次加新模型都要改 7 个地方（鉴权、模型列表、健康检查、配置向导、URL 探测、上下文长度、请求体拼装）。

Hermes Agent `v1.0.6` 用 `providers/`（4 个核心文件）+ `plugins/model-providers/`（**37 个内置模型插件**）+ `agent/transports/` + `agent/auxiliary_client.py` 优雅地根治了这个问题。

![模型接入与双路由协议层：ProviderProfile + Transport + Aux 分离](../assets/diagrams/04-provider-transport-layer.png)

---

## 2.1 `ProviderProfile`：一次声明，七处自动复用

打开 [`providers/base.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/providers/base.py)（924 行），你会发现 Hermes 对「一家推理厂商」的抽象既克制又精准——它就是一个 `ProviderProfile` 数据类 + 几个高内聚的钩子方法，加上一个非常聪明的哨兵对象 `OMIT_TEMPERATURE`：

```python
# 来源：providers/base.py (节选与语义注释)
OMIT_TEMPERATURE = object()  # 哨兵：严禁发送 temperature 字段！
# 为什么要区分 None 和 OMIT_TEMPERATURE？
# - temperature=None       -> 使用调用方默认值（如 0.2 或服务端默认）
# - temperature=OMIT_TEMPERATURE -> 某些推理模型(如 o 系列/特定网关)只要传了 temperature 字段就直接 HTTP 400！

class ProviderProfile:
    # URL 主机名识别（默认从 base_url 推导）
    def get_hostname(self) -> str: ...

    # 厂商专属消息预处理（如 Qwen 归一化为 list-of-parts 并注入 cache_control）
    def prepare_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]: ...

    # 厂商专属 extra_body（如 OpenRouter 路由偏好、Gemini thinking_config）
    def build_extra_body(self, **ctx) -> dict[str, Any]: ...

    # 拆分顶层 kwargs 与 extra_body（例如 Kimi 把 reasoning_effort 放顶层，Qwen 拆成 enable_thinking/thinking_budget）
    def build_api_kwargs_extras(self, **ctx) -> tuple[dict[str, Any], dict[str, Any]]: ...

    # 每模型支持的推理档位词汇表（必须纯读缓存，因为在请求热路径上调用！）
    # 返回 None=走默认，()=该模型不接受任何推理参数，tuple=合法档位用于 clamp
    def supported_reasoning_efforts(self, model: str) -> tuple[str, ...] | None: ...

    # 在线模型目录抓取（默认 GET {models_url}/models；Bedrock/Anthropic OAuth/OpenRouter 可重写）
    def fetch_models(self, *, api_key: str) -> list[str]: ...
```

### 「一次声明，七处自动接线」的威力

在 `providers/__init__.py` 中，注册表采用 **惰性发现（lazy discovery）**：第一次调用 `get_provider_profile()` 或 `list_providers()` 时，自动扫描仓库内的 `plugins/model-providers/<name>/` 和用户私有的 `$HERMES_HOME/plugins/model-providers/<name>/`（后者支持私有覆盖）。一旦注册成功，下游 **7 个核心子系统** 会自动从同一份 `ProviderProfile` 读取数据，零重复维护：

| 下游消费方 | 自动获得的声明数据 |
| :--- | :--- |
| `hermes_cli/auth_plugin_providers.py` | 自动镜像到 `PROVIDER_REGISTRY`，接入统一鉴权流 |
| `hermes_cli/models.py` | 自动扩充 `CANONICAL_PROVIDERS` 并调用 `fetch_models()` |
| `hermes_cli/doctor.py` | 自动为所有 `auth_type="api_key"` 插件添加 `/models` 健康探测 |
| `hermes_cli/config.py` | 自动将插件 `env_var` 注入 `OPTIONAL_ENV_VARS` 向导 |
| `hermes_cli/runtime_provider.py` | URL 未命中时回退读取 `profile.api_mode` |
| `agent/model_metadata.py` | 通过 `profile.get_hostname()` 把域名反查为厂商名 |
| `agent/auxiliary_client.py` | 优先读取 `profile.default_aux_model` 作为默认辅模型 |
| `agent/transports/chat_completions.py` | 每次发包调用 `prepare_messages` / `build_extra_body` / `build_api_kwargs_extras` |

> **工程启示**：在设计自己的 Agent 框架时，即使你最初只接入 2 家模型（比如 DeepSeek 和 OpenAI），也强烈建议第一天就定义好 `ProviderProfile` Dataclass。等到你要接入第 3 家推理模型或私有 vLLM 集群时，你只需新增一个配置对象，主循环一行不用动。

---

## 2.2 厂商协议差异：为什么不能只假设「所有厂商都兼容 OpenAI」？

虽然市面上 80% 的平台号称「OpenAI 兼容」，但在真实生产环境（尤其是强工具调用 + 推理模型 + Prompt Cache 场景）里，厂商间的隐形坑多到令人发指。Hermes 在 `agent/transports/` 中把这些差异彻底收口，下面是最常见的 5 类协议裂痕与 Hermes 的解法：

| 差异维度 | 常见踩坑现象 | Hermes 的归一化做法 |
| :--- | :--- | :--- |
| **Temperature 参数** | 推理模型收到 `temperature=0.2` 直接返回 HTTP 400 | `OMIT_TEMPERATURE` 哨兵直接从 JSON Payload 移除该键 |
| **Reasoning 参数位置** | 有的放顶层 `reasoning_effort`，有的放 `extra_body.thinking`，且允许档位各异 | `build_api_kwargs_extras()` 拆分 + `supported_reasoning_efforts()` 缓存级 Clamp |
| **API 形态裂变** | Chat Completions vs OpenAI Responses API（Codex）vs 原生 Anthropic Messages vs Bedrock | 按 `api_mode` 分派到不同 Transport 模块，统一输出内部 `assistant` 消息（推理过程统一落到 `assistant_msg["reasoning"]`） |
| **缓存控制标记** | LiteLLM 某些路由在 `role: tool` 分片上挂 `cache_control` 会报错；切换厂商后旧标记会引发 400 | `prompt_caching.py` 每次发包前先 `_strip_prior_decoration()`，再按 `tool_part_markers` 与 `native_anthropic` 做 Copy-on-Write 装饰 |
| **Tool Call ID 格式** | 并行调用 ID 撞车、Responses API 缺少匹配 ID、跨模型续聊时 ID 格式不合法 | `uniquify_tool_call_ids()` + `deterministic_call_id()` + `_split_responses_tool_id()` |

### 真实线上血泪案例（来自 `pyproject.toml` 注释）

翻看 Hermes 根目录 [`pyproject.toml`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/pyproject.toml)，你会看到两段极其硬核的工程注释，简直是教科书级别的生产防御：

1. **非主线程调用 Responses API 段错误（Segfault）**：
   `pydantic-core 2.41.5`（由 `pydantic 2.12.5` 拉取）在**非主线程**执行 OpenAI SDK 的 Responses API（`codex_responses`）时会直接触发底层 **C/Rust segfault 进程崩溃**！Hermes 因此强制将 `pydantic` 精确锁定到 `==2.14.4`（引入 `pydantic-core 2.46.4`）。
2. **精确锁死依赖版本 `==X.Y.Z` 防供应链投毒**：
   Hermes 所有核心直接依赖全部禁用 `>=X,<Y` 区间语法，改用精确锁死 `==X.Y.Z` —— 原因是 2026 年 5 月发生 Mini Shai-Hulud 蠕虫攻击污染 `mistralai 2.4.6` 事件，如果使用范围依赖，在隔离前的数小时内所有新安装用户都会直接中招。并且遵循最小核心依赖原则：特定厂商 SDK（`anthropic`、`firecrawl-py`、`exa-py`）全部放进 optional extras，按需安装，缩小爆炸半径。

---

## 2.3 主推理与辅模型（`auxiliary_client.py`）双路由分离

这是一个**投入产出比极高、但 90% 的自研 Agent 都没做**的架构设计。

在一个成熟 Agent 的生命周期里，其实存在两种截然不同的 LLM 调用：

1. **主推理调用（Main Turn）**：决定下一步调什么工具、定位复杂 Bug、写核心代码、综合多源证据做决策。这类调用**必须使用智商最高、定价最贵的主模型**。
2. **辅助侧路调用（Auxiliary / Side-LLM Work）**：
   - 上下文压缩摘要（`compression`）
   - 会话标题生成（`title generation`）
   - 跨会话检索总结（`session_search`）
   - 视觉图片解析（`vision`）
   - 向量嵌入（`embedding`）
   - 技能维护审阅（`curator`）

把所有这些「打杂任务」全丢给主模型，既慢又贵。Hermes 在 `agent/auxiliary_client.py` 中实现了统一的 **`_resolve_auto_route`** 解析器：用户在 `config.yaml` 的 `auxiliary:` 节点下，可以为**每一种侧路任务单独指定 `provider / model / base_url / reasoning_effort / fallback_chain`**！

### 关键安全细节：Aux 钩子与主回路事件严格隔离（`#79733`）

在 `auxiliary_client.py` 中，每一次真实的物理网络请求都通过 `_relay_sync_completion` / `_relay_async_completion` / `_relay_sync_stream` 漏斗发出，并触发独立的 **`pre_auxiliary_call` / `post_auxiliary_call`**（observer-only、fail-open，携带 `aux_task` 字段）。源码注释特别强调：

> **主循环的 `pre_api_request` / `post_api_request` 绝对不允许为 Aux 调用触发！**

为什么？因为如果你的 UI 进度条、迭代计数器、计费仪表盘或中间件监听了 `pre_api_request`，一次后台静默的标题生成或 Curator 评审就会错误地拨动主对话的步数计数器、污染用户看到的「第 N 次思考」状态，甚至把压缩摘要误记为主模型响应！

---

## 2.4 本章设计权衡与可抄作业清单

| 方案选择 | 优点 | 缺点 | 结论 |
| :--- | :--- | :--- | :--- |
| 硬编码 `OpenAI()` 客户端 | 上手快，10 行能跑 | 加第 2 家厂商立刻爆炸，无法隔离推理参数差异 | 仅适合 1 小时原型 |
| 通用厚抽象框架（如 LiteLLM 强耦合） | 覆盖厂商广 | 黑盒行为难控、错误栈深、缓存标记易被吞或乱改 | 适合网关代理，不适合追求极致可控的 Harness |
| **Hermes `ProviderProfile` + 轻量 `Transport` 适配** | 声明式插件、零条件阶梯、精确控制缓存标记与 `OMIT_TEMPERATURE` | 前期需要定义好约 6 个钩子方法 | **生产级 Agent 最佳平衡点** |

### 可抄作业清单

- [ ] 定义 `ProviderProfile` dataclass，至少包含 `name`, `base_url`, `api_key_env`, `default_model`, `aux_model`, `temperature`（支持 `OMIT_TEMPERATURE` 哨兵）, `prepare_messages()` 钩子。
- [ ] 第一天就引入 **`AuxiliaryRouter`**，哪怕你暂时把 `aux_model` 设成和 `default_model` 一样，只要路由点分开了，以后切便宜模型只需改一行配置就能省下 60%+ 的辅助开销。
- [ ] 确保辅任务调用使用独立日志/事件标记（如 `purpose="aux_compression"`），绝不混淆主循环步数统计。
- [ ] 对你的 `requirements.txt` / `pyproject.toml` 中的关键依赖使用精确版本锁定，防止上游突然升级触发 SDK 回归或供应链风险。
