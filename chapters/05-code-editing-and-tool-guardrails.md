# 第 5 章：Code Agent 的两把手术刀 —— 文件精准编辑引擎与循环护栏

> **本章一句话心智模型**：普通对话机器人只要「会说话」就行，但一个真正能干活的 **Code Agent**，必须同时解决两个要命问题：**动手术改代码时绝不能手抖切错动脉（`tools/builtin/files/`），以及发现自己原地打转时能及时踩刹车换思路（`agent/tool_guardrails.py`）。**

这是 **v2.0 新增的独立王牌章节**！如果你想自己做一个像 Claude Code、Codex 或 Pi 一样靠谱的编程助手，这一章的每一条设计都直接决定你的 Agent 是「惊艳全场」还是「把用户代码库改得面目全非」。

![Code Agent 文件精准编辑流水线与工具循环护栏](../assets/diagrams/26-file-editing-and-guardrails.png)

---

## 5.1 为什么让大模型直接「重写整个文件」是灾难？

新手写 Code Agent 时，最省事的工具设计就是只给两个函数：`read_file(path)` 和 `write_file(path, full_content)`。但你跑两次就会立刻发现 4 个崩溃体验：

1. **巨额 Token 浪费 + 🐢 慢如蜗牛**：一个 800 行的文件只想改 2 行，结果模型把整整 800 行重新吐了一遍，光输出就要等 20 秒！
2. **偷偷删代码（Lazy Truncation）**：很多模型写到一半犯懒，会输出 `# ... 其余代码保持不变 ...`，然后你的 `write_file` 直接把用户原本好好的 600 行代码删得精光！
3. **静默覆盖用户的新改动**：Agent 在 10:00 读了 `app.py`，10:01 你自己在 VS Code 里顺手加了 5 行日志；10:02 Agent 按 10:00 的记忆把旧版写回去——你刚写的代码悄无声息人间蒸发！
4. **一个空格对不上就报错崩溃**：有时候文件里是 4 个空格缩进，模型输出补丁时少打了 1 个空格或混进了转义字符 `\n`，如果只会死板的 `str.replace()`，Agent 就会连失败 5 次直接放弃。

Hermes Agent `v1.0.6` 专门把文件操作重构为一个独立、高度模块化的大包——[`tools/builtin/files/`](https://github.com/NousResearch/hermes-agent/tree/04033c29c63/tools/builtin/files)（整整 **14 个子模块**），用一条严谨的五步流水线把上面 4 个问题全部消灭！

---

## 5.2 解剖 `tools/builtin/files/`：五步安全手术台

顺着图 26 上半部分（PART A），看看一次代码修改在 Hermes 里是怎么被「小心翼翼地保护起来」的：

| 流水线阶段 | 对应源码模块 | 行数 | 用人话讲它解决了什么痛点 |
| :--- | :--- | ---: | :--- |
| **① 读基线 + 多格式提取** | `native.py` / `extract.py` / `binary.py` | — | 直接读文本（带行号）；遇到 PDF、旧 Office、EPUB 自动走 `firecrawl-anydoc` 抽成 Markdown；遇到图片/二进制文件直接拒绝乱改，防止把文件写坏 |
| **② 过期账本（Staleness Ledger）** | `state.py` | — | **防静默覆盖神技！** 每次 `read_file` 时记录文件当前的修改状态/哈希和路径锁。准备写入前先核对：*「从我读完到现在，这个文件有没有被人偷偷改过？」* 如果变了，立刻拒写并要求重新读取最新内容！ |
| **③ 补丁解析 + 三级容错** | `v4a.py` / `fuzzy.py` / `escapes.py` | 606 + 913 | • `v4a.py`：解析 Codex / Cline 风格的 `*** Begin Patch` 多文件结构化补丁（同时支持 Add / Update / Delete 文件）<br>• `fuzzy.py`：当精确匹配失败时，逐级尝试容忍行尾空白、缩进微差、空行抖动等模糊匹配策略<br>• `escapes.py`：自动修复模型偶尔把 `\\n` / `\"` 双重转义搞岔的「转义漂移」 |
| **④ 写入安全守卫** | `guards.py` | — | 检查路径是否逃逸出允许的工作区、是不是受保护的系统/密钥文件，在真正落盘前筑起最后一道物理防线 |
| **⑤ 即时语法体检** | `lint.py` | — | **极高 ROI 的自愈闭环！** 补丁刚一落盘，立刻跑轻量语法检查 / LSP 诊断，把刚刚引入的 `SyntaxError` 或未闭合括号直接塞进本次工具返回体里——模型下一轮不用跑完整测试就能当场秒修！ |

### 顺手看两个特别聪明的「细节模块」

1. **`tracking.py`（阅读去重与分页覆盖跟踪）**：
   模型有时候像金鱼，第 2 轮刚读完 `auth.py`，第 8 轮又想再从头读一遍。`tracking.py` 默默记录「这个会话已经读过哪些文件的哪几行」，帮助减少重复瞎读烧 Token，并提醒模型哪些分页还没看全。
2. **`__init__.py` 的 PEP 562 惰性导出**：
   打开 [`tools/builtin/files/__init__.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/builtin/files/__init__.py)，它用 `__getattr__` 把对外符号按需延迟加载——这样别的模块只是想 `import` 一下 `fuzzy.py` 里的纯算法函数时，**绝不会顺带触发 `tool.py` 里的全局工具注册或 `operations.py` 的终端后端初始化！**

> **给自研 Code Agent 的分级建议**：
> - **第 1 天（Mini-Hermes 阶段）**：先用「**精确单匹配 `patch_file`**」（`original.count(target) == 1` 才放行，否则报错告诉模型匹配了 0 次还是多次）+ `resolve_safe_path()` 防路径逃逸。
> - **进阶第 2 周**：加上 **`state.py` 过期哈希校验**（只需 30 行字典！）和 **改完自动跑 `py_compile` / `ruff` / `tsc --noEmit` 反馈**，你的 Code Agent 稳定性会立刻暴涨一个档次！
> - **进阶第 1 个月**：再抄 Hermes 的 `v4a.py` + `fuzzy.py`，支持一次性跨文件原子打补丁和缩进模糊容错。

---

## 5.3 解剖 `agent/tool_guardrails.py`：为什么死循环不该「一刀切杀掉」？

再看图 26 的下半部分（PART B）。写过 Agent 的人一定见过这种让人抓狂的画面：

```text
[Iter 1] search_files("foo") -> 0 hits
[Iter 2] search_files("foo") -> 0 hits
[Iter 3] search_files("foo") -> 0 hits
[Iter 4] search_files("foo") -> 0 hits
... 一直烧到 max_iterations=50！
```

更狡猾的是下面这种 **`A → B → A → B` 周期鬼打墙**：

```text
[Iter 1] search_files("bar") -> line 10 in app.py
[Iter 2] read_file("app.py") -> code...
[Iter 3] search_files("bar") -> line 10 in app.py   ← 单次连续计数被重置成 1 了！
[Iter 4] read_file("app.py") -> code...              ← 单次连续计数又重置成 1 了！
```

打开 [`agent/tool_guardrails.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/agent/tool_guardrails.py)（820 行），开篇第一段注释就道出了一个反直觉但极其老辣的设计哲学：

```python
# 来源：agent/tool_guardrails.py:1-10 (真实源码)
"""Pure tool-call loop guardrail primitives.

控制器本身完全无副作用（side-effect free）：只记录本回合的工具调用观测，并返回决策。
运行层再决定把这个决策变成「警告提示」、「伪造工具结果」还是「受控终止」。

核心原则：重复调用同一工具【绝不】在任何界面上直接一刀切杀掉整个回合！
超过阈值后，决策是注入一条 steer 提示，在工具返回体里明确告诉模型：
「你已经用完全相同的参数调了 N 次了，必须换个思路或者直接作答！」
最终兜底防线才是 iteration_budget（迭代预算）。
"""
```

### 为什么「先温和纠偏，不直接杀死回合」更聪明？

用生活类比：**一个实习生在图书馆同一格书架翻了 3 遍没找到书，好导师的做法不是立刻把他开除出公司（直接 abort），而是走过去拍拍他的肩膀说：「你已经翻过这一格 3 遍了，换个书架找，或者回来汇报说这书馆里没有！」** 90% 的情况下，大模型看到工具返回里那句醒目的提醒，下一轮立刻就会清醒过来、换个关键词或直接给出答案！

同时，`tool_guardrails.py` 里藏着 **3 个非常精巧的实战细节**：

1. **为什么阈值定在 `3` 而不是 `2`？**
   真实常量 `STALL_GUARD_IDENTICAL_CALL_THRESHOLD = 3`。因为允许模型「复查 1 次」确认状态（比如改完再读一次、或者网络偶发抖动再试一次）非常正常；连续第 3 次得到**一模一样的 `(tool, args, result)`**，才判定是原地打转。
2. **整批周期检测（移植自 `oh-my-pi#10521`）**：
   只盯着「上一次是不是和这一次相同」，会被 `A,B,A,B` 轻松绕过！Hermes 把检测窗口扩宽到了 **2~4 次调用组成的重复批次**，把交替鬼打墙也一网打尽。
3. **合法轮询工具豁免 + 幂等查询白名单**：
   - `STALL_GUARD_REPEATABLE_TOOLS = {"process_manage"}` 以及后缀 `_get_result`、`_poll`：**这类工具天生就需要用相同参数一遍遍轮询进度**，绝不能误判成死循环！
   - `IDEMPOTENT_TOOL_NAMES`（如 `read_file`、`search_files`、`web_search`、`session_search`、`tool_search`）：这些只读查询工具没有破坏性副作用，只会触发「无进展提醒」，而不会被误当成危险变更拦截。

---

## 5.4 本章可抄作业清单

- [ ] **别只给 `write_file` 覆写！** Code Agent 默认主力编辑工具必须是单匹配 `patch_file`（精确替换 + 匹配数 ≠ 1 直接拒改并给出原因）。
- [ ] **加一张 30 行的「文件读取基线表」**：`read_file` 时记录 `(path, sha256)`，写入前核对是否被外部改动过，防止悄悄覆盖用户新写的代码。
- [ ] **改完代码顺手做语法检查**：Python 跑 `py_compile` / `ruff check`，TS 跑 `tsc --noEmit`，把报错直接附在工具返回 JSON 里，模型当场就能自愈。
- [ ] **把你的循环守卫写成纯函数控制器**：同时抓「连续 3 次同参同结果」和「2~4 步 `A,B,A,B` 周期循环」，优先在 tool result 里注入纠偏提示，豁免 `*_poll` 等轮询工具！

---

## 5.5 实战对比：一次 `v4a` 多文件补丁长什么样？

很多没接触过 Codex / Cline 风格补丁的同学，光听名字觉得很玄乎。其实 **`v4a` 格式**（[`tools/builtin/files/v4a.py`](https://github.com/NousResearch/hermes-agent/blob/04033c29c63/tools/builtin/files/v4a.py)，606 行）非常符合人类直觉——它把「新增、修改、删除多个文件」打包进一次工具调用里原子完成：

```text
*** Begin Patch
*** Update File: pricing.py
@@ def apply_discount
-    return round(price * (1 + discount_rate), 2)
+    clamped = min(max(discount_rate, 0.0), 1.0)
+    return round(price * (1.0 - clamped), 2)
*** Add File: docs/pricing_rule.md
+# 折扣计算规则
+折扣率一律钳制在 [0.0, 1.0] 区间。
*** End Patch
```

相比传统的 Unified Diff（要求大模型精确数对 `@@ -12,7 +12,9 @@` 这种行号，而大模型偏偏最不擅长数行号！），**`v4a` 只需要给出上下文锚点（`@@ def apply_discount`），根本不需要数行号！** 改代码的成功率直接飙升一大截！

---

## 5.6 初学者最容易问的 4 个问题（FAQ）

**问 1：为什么我自己用 `patch_file` 时，大模型经常报「target 匹配了 0 次」？**
答：90% 是三个原因：① 模型凭记忆瞎猜了一段没 `read_file` 过的代码；② 文件里是 Tab 或 2 空格缩进，模型输出了 4 空格；③ 模型把代码里的 `\n` 字符串双重转义搞混了。解决方法正好对应 Hermes 的三层防御：Prompt 里要求「改前必先读」 + 错误消息里提示「请重新 `read_file` 复制精确片段」 + 进阶加上 `fuzzy.py` 模糊空白容错和 `escapes.py` 转义自愈！

**问 2：如果用户自己在编辑器里刚改完代码，Hermes 的 `staleness ledger` 会怎么提示模型？**
答：它会明确拒绝写入并返回类似「该文件自你上次读取后已被外部修改，请重新调用 `read_file` 读取最新版本后再打补丁」。这比静默覆盖掉用户半小时心血强一万倍！

**问 3：`A → B → A → B` 周期循环检测到底怎么写代码才简洁？**
答：一点都不难！只需要把每次工具调用压缩成一个紧凑签名 `sig = hash((tool_name, sorted_args_json, result_hash))`，塞进一个长度为 12 的双端队列（deque）。每轮结束时，分别检查周期长度 `p = 1, 2, 3, 4`：只要最近 `2 * p` 条签名满足 `recent[-p:] == recent[-2*p:-p]`（且不是轮询工具），就抓住了现行！

**问 4：既然 `lint.py` 能自动跑语法检查，为什么不顺手把整个 `pytest` 测试套也绑在 `patch_file` 里？**
答：因为 **速度差了 100 倍！** 语法/Lint 检查（如 `py_compile` / `ruff`）只需要 30~100 毫秒，每次改完顺手跑几乎零感知；而完整测试套可能要跑 30 秒甚至几分钟——而且模型有时要连改 3 个文件才能让测试变绿，改第 1 个文件就强行跑测试只会不断刷屏误报。**把「秒级语法体检」绑进编辑工具，把「重型单元测试」留给模型在所有修改完成后显式调 `run_terminal`！**
