# 第 2 章：模型接入与双路由协议层（`providers/` + `auxiliary_client`）

> **本章一句话心智模型**：别在代码里到处写 `if provider == "deepseek": ... elif provider == "claude": ...`；把每家模型厂商的「脾气和方言」封装成一张声明式档案卡（`ProviderProfile`），再把**高智商主模型**和**便宜快辅模型**分成两条独立车道。

---

## 2.1 从一个真实的崩溃故事说起：为什么「兼容 OpenAI」最坑人？

几乎每个开发者写第一版 Agent 时，心里都是这么想的：

> *「现在不都说兼容 OpenAI API 嘛！我直接 `from openai import OpenAI` 改个 `base_url` 不就通吃全宇宙了？」*

头三天确实很丝滑。直到第四天，你兴冲冲地想给用户加上「自由切换 Claude / GPT / DeepSeek / Kimi / Qwen / Gemini / 本地 Ollama」的功能，噩梦就开始了：

- 切到某款推理模型时，你习惯性传了 `temperature=0.2`，结果对面直接摔回一个冷冰冰的 `HTTP 400: temperature is not supported`！
- 切到 Kimi 和 Qwen 时，思考强度参数一个要放在 JSON 顶层叫 `reasoning_effort`，另一个要拆成 `extra_body` 里的 `enable_thinking` + `thinking_budget`！
- 切到 OpenAI Codex 的新 `Responses API` 时，数据结构和传统的 `Chat Completions` 完全长得不一样！
- 切到 Anthropic 原生接口时，提示词缓存标记 `cache_control` 规则严苛；而当你从 Anthropic 切回中转网关 LiteLLM 时，历史消息里残留的旧 `cache_control` 字段又会直接炸出 400！
- 最后，你那个原本 30 行的 `call_llm()` 函数，在三个月内膨胀成了 **800 行的 `if/elif` 恐怖怪兽**，每次加一家新厂商，还要同时去改鉴权、模型列表、健康检查、配置向导等 7 个地方。

**Hermes Agent `v1.0.6` 就是为了彻底终结这种痛苦，才设计了 `providers/` + `plugins/model-providers/`（37 个内置模型插件）+ `agent/auxiliary_client.py` 这三件套。**

![模型接入与双路由协议层：ProviderProfile + Transport + Aux 分离](../assets/diagrams/04-provider-transport-layer.png)

---

## 2.2 一张「档案卡」走天下：`ProviderProfile`

用生活类比来说，`ProviderProfile` 就像**外卖平台给每家餐厅建的标准档案卡**——上面写清楚餐厅地址、营业执照（鉴权方式）、特色要求（「本店不接微辣」）、菜单抓取接口。外卖骑手（Transport 层）只要照着档案卡送餐就行，完全不需要在骑手脑子里背 37 家餐厅的脾气！

打开真实源码 [`providers/base.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/providers/base.py)（924 行），看这张档案卡最核心的 6 个字段和钩子：

```python
# 来源：providers/base.py (节选与白话注释)

# 巧思：用独一无二的哨兵对象，区分「没传温度」和「严禁传温度字段」！
# - temperature = None              -> 用调用方/服务端默认值（比如 0.2）
# - temperature = OMIT_TEMPERATURE  -> 连 JSON 里的 "temperature" 键都直接删掉，防推理模型报 400！
OMIT_TEMPERATURE = object()

class ProviderProfile:
    # 1) 怎么认出是我家域名？（默认自动从 base_url 推导）
    def get_hostname(self) -> str: ...

    # 2) 发包前怎么帮我家预处理消息？
    #    例：Qwen 需要把消息归一化成 list-of-parts 结构并注入 cache_control
    def prepare_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]: ...

    # 3) 我家 extra_body 里有哪些专属扩展参数？
    #    例：OpenRouter 路由偏好、Gemini 的 thinking_config
    def build_extra_body(self, **ctx) -> dict[str, Any]: ...

    # 4) 哪些推理参数放顶层 kwargs，哪些放 extra_body？
    #    例：Kimi 把 reasoning_effort 放顶层；Qwen 拆成 enable_thinking / thinking_budget
    def build_api_kwargs_extras(self, **ctx) -> tuple[dict[str, Any], dict[str, Any]]: ...

    # 5) 这款模型到底支持哪几档推理强度？（必须只读本地缓存，绝不能发网络请求拖慢热路径！）
    #    返回 None = 用默认规则；() = 该模型不接受任何推理参数；tuple = 合法档位，超出的自动 clamp 钳制
    def supported_reasoning_efforts(self, model: str) -> tuple[str, ...] | None: ...

    # 6) 怎么拉取这家店的最新菜单（可用模型列表）？
    #    默认请求 {models_url}/models；像 Bedrock(无 REST)、Anthropic(OAuth) 可以自己重写
    def fetch_models(self, *, api_key: str) -> list[str]: ...
```

### 「一次填表，七处自动通电」是什么体验？

在 `providers/__init__.py` 里，Hermes 用了 **惰性自动发现（lazy discovery）**：第一次需要查某家厂商时，自动扫描仓库内的 `plugins/model-providers/<name>/` 和用户私有的 `$HERMES_HOME/plugins/model-providers/<name>/`（私有目录还能覆盖默认配置）。一旦扫进来，下游 **8 个模块** 全部直接读这同一张档案卡：

1. **鉴权模块**（`auth_plugin_providers.py`）：自动知道这家店要 API Key 还是 OAuth；
2. **模型目录**（`hermes_cli/models.py`）：运行 `hermes model` 时自动出现新厂商和它的实时模型菜单；
3. **体检命令**（`hermes_cli/doctor.py`）：自动帮你给这家 `/models` 接口跑一次健康探测；
4. **配置向导**（`hermes_cli/config.py`）：自动把它的 `API_KEY` 变量名加入安装引导；
5. **运行时路由**（`runtime_provider.py`）：URL 识别不出时自动回退读 `profile.api_mode`；
6. **模型元信息**（`model_metadata.py`）：域名反查厂商名，决定上下文窗口大小；
7. **辅模型默认选型**（`auxiliary_client.py`）：直接读 `profile.default_aux_model`；
8. **请求拼装**（`agent/transports/chat_completions.py`）：每次发请求自动调钩子。

你不用担心「加个新模型是不是漏改了某个文件」——**只要档案卡填对了，全系统 8 个地方同步生效！**

---

## 2.3 五大常见厂商协议暗坑（帮你省下三天踩坑时间）

即便你现在只接 3 家模型，下面这张对照表也绝对值得收藏：

| 暗坑类型 | 你会遇到的真实报错 | Hermes 怎么一招化解 |
| :--- | :--- | :--- |
| **1. 温度字段过敏** | 推理模型收到 `temperature=0.2` 直接 400 | 用 `OMIT_TEMPERATURE` 哨兵直接把字段从 payload 删干净 |
| **2. 思考参数各放各处** | 有的放顶层，有的放 `extra_body`，传错档位名直接 400 | `build_api_kwargs_extras()` 拆分位置 + `supported_reasoning_efforts()` 自动钳制到合法档位 |
| **3. 同一厂商多种 API 形态** | Chat Completions vs Codex Responses API vs 原生 Anthropic Messages | 按 `api_mode` 走不同 Transport 适配器，向外统一吐出同一种内部消息（推理文本统一存进 `assistant_msg["reasoning"]`） |
| **4. 缓存标记串台污染** | 换模型后，历史消息里残留上一家私有 `cache_control` 引发报错 | 每次发包前做 Copy-on-Write：先剥离旧标记，再按当前厂商规则重新贴（第 4 章详解） |
| **5. Tool Call ID 撞车/缺失** | 并行调用 ID 重复、跨模型续聊 ID 不符合格式要求 | `uniquify_tool_call_ids()` + `deterministic_call_id()` 自动修复并保证唯一 |

---

## 2.4 双车道省钱绝招：主推理与辅模型彻底分离

**这是所有自研 Agent 性价比最高、却最容易被忽视的一个架构开关。**

你仔细想想：一个 Agent 一天发出去的 LLM 请求里，其实只有一半是真的「动脑筋解题」，另一半全是在「干办公室打杂的活」：

- 把 50 轮旧对话总结成 300 字摘要（`compression`）
- 给新对话起个简短标题（`title_generation`）
- 从搜索到的 10 条历史聊天记录里提炼答案（`session_search`）
- 看一眼网页截图里按钮在哪（`vision`）
- 给长文档算向量（`embedding`）
- 定期帮 Agent 整理哪些过期技能该归档（`curator`）

如果你用**主模型（比如最贵的旗舰推理模型）**去做「给对话起个 5 个字的标题」，就好比**花 1,000 块/小时请首席架构师来帮办公室贴快递单**！

Hermes 在 [`agent/auxiliary_client.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/auxiliary_client.py) 里专门开辟了第二条车道——用户可以在 `config.yaml` 的 `auxiliary:` 节点下，给上面每一种打杂任务单独指定一个**又快又便宜的小模型**（甚至直接用本地 Ollama 免费跑！），并配上独立的 `fallback_chain` 备胎链：

```yaml
# 示意配置：主脑负责写代码和决策，小模型负责所有打杂摘要
model:
  default: claude-opus-4-6

auxiliary:
  compression:
    model: gemini-2.5-flash    # 摘要又快又便宜，省下 70%+ 成本！
    fallback_chain:
      - deepseek-chat
  title_generation:
    model: qwen3-4b            # 甚至可以走本地免费小模型
  curator:
    model: deepseek-chat
```

### 一个很细节、但救命的隔离规范（Issue `#79733`）

所有的辅模型请求都会穿过 `_relay_sync_completion` / `_relay_async_completion` / `_relay_sync_stream` 统一漏斗，并触发独立的 **`pre_auxiliary_call` / `post_auxiliary_call`** 观察者事件（带着 `aux_task` 标签）。

**源码特别警告**：绝对不允许让这些后台打杂调用去触发主循环的 `pre_api_request` / `post_api_request`！否则你的界面进度条、计费面板和迭代计数器就会彻底乱套——用户明明只发了一句话，结果看到屏幕上疯狂跳出「第 2 次思考：正在总结旧对话……」。

> 💡 **线上踩坑深水区（可先跳过，上线前必看）**：打开 Hermes 根目录 [`pyproject.toml`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/pyproject.toml)，你会看到两条极其震撼的真实生产记录：
> 1. **C/Rust 段错误崩溃**：`pydantic-core 2.41.5` 在**非主线程**调用 OpenAI SDK 的 `Responses API`（`codex_responses`）时会直接触发底层 **segfault** 把整个进程打挂！所以 Hermes 把依赖死死钉在 `pydantic==2.14.4`（拉取修复后的 `pydantic-core 2.46.4`）。
> 2. **禁用区间版本防投毒**：Hermes 核心直接依赖全部采用精确锁定 `==X.Y.Z`，严禁写 `>=1.0,<2.0`。原因是在 2026 年 5 月遭遇了 `Mini Shai-Hulud` 蠕虫投毒 `mistralai 2.4.6` 事件——如果用范围依赖，隔离前数小时内所有新装用户都会直接中招！同时，厂商专属 SDK 全部放到 optional extras，默认不装，大幅缩小攻击面。

---

## 2.5 设计权衡与本章可抄作业清单

| 方案选择 | 好处 | 风险/代价 | 适合谁 |
| :--- | :--- | :--- | :--- |
| 直接硬编码 `OpenAI()` | 10 行跑起来，最快看到 Hello World | 接第 2 家模型就开始痛苦堆积 `if/elif` | 1 小时验证 Demo |
| 套一层厚重的第三方全能网关 SDK | 开箱兼容 100 家 | 黑盒难调试、私有缓存标记易被吞或乱改 | 内部统一中转代理 |
| **Hermes `ProviderProfile` + 轻量 `Transport`** | 声明式、零条件分支、精确掌控每个字段和缓存标记 | 启动期要多写 ~50 行结构定义 | **所有想长期维护的自研 Agent** |

- [ ] 第一天就建一个 `ProviderProfile` dataclass（含 `name`, `base_url`, `api_key_env`, `default_model`, `aux_model`, `temperature`，以及 `OMIT_TEMPERATURE` 哨兵）。
- [ ] 在代码里留好 **`AuxiliaryRouter`** 这个接缝：哪怕初期主辅模型填成同一个，未来切便宜模型只需改 1 行配置。
- [ ] 给每次调用打上 `purpose` 标签（`"main"` / `"aux_compression"` / `"subagent"`），计费和进度条只统计 `"main"`。
- [ ] 关键依赖精确锁版本号，不要让上游凌晨发版偷偷弄崩你的线上 Agent。

---

## 2.6 手把手推演：一次切换模型的真实请求变化

光看概念容易晕，我们直接跟着一个真实场景走一遍——假设用户正在用 **DeepSeek Reasoner** 查 Bug，查到一半觉得太贵，在 REPL 里输入 `/model qwen-plus` 切到了通义千问。底层 `ProviderProfile` 到底帮你默默做了哪些脏活？

1. **地址与钥匙切换**：从 `ProviderProfile("deepseek")` 换成 `ProviderProfile("qwen")`。鉴权层自动去拿 `DASHSCOPE_API_KEY`，如果当前没配，直接友好报错告诉你去哪配，而不会发个空 Bearer Token 出去等对面返回莫名其妙的 401。
2. **温度参数自适应**：DeepSeek 推理模型可能标记了 `temperature = OMIT_TEMPERATURE`，上一轮发出去的 JSON 里压根没有 `"temperature"` 这个键；切回 Qwen 后，钩子自动按 Qwen 的偏好补上合适的默认值。
3. **推理强度翻译**：你在设置里选了「高强度思考（high）」。在 OpenAI 系里它被放在顶层字段 `reasoning_effort: "high"`；到了 Qwen 这里，`build_api_kwargs_extras()` 把它翻译成了 `extra_body: {"enable_thinking": True, "thinking_budget": 4096}`；如果遇到一家完全不支持思考参数的旧模型，`supported_reasoning_efforts()` 返回空元组 `()`，Transport 就干净地把这两个参数全删掉，避免对面报 400。
4. **私有缓存标记大扫除**：假如上一轮你用的是 Anthropic，历史消息数组里贴满了 `cache_control: {"type": "ephemeral"}` 贴纸；发给 Qwen 之前，`prompt_caching.py` 自动先撕掉旧贴纸，再按 Qwen 自己的规则重贴。整个过程，**原始对话历史一字未动！**

---

## 2.7 初学者最容易问的 4 个问题（FAQ）

**问 1：我自己写个人小项目，只打算用一家模型（比如 DeepSeek），还有必要折腾 `ProviderProfile` 吗？**
答：非常值得！你不需要写 Hermes 那么庞大的 37 个插件自动发现系统，**只需写一个 20 行的 `@dataclass class ProviderProfile`** 就够了。最大的好处不是「今天能切 37 家模型」，而是把 API 地址、密钥变量名、默认模型、便宜辅模型集中放在同一个地方——三个月后 DeepSeek 发了新版本，或者你想把压缩摘要换成更便宜的小模型，只改 1 行配置就完事，完全不用满代码库翻 `model="deepseek-chat"`。

**问 2：辅模型（`aux_model`）万一能力太弱，把我的压缩摘要写歪了怎么办？**
答：摘要任务考验的其实是「阅读理解和提取清单」，并不需要顶级旗舰的复杂数学或写代码能力。选一个响应飞快、指令遵循稳的中等偏小模型（例如各家 Flash / Mini / 14B 级模型）往往性价比最高；而且 Hermes 在配置里支持 `fallback_chain` 备胎链，小模型超时或报错时自动切回备胎，极端情况下还能退回纯程序的确定性回退摘要，双重保险。

**问 3：为什么 `supported_reasoning_efforts()` 的注释特别叮嘱「必须只读缓存，不准发网络请求」？**
答：因为这个方法在**每一次发包前的热路径**上都会被调用！如果每次问大模型之前，还要先去连一次远程 `/models` 接口查它支持哪几档思考强度，不仅平白多出 300ms~1s 的网络延迟，一旦元数据接口偶尔抽风抖动，连正常聊天都会跟着瘫痪。正确做法是在后台或启动时刷新一次缓存，请求热路径永远只查内存。

**问 4：怎么快速检查我接入的新模型是不是真的支持 Tool Calling 和 Cache？**
答：别靠文档承诺！像 Hermes 一样准备两个最简「冒烟探针」（Smoke Probe）：① 发一条「请调用 `get_weather(city="Beijing")` 工具」看它返回的是标准 `tool_calls` 还是把 JSON 乱吐在正文 `content` 里；② 连续发两轮完全相同前缀的长请求（>2,000 Tokens），打印 `usage.prompt_tokens_details.cached_tokens`，如果第 2 轮返回 0，说明你的路由或参数破坏了前缀缓存！

---

## 2.8 动手小实验：给 `Mini-Hermes` 新增一家模型档案

打开 `mini_hermes/providers.py`，试着给本地 Ollama 写一份档案，并把温度设为 `OMIT_TEMPERATURE`（模拟推理模型）：

```python
from mini_hermes.providers import OMIT_TEMPERATURE, OpenAICompatTransport, ProviderProfile

ollama_profile = ProviderProfile(
    name="ollama-local",
    base_url="http://localhost:11434/v1",
    api_key_env="OLLAMA_API_KEY",   # 本地服务允许为空
    default_model="qwen3:14b",      # 主模型：负责思考和改代码
    aux_model="qwen3:4b",           # 辅模型：负责摘要和标题
    temperature=OMIT_TEMPERATURE,   # 模拟不接受 temperature 的推理模型
)
transport = OpenAICompatTransport(ollama_profile)
```

把这段代码放进 REPL 启动脚本里跑一次，抓包或打印 payload 你会看到：JSON 里确实没有 `"temperature"` 字段，而主辅模型已经被优雅拆开了！
