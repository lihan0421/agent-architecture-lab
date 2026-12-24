#!/usr/bin/env python3
"""Diagrams 12 - 23: Sandbox, Code Exec RPC, MCP/Vision, Persistence, Learning Loop,
Subagents, Gateway Guards, Streaming Contract, Cron/Isolation, Evals, Comparison & Mini-Hermes."""

from __future__ import annotations

from diagram_kit import wrap_sheet


def _arrow_r(label: str = "") -> str:
    return (
        f'<div class="arr-r">'
        f'{f"<span>{label}</span>" if label else ""}'
        f'<svg width="28" height="16" viewBox="0 0 28 16"><path d="M2 8h22m-6-5 6 5-6 5" fill="none" stroke="#475569" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        f'</div>'
    )


def _arrow_d(label: str = "", color: str = "#475569") -> str:
    return (
        f'<div class="arr-d" style="color:{color}">'
        f'<svg width="16" height="20" viewBox="0 0 16 20"><path d="M8 1v16m-5-5 5 5 5-5" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        f'{f"<span>{label}</span>" if label else ""}'
        f'</div>'
    )


def diag_12_terminal_sandbox() -> str:
    body = """
    <div class="zone t-amber">
      <div class="zone-title"><div class="zleft"><span class="pill p-amber">DISPATCH TABLE</span> terminal_backends/backends.py::_ENV_BUILDERS（表驱动后端选择，无 elif 阶梯）</div><span class="chip c-amber">53 个模块化文件</span></div>
      <div class="grid g4" style="gap:10px;">
        <div class="card b-slate"><div class="card-h">local</div><div class="card-b">直接宿主进程执行；受 <code>terminal.cwd</code> 与安全审批门控约束。</div></div>
        <div class="card b-blue"><div class="card-h">docker</div><div class="card-b">本地容器强隔离；自动探测 Docker 二进制与版本，适合不可信代码。</div></div>
        <div class="card b-teal"><div class="card-h">ssh</div><div class="card-b">远端开发机/VPS（$5 服务器即可）；通过 <code>ssh_host</code> 显式绑定。</div></div>
        <div class="card b-purple"><div class="card-h">modal / daytona</div><div class="card-b">Serverless 持久沙箱；空闲自动休眠、按需唤醒，跨会话几乎零成本。</div></div>
        <div class="card b-blue"><div class="card-h">vercel_sandbox</div><div class="card-b">云端轻量沙箱，按需探测 SDK <code>vercel</code> 可用性。</div></div>
        <div class="card b-red"><div class="card-h">device（强绑定）</div><div class="card-b"><code>_BOUND_ENV_TYPES</code> 强制<strong>永不回退本地</strong>，防用户本机命令误跑在服务器！</div></div>
        <div class="card b-green" style="grid-column: span 2;"><div class="card-h">扩展插件后端（如 Singularity / Apptainer）</div><div class="card-b">同样通过统一环境构建器与环境变量管道接入；所有 spawn 强制走 <code>build_subprocess_env()</code> / <code>served_profile_child_env()</code>，杜绝直接 <code>os.environ.copy()</code> 泄漏启动 Profile 密钥。</div></div>
      </div>
    </div>

    <div class="grid g2 mt14" style="gap:14px;">
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">父进程优先终止树（Parent-First Teardown）</div><span class="chip c-red">process_registry_termination.py</span></div>
        <div class="col" style="gap:7px;font-size:11.5px;">
          <div class="card b-red"><strong>错误做法 ❌：</strong>先 SIGTERM 子进程/zygote → Chromium/Electron 监管进程把正常退出误判为 <strong>SIGTRAP Core Dump 崩溃！</strong></div>
          <div class="card b-green">
            <strong>Hermes 正确四步终止协议 ✅：</strong>
            <ol style="padding-left:18px;margin-top:5px;line-height:1.6;">
              <li>先快照记录完整后代进程树（PID 快照）</li>
              <li><strong>只向记录的父进程发送 SIGTERM</strong></li>
              <li>等待 <code>terminal.daemon_term_grace_seconds</code>，让父进程优雅回收子进程</li>
              <li>仅对残留幸存者补发 SIGTERM → SIGKILL（最后才执行 <code>_stop_systemd_unit</code>）</li>
            </ol>
          </div>
        </div>
      </div>

      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft">统一环境构造与防泄漏门禁</div></div>
        <div class="card b-teal"><div class="card-b">
          <strong><code>environments/local.py::served_profile_child_env()</code></strong>
          <ul class="mt8" style="line-height:1.6;">
            <li>第 1 步：<code>strip_launch_profile_env()</code> 剥离启动 Profile 的 <code>.env</code> 与 <code>TERMINAL_*</code> 残留</li>
            <li>第 2 步：显式钉死目标 <code>HERMES_HOME</code></li>
            <li>第 3 步：仅叠加目标 Profile 自身的密钥集合</li>
            <li>第 4 步：通过 <code>env_passthrough.py</code> 白名单透传必要变量</li>
          </ul>
          <div class="mt8" style="background:#CCFBF1;padding:7px 9px;border-radius:6px;"><strong>为什么不能依赖 contextvars？</strong>因为 Python 的 <code>contextvars</code> 不跨进程边界，必须在 <code>Popen</code> 之前解析成显式 dict。</div>
        </div></div>
      </div>
    </div>
    """
    return wrap_sheet(
        "终端执行沙箱矩阵：7 种内置后端与父进程优先终止树",
        "既能让 Agent 在 $5 VPS、Docker 或 Serverless 沙箱里跑代码，又能优雅杀死复杂进程树零孤儿",
        "FIG 12 · TERMINAL SANDBOXES",
        body,
        "把「命令执行位置」抽象为表驱动后端，把「进程生命周期」抽象为父进程优先信号树，这是生产级 Code Agent 稳定性的分水岭。",
    )


def diag_13_code_exec_rpc() -> str:
    body = """
    <div class="grid g2" style="gap:16px;">
      <!-- Traditional ReAct -->
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft"><span class="pill p-red">传统方式</span> 多轮 ReAct 逐步工具调用</div><span class="chip c-red">高延迟 · Token 爆炸</span></div>
        <div class="col" style="gap:7px;">
          <div class="card"><strong>Turn 1：</strong>模型 → <code>search_files</code> → 200 行路径全塞进上下文</div>
          <div class="card"><strong>Turn 2：</strong>模型 → <code>read_file(a.py)</code> → 800 行代码塞进上下文</div>
          <div class="card"><strong>Turn 3：</strong>模型 → <code>read_file(b.py)</code> → 900 行代码塞进上下文</div>
          <div class="card"><strong>Turn 4：</strong>模型 → <code>terminal(pytest)</code> → 500 行日志塞进上下文</div>
          <div class="card"><strong>Turn 5：</strong>模型做统计分析 → 再次重复支付前面 2,400 行输入 Token！</div>
          <div class="card b-red" style="background:#FEE2E2;">
            <strong>代价汇总：</strong><br>
            • <strong>5 次</strong> LLM 往返 RTT 延迟<br>
            • <strong>~20,000+</strong> 中间过程累计 Token 账单<br>
            • 中间垃圾数据长期霸占上下文窗口，稀释推理注意力
          </div>
        </div>
      </div>

      <!-- Hermes execute_code RPC -->
      <div class="zone t-green">
        <div class="zone-title"><div class="zleft"><span class="pill p-green">Hermes 模式</span> execute_code Python Kernel RPC</div><span class="chip c-green">Zero-Context-Cost</span></div>
        <div class="card b-green">
          <div class="card-h">Turn 1：模型一次性编写短 Python 脚本</div>
          <div style="background:#0F172A;color:#E2E8F0;border-radius:8px;padding:10px 12px;font-family:SF Mono,Menlo,monospace;font-size:10.8px;line-height:1.55;">
            <span style="color:#93C5FD;"># 在持久 Python Kernel 内通过 RPC 编排多步工具</span><br>
            files = tools.search_files(pattern=<span style="color:#86EFAC;">"TODO"</span>)<br>
            hits = []<br>
            <span style="color:#C4B5FD;">for</span> f <span style="color:#C4B5FD;">in</span> files[:20]:<br>
            &nbsp;&nbsp;&nbsp;&nbsp;text = tools.read_file(f)<br>
            &nbsp;&nbsp;&nbsp;&nbsp;hits.append((f, text.count(<span style="color:#86EFAC;">"TODO"</span>)))<br>
            <span style="color:#FDE68A;">print</span>(sorted(hits, key=<span style="color:#C4B5FD;">lambda</span> x: -x[1])[:5])
          </div>
        </div>
        <div class="arr-d" style="color:#15803D;">本地 / 远端 Kernel 执行完毕（20 个文件内容从未离开 Kernel 内存！）</div>
        <div class="card b-teal">
          <div class="card-h">仅返回最终精炼结果给模型（~5 行 JSON）</div>
          <div class="card-b" style="font-family:SF Mono,Menlo,monospace;font-size:11px;">[("agent/foo.py", 7), ("tools/bar.py", 4), ...]</div>
        </div>
        <div class="card b-green mt8" style="background:#DCFCE7;">
          <strong>代价汇总：</strong><br>
          • <strong>1 次</strong> LLM 往返 RTT 延迟（快 3~5x）<br>
          • <strong>&lt; 200</strong> 最终返回 Token（节省 90%+ 中间上下文）<br>
          • 支持本地与远端 Kernel（<code>code_kernel.py</code> / <code>code_kernel_remote.py</code>）
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">子代理 Kernel 生命周期保护（防 LRU 槽位被僵尸子会话占满）</div></div>
      <div class="grid g3" style="gap:10px;font-size:11.5px;">
        <div class="card"><strong>命名空间隔离</strong><br>子代理 Kernel 键名严格采用 <code>&lt;parent&gt;::child::&lt;child_session_id&gt;</code>，避免变量相互污染。</div>
        <div class="card"><strong>运行期钉住</strong><br>子代理运行期间豁免 <code>max_session_kernels</code> LRU 驱逐，保证长脚本不半途被回收。</div>
        <div class="card"><strong>结束即释放</strong><br>由 <code>cleanup</code> 主动调用 <code>shutdown_kernels_for_delegated_child()</code> 回收内存与进程。</div>
      </div>
    </div>
    """
    return wrap_sheet(
        "execute_code 零上下文膨胀机制：用 Python RPC 折叠多步流水线",
        "对比传统逐轮 ReAct 调用，揭示 Code Agent 为什么用「写代码调工具」大幅超越纯 JSON Tool Calling",
        "FIG 13 · CODE EXECUTION RPC",
        body,
        "让模型把循环、过滤、聚合留给 Python Kernel，只让模型看见最终结论——这是降低 Token 成本与提升复杂任务成功率最立竿见影的杠杆。",
    )


def diag_14_mcp_vision() -> str:
    body = """
    <div class="grid g2" style="gap:14px;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft"><span class="pill p-purple">MCP CLIENT</span> tools/mcp/ 分层与 Per-Profile 信任门控</div></div>
        <div class="grid g2" style="gap:8px;">
          <div class="card"><div class="card-h">模块职责</div><div class="card-b"><code>models</code> · <code>manager</code> · <code>connection</code> · <code>transport</code> · <code>handlers</code> · <code>policy</code> · <code>schema</code> · <code>errors</code></div></div>
          <div class="card b-purple"><div class="card-h">多传输协议支持</div><div class="card-b">stdio 子进程（同样经 <code>build_subprocess_env</code> 构造环境）+ HTTP/SSE + OAuth 鉴权。</div></div>
        </div>
        <div class="card b-red mt10">
          <div class="card-h">🔒 Per-Profile 信任隔离（防跨租户冒用信任）</div>
          <div class="card-b">
            <ul>
              <li><code>mcp/handlers.py::_record_scope_trust()</code> 以 <strong>Profile Home</strong> 为键记录信任状态</li>
              <li><code>_trust_gate_check()</code> 每次调用前校验<strong>当前会话所属 Profile</strong> 的信任记录</li>
              <li><strong>绝不允许</strong> Profile B 自动继承 Profile A 对同名 MCP Server 的授权！</li>
              <li>安全防线：恶意插件不能借同名 server 绕过用户确认</li>
            </ul>
          </div>
        </div>
      </div>

      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft"><span class="pill p-amber">VISION BUDGET</span> tools/vision_tools_history_budget.py</div></div>
        <div class="card b-amber">
          <div class="card-h">为什么「图片」比文本危险 10 倍？</div>
          <div class="card-b">原生视觉嵌入（Native Vision Embed）一旦放进 <code>tool</code> 返回结果，<strong>就会成为对话历史的一部分，在后续每一轮 API 调用中被反复重传！</strong> 一张未压缩的 4MB 截图跑 20 轮 ≈ 80MB 重复流量与巨额视觉 Token。</div>
        </div>
        <div class="grid g2 mt10" style="gap:8px;">
          <div class="card b-teal">
            <div class="card-h">自适应体积预算</div>
            <div class="card-b">
              <code>_DEFAULT_EMBED_TARGET_BYTES = 256 KB</code><br>
              钳制范围：<code>[64 KB, 4 MB]</code><br>
              配置项：<code>vision.embed_target_bytes</code>
            </div>
          </div>
          <div class="card b-red">
            <div class="card-h">重复看图熔断器</div>
            <div class="card-b">
              Key = <code>(session_id, resolved_source)</code><br>
              区域裁剪（region crop）与原图共享同一计数<br>
              默认上限作用于委派子代理，防死循环反复截图
            </div>
          </div>
        </div>
        <div class="card mt10" style="background:#FFFBEB;border-color:#FCD34D;font-size:11px;">
          <strong>统一入口原则：</strong>浏览器截图（<code>browser_use_cli.py</code>）与读图工具共用同一 <code>_native_tool_result_images</code> 通道与预算计数器，严禁另起炉灶。
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "MCP 客户端信任门控与原生视觉嵌入历史预算",
        "外部工具接入的安全边界，以及多模态 Agent 最容易忽略的「历史图像隐形计费炸弹」",
        "FIG 14 · MCP & VISION BUDGET",
        body,
        "一切外部连接（MCP）都必须绑定到租户信任账本，一切进入历史的多模态载荷（截图/PDF）都必须受字节预算与重复次数双闸门控制。",
    )


def diag_15_persistence() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">严格分层：上层只依赖 Protocol 契约，SQLite 实现完全可替换</div><span class="chip">persistence/ · 189 个文件 · Schema v35</span></div>
      <div class="flex" style="align-items:stretch;gap:8px;">
        <div class="zone t-teal" style="width:24%;">
          <div class="zone-title"><div class="zleft">业务调用方</div></div>
          <div class="col" style="gap:7px;">
            <div class="card"><code>run_agent.py</code> / Session</div>
            <div class="card"><code>gateway/</code> 多端路由</div>
            <div class="card"><code>tools/session_search</code></div>
            <div class="card"><code>hermes_cli/</code> 备份迁移</div>
          </div>
        </div>
        {_arr}
        <div class="zone t-purple" style="width:25%;">
          <div class="zone-title"><div class="zleft">唯一入口门面</div></div>
          <div class="card b-purple"><div class="card-b">
            <span class="chip c-purple">persistence_assembly.py</span><br>
            <div class="mt8">
              • <code>open_persistence()</code> — 写自家库<br>
              • <code>open_persistence_reader()</code> — 只读跨进程/跨租户（永不建库/迁移）<br>
              • <code>open_store_admin()</code> — 离线体检与快照
            </div>
          </div></div>
          <div class="card b-red mt8"><div class="card-h">CI 强制守卫</div><div class="card-b"><code>scripts/check --only backend-imports</code> 禁止业务文件直连 <code>sqlite3</code> 或 import <code>persistence.sqlite</code>。</div></div>
        </div>
        {_arr}
        <div class="zone t-blue" style="flex:1;">
          <div class="zone-title"><div class="zleft">领域 Protocol 契约（零驱动依赖）</div></div>
          <div class="grid g3" style="gap:7px;font-size:11px;">
            <div class="card"><strong><code>core/</code></strong><br>StoreAdmin、类型化异常（禁裸 sqlite3.Error）</div>
            <div class="card"><strong><code>conversation/</code></strong><br>Sessions / Messages / FTS5 检索</div>
            <div class="card"><strong><code>authority/</code></strong><br>运行代际与租约围栏</div>
            <div class="card"><strong><code>gateway/</code></strong><br>路由与 Hygiene 状态</div>
            <div class="card"><strong><code>workers/</code></strong><br>后台任务执行与回执</div>
            <div class="card"><strong><code>housekeeping/</code></strong><br>清理、保留策略与归档</div>
          </div>
          <div class="grid g2 mt10" style="gap:8px;">
            <div class="card b-blue"><strong>实现 A：<code>persistence/sqlite/</code></strong><br><span class="card-b">生产级 SQLite WAL 模式（支持并发读 + 安全 -wal/-shm）</span></div>
            <div class="card b-green"><strong>实现 B：<code>tests/contracts/_reference/</code></strong><br><span class="card-b">纯内存参考实现，同一套契约测试双端齐跑！</span></div>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-purple mt14">
      <div class="zone-title"><div class="zleft">核心表结构亮点（persistence/sqlite/_schema_ddl.py · SCHEMA_VERSION = 35）</div></div>
      <div class="grid g4" style="gap:9px;font-size:11px;">
        <div class="card b-purple"><strong><code>system_prompts</code></strong><br>按 SHA 哈希去重存储，避免上万条会话重复落盘同一份 System Prompt！</div>
        <div class="card b-blue"><strong><code>sessions</code></strong><br>记录 <code>parent_session_id</code>、<code>end_reason</code>、<code>_branched_from</code> / <code>_delegate_from</code> / <code>_reset_from</code> 谱系标记。</div>
        <div class="card b-teal"><strong><code>messages</code></strong><br>含 <code>active</code>/<code>compacted</code>/<code>_compressed_summary</code>、<code>reasoning_details</code>、<code>tool_call_uid</code>、显示元数据。</div>
        <div class="card b-amber"><strong><code>worker_executions</code> + <code>session_admissions</code></strong><br>支持准入回执与幂等追踪，跨进程崩溃恢复不丢账。</div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "持久化架构：Protocol 契约、SQLite WAL 读写分离与谱系建模",
        "为什么大型 Agent 一定要用「契约 + 双实现（SQLite / 内存）」，而不是在业务代码里随手写 SQL？",
        "FIG 15 · PERSISTENCE ARCHITECTURE",
        body,
        "把存储层抽象为「领域动词 Protocol」+ 类型化错误，不仅能防 SQLite 锁死与跨进程误迁移，还能让整套测试在内存后端毫秒级跑完契约验证。",
    )


def diag_16_learning_loop() -> str:
    body = """
    <div class="zone t-purple">
      <div class="zone-title"><div class="zleft">Hermes 最具辨识度的护城河：四环闭环自学习引擎（越用越聪明）</div><span class="chip c-purple">Closed Learning Loop</span></div>
      <div class="flex" style="align-items:stretch;gap:6px;">
        <div class="card b-teal" style="flex:1;">
          <div class="card-h"><span class="num n-teal">1</span>经验捕获与执行</div>
          <div class="card-b">Agent 完成复杂多步排障/工程任务后，触发周期性 nudge 或自主判断：<br>• 用户偏好 / 环境事实<br>• 可复用的标准流程 (SOP)</div>
        </div>
        {_arr}
        <div class="card b-purple" style="flex:1.1;">
          <div class="card-h"><span class="num n-purple">2</span>双轨知识沉淀</div>
          <div class="card-b">
            <strong>A. 记忆轨（Facts）：</strong>写入 <code>MEMORY.md</code> / <code>USER.md</code>（带注入/外泄安全扫描）<br>
            <div class="mt8"><strong>B. 技能轨（Procedures）：</strong>生成符合 <span class="chip">agentskills.io</span> 标准的 <code>SKILL.md</code> + <code>scripts/</code></div>
          </div>
        </div>
        {_arr}
        <div class="card b-amber" style="flex:1.1;">
          <div class="card-h"><span class="num n-amber">3</span>按需加载与实战改进</div>
          <div class="card-b">
            • System Prompt 只放 ≤60 字简介索引<br>
            • 调用 <code>skill_view</code> <strong>完整读取（严禁分页！）</strong><br>
            • 实践中发现坑 → <code>skill_manage(patch)</code> 就地修补，越跑越稳
          </div>
        </div>
        {_arr}
        <div class="card b-blue" style="flex:1.1;">
          <div class="card-h"><span class="num n-blue">4</span>Curator 后台治理</div>
          <div class="card-b">
            <code>agent/curator.py</code> + <code>.usage.json</code><br>
            跟踪 <code>use_count</code> / <code>view_count</code> / <code>patch_count</code>，定期评估、快照备份并自动归档过期技能
          </div>
        </div>
      </div>
    </div>

    <div class="grid g2 mt14" style="gap:14px;">
      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft">Curator 技能生命周期状态机（永不物理删除！）</div><span class="chip">~/.hermes/skills/.archive/</span></div>
        <div class="flex" style="align-items:center;justify-content:space-between;gap:6px;margin-top:8px;">
          <div class="card b-green" style="flex:1;text-align:center;"><strong>active</strong><br><span style="font-size:10.5px;color:#15803D;">正常被检索与调用</span></div>
          {_arr_s}
          <div class="card b-amber" style="flex:1;text-align:center;"><strong>stale</strong><br><span style="font-size:10.5px;color:#B45309;">超 stale_after_days 未用</span></div>
          {_arr_s}
          <div class="card b-slate" style="flex:1;text-align:center;"><strong>archived</strong><br><span style="font-size:10.5px;color:#475569;">移入 .archive/ 可一键 restore</span></div>
        </div>
        <div class="card b-purple mt10" style="font-size:11.5px;">
          <strong>四大安全不变量：</strong>
          <ul style="margin-top:4px;padding-left:16px;line-height:1.55;">
            <li><strong>仅管理 <code>created_by: "agent"</code> 技能</strong>，绝不乱改内置与 Hub 安装技能</li>
            <li><strong><code>pinned</code> 技能绝对免疫</strong>自动流转、LLM 审阅与 delete（但允许 patch 继续进化）</li>
            <li>每次运行前先用 <code>curator_backup.py</code> 生成 <code>tar.gz</code> 快照，支持 <code>hermes curator rollback</code></li>
            <li>LLM 评审严格走 <code>auxiliary</code> 便宜模型，不浪费主模型预算</li>
          </ul>
        </div>
      </div>

      <div class="zone t-green">
        <div class="zone-title"><div class="zleft">SKILL.md 硬性写作规范（CI 自动验收）</div><span class="chip">tests/skills/test_authoring_standards.py</span></div>
        <table class="dtbl">
          <thead><tr><th>规范项</th><th>设计原因</th></tr></thead>
          <tbody>
            <tr><td><code>description</code> ≤ 60 字符、单句句号结尾</td><td>索引行展示宽度受限，防长文案稀释注意力</td></tr>
            <tr><td><strong>严禁 <code>offset/limit</code> 分页读取</strong></td><td>模型常只读第 1 页就跳过核心安全约束！</td></tr>
            <tr><td>正文引用原生工具名（反引号包裹）</td><td>如 <code>search_files</code>/<code>patch</code>，避免模型退回脆弱 <code>grep</code>/<code>sed</code></td></tr>
            <tr><td>显式声明 <code>platforms:</code></td><td>审计 POSIX 原语（<code>fcntl</code>/<code>osascript</code>/<code>systemctl</code>）</td></tr>
            <tr><td>复杂逻辑外置 <code>scripts/</code></td><td>不要让模型每次临场手写解析器，稳定且省 Token</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r()).replace("{_arr_s}", _arrow_r("超期"))
    return wrap_sheet(
        "闭环自学习引擎：MEMORY + SKILL.md + Curator 生命周期",
        "为什么 Hermes 把「过程知识」沉淀为可审计、可版本化、可自动归档的 Markdown 技能？",
        "FIG 16 · CLOSED LEARNING LOOP",
        body,
        "真正的「自我进化」不是盲目微调权重，而是让 Agent 把踩过的坑沉淀成可完整读取的 SKILL.md，并用 Curator 做可回滚的优胜劣汰。",
    )


def diag_17_subagents() -> str:
    body = """
    <div class="zone t-teal">
      <div class="zone-title"><div class="zleft">delegate_task 架构：隔离上下文、双角色授权与异步分批交付</div><span class="chip c-teal">agent/subagents/{spawn,batch,background,routes}.py</span></div>
      <div class="grid" style="grid-template-columns: 1fr 2fr; gap:14px;">
        <div class="col" style="gap:10px;">
          <div class="card b-teal">
            <div class="card-h">父 Agent（Orchestrator）</div>
            <div class="card-b">发起 <code>delegate_task</code>：<br>• <strong>单任务：</strong><code>goal</code> + <code>context</code> + <code>toolsets</code><br>• <strong>批处理：</strong><code>tasks: [...]</code>（默认并发上限 10）<br>• 可附加 <code>output_schema</code> 强校验结构化返回</div>
          </div>
          <div class="card b-purple">
            <div class="card-h">可插拔路由（routes.py）</div>
            <div class="card-b">由 <code>delegation.backend</code> 插件决定每个子任务跑在哪个模型 / Provider / <code>service_tier</code> 或哪个隔离 <strong>Profile</strong> 下。<strong>失败关闭：</strong>不可用后端直接报错，绝不静默回退。</div>
          </div>
          <div class="card b-red">
            <div class="card-h">Stop 广播边界（重要！）</div>
            <div class="card-b">
              • <strong>普通打断（Ctrl+C/Esc/Stop按钮）：</strong>只停止同步 <code>_active_children</code>；<strong>后台子代理默认存活！</strong><br>
              • <strong>显式 <code>/stop</code> / 会话关闭：</strong>才终止后台子任务。
            </div>
          </div>
        </div>

        <div class="col" style="gap:10px;">
          <div class="grid g2" style="gap:10px;">
            <div class="card b-blue">
              <div class="card-h"><span class="pill p-blue">leaf</span> 叶子工人（默认）</div>
              <div class="card-b">
                • 独立对话历史 + 独立终端会话<br>
                • <strong>剥离危险/递归工具：</strong>无 <code>delegate_task</code>、<code>clarify</code>、<code>memory</code>、<code>send_message</code>、<code>cronjob</code><br>
                • 保留 <code>execute_code</code>、文件与搜索工具
              </div>
            </div>
            <div class="card b-amber">
              <div class="card-h"><span class="pill p-amber">orchestrator</span> 嵌套主管</div>
              <div class="card-b">
                • 保留 <code>delegate_task</code> 允许多层拆解<br>
                • 受 <code>delegation.orchestrator_enabled</code> 开关控制<br>
                • 受 <code>max_spawn_depth</code>（默认 1）严格限深防爆炸<br>
                • Depth &gt; 0 一律强制同步等待返回
              </div>
            </div>
          </div>

          <div class="zone t-slate" style="padding:12px;">
            <div class="zone-title" style="margin-bottom:6px;">批处理完成单元（batch._units_of）与 pool slot 计费</div>
            <div class="grid g3" style="gap:8px;font-size:11px;">
              <div class="card"><strong>默认模式</strong><br>整批任务打包成 <strong>1 个</strong> 完成通知统一回传父会话。</div>
              <div class="card b-teal"><strong>independent_completions</strong><br>同 <code>group</code> 合并汇报；未分组任务先完先报，互不阻塞！</div>
              <div class="card b-amber"><strong>单槽位共享规则</strong><br>同一次调用的多单元共享 <strong>1 个 pool slot</strong>（按 <code>slot_key</code>），排队期间不计入 stall 超时。</div>
            </div>
          </div>

          <div class="card b-green">
            <div class="card-h">子进程所有权交接（process_manage handoff）与 output_schema 容错</div>
            <div class="card-b">
              • 子代理退出时自动清理残留后台进程（避免孤儿）；若需保留，必须显式调用 <code>process_manage(action="handoff")</code> 将 <code>owner_task_id</code> 转交给父会话。<br>
              • 未交接的遗留进程写入 <code>orphaned_processes</code> / <code>unread_completions</code>。<br>
              • <code>output_schema</code> 重试 1 次仍失败时，<strong>绝不丢弃子代理劳动成果</strong>，保留 <code>status: completed</code> + 原文 + <code>schema_valid: false</code>！
            </div>
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "多 Agent 编排：delegate_task 隔离、分层角色与可靠交付",
        "并发执行、上下文防爆、失败不丢成果、后台任务寿命与中断语义全解",
        "FIG 17 · SUBAGENT DELEGATION",
        body,
        "子代理的第一价值不是「炫技多 Agent」，而是用隔离上下文吸收海量探索噪音，只把高密度摘要交还给主对话。",
    )


def diag_18_gateway_double_guard() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">当 Agent 正在忙着执行工具时，用户突然发来新消息 —— 双重守卫如何分流？</div><span class="chip">gateway/platforms/base.py + gateway/run_busy.py</span></div>
      <div class="flex" style="align-items:stretch;gap:6px;">
        <div class="card b-slate" style="width:17%;">
          <div class="card-h">用户入站消息</div>
          <div class="card-b">来自 Telegram / Slack / Discord / WhatsApp / Signal / Email…</div>
        </div>
        {_arr}
        <div class="zone t-amber" style="width:27%;">
          <div class="zone-title"><div class="zleft"><span class="num n-amber">1</span> 第一道守卫：Adapter</div></div>
          <div class="card b-amber"><div class="card-b">
            检查 <code>session_key in _active_sessions</code>：<br>
            • 普通消息 → 压入 <strong><code>_pending_messages</code></strong> 排队<br>
            • <strong>控制/审批指令</strong> → <strong style="color:#DC2626;">必须穿透!</strong>
          </div></div>
        </div>
        {_arr}
        <div class="zone t-red" style="width:29%;">
          <div class="zone-title"><div class="zleft"><span class="num n-red">2</span> 第二道守卫：Runner</div></div>
          <div class="card b-red"><div class="card-b">
            查表 <code>_command_handler_table</code>（无 if 链）：<br>
            • <code>/stop</code> <code>/new</code> <code>/queue</code> <code>/status</code><br>
            • <code>/approve</code> <code>/deny</code>（<strong>解锁阻塞审批!</strong>）<br>
            • 区分 <code>_IDLE_COMMANDS</code> vs <code>_PLAIN_COMMANDS</code>
          </div></div>
        </div>
        {_arr}
        <div class="zone t-teal" style="flex:1;">
          <div class="zone-title"><div class="zleft">三路最终去向</div></div>
          <div class="col" style="gap:6px;font-size:11px;">
            <div class="card b-green"><strong>控制指令（内联直达）：</strong>立刻解锁审批或中断运行，<strong>严禁</strong>走后台竞态协程！</div>
            <div class="card b-blue"><strong><code>/steer</code> 纠偏：</strong>下一轮 tool result 后以独立 user 行注入。</div>
            <div class="card b-slate"><strong>普通排队消息：</strong>当前回合结束释放租约后按顺序消费。</div>
          </div>
        </div>
      </div>
    </div>

    <div class="grid g2 mt14" style="gap:14px;">
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">隐私与日志铁律（HX017）</div></div>
        <div class="card b-red"><div class="card-b">
          因为日志会进入 <code>hermes debug share</code> 排障上传包，<strong>INFO 及以上级别严禁打印任何用户正文、主题、昵称、邮箱或手机号！</strong><br>
          只能打印：<code>len(text)</code>、会话 ID、<code>hash_for_log(chat_id)</code>、<code>redact_phone(...)</code>；原文仅限 DEBUG 级别。
        </div></div>
      </div>
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">配置读取陷阱（Gateway vs CLI）</div></div>
        <div class="card b-blue"><div class="card-b">
          CLI 用 <code>load_cli_config()</code>（合并 <code>DEFAULT_CONFIG</code>）；Gateway/TUI/Cron/Doctor 用 <code>load_user_config_effective()</code>（原始 YAML + overlay + <code>${VAR}</code> 展开，无默认值）。写错 Loader 会出现「CLI 认这个配置项，Gateway 却完全无视」的幽灵 Bug！
        </div></div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "消息网关核心：双重消息守卫与审批指令直通路径",
        "解决生产聊天机器人最经典的死锁：Agent 卡在等用户 /approve，却把用户的 /approve 排在了队列后面",
        "FIG 18 · GATEWAY DOUBLE GUARD",
        body,
        "任何需要在 Agent 阻塞期间生效的控制或审批指令，都必须显式穿透 Adapter 与 Runner 双重守卫并内联派发，绝不进入后台任务队列。",
    )


def diag_19_streaming_contract() -> str:
    body = """
    <div class="zone t-blue">
      <div class="zone-title"><div class="zleft">源自真实重复发送事故（Slack Native Streaming · hermes#85796）的四大交付契约</div><span class="chip c-blue">draft_stream_is_message is True</span></div>
      <div class="grid g2" style="gap:12px;">
        <div class="card b-blue">
          <div class="card-h"><span class="num n-blue">1</span> 草稿帧必须前缀稳定（Prefix-Stable）</div>
          <div class="card-b">
            <strong>铁律：</strong>Frame N 必须是 Frame N+1 的严格字符串前缀！<br>
            <div class="mt8" style="background:#FEF2F2;border:1px solid #FCA5A5;border-radius:6px;padding:7px 9px;">❌ 严禁每 tick 闭合代码块（<code>ensure_closed_code_fences</code>）、加闪烁光标后缀、在工具边界重置分段状态、或实时转 mrkdwn —— 否则触发整段重贴（"堆叠双胞胎消息"）！</div>
          </div>
        </div>

        <div class="card b-teal">
          <div class="card-h"><span class="num n-teal">2</span> 终态由消费者宣告（Adapter 不猜测）</div>
          <div class="card-b">
            <strong>铁律：</strong><code>finish(final_text)</code> 必须携带完整成型的 <code>final_response</code>（包含 verifier 页脚与完成说明）。<br>
            <div class="mt8" style="background:#FEF2F2;border:1px solid #FCA5A5;border-radius:6px;padding:7px 9px;">❌ 若在流封口（seal）后再篡改 <code>final_response</code>，会触发 <code>delivered_final_matches</code> 不一致校验 → 产生一条补发重复消息！</div>
          </div>
        </div>

        <div class="card b-amber">
          <div class="card-h"><span class="num n-amber">3</span> 临时发送必须打标 <code>_interim_send = True</code></div>
          <div class="card-b">
            <strong>铁律：</strong>任何非回合终态的 <code>adapter.send()</code>（进度播报、分段尾巴刷新）都必须携带 <code>metadata["_interim_send"] = True</code>。<br>
            <div class="mt8" style="background:#FFFBEB;border:1px solid #FCD34D;border-radius:6px;padding:7px 9px;">两个出口门（<code>send()</code> 与 <code>send_for_platform()</code>）同时运行封口拦截，漏标就会提前把实时流用半截文字封死。</div>
          </div>
        </div>

        <div class="card b-green">
          <div class="card-h"><span class="num n-green">4</span> 对账优先 Edit，万不得已才 plain send</div>
          <div class="card-b">
            <strong>铁律：</strong>已封口的原生流本质上是一条普通消息（Slack <code>chat.update</code> 完全可用）。当带附件的终态消息到达时，先尝试 <code>edit_message(message_id)</code> 原地修正，仅在没有可编辑消息时才退回新建 <code>send()</code>。
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">一次流式回合生命周期与测试防线</div></div>
      <div class="flex" style="align-items:center;gap:6px;font-size:11.5px;">
        <div class="card" style="flex:1;text-align:center;"><strong>startStream()</strong><br>创建唯一原生流</div>
        {_arr}
        <div class="card b-blue" style="flex:1.2;text-align:center;"><strong>append(delta) × N</strong><br>严格前缀递增 + 限速</div>
        {_arr}
        <div class="card b-amber" style="flex:1.2;text-align:center;"><strong>interim send()</strong><br><code>_interim_send=True</code></div>
        {_arr}
        <div class="card b-teal" style="flex:1.2;text-align:center;"><strong>finish(final_text)</strong><br>一次性携完整终态封口</div>
        {_arr}
        <div class="card b-green" style="flex:1;text-align:center;"><strong>edit_message 对账</strong><br>零重复、零冻结</div>
      </div>
      <div class="mt10" style="font-size:11.5px;color:#475569;"><strong>细节提示：</strong>契约测试 <code>tests/gateway/test_stream_final_contract.py</code> 通过变异检查（mutation-checked）守护以上四条不变量；并显式判定 <code>draft_stream_is_message is True</code>（防旧单测的 MagicMock 自动返回真值）。</div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "流式交付四大契约：为什么聊天机器人的流式输出总是重复或冻结？",
        "针对 stream-is-the-message 类平台（Slack 原生流等）沉淀的生产级血泪不变量",
        "FIG 19 · STREAMING CONTRACT",
        body,
        "流式不是把文本切片往外扔：守住前缀单调递增、消费者定终态、临时包显式打标与 Edit 优先对账，才能彻底根治重复消息。",
    )


def diag_20_cron_isolation() -> str:
    body = """
    <div class="grid g2" style="gap:14px;">
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft"><span class="pill p-red">MULTI-PROFILE</span> 单进程多租户强隔离体系</div><span class="chip">agent/secret_scope.py</span></div>
        <div class="card b-red">
          <div class="card-h">Fail-Closed 铁律（set_multiplex_active(True)）</div>
          <div class="card-b">
            <div style="background:#0F172A;color:#E2E8F0;border-radius:8px;padding:9px 11px;font-family:SF Mono,Menlo,monospace;font-size:10.5px;line-height:1.55;">
              1. 全局变量 → 读取 os.environ<br>
              2. 当前已绑定 Profile Scope → 命中则返回；<br>
              &nbsp;&nbsp;&nbsp;多路复用下未命中 → 返回 default（<span style="color:#FCA5A5;">严禁回落 os.environ!</span>）<br>
              3. 无 Scope 且多路复用开启 → <span style="color:#F87171;">raise UnscopedSecretError</span>
            </div>
          </div>
        </div>
        <div class="grid g2 mt10" style="gap:8px;font-size:11px;">
          <div class="card b-amber"><strong>跨线程传播</strong><br>必须用 <code>spawn_context_thread()</code>（自动 <code>copy_context</code>），禁止裸 <code>threading.Thread</code>。</div>
          <div class="card b-teal"><strong>跨进程传播</strong><br>必须用 <code>served_profile_child_env()</code> 清洗并重注目标 Profile <code>.env</code>。</div>
        </div>
      </div>

      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft"><span class="pill p-teal">ASYNC WAKEUP</span> Cron 定时调度与后台进程通知闭环</div><span class="chip">cron/ + run_notifications.py</span></div>
        <div class="col" style="gap:8px;">
          <div class="card b-blue">
            <div class="card-h">Cron 无人值守调度（cron/ · 71 文件）</div>
            <div class="card-b">基于 <code>croniter==6.2.4</code> 支持自然语言定时的日报/巡检/备份，直接投递到任意消息平台。<strong>隔离保护：</strong>Cron 默认 <code>skip_memory=True</code>，并跑在<strong>独立会话</strong>中，不打乱用户主对话的角色交替与记忆。</div>
          </div>
          <div class="card b-amber">
            <div class="card-h">后台长任务唤醒（Process Watcher）</div>
            <div class="card-b"><code>terminal(background=true, notify_on_complete=true)</code> 在 Gateway 事件循环挂载 <code>arm_process_watcher</code>，任务完成自动拉起新一轮 Turn 汇报结果！可选 <code>heartbeat=N</code> 发送增量心跳。</div>
          </div>
          <div class="card b-green">
            <div class="card-h">严格准入回执（admit_internal_event）</div>
            <div class="card-b">注入必须取得明确的 <strong>admission receipt</strong>（返回 <code>None</code> 不算接收成功）；若准入被拒，整批兄弟通知全部退回队列且<strong>不扣减重试次数</strong>。</div>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">配置文件单一写入接缝：atomic_config_write（注释永不丢失）</div></div>
      <div class="grid g3" style="gap:10px;font-size:11.5px;">
        <div class="card"><strong><code>config.yaml</code>（行为设置）</strong><br>所有非密钥配置；通过 <code>ruamel.yaml</code> 往返写入保留用户注释，<code>atomic_config_write</code> 拒绝因遗漏导致的静默删键。</div>
        <div class="card"><strong><code>.env</code>（仅放密钥）</strong><br>API Key / Token / Password 专属区域，由 <code>config_env_routing.py</code> 自动分流。</div>
        <div class="card"><strong><code>config_backend.py</code>（防吞异常）</strong><br>守护进程/RPC 显式捕获 <code>ConfigBackendUnavailable</code>（继承自 <code>SystemExit</code>，普通 <code>except Exception</code> 拦不住！）。</div>
      </div>
    </div>
    """
    return wrap_sheet(
        "多 Profile 进程隔离与 Cron / 后台进程异步唤醒闭环",
        "如何在单进程内安全托管多个用户的密钥，并让 Agent 具备 7×24 小时无人值守执行能力",
        "FIG 20 · ISOLATION & SCHEDULING",
        body,
        "多租户隔离的黄金法则是 Fail-Closed：一旦忘记绑定租户作用域，立刻抛 UnscopedSecretError 暴露 Bug，绝不悄悄回退到默认环境变量。",
    )


def diag_21_plugins_evals() -> str:
    body = """
    <div class="grid g2" style="gap:14px;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft"><span class="pill p-purple">ECOSYSTEM</span> 插件生态与边界守护</div><span class="chip">plugins/ · 314 文件 · 18 子类</span></div>
        <div class="card b-purple">
          <div class="card-h">四类一等插件扩展接口</div>
          <div class="grid g2 mt8" style="gap:7px;font-size:11px;">
            <div style="background:#F5F3FF;border-radius:6px;padding:6px 8px;"><strong>Model Providers (37)</strong><br><code>ProviderProfile</code></div>
            <div style="background:#F5F3FF;border-radius:6px;padding:6px 8px;"><strong>Platforms (21)</strong><br>消息适配器</div>
            <div style="background:#F5F3FF;border-radius:6px;padding:6px 8px;"><strong>Memory / Context Engine</strong><br>外部记忆与压缩插件</div>
            <div style="background:#F5F3FF;border-radius:6px;padding:6px 8px;"><strong>Tools / Delegation / Auth</strong><br><code>ctx.register_tool()</code></div>
          </div>
        </div>
        <div class="card b-red mt10">
          <div class="card-h">边界防火墙：scripts/boundary_lint.py</div>
          <div class="card-b">
            • <strong>Core 不得 import 具体捆绑插件</strong>（默认委派策略也放在 <code>plugins/delegation/default</code>）<br>
            • <strong>插件只依赖发布的 <code>hermes_cli/data/plugin_api.json</code> + <code>ctx</code></strong><br>
            • 存量交叉写入基线文件；任何<strong>新增越界</strong>直接让测试套件变红！
          </div>
        </div>
      </div>

      <div class="zone t-green">
        <div class="zone-title"><div class="zleft"><span class="pill p-green">QUALITY</span> 测试与 Eval 评测工程体系</div><span class="chip">evals/ · 178 文件 · 50 子目录</span></div>
        <div class="card b-green">
          <div class="card-h">真模型探针与 A/B 实验矩阵</div>
          <div class="card-b" style="display:flex;flex-wrap:wrap;gap:5px;margin-top:6px;">
            <span class="chip c-green">compaction</span>
            <span class="chip c-green">child_cache_marker</span>
            <span class="chip c-green">core_tool_deferral</span>
            <span class="chip c-green">delegation_grouping</span>
            <span class="chip c-green">desktop_mcp_oauth</span>
            <span class="chip c-green">codebase_navigability</span>
            <span class="chip c-green">anthropic_proxy_thinking_replay</span>
            <span class="chip c-green">approval_deny_dispatch</span>
            <span class="chip c-green">botmode-dm-matrix</span>
            <span class="chip c-green">fanout_resource_bench</span>
          </div>
        </div>
        <div class="card b-teal mt10">
          <div class="card-h">反脆弱测试哲学（tests/AGENTS.md）</div>
          <div class="card-b">
            <ul>
              <li><strong>测行为契约，禁写 change-detector：</strong>断言「角色交替」「System Prompt 字节稳定」「每工具必有所属 Toolset」，不快照易变文案</li>
              <li><strong>Hypothesis 属性测试：</strong>对状态机与边界条件做随机化探索</li>
              <li><strong>真导入 E2E：</strong>隔离临时 <code>HERMES_HOME</code> 验证鉴权/配置/安全边界</li>
              <li><strong>平台门禁：</strong><code>@pytest.mark.platforms(...)</code>，禁止伪造 <code>sys.platform</code></li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">研发质量闭环：每次 PR 合入前的 5 道门禁</div></div>
      <div class="flex" style="align-items:center;gap:6px;font-size:11.5px;">
        <div class="card" style="flex:1;text-align:center;"><strong><code>just check</code></strong><br>HX0xx / PS-P0x 规则</div>
        {_arr}
        <div class="card" style="flex:1;text-align:center;"><strong><code>check_tool_discovery</code></strong><br>工具注册无遗漏</div>
        {_arr}
        <div class="card" style="flex:1;text-align:center;"><strong><code>boundary_lint</code></strong><br>核心/插件零新越界</div>
        {_arr}
        <div class="card" style="flex:1;text-align:center;"><strong><code>test_prompt_surface</code></strong><br>核心 Prompt 零偷涨</div>
        {_arr}
        <div class="card b-green" style="flex:1;text-align:center;"><strong><code>scripts/run_tests.sh</code></strong><br>契约 + E2E + Evals</div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "插件生态边界守护与 Eval 评测工程体系",
        "如何让一个拥有 3,000+ Python 文件和 300+ 插件的开源 Agent 在高频迭代中不崩盘？",
        "FIG 21 · PLUGINS & EVALS",
        body,
        "把「架构共识」翻译成 CI 脚本（boundary_lint / prompt_surface / check_tool_discovery），比写一万字开发规范文档管用十倍。",
    )


def diag_22_hermes_vs_pi() -> str:
    body = """
    <table class="dtbl" style="font-size:12px;">
      <thead>
        <tr>
          <th style="width:17%;">对比维度</th>
          <th style="width:41.5%;background:#0F766E;">Hermes Agent v1.0.6（Nous Research · Python）</th>
          <th style="width:41.5%;background:#1E3A8A;">Pi v1.8.0（Earendil Works · TypeScript）</th>
        </tr>
      </thead>
      <tbody>
        <tr><td><strong>核心定位</strong></td><td>通用自治、跨平台常驻、<strong>闭环自学习</strong>的个人/团队 Agent 操作系统（同时胜任 Code Agent）</td><td>极简内核、树形会话、面向开发者的 <strong>Coding Agent Harness</strong> + 独立 Durable 运行时</td></tr>
        <tr><td><strong>架构主干</strong></td><td>一核多端单体多包：<code>run_agent.py</code> + 43 阶段 <code>turn_*.py</code> + <code>gateway/</code> + <code>persistence/</code></td><td>双主线分层 Monorepo：主链（<code>pi-ai</code>/<code>pi-agent-core</code>/<code>pi-coding-agent</code>）+ 持久链（<code>pi-durable</code>/<code>pi-env</code>）</td></tr>
        <tr><td><strong>模型接入层</strong></td><td><code>ProviderProfile</code> 声明式插件（37 个内置）+ <code>auxiliary_client</code> 主辅双路由</td><td><code>pi-ai</code> 协议归一化层 + <code>StreamFn</code> 依赖注入（<code>streamSimple</code> / <code>streamProxy</code>）</td></tr>
        <tr><td><strong>执行循环控制</strong></td><td>同步分阶段 <code>turn_*.py</code>（43 模块）：含溢出压缩、冷却退避、宽限轮、重复熔断</td><td>事件驱动异步 <code>agentLoop()</code> + Steering/Follow-up 双队列 + <code>AbortSignal</code></td></tr>
        <tr><td><strong>会话与存储</strong></td><td><strong>SQLite WAL + FTS5 全文检索</strong>（Schema v35），<code>system_prompts</code> 哈希去重，跨会话回忆</td><td>主链 <strong>Append-only JSONL 树形日志</strong>（<code>id/parentId/leaf</code>）；Durable 链 SQLite group-commit</td></tr>
        <tr><td><strong>记忆与自进化</strong></td><td><strong>原生护城河：</strong><code>MEMORY.md</code>/<code>USER.md</code> + <code>SKILL.md</code> 自主创建修补 + <code>Curator</code> 自动归档</td><td>依赖外部扩展与 Context 资源加载；无内置自主 Skill Curator 闭环</td></tr>
        <tr><td><strong>工具与代码执行</strong></td><td>300 文件注册表 + BM25 <code>tool_search</code> + <strong>Python Kernel RPC</strong>（<code>execute_code</code>）+ 7 终端后端</td><td>核心工具精简 + <code>pi-mcp</code>（大输出落盘）+ <strong><code>pi-codemode</code>（QuickJS/WASM 沙箱）</strong></td></tr>
        <tr><td><strong>多端与远程执行</strong></td><td>CLI / TUI / Desktop / Web / ACP / <strong>21 个聊天平台</strong> + Cron + 多 Profile 强隔离</td><td>Interactive / Print / RPC / TUI + <code>pi-env</code> SSH/Rust 远端 Daemon（v1.8 工具默认仍本地）</td></tr>
        <tr><td><strong>多 Agent 编排</strong></td><td>内置 <code>delegate_task</code>（<code>leaf</code>/<code>orchestrator</code>、批量 <code>group</code> 交付、进程 <code>handoff</code>）</td><td>主要聚焦单会话控制与 Durable Worker 隔离；无对等内置编排矩阵</td></tr>
        <tr><td><strong>最值得偷师的绝招</strong></td><td>① Byte-Stable Cache 纪律 ② 两层压缩+兜底 ③ SKILL+Curator 闭环 ④ 双守卫+流式四契约 ⑤ 多租户 Fail-Closed</td><td>① 极简清晰三包拆分 ② JSONL 树形分支会话 ③ QuickJS 代码沙箱 ④ Durable 意图先于副作用 ⑤ Docker A/B 评测</td></tr>
      </tbody>
    </table>

    <div class="grid g2 mt14" style="gap:14px;">
      <div class="zone t-teal"><div class="card-b"><strong>如果你想做「长期陪伴、跨平台、会自己积累经验的通用 Agent」：</strong>优先抄 <strong>Hermes</strong> 的闭环学习、SQLite FTS5、Auxiliary 辅模型路由、双重网关守卫与多 Profile 隔离。</div></div>
      <div class="zone t-blue"><div class="card-b"><strong>如果你想做「轻量、嵌入产品、可回溯分支的 Coding Agent / SDK」：</strong>优先抄 <strong>Pi</strong> 的三包极简解耦、<code>id/parentId/leaf</code> 树形会话、QuickJS WASM 沙箱与 Durable 状态机。</div></div>
    </div>
    """
    return wrap_sheet(
        "巅峰架构横评：Hermes Agent v1.0.6 vs Pi v1.8.0",
        "两位代表性开源 Agent Harness 的核心取舍、共性底座与差异化护城河一目了然",
        "FIG 22 · HERMES VS PI",
        body,
        "底层原语惊人一致（统一模型协议 + 循环 + 上下文 + 工具 + 持久状态），真正的差异在于产品目标塑造的架构重心。",
    )


def diag_23_mini_hermes_blueprint() -> str:
    body = """
    <div class="zone t-green">
      <div class="zone-title"><div class="zleft"><span class="pill p-green">HANDS-ON BUILD</span> mini_hermes/ — 零第三方依赖、纯 Python 标准库可运行的教学级 Agent 框架</div><span class="chip c-green">Ch.10 完整实战 · 10+ 契约测试全绿</span></div>
      <div class="grid" style="grid-template-columns: 1.05fr 1.95fr; gap:14px;">
        <div class="col" style="gap:10px;">
          <div class="card b-slate">
            <div class="card-h">cli.py · 交互外壳与双演示剧本</div>
            <div class="card-b">
              <div style="background:#0F172A;color:#E2E8F0;border-radius:7px;padding:8px 10px;font-family:SF Mono,Menlo,monospace;font-size:10.5px;line-height:1.55;">
                python3 -m mini_hermes.cli --demo code<br>
                python3 -m mini_hermes.cli --demo general<br>
                python3 -m mini_hermes.cli --mode code
              </div>
              <div class="mt8">内置斜杠命令：<code>/mode</code> <code>/compress</code> <code>/skills</code> <code>/memory</code> <code>/search</code> <code>/steer</code> <code>/stats</code></div>
            </div>
          </div>
          <div class="card b-blue">
            <div class="card-h">providers.py · 统一协议与双路由</div>
            <div class="card-b">• <code>ProviderProfile</code> + <code>prepare_messages</code><br>• <code>OpenAICompatTransport</code>（urllib 零依赖）<br>• <code>AuxiliaryRouter</code>（主/辅分离）<br>• <code>MockScriptedProvider</code>（零 Key 演示）</div>
          </div>
          <div class="card b-purple">
            <div class="card-h">storage.py · SQLite WAL + FTS5</div>
            <div class="card-b">• <code>sessions</code> + <code>messages</code> + <code>messages_fts</code><br>• 触发器自动同步全文索引<br>• 支持跨会话关键词检索 <code>fts_search()</code></div>
          </div>
        </div>

        <div class="col" style="gap:10px;">
          <div class="card b-teal">
            <div class="card-h">agent.py · 分阶段 Turn Loop 执行内核（MiniHermesAgent）</div>
            <div class="flex mt8" style="align-items:center;gap:4px;font-size:10.5px;">
              <span class="pill p-slate">preflight</span>→
              <span class="pill p-blue">request_assembly</span>→
              <span class="pill p-blue">api_call</span>→
              <span class="pill p-amber">tool_dispatch</span>→
              <span class="pill p-purple">compression</span>→
              <span class="pill p-green">grace_call</span>→
              <span class="pill p-navy">finalize</span>
            </div>
            <div class="card-b mt8">内建不变量：<strong>SHA-256 缓存指纹锁</strong> · <strong>严格角色交替校验</strong> · <strong>/steer 队列合法注入</strong> · <strong>重复熔断</strong> · <strong>预算耗尽宽限轮</strong> · <strong>隔离上下文子代理 <code>run_subagent()</code></strong></div>
          </div>

          <div class="grid g3" style="gap:10px;">
            <div class="card b-blue">
              <div class="card-h">context.py</div>
              <div class="card-b"><strong>缓存 + 两阶段压缩</strong><br>• <code>SystemPromptBuilder</code><br>• 阶段 1：零 LLM 剪裁旧工具结果<br>• 阶段 2：安全切分 + 辅模型摘要（不拆 tool_call 配对）</div>
            </div>
            <div class="card b-amber">
              <div class="card-h">tools.py</div>
              <div class="card-b"><strong>Code + 通用双模式</strong><br>• <code>code</code>：<code>read_file</code> / <code>patch_file</code> / <code>write_file</code> / <code>search_files</code> / <code>run_terminal</code><br>• <code>general</code>：<code>memory_manage</code> / <code>skill_manage</code> / <code>session_search</code> / <code>delegate_task</code><br>• 错误截断 2048 字符</div>
            </div>
            <div class="card b-purple">
              <div class="card-h">memory_skills.py</div>
              <div class="card-b"><strong>闭环自学习</strong><br>• <code>MEMORY.md</code> / <code>USER.md</code> 安全读写<br>• <code>SKILL.md</code> Frontmatter 解析、≤60 字索引、完整读取、自主创建/修补<br>• <code>.usage.json</code> 使用遥测</div>
            </div>
          </div>

          <div class="zone t-slate" style="padding:10px 12px;">
            <div class="zone-title" style="margin-bottom:5px;font-size:12px;">如何从 Mini-Hermes 进阶成你的专属 Agent？</div>
            <div class="grid g4" style="gap:8px;font-size:10.5px;">
              <div class="card"><strong>→ 强力 Code Agent</strong><br>加 Tree-sitter 索引、LSP 诊断、Docker 沙箱与 Git worktree</div>
              <div class="card"><strong>→ 个人全能助理</strong><br>接 Telegram/飞书 Bot 双重守卫 + Cron 定时早报</div>
              <div class="card"><strong>→ 团队研发平台</strong><br>加多租户 SecretScope + Eval 回归集 + 轨迹导出微调</div>
              <div class="card"><strong>→ 可靠持久运行时</strong><br>引入意图日志 + Checkpoint 断点续跑（偷师 Pi Durable）</div>
            </div>
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "从零手搓 Mini-Hermes 实战蓝图（8 模块全解析）",
        "把前面 9 章拆解的 Hermes 核心机制浓缩成不到千行、零依赖、带 10+ 契约测试的可运行 Python 骨架",
        "FIG 23 · MINI-HERMES BLUEPRINT",
        body,
        "看懂 100 篇架构文章不如亲手跑通一个 Mini-Hermes：一旦你握住「稳定缓存 + 工具分发 + 两阶段压缩 + FTS5 记忆 + SKILL 闭环 + 子代理隔离」，你就真正学会了造 Agent。",
    )


DIAGRAMS_PART2 = [
    ("12-terminal-backends-sandbox.png", diag_12_terminal_sandbox),
    ("13-code-execution-rpc.png", diag_13_code_exec_rpc),
    ("14-mcp-and-multimodal-budget.png", diag_14_mcp_vision),
    ("15-persistence-architecture.png", diag_15_persistence),
    ("16-closed-learning-loop.png", diag_16_learning_loop),
    ("17-subagent-delegation.png", diag_17_subagents),
    ("18-gateway-double-guard.png", diag_18_gateway_double_guard),
    ("19-streaming-delivery-contract.png", diag_19_streaming_contract),
    ("20-cron-profile-isolation.png", diag_20_cron_isolation),
    ("21-plugins-boundary-and-evals.png", diag_21_plugins_evals),
    ("22-hermes-vs-pi-comparison.png", diag_22_hermes_vs_pi),
    ("23-mini-hermes-blueprint.png", diag_23_mini_hermes_blueprint),
]
