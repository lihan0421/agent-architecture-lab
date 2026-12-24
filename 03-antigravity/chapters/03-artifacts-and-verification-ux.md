# 第 3 章：Artifacts 透明协作层 —— 用“交付物与验收单”取代肉眼盯日志

> **一句话心智模型**：**当 Agent 能一口气工作 10 分钟甚至 1 小时时，人类最稀缺的不再是打字速度，而是“审阅带宽”——Artifacts 的本质，就是把零散的工具调用压缩成少数几个结构化里程碑交付物：施工前看 `implementation_plan.md`（阻断门），竣工后看 `walkthrough.md`（验收单）。**

---

## 一、日常类比：你想要“全程直播”，还是“设计图 + 竣工报告”？

假设你请一位装修队队长帮你改造厨房。如果队长每隔 30 秒就给你发一条微信：
- “我打开了橱柜门”
- “我拧下了一颗螺丝”
- “我发现扳手不太合手，换了一把”
- “我又量了一次水龙头尺寸”

你不到十分钟就会被轰炸到崩溃，干脆闭眼回一句“行行行你看着办吧”。**一旦人类放弃审阅，自主代理也就失去了最重要的安全网。**

真正专业的协作只有两个高杠杆节点：
1. **动工前**：队长递给你一张**施工蓝图**（打算拆哪面墙、买哪批管材、预算多少）。你在图上圈出“水槽再往左移 10 厘米”，签字说“开工”。
2. **完工后**：队长递给你一份**竣工验收报告**（改了什么、试水压有没有漏、附带前后对比照片）。你对着验收单打钩，如果哪一项证据不够，就在报告那一行写一句“再拍一下地漏排水测试”。

Google Antigravity 的 **Artifacts 体系**，就是把这套人类协作了几百年的工程默契，原生做进了 App、Mobile 和 CLI 三端 UI 里。

![Artifacts 透明协作层](../assets/diagrams/04-artifacts-verification-ux.png)

---

## 二、五大核心 Artifact 类型全解析

对照公开文档 [Artifacts](https://antigravity.google/docs/artifacts)、[Implementation plan](https://antigravity.google/docs/implementation-plan) 与 [Walkthrough](https://antigravity.google/docs/walkthrough)，这套透明层包含五类核心交付物：

### 1. Task Checklist（实时任务清单）
把大目标拆成可追踪的状态项。每个步骤只有四种一目了然的状态：
- `[ ]` **Pending**：尚未开始
- `[/]` **In Progress**：正在执行
- `[x]` **Done**：已完成且经过验证
- `[!]` **Blocked**：被权限、Hook 或测试失败阻断，等待重规划或人工介入

### 2. Implementation Plan（实施计划 —— 阻断式审批门）
当你输入 `/plan` 或遇到高风险跨文件改动时，代理会先在**无副作用只读模式**下勘察仓库，如果需求模糊还会先向你发起结构化追问（想做更深的苏格拉底式需求拷问，还可以先跑 `/grill-me`）。随后落盘一份 `implementation_plan.md`，列出：
- 目标描述（Goal Description）
- 拟改动的文件与技术方案
- 内联代码 Diff 预览（Proposed Diff）
- 验证计划（Verification Plan）

**关键契约：不管你把 Artifact 审阅策略调成什么样，`implementation_plan.md` 都是一个显式的“施工前确认门禁”**——卡片上带着蓝色的 **Proceed** 按钮，你点头之前不会偷偷改本地源码。

### 3. Review Changes（统一代码 Diff）
聚合本次任务修改的全部文件（例如 `3 files changed +38 -0`），提供语法高亮的统一 Diff 视图：
- 桌面端和 IDE 内支持**逐行 Accept / Reject**，以及在某一行挂接评审评论。
- 手机端也原生支持滑动浏览统一 Diff，并能 **Quote** 某段内容直接回传到下一条提示里。

### 4. Walkthrough（竣工验收单 —— 非阻断式报告）
**它和 Implementation Plan 最重要的区别在于：Walkthrough 不阻断执行流！** 卡片上没有 `Proceed` 按钮，CLI `/artifact` 选择器也不要求你点批准或拒绝。它通常包含四块清晰内容：
- **Summary**：哪怕是不写代码的产品经理或设计师也能看懂的成果摘要
- **Changes Made**：按文件或功能模块分组的变更清单（附可点击的文件与行号链接）
- **What Was Tested**：实际验证过的用例、边界条件与浏览器流程
- **Validation Results**：原汁原味的测试命令与通过/失败输出（如 `tests 5 | pass 5 | fail 0`），避免模型“脑补测试通过”。

### 5. Media & Interactive HTML（富媒体与交互件）
- **截图与浏览器录屏**：内嵌进 `walkthrough.md`，桌面端支持流式回放最高 **200 MB** 的音视频与录屏文件。
- **PDF 与 Mermaid**：桌面端可直接把渲染后的 Markdown 交付物 **Export as PDF**；CLI 在支持 Kitty 图形协议的终端（如 Kitty、Ghostty）里能把 Mermaid 直接画成图。
- **交互式 HTML（`/generative_ui`）**：针对当前任务临时生成的小工具、计算器或可交互看板，支持页内搜索（`Cmd/Ctrl+F`）和划词 **Comment / Add to Chat**。

---

## 三、人机异步协作的秘密武器：行内批注（Inline Comments）

为什么很多 AI 工具的“确认计划”不好用？因为只给了“同意”和“拒绝”两个死按钮——你想微调一个小细节，得自己在聊天框重新写一大段“把计划里第三节第 2 条那个 404 返回体改成和 DELETE 一样”。

Antigravity 把文档评审搬进了 Artifact 面板：
1. 在 `implementation_plan.md` 或 `walkthrough.md` 里**高亮选中任意句子或段落**。
2. 点击 **Comment**（或按 `c`）写下具体意见，比如：“*404 返回体复用 DELETE 的结构，别让客户端处理两套 schema*”。
3. 多条评论不会立刻打断正在思考的界面，而是打包成一个 **`2 Comments` 标签（Chip）** 悬停在输入框上方，鼠标放上去就能预览每一条对应哪一行。
4. 你可以继续点 **Proceed**（带着这 2 条批注直接按修订意见开工），也可以先发消息让它改完计划再审第二版。

对 **Walkthrough** 追要证据也是同理：如果觉得“没测过期 API Key 返回 401”，直接在 `Validation Results` 那块划词批注：“*补一个过期 Key 返回 401 的测试，把更新后的 `npm test` 输出贴进来*”。Agent 会补测并**原地更新同一份 `walkthrough.md`**，不会生出一堆 `walkthrough_v2.md` 垃圾文件。

---

## 四、进阶技巧：用一条 Workspace Rule 固化你的团队验收标准

如果你的团队每次 PR 都要求固定的验收证据，根本不需要每回手动打字提醒！直接参照官方文档，在 `.agents/rules/walkthrough-evidence.md` 放一条 `model_decision` 规则：

```markdown
---
trigger: model_decision
description: "Apply whenever creating or updating a walkthrough artifact after completing a task."
---

# Walkthrough verification evidence

Whenever you create or update a walkthrough, include:

- The exact test, lint, and build commands you ran along with their pass/fail summary.
- At least one edge-case check covering invalid input or an empty state.
- Desktop and 390px mobile screenshots embedded directly in the walkthrough for any UI change.
- A plain-language summary at the top for reviewers who aren't reading the code diff.
```

看这里的设计美感：**Artifact（协作载体）+ Rule（`model_decision` 按需触发的质量规范）** 双剑合璧——平时不占多余的规则预算，一旦代理准备写竣工报告，这条验收标准就会自动生效。

---

## 五、三端体验速览

| 产品表层 | 如何打开与交互 Artifacts |
| --- | --- |
| **Antigravity App** | 右侧 Overview 面板集中管理 Plans / Diff / PDF / 200 MB 流式视频 / 交互 HTML，支持 `Export as PDF` 与 `Refresh` |
| **Antigravity Mobile** | 原生渲染 Markdown、LaTeX、Jetpack PDF/PDFKit、可缩放图片与 Diff；折叠屏/iPad 双栏对照，支持行内评论与 `Quote` |
| **Antigravity CLI** | `/artifacts`（或 `Ctrl+R`）进入键盘面板，`t` 打开标题大纲，自动折叠 carousel，支持 Kitty/Ghostty 渲染 Mermaid |

### 为什么“可编辑批注的计划”能把返工率压低一个数量级？

很多工程师一开始会低估 Artifacts 的威力，觉得“不就是把回复存成 Markdown 文件吗”。其实它背后藏着三个极精妙的心理学与工程学设计：

- **第一，消灭“模糊同意”**：聊天记录里模型说“接下来我会重构这三个模块并更新测试”，你很难立刻发现它漏掉了向后兼容分支。而 `implementation_plan.md` 强制它把**目标、拟改文件清单、核心 Diff 预览与验证计划**并排摊开，任何一个遗漏在结构化列表面前都会立刻刺眼。
- **第二，降低“纠偏成本”**：如果用户只有“打回重来”一个选项，很多人为了省事干脆忍了瑕疵先让它跑完再自己手动修。行内划词评论（Inline Comments）让纠偏变得像在 Google Docs 里批注同事文档一样顺手：你只需精准圈出那一句话写下“这里复用旧的 404 错误结构”，其他已经想对的 90% 方案丝毫不受干扰。
- **第三，构建“审计与信任的证据链”**：对于不直接读 Diff 的协作角色（比如产品经理、设计师、财务或安全合规同事），`walkthrough.md` 是一份天然友好的交付件。它把“口头宣称修好了”强行升级为“截图 + 录屏 + 真实命令与原始 `pass/fail` 输出”，而且以后复盘“当时为什么要这么改、到底测过哪几种边界”时，翻开这份交付物就一目了然。

记住一句话：**聊天流适合探索灵感，Artifacts 才适合承载严肃的工程承诺与验收证据。** 凡是需要超过五次工具调用的任务，一旦脱离结构化交付物，人机之间的信任就会迅速崩塌。

---

## 六、公开文档锚点

- Artifacts 总览与三端查看器：[Artifacts](https://antigravity.google/docs/artifacts)
- 实施计划与行内批注：[Implementation plan](https://antigravity.google/docs/implementation-plan)
- 竣工验收报告与证据规范：[Walkthrough](https://antigravity.google/docs/walkthrough)
- 结构化规划命令：[Plan (`/plan`)](https://antigravity.google/docs/plan)

---

## 七、常见问答（FAQ）

**Q1：如果我只想快速改一行 typo，也会弹出 Implementation Plan 卡住我吗？**
不会。标准小任务直接执行；`Implementation Plan` 主要在 **Planning mode** 或显式敲 `/plan` 时触发。你也可以根据团队习惯调整项目级的 Artifact Review Policy。

**Q2：Walkthrough 会不会越来越臃肿？追测时会新建第二个文件吗？**
不会。官方文档约定：在同一会话的后续追改与补测中，代理会**原地更新既有 `walkthrough.md`**，保持唯一可信的验收入口。

**Q3：非工程师（产品/设计/测试）怎么看 Walkthrough？**
按“三步阅读法”：先看顶部 Summary 确认方向没偏 → 再看内嵌截图/录屏核对视觉与文案 → 最后扫一眼 Validation Results 的 `pass/fail` 数字。有疑问直接用大白话划词评论即可。

---

## 八、直接抄作业检查单

- [ ] 把代理输出区分成两类状态：**阻断式审批物（Plan）** 与 **非阻断式验收物（Walkthrough）**，别把所有报告都变成弹窗。
- [ ] 为长任务设计可原地更新的唯一 `walkthrough.md`，并强制保留**真实命令与原始 pass/fail 输出**。
- [ ] 支持将多条**划词批注打包为 Chip** 随下一次放行一并送回，大幅降低人机对齐成本。
- [ ] 把团队的验收底线写成一条 `trigger: model_decision` 的规则，只在生成交付物时按需加载。
