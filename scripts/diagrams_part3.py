#!/usr/bin/env python3
"""Diagrams 24 - 29: New v2.0 high-value visual diagrams with diverse layouts
(swimlane timeline, message-array before/after diff, code editing + guardrails,
browser/CUA/RL pipeline, bidirectional JSON-RPC, and 7-stage Mini-Hermes evolution)."""

from __future__ import annotations

from diagram_kit import wrap_sheet


def _arrow_r(label: str = "") -> str:
    return (
        f'<div class="arr-r">'
        f'{f"<span>{label}</span>" if label else ""}'
        f'<svg width="26" height="16" viewBox="0 0 26 16"><path d="M2 8h20m-5-5 5 5-5 5" fill="none" stroke="#475569" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        f'</div>'
    )


def diag_24_e2e_swimlane() -> str:
    extra = r"""
    .lane-hdr {
      display: grid;
      grid-template-columns: 76px repeat(5, 1fr);
      gap: 8px;
      margin-bottom: 8px;
    }
    .lh-cell {
      text-align: center;
      font-size: 12px;
      font-weight: 800;
      padding: 8px 6px;
      border-radius: 9px;
      color: #FFFFFF;
    }
    .sw-row {
      display: grid;
      grid-template-columns: 76px repeat(5, 1fr);
      gap: 8px;
      align-items: center;
      padding: 6px 0;
      border-bottom: 1px dashed #E2E8F0;
    }
    .sw-row:last-child { border-bottom: none; }
    .sw-step {
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 11px;
      font-weight: 800;
      color: #334155;
      background: #F1F5F9;
      border: 1px solid #CBD5E1;
      border-radius: 7px;
      padding: 5px 4px;
    }
    .sw-box {
      font-size: 11px;
      line-height: 1.4;
      padding: 7px 9px;
      border-radius: 8px;
      border: 1.25px solid #CBD5E1;
      background: #FFFFFF;
    }
    .sw-box.active-u { background: #F8FAFC; border-color: #64748B; }
    .sw-box.active-s { background: #F1F5F9; border-color: #475569; }
    .sw-box.active-a { background: #F0FDFA; border-color: #2DD4BF; }
    .sw-box.active-m { background: #EFF6FF; border-color: #60A5FA; }
    .sw-box.active-t { background: #FFFBEB; border-color: #FBBF24; }
    .sw-box.active-d { background: #F5F3FF; border-color: #A78BFA; }
    .sw-empty { text-align: center; color: #CBD5E1; font-size: 11px; }
    """
    body = """
    <div class="zone t-slate" style="padding:14px 16px;">
      <div class="lane-hdr">
        <div class="lh-cell" style="background:#64748B;">步骤</div>
        <div class="lh-cell" style="background:#334155;">① 开发者（用户）</div>
        <div class="lh-cell" style="background:#475569;">② 外壳 (CLI / 网关)</div>
        <div class="lh-cell" style="background:#0F766E;">③ AIAgent 内核 + 缓存</div>
        <div class="lh-cell" style="background:#1D4ED8;">④ 大模型 (Provider)</div>
        <div class="lh-cell" style="background:#B45309;">⑤ 工具 / 文件 / SQLite</div>
      </div>

      <div class="sw-row">
        <div class="sw-step">Step 1</div>
        <div class="sw-box active-u">输入：「修好 <code>pricing.py</code> 测试失败」</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div><div class="sw-empty">·</div><div class="sw-empty">·</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 2</div>
        <div class="sw-empty">·</div>
        <div class="sw-box active-s">检查双守卫，无冲突 → 绑定 <code>Profile Scope</code> 转发</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div><div class="sw-empty">·</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 3</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">抢占 <strong>Session Lease</strong>，锁定字节稳定 System Prompt SHA</div>
        <div class="sw-empty">·</div>
        <div class="sw-box active-d"><code>system_prompts</code> 哈希去重，落盘 <code>user</code> 消息</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 4</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a"><code>build_prompt_cache_plan</code> 打静态前缀断点，首次发包</div>
        <div class="sw-box active-m">决定先搜索：返回 <code>tool_calls: [search_files]</code></div>
        <div class="sw-empty">·</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 5</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">校验参数 + 护栏检查 → 走 Registry 轨道派发</div>
        <div class="sw-empty">·</div>
        <div class="sw-box active-t">搜索命中 <code>pricing.py</code> + <code>test_pricing.py</code></div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 6</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">追加 <code>tool</code> 结果（前缀未改，缓存保持 <strong>100% 命中</strong>）</div>
        <div class="sw-box active-m">KV-Cache 命中！要求调用 <code>read_file</code></div>
        <div class="sw-empty">·</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 7</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">可选：把该子目录 <code>AGENTS.md</code> 附在 tool 末尾</div>
        <div class="sw-empty">·</div>
        <div class="sw-box active-t">读取源码 + 在 <code>staleness ledger</code> 登记基线哈希</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 8</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">检查无 <code>/steer</code> 插话、未超压缩阈值</div>
        <div class="sw-box active-m">定位 bug：返回 <code>patch_file</code> 精确替换参数</div>
        <div class="sw-empty">·</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 9</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">单匹配检查 + <code>guards</code> 校验防误改</div>
        <div class="sw-empty">·</div>
        <div class="sw-box active-t">原子写入补丁 + 可选 Lint/LSP 语法检查</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 10</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">继续下一轮，缓存命中率升至 ~85%</div>
        <div class="sw-box active-m">决定验证：返回 <code>run_terminal(unittest)</code></div>
        <div class="sw-empty">·</div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 11</div>
        <div class="sw-empty">·</div><div class="sw-empty">·</div>
        <div class="sw-box active-a">超时保护 + 父进程优先回收监视</div>
        <div class="sw-empty">·</div>
        <div class="sw-box active-t">测试全部通过 <code>exit_code=0 (OK)</code></div>
      </div>
      <div class="sw-row">
        <div class="sw-step">Step 12</div>
        <div class="sw-box active-u">收到简洁结论与改动摘要（✅）</div>
        <div class="sw-box active-s"><code>finish(final_text)</code> 一次性封口交付</div>
        <div class="sw-box active-a">记录用量/结算、释放 Lease（可选沉淀 <code>SKILL.md</code>）</div>
        <div class="sw-box active-m">无 <code>tool_calls</code> → 输出最终答复</div>
        <div class="sw-box active-d">FTS5 触发器同步索引，下次会话可搜！</div>
      </div>
    </div>

    <div class="grid g3 mt12" style="gap:10px;font-size:11.5px;">
      <div class="card b-blue"><strong>看懂一条主线：</strong>真正发给大模型的只有蓝色列，每一轮它都在「看完整历史 → 决定下一步」；所有真实副作用都在橙色列执行。</div>
      <div class="card b-teal"><strong>看懂缓存秘密：</strong>Step 4 → 10 的系统提示词与历史前缀<strong>一个字节都没改过</strong>，所以后面几轮大部分 Token 都在白嫖缓存折扣。</div>
      <div class="card b-purple"><strong>看懂零丢失账本：</strong>每一次用户提问、工具结果、最终回复都按 append-only 顺序落盘 SQLite，并实时同步 FTS5 全文索引。</div>
    </div>
    """
    return wrap_sheet(
        "端到端一次真实任务 12 步泳道时序图（修 pricing.py 并跑测试）",
        "把 5 个核心角色放进同一张时间表，一眼看懂一条用户指令如何在 Hermes 各层之间来回穿梭",
        "FIG 24 · E2E TASK SWIMLANE",
        body,
        "Agent 运行本质上是「内核不断在 LLM（出主意）和 Tool（干实事）之间跑腿，同时守住缓存前缀与 SQLite 事实账本」的接力赛。",
        extra_css=extra,
    )


def diag_25_compression_before_after() -> str:
    extra = r"""
    .msg-item {
      font-family: "SF Mono", "Menlo", monospace;
      font-size: 10.5px;
      padding: 6px 9px;
      border-radius: 7px;
      border: 1px solid #CBD5E1;
      background: #FFFFFF;
      line-height: 1.4;
    }
    .m-sys  { background: #DBEAFE; border-color: #60A5FA; color: #1E3A8A; }
    .m-usr  { background: #F0FDF4; border-color: #4ADE80; color: #14532D; }
    .m-ast  { background: #F1F5F9; border-color: #94A3B8; color: #0F172A; }
    .m-tool { background: #FEF3C7; border-color: #FBBF24; color: #78350F; }
    .m-big  { background: #FEE2E2; border-color: #F87171; color: #991B1B; }
    .m-cut  { background: #DCFCE7; border-color: #22C55E; color: #166534; }
    .m-sum  { background: #EDE9FE; border-color: #A78BFA; color: #4C1D95; }
    .pair-box {
      border: 1.5px dashed #0D9488;
      border-radius: 9px;
      padding: 5px;
      background: rgba(13,148,136,0.05);
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .pair-tag {
      font-size: 10px;
      font-weight: 800;
      color: #0F766E;
      text-align: right;
    }
    .tok-meter {
      height: 10px;
      border-radius: 999px;
      background: #E2E8F0;
      overflow: hidden;
      margin-top: 8px;
    }
    .tok-fill { height: 100%; border-radius: 999px; }
    """
    body = """
    <div class="flex" style="align-items:stretch;gap:8px;">
      <!-- Stage 0: Before -->
      <div class="zone t-red" style="flex:1;">
        <div class="zone-title"><div class="zleft"><span class="pill p-red">压缩前</span> 即将爆窗</div><span class="chip c-red">~18,400 tok</span></div>
        <div class="col" style="gap:5px;">
          <div class="msg-item m-sys">[0] system (锁定前缀 · 1,200 tok)</div>
          <div class="msg-item m-usr">[1] user：「排查 build 报错」</div>
          <div class="pair-box">
            <div class="msg-item m-ast">[2] assistant(tool_calls: search)</div>
            <div class="msg-item m-big">[3] tool: <strong>6,800 字旧搜索日志!</strong></div>
            <div class="pair-tag">🔒 原子配对 A</div>
          </div>
          <div class="msg-item m-ast">[4] assistant：「我再看看测试输出」</div>
          <div class="pair-box">
            <div class="msg-item m-ast">[5] assistant(tool_calls: pytest)</div>
            <div class="msg-item m-big">[6] tool: <strong>9,200 字旧堆栈输出!</strong></div>
            <div class="pair-tag">🔒 原子配对 B</div>
          </div>
          <div class="msg-item m-usr">[7] user：「顺便修好 linter」</div>
          <div class="pair-box">
            <div class="msg-item m-ast">[8] assistant(tool_calls: read_file)</div>
            <div class="msg-item m-tool">[9] tool: 最新源码 (900 tok · 保留)</div>
            <div class="pair-tag">🔒 最近配对 C</div>
          </div>
        </div>
        <div class="tok-meter"><div class="tok-fill" style="width:94%;background:#DC2626;"></div></div>
        <div style="font-size:10.5px;color:#991B1B;margin-top:4px;font-weight:700;">窗口占用 94%：再加两轮就报 Context Overflow!</div>
      </div>

      {_arr1}

      <!-- Stage 1: Zero-LLM Prune -->
      <div class="zone t-amber" style="flex:1;">
        <div class="zone-title"><div class="zleft"><span class="pill p-amber">Stage 1</span> 免费裁剪旧工具</div><span class="chip c-amber">~5,600 tok</span></div>
        <div class="col" style="gap:5px;">
          <div class="msg-item m-sys">[0] system (原样不动 · 1,200 tok)</div>
          <div class="msg-item m-usr">[1] user：「排查 build 报错」</div>
          <div class="pair-box">
            <div class="msg-item m-ast">[2] assistant(tool_calls: search)</div>
            <div class="msg-item m-cut">[3] tool: <strong>[pruned: 6,800 chars…]</strong></div>
            <div class="pair-tag">✅ 配对完好</div>
          </div>
          <div class="msg-item m-ast">[4] assistant：「我再看看测试输出」</div>
          <div class="pair-box">
            <div class="msg-item m-ast">[5] assistant(tool_calls: pytest)</div>
            <div class="msg-item m-cut">[6] tool: <strong>[pruned: 9,200 chars…]</strong></div>
            <div class="pair-tag">✅ 配对完好</div>
          </div>
          <div class="msg-item m-usr">[7] user：「顺便修好 linter」</div>
          <div class="pair-box">
            <div class="msg-item m-ast">[8] assistant(tool_calls: read_file)</div>
            <div class="msg-item m-tool">[9] tool: 最新源码 (900 tok · 完整!)</div>
            <div class="pair-tag">✅ 最近 N 条豁免</div>
          </div>
        </div>
        <div class="tok-meter"><div class="tok-fill" style="width:32%;background:#D97706;"></div></div>
        <div style="font-size:10.5px;color:#92400E;margin-top:4px;font-weight:700;">0 次 API 调用！瞬间释放 ~70% 窗口（若已达标直接返回!）</div>
      </div>

      {_arr2}

      <!-- Stage 2: Safe Split + Aux Summary -->
      <div class="zone t-purple" style="flex:1;">
        <div class="zone-title"><div class="zleft"><span class="pill p-purple">Stage 2</span> 安全切分+摘要</div><span class="chip c-purple">~2,900 tok</span></div>
        <div class="col" style="gap:6px;">
          <div class="msg-item m-sys">[0] system (原样保留 · 1,200 tok)</div>
          <div class="msg-item m-sum" style="padding:12px 10px;">
            <strong>[1] user (&lt;compressed_context&gt;)</strong><br>
            由便宜的 <code>aux_model</code> 把旧 [1..6] 折叠成 250 字摘要：<br>
            • 目标：修复 build &amp; linter<br>
            • 已做：已跑 search/pytest，确认根因<br>
            • <strong>若摘要流卡死：</strong>切 fallback_chain 或确定性回退摘要<br>
            • <em>（已与原 [7] user 合并，防止 user→user 违规!）</em>
          </div>
          <div class="pair-box">
            <div class="msg-item m-ast">[2] assistant(tool_calls: read_file)</div>
            <div class="msg-item m-tool">[3] tool: 最新源码 (900 tok · 完整!)</div>
            <div class="pair-tag">✂️ 切分点绝不落在框内！</div>
          </div>
          <div class="card b-red" style="padding:8px 10px;font-size:10.8px;">
            <strong>❌ 反面教材（新手最易写崩）：</strong><br>
            粗暴执行 <code>msgs = [msgs[0]] + msgs[-3:]</code> → 若刚好切到 <code>[6] tool</code> 开头，下一轮 API 立刻报 <strong>HTTP 400: orphan tool message</strong>！
          </div>
        </div>
        <div class="tok-meter"><div class="tok-fill" style="width:16%;background:#7C3AED;"></div></div>
        <div style="font-size:10.5px;color:#5B21B6;margin-top:4px;font-weight:700;">窗口回落到 16%：角色交替 100% 合法，可继续再跑几十轮！</div>
      </div>
    </div>
    """
    body = body.replace("{_arr1}", _arrow_r("0 成本")).replace("{_arr2}", _arrow_r("仍超限"))
    return wrap_sheet(
        "消息数组 messages[] 两阶段压缩前后可视化对比图",
        "用真实数组下标带你看懂：为什么「先免费剪旧工具、再安全切分摘要」不会像粗暴滑动窗口那样报 400？",
        "FIG 25 · COMPRESSION DIFF",
        body,
        "记住一条死规矩：任何裁剪或压缩都把 assistant(tool_calls) + 对应的 tool 消息当成「焊死的连体婴」，绝不能从中间一刀切开。",
        extra_css=extra,
    )


def diag_26_file_editing_guardrails() -> str:
    body = """
    <div class="zone t-amber">
      <div class="zone-title"><div class="zleft"><span class="pill p-amber">PART A</span> Code Agent 文件精准编辑流水线（tools/builtin/files/ · 14 个子模块）</div><span class="chip c-amber">防错改 · 防覆盖 · 实时语法反馈</span></div>
      <div class="flex" style="align-items:stretch;gap:4px;">
        <div class="card b-slate" style="flex:1;"><div class="card-h"><span class="num n-slate">1</span>读基线</div><div class="card-b"><code>native.py</code> / <code>extract.py</code><br>支持 PDF/Office 提取与行号切片</div></div>
        {_arr}
        <div class="card b-red" style="flex:1;"><div class="card-h"><span class="num n-red">2</span>过期账本</div><div class="card-b"><code>state.py</code><br><strong>staleness ledger</strong>：记录读时哈希，防止静默覆盖用户刚改的新代码！</div></div>
        {_arr}
        <div class="card b-amber" style="flex:1.15;"><div class="card-h"><span class="num n-amber">3</span>补丁解析与容错</div><div class="card-b">• <code>v4a.py</code> (606 行)：Codex 风格多文件补丁<br>• <code>fuzzy.py</code> (913 行)：空白/缩进模糊匹配<br>• <code>escapes.py</code>：转义漂移自愈</div></div>
        {_arr}
        <div class="card b-purple" style="flex:1;"><div class="card-h"><span class="num n-purple">4</span>写入守卫</div><div class="card-b"><code>guards.py</code><br>路径边界、二进制文件保护、危险路径拒绝写入</div></div>
        {_arr}
        <div class="card b-green" style="flex:1;"><div class="card-h"><span class="num n-green">5</span>即时体检</div><div class="card-b"><code>lint.py</code><br>改完立刻跑语法/LSP 诊断，把错误直接喂回下一轮修复！</div></div>
      </div>
      <div class="card mt10" style="font-size:11.5px;background:#FFFBEB;border-color:#FCD34D;">
        <strong>为什么还专门有个 <code>tracking.py</code>？</strong> 模型经常忘了自己刚读过某个文件，反复全文 <code>read_file</code> 烧 Token。<code>tracking.py</code> 记录阅读去重与分页覆盖率，让「该读没读、重复瞎读」都被温和提示纠偏！此外 <code>__init__.py</code> 采用 PEP 562 惰性导出，import 工具库模块不会误触发注册副作用。
      </div>
    </div>

    <div class="zone t-red mt14">
      <div class="zone-title"><div class="zleft"><span class="pill p-red">PART B</span> 纯函数工具循环护栏（agent/tool_guardrails.py · 820 行）</div><span class="chip c-red">side-effect free controller</span></div>
      <div class="grid g3" style="gap:12px;">
        <div class="card b-red">
          <div class="card-h">检测器 1：连续相同调用</div>
          <div class="card-b">
            阈值：<code>STALL_GUARD_IDENTICAL_CALL_THRESHOLD = 3</code><br>
            <div class="mt8">允许模型「复查 1 次」确认状态，但第 3 次返回完全相同的 <code>(tool, args, result)</code> 立刻触发警告！</div>
          </div>
        </div>
        <div class="card b-purple">
          <div class="card-h">检测器 2：A,B,A,B 周期死循环</div>
          <div class="card-b">
            真实漏洞：模型交替调 <code>search → read → search → read</code>，单次连续计数每次都被清零！<br>
            <div class="mt8">Hermes 移植了整批周期检测（来自 oh-my-pi#10521），抓住 2~4 步循环团伙。</div>
          </div>
        </div>
        <div class="card b-green">
          <div class="card-h">温和纠偏 + 合法豁免</div>
          <div class="card-b">
            • <strong>不直接杀死回合！</strong>在 <code>tool</code> 返回体里注入 <code>steer</code> 提示：「你已重复 N 次，必须换思路或直接作答！」（预算作最终兜底）<br>
            • <strong>轮询工具豁免：</strong><code>process_manage</code>、<code>*_get_result</code>、<code>*_poll</code> 天生就会同参轮询，绝不误伤。
          </div>
        </div>
      </div>
      <div class="card mt10" style="font-size:11.2px;background:#FEF2F2;border-color:#FCA5A5;">
        <strong>幂等工具白名单（<code>IDEMPOTENT_TOOL_NAMES</code>）：</strong><code>read_file</code>、<code>search_files</code>、<code>web_search</code>、<code>session_search</code>、<code>skill_view</code>、<code>browser_snapshot</code>、<code>tool_search</code> 等无副作用查询工具，只会被「无进展检测器」提醒，而不会触发危险副作用拦截！
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "Code Agent 文件精准编辑流水线与工具循环护栏",
        "为什么顶级 Code Agent 很少改错文件、覆盖你的新代码，或者卡在 read→search→read 死循环里？",
        "FIG 26 · CODE EDIT & GUARDRAILS",
        body,
        "改代码前锁「过期基线」，改代码后给「即时语法体检」，发现死循环时「先在工具返回里温和纠偏，再用预算做最后兜底」。",
    )


def diag_27_browser_cua_rl() -> str:
    body = """
    <div class="grid g3" style="gap:14px;">
      <!-- Col 1: Browser Runtime -->
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft"><span class="pill p-blue">A</span> 浏览器运行时（browser_use_cli.py）</div></div>
        <div class="card b-blue">
          <div class="card-h">5 级 CDP 端点解析链</div>
          <div class="card-b" style="line-height:1.6;">
            <span class="num n-blue" style="width:18px;height:18px;font-size:10px;">1</span> 运维 <code>BU_CDP_*</code> 环境变量<br>
            <span class="num n-blue" style="width:18px;height:18px;font-size:10px;">2</span> 显式 CDP 覆盖（<code>/browser connect</code> &gt; env &gt; yaml）<br>
            <span class="num n-blue" style="width:18px;height:18px;font-size:10px;">3</span> 混合模式 <code>::local</code> 边车<br>
            <span class="num n-blue" style="width:18px;height:18px;font-size:10px;">4</span> 云端浏览器（失败回退本地并打标）<br>
            <span class="num n-blue" style="width:18px;height:18px;font-size:10px;">5</span> 本地引擎（Chromium 或显式 Lightpanda）
          </div>
        </div>
        <div class="card b-red mt10">
          <div class="card-h">崩溃孤儿进程收割机</div>
          <div class="card-b">每次启动 Chromium 都记录 <code>pid + start_time + --user-data-dir</code>；下次启动自动扫描并精准回收崩溃残留浏览器，防服务器内存被僵尸 Chrome 吃光！</div>
        </div>
      </div>

      <!-- Col 2: Computer Use -->
      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft"><span class="pill p-teal">B</span> 桌面操控（tools/computer_use/）</div></div>
        <div class="card b-teal">
          <div class="card-h">20 个模块化文件</div>
          <div class="card-b">
            <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px;">
              <span class="chip c-teal">native_ax.py</span>
              <span class="chip c-teal">observation.py</span>
              <span class="chip c-teal">permissions.py</span>
              <span class="chip c-teal">program_worker.py</span>
              <span class="chip c-teal">capture_hints.py</span>
              <span class="chip c-teal">cua_backend_*</span>
            </div>
            <div class="mt8"><strong>关键设计：</strong>除了像素截图，优先结合 <strong>原生无障碍树（<code>native_ax.py</code>）</strong> 定位按钮与文本，大幅降低视觉 Token 消耗并提升点击准确率。</div>
          </div>
        </div>
        <div class="card b-amber mt10">
          <div class="card-h">权限与会话隔离</div>
          <div class="card-b"><code>permissions.py</code> 管理桌面操控授权；<code>cua_backend_daemon.py</code> 与 <code>device.py</code> 保证输入操作严格路由到目标机器。</div>
        </div>
      </div>

      <!-- Col 3: RL Trajectory Pipeline -->
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft"><span class="pill p-purple">C</span> 轨迹生成与 RL 训练闭环</div></div>
        <div class="card b-purple">
          <div class="card-h">batch_runner.py (1,028 行)</div>
          <div class="card-b">大规模并发生成带工具调用的真实 Agent 轨迹，内置断点续跑（checkpointing），可一键导出 ShareGPT 等标准微调格式。</div>
        </div>
        <div class="card b-purple mt10">
          <div class="card-h">trajectory_compressor.py (868 行)</div>
          <div class="card-b">专门压缩超长多轮轨迹以适应开源模型微调/RL 训练窗口，并无缝对接 Nous 自研的 <strong>Atropos</strong> 强化学习框架。</div>
        </div>
        <div class="card b-green mt10" style="background:#DCFCE7;">
          <div class="card-b"><strong>飞轮效应：</strong>Agent 运行 → 收集真实成功轨迹 → 压缩清洗 → 微调下一代开源工具调用模型！</div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="card-b"><strong>为什么要把这三块也补进你的 Agent 知识版图？</strong>因为它们展示了 Hermes 不同于普通 CLI 编码器的三大外延能力：<strong>能上网（Browser CDP）</strong>、<strong>能操控桌面 GUI（Computer Use）</strong>、<strong>能反哺下一代模型训练（Batch + Trajectory Compressor）</strong>。</div>
    </div>
    """
    return wrap_sheet(
        "生态三大外延：浏览器 CDP 路由、Computer Use 与 RL 轨迹工程",
        "Hermes 如何从「只会读写代码的 CLI」进化为「能上网、能点桌面、还能生产训练数据」的通用平台",
        "FIG 27 · BROWSER, CUA & RL",
        body,
        "核心内核保持克制，重能力通过清晰边界挂在外延：浏览器重「防僵尸与路由」、桌面重「无障碍树 + 授权」、训练重「轨迹采集与压缩」。",
    )


def diag_28_tui_jsonrpc() -> str:
    body = """
    <div class="grid" style="grid-template-columns: 1fr 1.25fr 1fr; gap:12px; align-items:stretch;">
      <!-- Left: 3 Consumers -->
      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft">三大 UI 消费者（只管渲染屏）</div></div>
        <div class="col" style="gap:9px;">
          <div class="card b-slate"><div class="card-h">Terminal TUI（<code>ui-tui/</code>）</div><div class="card-b">Node + Ink 终端框架，通过 <code>gateway_bootstrap.py</code> 拿一次性票据接入。</div></div>
          <div class="card b-slate"><div class="card-h">Electron Desktop（<code>apps/desktop/</code>）</div><div class="card-b">经 <code>JsonRpcGatewayClient</code> 连接本地 / SSH / 云端网关。</div></div>
          <div class="card b-slate"><div class="card-h">Web Dashboard <code>/chat</code></div><div class="card-b">通过 <code>HERMES_TUI_GATEWAY_URL</code> 直连同一协议，零第二套 UI 逻辑。</div></div>
          <div class="card b-blue"><div class="card-h">IDE 接入（<code>acp_adapter/</code>）</div><div class="card-b">21 个文件实现 Agent Client Protocol，把同一套编辑审批/流式事件交给编辑器。</div></div>
        </div>
      </div>

      <!-- Center: Wire Protocol -->
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">双向 JSON-RPC 线协议（WebSocket / stdio）</div><span class="chip c-blue">hermes-gateway-v1</span></div>
        <div class="col" style="gap:9px;">
          <div class="card b-blue">
            <div class="card-h">① Client → Server（方法调用）</div>
            <div class="card-b"><code>methods_*.py</code> 表驱动分发（配置/补全/浏览器/中继），无 <code>if method ==</code> 阶梯。</div>
          </div>
          <div class="card b-teal">
            <div class="card-h">② Server → Client（事件推送）</div>
            <div class="card-b"><code>event_publisher.py</code> + <code>event_replay.py</code>：流式文本、工具状态、进度增量。</div>
          </div>
          <div class="card b-red">
            <div class="card-h">③ Server → Client（阻塞反向请求!）</div>
            <div class="card-b"><code>server_requests.py</code>：Agent 需要问用户 <code>approval / clarify / sudo / secret / vault.*</code> 时，发出带 <strong><code>srq-&lt;n&gt;</code></strong> ID 的反向请求并阻塞等待回包！<br>
            <div class="mt8">• <strong>断线重连不丢弹窗：</strong><code>open_requests(sid)</code> 在 <code>session.resume</code> 时重放未决问题！<br>• <strong>能力协商防卡死：</strong>客户端握手声明 <code>{server_requests: true}</code>，旧客户端直接快速失败而非干等超时。</div></div>
          </div>
        </div>
      </div>

      <!-- Right: Owner & Contract Gen -->
      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft">共享宿主与单一契约源</div></div>
        <div class="col" style="gap:9px;">
          <div class="card b-teal">
            <div class="card-h">Profile 共享 Gateway Owner</div>
            <div class="card-b"><code>hermes gateway run</code>（按需拉起、空闲退出）。Ink 绝不拉起私有子 Agent，始终附着在同一个 Owner 上，保证多窗口状态唯一！</div>
          </div>
          <div class="card b-purple">
            <div class="card-h">Python → TS 契约代码生成</div>
            <div class="card-b"><code>tui_gateway/contracts/</code><br>每个方法/请求/事件都是一个 <strong>Pydantic 模型（<code>extra="forbid"</code>）</strong>。<br><div class="mt8">未知字段立刻报 <code>4000</code> + 键路径，并自动生成 TypeScript 类型，前后端永远不会「改了字段忘了同步」。</div></div>
          </div>
          <div class="card b-green" style="font-size:11px;">
            <strong>极简职责划分：</strong><br>TypeScript 只拥有「屏幕像素」，Python 拥有「会话、工具、模型、斜杠逻辑」。
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "一核三端双向 JSON-RPC 架构：tui_gateway/ 如何统一驱动 TUI、Desktop 与 Web",
        "解析容易被忽视的工程亮点：服务端反向请求审批（srq-&lt;n&gt;）、断线重连重放与 Python→TS 强类型契约生成",
        "FIG 28 · BIDIRECTIONAL JSON-RPC",
        body,
        "多端一致性的秘密不是写三个差不多的后端，而是用一份「Python Pydantic 强契约 + 双向 JSON-RPC」把所有 UI 降级为纯渲染终端。",
    )


def diag_29_mini_hermes_evolution() -> str:
    body = """
    <div class="zone t-green">
      <div class="zone-title"><div class="zleft">从 30 行裸循环到完整 Mini-Hermes：新手友好的 7 步渐进构建路线（Ch.12 配套）</div><span class="chip c-green">每一步都解决一个具体痛点</span></div>
      <div class="grid g4" style="gap:10px;">
        <div class="card b-slate"><div class="card-h"><span class="num n-slate">0</span>30 行裸循环</div><div class="card-b"><strong>能跑通：</strong><code>while</code> + 调 API + 执行函数 + append 结果。<br><span style="color:#DC2626;">痛点：</span>换模型就改代码、工具无校验。</div></div>
        <div class="card b-blue"><div class="card-h"><span class="num n-blue">1</span>协议抽象 + 注册表</div><div class="card-b"><strong>加：</strong><code>ProviderProfile</code> + <code>ToolRegistry</code>。<br><span style="color:#0F766E;">收益：</span>任意 OpenAI 兼容模型即插即用，出错截断 2048 字符。</div></div>
        <div class="card b-amber"><div class="card-h"><span class="num n-amber">2</span>安全文件 + 终端</div><div class="card-b"><strong>加：</strong>单匹配 <code>patch_file</code> + 路径防逃逸 + 超时终止。<br><span style="color:#0F766E;">收益：</span>安全变身可用 Code Agent。</div></div>
        <div class="card b-blue"><div class="card-h"><span class="num n-blue">3</span>缓存锁 + 两阶段压缩</div><div class="card-b"><strong>加：</strong>SHA-256 指纹 + 剪旧工具 + 安全切分摘要。<br><span style="color:#0F766E;">收益：</span>省 80% 账单且长对话不爆窗。</div></div>
        <div class="card b-purple"><div class="card-h"><span class="num n-purple">4</span>SQLite WAL + FTS5</div><div class="card-b"><strong>加：</strong>会话表 + Prompt 哈希去重 + 全文触发器。<br><span style="color:#0F766E;">收益：</span>关机不丢记录，跨会话秒搜。</div></div>
        <div class="card b-purple"><div class="card-h"><span class="num n-purple">5</span>Memory + SKILL 闭环</div><div class="card-b"><strong>加：</strong><code>USER.md</code>/<code>MEMORY.md</code> + <code>SKILL.md</code> 全文读取。<br><span style="color:#0F766E;">收益：</span>踩过的坑下次不再踩。</div></div>
        <div class="card b-red"><div class="card-h"><span class="num n-red">6</span>韧性护栏与控场</div><div class="card-b"><strong>加：</strong><code>/steer</code> 队列 + 宽限轮 + 重复熔断 + 角色校验。<br><span style="color:#0F766E;">收益：</span>不死循环、不半途报错。</div></div>
        <div class="card b-green"><div class="card-h"><span class="num n-green">7</span>子代理 + 双模式 CLI</div><div class="card-b"><strong>加：</strong>隔离 <code>leaf</code> 子代理 + <code>--demo</code> + 11 项单测。<br><span style="color:#15803D;">成果：</span>零依赖可运行的完整框架！</div></div>
      </div>
    </div>

    <div class="grid g2 mt14" style="gap:14px;">
      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft">模式 A：<code>--mode code</code>（Code Agent 专精配置）</div></div>
        <div class="card b-amber"><div class="card-b">
          <strong>暴露工具集：</strong><code>read_file</code> · <code>patch_file</code> · <code>write_file</code> · <code>search_files</code> · <code>run_terminal</code> · <code>skill_manage</code><br>
          <strong>核心准则：</strong>先定位根因 → 最小精确补丁 → 跑测试验证 → 沉淀修复技能。
        </div></div>
      </div>
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">模式 B：<code>--mode general</code>（通用自治助理配置）</div></div>
        <div class="card b-purple"><div class="card-b">
          <strong>暴露工具集：</strong><code>search_files</code> · <code>read_file</code> · <code>memory_manage</code> · <code>skill_manage</code> · <code>session_search</code> · <code>delegate_task</code><br>
          <strong>核心准则：</strong>记偏好 → 搜历史 → 派子代理吸收噪音 → 写长期记忆。
        </div></div>
      </div>
    </div>
    """
    return wrap_sheet(
        "从 30 行裸循环到完整 Mini-Hermes：7 步渐进演进路线图",
        "不用一次吞下 1,000 行代码——按痛点逐级叠加能力，每加一层都能立刻看见它解决了什么真实事故",
        "FIG 29 · 7-STAGE EVOLUTION",
        body,
        "学会造 Agent 最好的方法就是「先让 30 行跑起来，再亲自撞上一次爆窗/死循环/丢记忆，然后逐层装上对应的安全护甲」。",
    )


DIAGRAMS_PART3 = [
    ("24-e2e-task-swimlane.png", diag_24_e2e_swimlane),
    ("25-compression-before-after.png", diag_25_compression_before_after),
    ("26-file-editing-and-guardrails.png", diag_26_file_editing_guardrails),
    ("27-browser-cua-and-rl-pipeline.png", diag_27_browser_cua_rl),
    ("28-tui-jsonrpc-bidirectional.png", diag_28_tui_jsonrpc),
    ("29-mini-hermes-7-stage-evolution.png", diag_29_mini_hermes_evolution),
]
