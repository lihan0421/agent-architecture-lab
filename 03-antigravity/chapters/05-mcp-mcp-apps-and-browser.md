# 第 5 章：MCP Apps 与内置浏览器验证闭环 —— 让工具长出界面，让代理自己点网页

> **一句话心智模型**：**MCP 解决了“模型怎么调外部工具”，MCP Apps 解决了“人怎么看得懂、点得动工具返回的实时状态”，而内置浏览器验证代理则让 AI 从“盲写代码的程序员”升级为“能自己打开网页验收的 QA 工程师”——同时把登录态和支付权死死锁在人类手里。**

---

## 一、生活类比：为什么光靠文字返回 JSON，协作效率会卡住？

想象一下你在机场查航班改签：
- **纯文本 MCP 模式**：柜台工作人员不给你看屏幕，只是用嘴念一大段 JSON：“航班号 CA1234，起飞时间 14:20，剩余座位 3 个，经济舱改签费 420 元，是否确认？” 你得在脑子里拼出对比表格，再打字回复“改第二班”。
- **MCP Apps 模式**：他直接把平板转过来，一张清清楚楚的**交互式卡片**浮现在聊天流里，每班航班带按钮、带进度条、带风险标签。你扫一眼点一下 **Promote** 或 **Rollback**，状态实时刷新，还能把某个服务节点直接 **Attach to prompt** 发回给代理深挖。

这就是 Antigravity 率先落地的 **MCP Apps** 规范（`io.modelcontextprotocol/ui` + Antigravity 扩展 `com.google.antigravity/ui`）。

![MCP 与 MCP Apps 架构](../assets/diagrams/08-mcp-and-mcp-apps.png)

---

## 二、MCP Apps 深度拆解：双通道返回与四大交互表层

对照官方 [MCP Apps](https://antigravity.google/docs/mcp-apps) 文档（App `v2.34.0+` 支持渲染交互 UI），整个协议设计非常克制而优雅：

### 1. 一次编写，跨端平滑退化
MCP 工具在返回时走**双通道**：
- 保留清晰的纯文本 `content`（以及 `structuredContent`）
- 通过 `_meta.ui.resourceUri` 附带一个单文件 `ui://` HTML 资源（MIME 类型 `text/html;profile=mcp-app`）

在支持 `capabilities.extensions["io.modelcontextprotocol/ui"]` 的 **Antigravity App** 中，宿主会在**默认全拒（Default-Deny）的隔离 iframe** 里挂载交互界面；而在 **Antigravity CLI** 或 **IDE** 等非 UI 客户端里，同一插件自动退化为普通纯文本 MCP 工具，完全不用维护两套服务端！

### 2. 四大渲染入口（Entrypoints）

除了标准对话内嵌卡片，Antigravity 还通过 `_meta["com.google.antigravity/ui"].entrypoints` 增加了三个桌面级入口：

```json
{
  "_meta": {
    "ui": { "resourceUri": "ui://acme-cloud/deployments.html" },
    "com.google.antigravity/ui": {
      "entrypoints": [
        { "type": "aux_pane", "title": "Acme Deployments" },
        { "type": "global", "title": "Acme Deployments" }
      ]
    }
  }
}
```

1. **Inline in chat**（仅 `_meta.ui.resourceUri`）：直接替换对话流里的工具卡片，高度自动伸缩至 **`800 px`**（100ms 无尺寸汇报则兜底 `150 px`）。
2. **Side panel（`aux_pane`）**：在对话右侧独立标签页打开，适合发布看板、检查清单。重复调用原地刷新同一标签页（每 `(server, tool)` 一个 Tab）。
3. **Full page（`global`）**：从左侧 `Plugins` 菜单全宽打开，脱离具体某一条对话，作为独立小应用使用（此时不注入对话专属的 `message` 与 `updateModelContext` 能力）。
4. **File viewer（`file`）**：声明 `extensions: [".acmetopo", ".jsonc"]` 后，接管特定后缀文件的自定义查看/编辑器！出于安全考虑，**带 `file` 入口的工具对模型永远隐藏**，且宿主会下发不透明的 `antigravity-file://<uuid>/bracket.stl` 句柄，**绝不把真实本地绝对路径暴露给 iframe**。

### 3. 工程边界与硬限制

| 宿主限制 | 数值 | 设计考量 |
| --- | --- | --- |
| `ui://` HTML 与文件读写 | **10 MiB** | 防止恶意或肥大页面拖垮客户端内存 |
| 持久化 `CallToolResult` | **1 MiB** | 大数据集应通过 app-only 工具按需分页拉取 |
| 并发 `tools/call` | **4 路 / 视图** | 仅限该视图所属 MCP Server，关视图即中止 |
| 后台隐藏帧缓存 | **5 帧（LRU）** | 平衡切换流畅度与内存占用 |
| iframe 隔离与存储 | **Default-Deny** | 无持久化浏览器存储，仅在 `_meta.ui.csp` 放行裸域名 |

> **选型口诀**：背后连着真实长期 MCP 数据源与操作 → 用 **MCP Apps**；只想给当前对话临时画一个一次性的原型、图表或计算器 → 用 **`/generative_ui`**。

---

## 三、内置浏览器验证闭环：让 AI 自己点开页面验收

如果说 MCP Apps 让工具结果“看得见”，那么 **Browser Use**（[Browser use](https://antigravity.google/docs/browser)）解决的就是前端与全栈开发最头疼的最后一公里：**单测全绿，结果页面按钮点了没反应、390px 手机视口导航栏溢出、Console 疯狂飘红！**

![内置浏览器验证代理与安全边界](../assets/diagrams/09-browser-verification-agent.png)

### 1. 两种后端，按场景自动切换
- **App 内置浏览器代理（`v2.30.0+` 个人 Google 账号）**：零安装、零 Chrome 配置！用大白话直接说“*打开 `http://localhost:5174/checkout` 测试年度账单加 `LAUNCH15`，修完再验证总价正确且无控制台报错*”，主代理会自动唤起 `browser` 子代理。
- **Chrome DevTools MCP（`/browser`）**：适用于 **Antigravity CLI**、企业账号及本地 **Antigravity IDE / VS Code**（[IDE browser overview](https://antigravity.google/docs/ide/browser)）。开启 Chrome 144+ 的 `chrome://inspect/#remote-debugging` 后，60 秒内点 Allow 即可驱动本地 Chrome，支持 Lighthouse 审计与 WebM 录屏。

### 2. 并行独立 Tab、零抢焦点与省配额设计
- **独立上下文窗口**：页面 DOM 快照与截图动辄占上万 Token，全部关在 `browser` 子代理自己的上下文里，不污染主对话记忆。
- **默认运行在 Gemini Flash 级模型**：点按钮、填表单这种高频步骤交给快模型，省下高阶规划配额。若 Flash 配额耗尽，代理会**停下来问你**，绝不偷偷切贵模型烧钱。
- **并行多 Tab + 不抢焦点**：主代理可以同时开三个子代理分别核对定价页、文档页和更新日志；每个子代理严格锁死在自己创建的 Tab 里，**无权导航、偷窥或关闭你打开的页面或其他子代理的 Tab**，也不会抢走你的键盘焦点。

### 3. 登录态暂停接管（Pause-and-Resume Handoff）
真实业务系统几乎都有登录墙。一旦子代理碰到 Google Sign-In、OAuth/SSO（Microsoft/Apple/Okta/Auth0）、MFA、Passkey 或 CAPTCHA，它会**主动暂停**，把登录页留在当前标签页里（内置浏览器拥有与 Chrome 隔离的持久化 Cookie Profile）：
1. 你在桌面右侧浏览器（或手机端点击 **Take control**）亲自完成登录与人机验证。
2. 在聊天框回复 `Signed in, continue`（或手机端 **Hand back**）。
3. 子代理从已经鉴权的页面无缝续跑！

### 4. 不可逾越的安全红线（即便开 Turbo 也硬生效）
官方文档明确列出几条永远锁死的底线：
- **身份与支付硬阻断**：`accounts.google.com`、Stripe、PayPal、Adyen、Braintree、Google Pay 等页面禁止自动操控，并在截图/快照中自动遮罩。
- **逐跳检查与端口隔离**：跨域重定向每一跳都检查 `execute_url` 权限；`localhost:3000` 和 `localhost:8080` 按端口严格隔离；Gmail、Docs、Drive、Calendar、Cloud Console 等敏感子域必须显式授权。
- **上传与下载双闸**：上传仅限任务暂存文件（最多 20 个、单件 50 MiB），**Turbo 模式也每次必问**；下载严禁 `.exe / .dmg / .sh / .html / .svg / .xml / .wasm` 等可执行体或活跃标记文件；`data:` 与 `blob:` 下载每次必问。
- **日志脱敏与防劫持**：自动清洗 Cookie、`Authorization` Header 与 OAuth/JWT Token；禁止全屏/指针锁定，禁止外站重定向至 `localhost`/LAN/云元数据地址。

### 端到端闭环实例：抓出并修好一个隐蔽的前端计算 Bug

假设你在本地 `http://localhost:5174/checkout` 跑着一个结账页，用户反馈“切到年付再填优惠码 `LAUNCH15`，总价看起来怪怪的”。只靠跑后端单测可能全绿，因为 Bug 藏在前端状态同步和折扣顺序里。看看 Antigravity 的浏览器验证闭环是怎么抓现行的：

1. **自动唤起与复现**：你用自然语言下令“测试年付 + `LAUNCH15`，修好 Bug 并确认浏览器总价正确”。主代理自动派生隔离的 `browser` 子代理（默认跑 Gemini Flash 省配额），在侧边栏后台标签页打开页面，模拟点击“年付”单选框、填入优惠码、点击“应用”。
2. **多维证据采集**：子代理同时比对页面渲染的 DOM 文本、浏览器 Console 报错和 Network 响应 JSON，立刻抓到核心矛盾——前端在切换周期时没有清空旧的按月折扣缓存，导致二次按年折算少减了金额，且控制台打出了一条警告。
3. **交回主代理精准修码**：子代理只把简炼的复现步骤、截图与报错交回主代理（不把几万字 DOM 树倒进主对话），主代理定位到前端计费钩子并提交修复 Diff。
4. **原地复验与入档**：浏览器子代理再次打开同一页面重走一遍点击路径，确认总价准确、**零 Console 报错、零失败网络请求**，最后把验证截图直接嵌入 `walkthrough.md` 供你一眼验收。

这一整条“写代码 → 点页面 → 抓报错 → 修代码 → 再点一遍 → 存截图”的自动闭环，才是 AI 编程从“代码生成器”真正迈向“端到端软件交付”的临界点。

---

## 四、公开文档锚点

- MCP 协议接入指南：[Model Context Protocol (MCP)](https://antigravity.google/docs/mcp)
- MCP Apps 规范与桌面扩展：[MCP Apps](https://antigravity.google/docs/mcp-apps)
- 开放规范源地址：[MCP Apps specification (`ext-apps`)](https://github.com/modelcontextprotocol/ext-apps/blob/main/specification/2026-01-26/apps.mdx)
- 桌面/CLI/手机端浏览器代理：[Browser use](https://antigravity.google/docs/browser)
- IDE Chrome DevTools 浏览器模式：[IDE browser overview](https://antigravity.google/docs/ide/browser)

---

## 五、常见问答（FAQ）

**Q1：开发 MCP Apps 插件时，每次改 HTML 都要重启客户端吗？**
不需要！`aux_pane`、`global` 和 `file` 视图每次打开都会重新拉取 `ui://` 资源（Inline 卡片缓存约 30 秒）。只有改了本地 `stdio` 服务端代码才需要在插件菜单点 Restart。

**Q2：为什么我打开 `http://localhost:8080` 被再问了一次权限，明明刚才放行了 `localhost:3000`？**
这是刻意的安全隔离。本地开发机常常在不同端口跑着完全不同的管理后台、数据库工具或预览站，按 `:port` 隔离能避免“给演示页面授权，结果代理跳转控制了另一个本地敏感服务”。

**Q3：内置浏览器代理能随便执行页面里的自定义 JS（`evaluate_script`）吗？**
不能。内置浏览器代理采用**结构化动作**，不暴露任意页面 JS 执行能力、也不带本地工作区或 Shell 工具。只有在连接外部 Chrome DevTools MCP 时，才会出现 `Browser Javascript Execution Policy` 设置项。

---

## 六、直接抄作业检查单

- [ ] 给任何带 UI 的 Agent 工具协议都设计**“纯文本 + 结构化对象 + 可选 UI URI”双通道**，确保终端与无头环境永不失效。
- [ ] 把浏览器验证代理关进**独立上下文窗口 + 独立标签页 + 更快/更便宜的模型档位**，防止截图和 DOM 拖垮主对话。
- [ ] 遇到 SSO / MFA / CAPTCHA / 支付页面一律**主动暂停交人接管**，绝不试图绕过认证或代人点付款。
- [ ] 对上传、活跃标记文件下载、外站跳内网以及日志中的 Token 凭据做**硬编码级防护**，不能交给“预设模式”开关控制。
