# 第 4 章：apply-patch V4A 补丁文法与原子应用引擎

> **一句话心智模型**：顺应大模型的强项与弱点重新设计编辑 DSL——扔掉它最不擅长的精确行号，改用“语义上下文锚点 + 4 级渐进模糊匹配 + 内存预演事务落盘”。

![apply-patch V4A 补丁文法与原子应用引擎](../assets/diagrams/05-apply-patch-v4a-engine.png)

## 一、为什么传统 `unified diff` 会把大模型逼疯？

在 `git diff` 的世界里，一个标准的补丁长这样：

```diff
--- a/src/parser.py
+++ b/src/parser.py
@@ -142,7 +142,9 @@ def parse_line(lines, i):
     if i < 0:
         return None
-    return lines[i]
+    if i >= len(lines):
+        return None
+    return lines[i]
```

人类开发者和 `git apply` 很喜欢这个格式，因为有机器提前算好了 `-142,7 +142,9`。**但让大模型从头凭空输出这个数字，简直是在为难它**：Tokenizer 会把代码切碎成奇怪的块，只要前面插了两行注释、或者模型少算了一个空行，整个 patch 立刻报 `corrupt patch at line 142` 失败重来，白白烧掉好几轮 Token！

另一个极端是让模型每次都**整文件重写（overwrite）**。文件只有 50 行还凑合，一旦遇到 800 行的业务模块，不仅输出慢如蜗牛、Token 费爆表，模型还经常在中间偷懒写一句 `# ... 其余代码保持不变 ...`，瞬间把你的源代码删掉一半。

Codex 的杀手锏是独立 crate [`codex-rs/apply-patch`](https://github.com/openai/codex/tree/968b740/codex-rs/apply-patch) 定义的 **V4A 补丁格式**。

## 二、官方 Lark 文法：简单到模型 100% 记得住

打开 [`codex-rs/apply-patch/src/parser.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/apply-patch/src/parser.rs) 顶部注释，你会看到官方写死的形式文法：

```text
start: begin_patch environment_id? hunk+ end_patch
begin_patch: "*** Begin Patch" LF
environment_id: "*** Environment ID: " filename LF
end_patch: "*** End Patch" LF?

hunk: add_hunk | delete_hunk | update_hunk
add_hunk: "*** Add File: " filename LF add_line+
delete_hunk: "*** Delete File: " filename LF
update_hunk: "*** Update File: " filename LF change_move? change?
filename: /(.+)/
add_line: "+" /(.+)/ LF -> line

change_move: "*** Move to: " filename LF
change: (change_context | change_line)+ eof_line?
change_context: ("@@" | "@@ " /(.+)/) LF
change_line: ("+" | "-" | " ") /(.+)/ LF
eof_line: "*** End of File" LF
```

解析之后，整个补丁变成一个极其干净的强类型 Rust 枚举 `Hunk`：

```rust
pub enum Hunk {
    AddFile { path: PathBuf, contents: String },
    DeleteFile { path: PathBuf },
    UpdateFile {
        path: PathBuf,
        move_path: Option<PathBuf>,
        chunks: Vec<UpdateFileChunk>,
    },
}
```

一次补丁调用就能同时**新建多个文件、修改多个文件、顺手重命名/移动文件、再删除废弃文件**，而且**一个行号都不用写**！模型只需要写 `@@ def parse_line(lines, i):` 这样的语义锚点，加上要删减/新增的上下文行即可。

## 三、核心黑科技：`seek_sequence` 4 级渐进模糊匹配

哪怕不写行号，模型偶尔还是会输出细微的格式差异——比如多一个行尾空格、缩进差了两格，或者把源码里的中文弯引号 `“”` 误敲成 ASCII 直引号 `""`。

[`codex-rs/apply-patch/src/seek_sequence.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/apply-patch/src/seek_sequence.rs) 用 **4 级降级匹配** 优雅化解了这个难题：

1. **第 1 级（Exact）**：逐字符完全精确匹配，命中率最高、零副作用。
2. **第 2 级（`trim_end`）**：忽略每行末尾多余空白字符。
3. **第 3 级（`trim`）**：忽略首尾缩进差异，容忍模型偶发的空格/制表符小偏差。
4. **第 4 级（Unicode 归一化）**：将各类排版破折号、弯引号、不换行空格统一映射到标准 ASCII 再比对。

这段源码里还留了一个非常真实的**防崩溃历史教训**：

```rust
// When the pattern is longer than the available input there is no possible
// match. Early-return to avoid the out-of-bounds slice that would occur in
// the search loops below (previously caused a panic when
// `pattern.len() > lines.len()`).
if pattern.len() > lines.len() {
    return None;
}
```

当 `eof=true` 时，它还会优先从文件末尾 `lines.len() - pattern.len()` 处开始锚定搜索，避免文件里恰好有两段相同代码时改错位置。

## 四、原子应用、路径逃逸防御与自调用入口

好的补丁引擎绝不允许“改完 3 个文件，第 4 个 hunk 失败，把仓库留在半死不活的中间态”。因此标准的执行流程必须是两阶段：

- **阶段 1（内存预演 + 边界校验）**：先把所有 `Hunk` 涉及的路径规范化为 `PathUri`，拒绝绝对路径、`../` 越界逃逸以及受保护子路径（如 `.git/`、`.codex/`）；然后**纯在内存里**算出每个文件的最终文本和 Unified Diff。任何一个 hunk 找不到匹配上下文，直接报错返回，磁盘连一个字节都没动。
- **阶段 2（事务提交 + 失败回滚）**：记录所有被改写文件的原始快照，遇到磁盘满或权限 `OSError` 时逆序还原所有文件并清理新建空目录。

此外，Codex 还把独立补丁执行器塞进了主二进制里，定义常量：

```rust
pub const CODEX_CORE_APPLY_PATCH_ARG1: &str = "--codex-run-as-apply-patch";
```

同时**始终保留原有换行符（CRLF / LF）**，防止在 Windows 和 Linux 混合仓库里因为一次小修改引发几百行的假 Diff 污染 Git 历史。

## 五、常见误区与 FAQ

**Q1：第 4 级 Unicode 归一化会不会不小心改错真正需要区分弯引号的文案？**
不会！归一化只用于**定位行号索引**，最终写入新内容时依然严格使用补丁里 `new_lines` 的原始字符，且只在前面 3 级全部失败时才启用。

**Q2：既然有宽容解析，为什么还要保留 `ParseError::InvalidHunkError { message, line_number }` 报错细节？**
因为这个报错字符串会直接反馈给大模型！错误信息越精确（明确指出“第几行、少了什么前缀、哪个上下文没找到”），模型下一轮一次性自我修复成功的概率就越高。

**Q3：如果模型一次性提交的补丁里同时出现“先创建 A 再修改 A”怎么处理？**
内存预演表 `staged_writes` 优先读当前内存暂存版本，再回退读取磁盘原始快照，天然支持同一批次内对同一文件的链式变更。

## 六、直接抄作业清单

- [ ] 把你的 Agent 文件编辑工具升级为 V4A 格式（`*** Begin Patch` / `Add` / `Update` / `Move to` / `Delete` / `*** End Patch`）。
- [ ] 实现 4 级 `seek_sequence`，并第一时间加上 `if len(pattern) > len(lines): return None` 的越界护栏。
- [ ] 强制“先在内存预演全部 Hunk → 校验工作区与受保护路径 → 再统一提交并保留回滚快照”。
- [ ] 在返回结果里同时附带标准 `unified_diff`，方便前端高亮展示与人工审计。

## 七、实战对比：用同一段代码改 Bug，看懂 V4A 为什么比另外三种方案更稳

为了让你彻底服气，我们把目前业界常见的 4 种代码编辑方案摆在一起做个“实战体检”：

| 编辑方案 | 典型格式 | 最致命翻车点 | Codex 选型结论 |
| --- | --- | --- | --- |
| **整文件覆写** | `write_file(path, full_code)` | 文件一大 Token 爆表，模型容易偷懒写 `# ... rest unchanged` 删代码 | 仅适合创建新小文件 |
| **字符串替换** | `replace(old_str, new_str)` | 同一段代码出现两次会改错；一次改 5 个文件要串行调 5 次，无法原子回滚 | 适合极简小工具，不适合多文件事务重构 |
| **传统 unified diff** | `@@ -142,7 +142,9 @@` | 大模型极易算错行号，差一行整份补丁直接报废 | 仅用来**给人类展示**结果，不让模型手算输入 |
| **V4A 语义补丁** | `*** Update File:` + `@@ 函数名` | 解析器实现略复杂，需要 4 级匹配与内存预演 | **最佳生产平衡点**（Codex 核心选择） |

特别提醒一个容易被忽略的细节：**为什么 `apply-patch` 要自带 `StreamingPatchParser`？**
想象模型正在一口气重构 4 个文件，耗时 12 秒。如果一定要等 `*** End Patch` 最后一个字符传完才开始解析，终端界面在这 12 秒里只能干转圈；而有了流式补丁解析器，模型刚吐出 `*** Update File: src/router.rs`，前端就能立刻在屏幕底部亮出“正在编辑 `src/router.rs` (+12 / -4)”，交互体感瞬间从“卡顿黑盒”升级成“透明直播”。

## 八、手写 V4A 解析器必防的 5 个边角 Bug

如果你打算在自己的项目里复刻 `apply-patch`，下面这 5 个边角坑提前记好，能帮你省下一下午 debug 时间：

1. **空文件创建与纯删除**：有时模型会创建一个空的 `__init__.py`（`Add File` 下面直接跟下一个指令没有任何 `+` 行）。解析器必须允许 `added_lines == []`，不要当成语法错误拒掉。
2. **CRLF 与 LF 混合仓库**：Windows 开发者提交的文件可能是 `\r\n` 换行。如果不做归一化再比对，第 1 级精确匹配会全军覆没；而写入时如果忘了保留原行尾，又会导致整份文件 500 行在 `git diff` 里全变红。
3. **重命名目标撞车或越界**：`*** Update File: a.py` 紧跟着 `*** Move to: ../../etc/evil.py`。一定要对 **`source` 和 `move_to` 两个路径同时调用工作区边界校验**，绝不能只检查源路径！
4. **同名多处匹配歧义**：一个文件里如果出现三处完全相同的 `return None`，裸搜索很容易改到第一处而不是函数末尾。合理使用 `@@ def target_func:` 语义上下文行推进 `cursor`，并严格遵循“下一个 chunk 从上一个 chunk 结束位置之后开始搜”的单调递进原则，能把误伤率压到极低。
5. **符号链接逃逸（Symlink Escape）**：光用字符串判断 `".." in rel_path` 是防不住黑客攻击的！只要工作区里存在一个指向 `/etc` 的软链接 `link_to_etc`，字符串检查就会乖乖放行 `link_to_etc/passwd`。必须使用规范化真实路径（`Path.resolve()` 再 `relative_to(root)`）才能彻底堵死。

## 九、为什么 Codex 愿意为“改文件”专门维护一个独立 Crate？

在很多轻量化代理项目里，“编辑文件”不过是 `tools.py` 里一个 25 行的辅助函数；而在 `codex-rs` 里，`apply-patch` 却是一个配备了形式文法、流式解析器、独立自调用入口、Unicode 标点归一化以及大量单元测试的独立 Crate。原因很简单：**在 Coding Agent 的全部工作里，改文件是出现频率最高、最容易引发灾难、也最直接决定用户信任感的动作**。只要连续两次把用户的代码改乱或者漏掉半截函数，开发者就会立刻关掉终端改回手动复制粘贴；反过来，只要补丁引擎稳得像老外科医生的手术刀——次次精准定位、失败分毫不伤、改完立刻给出清爽 Diff——用户就会放心地把越来越大的重构任务交给它去完成。
