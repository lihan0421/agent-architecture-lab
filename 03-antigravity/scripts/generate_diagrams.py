#!/usr/bin/env python3
"""Render all 18 crisp 2x Retina PNG diagrams for the Google Antigravity deep dive.

Uses shared/diagram_kit.py with sequential execution (max_workers=1) to avoid Chrome contention.
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # 03-antigravity/
SHARED = ROOT.parent / "shared"
OUT_DIR = ROOT / "assets" / "diagrams"
sys.path.insert(0, str(SHARED))

from diagram_kit import render_html_to_png, wrap_raw_page, wrap_sheet  # noqa: E402

SRC_TAG = "antigravity.google/docs · App v2.43.0 · CLI v1.5.30 · SDK v0.1.24"

# Purple/Indigo accent override matching Antigravity brand accent
AGY_CSS = """
.hdr-bar { background: linear-gradient(180deg, #4C1D95 0%, #7C3AED 55%, #06B6D4 100%) !important; }
.hdr-badge { background: #F5F3FF !important; color: #5B21B6 !important; border-color: #C4B5FD !important; }
.takeaway { background: linear-gradient(90deg, #1E1B4B 0%, #312E81 60%, #0F172A 100%) !important; }
.takeaway .tk-tag { color: #C4B5FD !important; }
"""


def d00_cover() -> str:
    extra_css = """
    .cover {
      width: 1440px;
      padding: 64px 72px 58px;
      background:
        radial-gradient(circle at 86% 18%, rgba(124, 58, 237, 0.42) 0%, rgba(124, 58, 237, 0.0) 44%),
        radial-gradient(circle at 12% 88%, rgba(6, 182, 212, 0.28) 0%, rgba(6, 182, 212, 0.0) 45%),
        linear-gradient(135deg, #0B1026 0%, #171238 48%, #0E172A 100%);
      color: #F8FAFC;
      position: relative;
      overflow: hidden;
    }
    .cover-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 44px; }
    .c-pill {
      display: inline-flex; align-items: center; gap: 8px;
      padding: 9px 20px; border-radius: 999px;
      background: rgba(124, 58, 237, 0.22); border: 1.5px solid rgba(167, 139, 250, 0.55);
      color: #DDD6FE; font-size: 14px; font-weight: 700; letter-spacing: 0.7px;
    }
    .c-ver {
      font-family: "SF Mono", "JetBrains Mono", monospace; font-size: 14px; color: #CBD5E1;
      padding: 8px 18px; border-radius: 10px;
      background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(148, 163, 184, 0.3);
    }
    .c-kicker {
      font-size: 15px; font-weight: 800; letter-spacing: 2.2px; color: #67E8F9;
      margin-bottom: 16px; text-transform: uppercase;
    }
    .c-title {
      font-size: 56px; font-weight: 900; line-height: 1.18; letter-spacing: -0.8px;
      color: #FFFFFF; margin-bottom: 22px;
    }
    .c-title .hl {
      background: linear-gradient(90deg, #C4B5FD 0%, #67E8F9 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .c-desc {
      font-size: 20px; line-height: 1.62; color: #CBD5E1; max-width: 1120px; margin-bottom: 28px;
    }
    .c-desc strong { color: #FCD34D; font-weight: 800; }
    .c-tags { display: flex; flex-wrap: wrap; gap: 11px; margin-bottom: 34px; }
    .c-tag {
      padding: 8px 16px; border-radius: 999px; font-size: 13.5px; font-weight: 600;
      color: #E2E8F0; background: rgba(30, 41, 59, 0.72); border: 1px solid rgba(148, 163, 184, 0.3);
    }
    .c-line { height: 1px; background: linear-gradient(90deg, rgba(167,139,250,0.45), rgba(103,232,249,0.22), rgba(255,255,255,0.06)); margin-bottom: 26px; }
    .c-stats { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 16px; }
    .c-stat {
      background: rgba(15, 23, 42, 0.62); border: 1px solid rgba(148, 163, 184, 0.25);
      border-radius: 14px; padding: 18px 20px;
    }
    .c-stat .v { font-size: 32px; font-weight: 900; color: #FCD34D; line-height: 1.15; }
    .c-stat .k { font-size: 13px; color: #CBD5E1; margin-top: 6px; }
    """
    body = """
    <div class="cover">
      <div class="cover-top">
        <div class="c-pill">🪐 PUBLIC ARCHITECTURE DEEP DIVE &amp; BUILD GUIDE</div>
        <div class="c-ver">App v2.43.0 · CLI v1.5.30 · IDE v2.10.0 · SDK v0.1.24 · 2026.12</div>
      </div>
      <div class="c-kicker">FROM AGENT-FIRST PLATFORM TO YOUR OWN HARNESS</div>
      <div class="c-title">一文读懂 Google Antigravity 架构设计：<br>公开机制拆解与<span class="hl">手搓实战</span></div>
      <div class="c-desc">
        基于 100% 官方公开文档与开源 Python SDK 的工程级拆解教程：深入剖析多端 Agent-First 平台架构、
        Orchestrator 双模型编排、Artifacts 透明审阅流、5 层定制发现与渐进披露、MCP Apps 交互式 UI、
        内置浏览器验证闭环、Dynamic Workflows / Swarm 多智能体协作，并附带纯标准库可运行的 <strong>Mini-Antigravity</strong> 实战框架。
      </div>
      <div class="c-tags">
        <span class="c-tag">App / Mobile / Web / CLI / IDE / SDK</span>
        <span class="c-tag">Orchestrator 双模型协作</span>
        <span class="c-tag">Artifacts &amp; Walkthrough 审阅</span>
        <span class="c-tag">5 层发现 + 20K 渐进披露</span>
        <span class="c-tag">MCP Apps + 内置浏览器闭环</span>
        <span class="c-tag">/run-workflow &amp; /swarm 编排</span>
        <span class="c-tag">Deny &gt; Ask &gt; Allow + 原生沙箱</span>
      </div>
      <div class="c-line"></div>
      <div class="c-stats">
        <div class="c-stat"><div class="v">10 章</div><div class="k">含序言 11 篇 · 由浅入深精讲</div></div>
        <div class="c-stat"><div class="v">18 张</div><div class="k">2x Retina 高清架构图解</div></div>
        <div class="c-stat"><div class="v">24,000+</div><div class="k">纯汉字白话精讲 · 含 JSON/代码</div></div>
        <div class="c-stat"><div class="v">6 模块</div><div class="k">零依赖可跑 Mini-Antigravity</div></div>
        <div class="c-stat"><div class="v">13 项</div><div class="k">自动化行为契约测试全绿通过</div></div>
      </div>
    </div>
    """
    return wrap_raw_page(body, extra_css=extra_css)


def d01_panorama() -> str:
    body = """
    <div class="zone t-purple">
      <div class="zone-title"><div class="zleft">🚀 六大产品表层（Multi-Surface Agent-First Platform）</div><span class="pill p-purple">共享同一套 Agent Harness</span></div>
      <div class="grid g3">
        <div class="card b-purple">
          <div class="card-h"><span class="num n-purple">1</span>Antigravity App <span class="chip c-purple">v2.43.0</span></div>
          <div class="card-b">独立桌面指挥中心（原 Agent Manager 演进）：左侧项目与 Automations 导航栏、中间时间线式验证流、右侧 Overview（Review / Files / Terminal / Plugins / Artifacts）与<strong>内置浏览器</strong>。</div>
        </div>
        <div class="card b-blue">
          <div class="card-h"><span class="num n-blue">2</span>Antigravity CLI <span class="chip c-blue">agy v1.5.30</span></div>
          <div class="card-b">键盘优先终端客户端，支持 SSH/tmux 远程开发机；含 <code>/btw</code> 非阻塞侧问、Swarm TUI 看板、以及 <code>agy --hub</code> 一键启动本地 <code>localhost:4400</code> 可视化 Web 工作台。</div>
        </div>
        <div class="card b-teal">
          <div class="card-h"><span class="num n-teal">3</span>IDE + 7 大编辑器扩展 <span class="chip c-teal">IDE v2.10.0</span></div>
          <div class="card-b">独立 Antigravity IDE 及 7 款扩展：<strong>VS Code</strong> (1.14)、<strong>Visual Studio</strong>、<strong>Eclipse</strong>、<strong>JetBrains</strong>、<strong>Android Studio</strong>、<strong>Zed</strong>、<strong>Xcode</strong>；通过 ACP 协议接入原生 AI 面板。</div>
        </div>
        <div class="card b-amber">
          <div class="card-h"><span class="num n-amber">4</span>Antigravity Mobile <span class="chip c-amber">Android/iOS</span></div>
          <div class="card-b">原生移动 App（含折叠屏/iPad 双栏分屏）：随时随地处理 <strong>Needs you</strong> 审批队列、查看统一 Diff 与交互式预览，并支持 <code>Take control</code> 接管远程浏览器登录。</div>
        </div>
        <div class="card b-green">
          <div class="card-h"><span class="num n-green">5</span>Antigravity Web <span class="chip c-green">Cloud Remote</span></div>
          <div class="card-b"><code>antigravity.google.com</code> 零安装云端工作区：挂载 GitHub 仓库与 Google Drive 资源，运行隔离的 Remote Agents 与定时 Automations。</div>
        </div>
        <div class="card b-slate">
          <div class="card-h"><span class="num n-slate">6</span>Python SDK <span class="chip">v0.1.24</span></div>
          <div class="card-b">开源 <code>google-antigravity</code> 库（Apache-2.0），通过本地 WebSocket 驱动 Go <code>localharness</code>，嵌入自定义工具、<code>policy</code> 策略、<code>workflows</code> 与 OTel 观测。</div>
        </div>
      </div>
    </div>

    <div class="arr-d">▼ 统一复用底层共享引擎与开放标准（一次定制，多端同步） ▼</div>

    <div class="grid g4">
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">🧠 推理与编排层</div></div>
        <div class="card-b">
          <ul>
            <li>Gemini Neon / Carbon / Argon</li>
            <li>Gemini Helium / Hydrogen</li>
            <li>Claude Sonnet 5.5 / Opus 5.5</li>
            <li><strong>Orchestrator</strong> 双模型协作</li>
          </ul>
        </div>
      </div>
      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft">📄 透明协作层</div></div>
        <div class="card-b">
          <ul>
            <li>Implementation Plan 审批门</li>
            <li>实时 Task Checklist 进度</li>
            <li>Review Changes 统一 Diff</li>
            <li>Walkthrough + 截图/录屏</li>
          </ul>
        </div>
      </div>
      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft">🧩 扩展与生态层</div></div>
        <div class="card-b">
          <ul>
            <li>5 层定制发现 + Manifest</li>
            <li>Rules / Skills / Plugins</li>
            <li>Hooks / Sidecars (cron)</li>
            <li>MCP + MCP Apps (<code>ui://</code>)</li>
          </ul>
        </div>
      </div>
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">🛡️ 安全与隔离层</div></div>
        <div class="card-b">
          <ul>
            <li>Workspace Trust 受限模式</li>
            <li>OS 原生 Terminal Sandbox</li>
            <li><code>Deny &gt; Ask &gt; Allow</code> 引擎</li>
            <li>Trusted CLI 凭据隔离</li>
          </ul>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "01 · Google Antigravity 全景图：Agent-First 多端平台架构",
        "从单一 IDE 插件进化为桌面、终端、移动端、云端、7 大 IDE 扩展与 Python SDK 共享内核的多端智能体平台",
        "全景总览",
        body,
        "Antigravity 的核心并非“编辑器侧边栏聊天框”，而是一套共享底层 Harness 与定制生态的多端智能体指挥系统。",
        SRC_TAG,
        AGY_CSS,
    )


def d02_e2e_swimlane() -> str:
    extra = AGY_CSS + """
    .lane { display: grid; grid-template-columns: 112px repeat(6, minmax(0, 1fr)); gap: 8px; align-items: stretch; margin-bottom: 10px; }
    .lane-lbl {
      border-radius: 10px; padding: 10px 8px; font-size: 11.5px; font-weight: 800;
      display: flex; align-items: center; justify-content: center; text-align: center; line-height: 1.3;
    }
    .step-box {
      background: #FFFFFF; border: 1.25px solid #CBD5E1; border-radius: 9px; padding: 8px 9px;
      font-size: 11px; line-height: 1.38; color: #1E293B;
    }
    .step-box .sh { font-weight: 800; font-size: 11.5px; margin-bottom: 3px; display: flex; align-items: center; gap: 5px; }
    .step-box.empty { background: transparent; border: 1px dashed #E2E8F0; color: #94A3B8; display: flex; align-items: center; justify-content: center; font-size: 10px; }
    .phase-bar { display: grid; grid-template-columns: 112px repeat(6, minmax(0, 1fr)); gap: 8px; margin-bottom: 8px; }
    .ph {
      text-align: center; font-size: 11px; font-weight: 800; padding: 5px 6px; border-radius: 7px;
      background: #1E293B; color: #F8FAFC;
    }
    """
    body = """
    <div class="phase-bar">
      <div></div>
      <div class="ph">Phase A · 发现与理解</div>
      <div class="ph">Phase B · 计划与审批</div>
      <div class="ph">Phase C · 实施与守护</div>
      <div class="ph">Phase D · 单测与重试</div>
      <div class="ph">Phase E · 浏览器验证</div>
      <div class="ph">Phase F · 交付与复盘</div>
    </div>

    <div class="lane">
      <div class="lane-lbl" style="background:#DBEAFE;color:#1E3A8A;">👤 用户 / 审阅者</div>
      <div class="step-box"><div class="sh"><span class="num n-blue">1</span>下发任务</div>输入自然语言或 <code>/plan</code> 目标与约束</div>
      <div class="step-box" style="border-color:#7C3AED;background:#F5F3FF;"><div class="sh"><span class="num n-purple">4</span>批注与 Proceed</div>行内评论修订范围，点击 <strong>Proceed</strong> 放行</div>
      <div class="step-box empty">异步推进 · 免盯屏</div>
      <div class="step-box"><div class="sh"><span class="num n-amber">8</span>必要时审批</div>仅对越出沙箱/高危权限响应 <code>Ask</code></div>
      <div class="step-box empty">实时观察光标准备</div>
      <div class="step-box" style="border-color:#16A34A;background:#F0FDF4;"><div class="sh"><span class="num n-green">12</span>审阅收尾</div>查看 Diff 与 <code>walkthrough.md</code> 验收或批注追测</div>
    </div>

    <div class="lane">
      <div class="lane-lbl" style="background:#EDE9FE;color:#5B21B6;">🧠 Planner 模型</div>
      <div class="step-box"><div class="sh"><span class="num n-purple">2</span>只读探索</div>加载 5 层规则与技能索引，只读检查代码</div>
      <div class="step-box"><div class="sh"><span class="num n-purple">3</span>产出计划 Artifact</div>生成 <code>implementation_plan.md</code> 与 <code>replan_if</code></div>
      <div class="step-box empty">移交执行</div>
      <div class="step-box"><div class="sh"><span class="num n-red">7</span>失败回交重规划</div>连续失败 2 次或遇歧义自动接回修订</div>
      <div class="step-box empty">等待验证汇总</div>
      <div class="step-box"><div class="sh"><span class="num n-purple">11</span>撰写 Walkthrough</div>汇总改动、测试输出、截图形成报告</div>
    </div>

    <div class="lane">
      <div class="lane-lbl" style="background:#CCFBF1;color:#115E59;">⚡ Executor 模型</div>
      <div class="step-box empty">未启动</div>
      <div class="step-box empty">等待审批门放行</div>
      <div class="step-box"><div class="sh"><span class="num n-teal">5</span>快步改动代码</div>Gemini Helium/Hydrogen 执行检索与文件编辑</div>
      <div class="step-box"><div class="sh"><span class="num n-teal">6</span>跑构建与单测</div>在 OS 原生沙箱内执行构建与单元测试</div>
      <div class="step-box"><div class="sh"><span class="num n-teal">9</span>派发验证子代理</div>调用隔离上下文的 <code>browser</code> 子代理</div>
      <div class="step-box empty">任务完成</div>
    </div>

    <div class="lane">
      <div class="lane-lbl" style="background:#FEE2E2;color:#991B1B;">🛡️ 安全与验证层</div>
      <div class="step-box empty">检查 Workspace Trust</div>
      <div class="step-box empty">保留反馈门锁</div>
      <div class="step-box" style="border-color:#DC2626;background:#FEF2F2;"><div class="sh"><span class="num n-red">5b</span>Hook &amp; Policy</div><code>PreToolUse</code> 拦截高危参数；<code>Deny&gt;Ask&gt;Allow</code></div>
      <div class="step-box"><div class="sh"><span class="num n-amber">6b</span>Terminal Sandbox</div>Seatbelt / Namespaces / AppContainer 隔离</div>
      <div class="step-box" style="border-color:#0D9488;background:#F0FDFA;"><div class="sh"><span class="num n-teal">10</span>内置浏览器核验</div>检查 DOM/控制台/网络/截图；隔离支付与登录页</div>
      <div class="step-box empty">记录审计轨迹</div>
    </div>
    """
    return wrap_sheet(
        "02 · Antigravity 端到端 12 步泳道图（Plan → Execute → Browser Verify → Walkthrough）",
        "把人类注意力从“逐条盯梢工具调用”解放到“计划审批 + 最终证据验收”两个关键里程碑",
        "端到端闭环",
        body,
        "先只读探索再出计划，审批放行后快模型推进，遇阻回交大盘手重规划，最终靠浏览器与单测证据闭环交付。",
        SRC_TAG,
        extra,
    )


def d03_orchestrator_dual() -> str:
    body = """
    <div class="grid g3" style="align-items:stretch;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">🧠 Planner（Orchestrator Model）</div><span class="pill p-purple">规划 &amp; 复核</span></div>
        <div class="card b-purple">
          <div class="card-h">候选大模型</div>
          <div class="card-b">
            <ul>
              <li><strong>Gemini Neon</strong>（默认 · 512K · 支持 Extra）</li>
              <li><strong>Gemini Carbon</strong>（深度架构与并发排障）</li>
              <li><strong>Gemini Argon</strong>（Enterprise 专属）</li>
              <li><strong>Claude Opus 5.5</strong>（thinking）</li>
            </ul>
          </div>
        </div>
        <div class="card b-slate mt10">
          <div class="card-h">核心职责</div>
          <div class="card-b">
            <ul>
              <li>只读探索代码库与依赖拓扑</li>
              <li>编写结构化计划与 <code>replan_if</code> 触发器</li>
              <li>纯问答/评审请求直接答复，<strong>零交接</strong></li>
              <li>定期进度复核与受阻重规划</li>
            </ul>
          </div>
        </div>
      </div>

      <div class="zone t-slate" style="display:flex;flex-direction:column;justify-content:center;gap:12px;">
        <div class="zone-title"><div class="zleft">🔁 同会话交接协议（Turn 内切换）</div></div>
        <div class="card b-blue" style="text-align:center;">
          <div class="card-h" style="justify-content:center;">1️⃣ 规划下发 ➔</div>
          <div class="card-b">输出步骤清单 + 验收标准 + <code>replan_if</code> 条件</div>
        </div>
        <div class="card b-red" style="text-align:center;">
          <div class="card-h" style="justify-content:center;">⬅ 2️⃣ 自动回交触发器</div>
          <div class="card-b">
            • 验证/测试<strong>连续失败 2 次</strong><br>
            • 接口行为与预期不符<br>
            • 遇到未决设计分叉<br>
            • 长任务定期检查点 / 用户中途插话
          </div>
        </div>
        <div class="card b-green" style="text-align:center;">
          <div class="card-h" style="justify-content:center;">⚡ 同模型优化（v2.36+）</div>
          <div class="card-b">若 Planner 与 Executor 设为<strong>同模型同思考档</strong>，直接跳过交接开销</div>
        </div>
      </div>

      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft">⚡ Executor（Fast Model）</div><span class="pill p-teal">执行 &amp; 验证</span></div>
        <div class="card b-teal">
          <div class="card-h">候选高速模型</div>
          <div class="card-b">
            <ul>
              <li><strong>Gemini Helium</strong>（默认 · 全套餐可用 · 512K）</li>
              <li><strong>Gemini Hydrogen</strong>（Helium 不可用时兜底）</li>
              <li><strong>Gemini Neon</strong>（可选低思考档执行）</li>
              <li><strong>Claude Sonnet 5.5</strong>（thinking）</li>
            </ul>
          </div>
        </div>
        <div class="card b-slate mt10">
          <div class="card-h">核心职责</div>
          <div class="card-b">
            <ul>
              <li>高频文件搜索与定位</li>
              <li>精确编写与修改多文件代码</li>
              <li>运行构建命令、Linter 与单元测试</li>
              <li>对照计划验收并回报状态</li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-amber mt14">
      <div class="zone-title"><div class="zleft">⚖️ 与传统“Prompt 路由器”的本质区别</div></div>
      <div class="grid g2">
        <div class="card b-red">
          <div class="card-h">传统 Prompt Router（整单分流）</div>
          <div class="card-b">在请求入口一次性猜“简单/复杂”，整轮对话锁定一个模型。猜错了要么全流程又慢又贵，要么小模型在中间卡死反复打转。</div>
        </div>
        <div class="card b-green">
          <div class="card-h">Antigravity Orchestrator（单 Turn 内协作）</div>
          <div class="card-b">强模型负责<strong>开头定调 + 卡点救火 + 结尾把关</strong>，快模型吞掉 80% 机械编辑与测试步骤——兼具顶配规划质量、更快速度与更低配额消耗。</div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "03 · Orchestrator 双模型协作机制：Planner 规划复核 + Executor 高速执行",
        "在同一个 Turn 内动态交接两个模型，既避免单跑旗舰模型的慢与贵，又避免快模型在复杂节点上迷路",
        "双模型编排",
        body,
        "Orchestrator 不是入口分类器，而是“总工程师定方案 + 熟练施工队跑落地 + 卡壳立刻呼叫总工”的单会话状态机。",
        SRC_TAG,
        AGY_CSS,
    )


def d04_artifacts_ux() -> str:
    body = """
    <div class="grid g5">
      <div class="card b-purple">
        <div class="card-h"><span class="num n-purple">1</span>Task Checklist</div>
        <div class="card-b">实时步骤状态机：<br><code>[ ]</code> 待办<br><code>[/]</code> 进行中<br><code>[x]</code> 已验证<br><code>[!]</code> 阻塞待重规划</div>
      </div>
      <div class="card b-blue">
        <div class="card-h"><span class="num n-blue">2</span>Implementation Plan</div>
        <div class="card-b"><strong>阻断式审批门</strong>：列出目标、拟改文件、技术方案与 Diff 预览。支持划词批注与 <strong>Proceed</strong> 按钮。</div>
      </div>
      <div class="card b-teal">
        <div class="card-h"><span class="num n-teal">3</span>Review Code Diff</div>
        <div class="card-b">统一多文件增删视图（<code>+38 -0</code>）：逐行 Accept/Reject，支持行内挂接修改意见直接回注下一轮提示。</div>
      </div>
      <div class="card b-amber">
        <div class="card-h"><span class="num n-amber">4</span>Walkthrough</div>
        <div class="card-b"><strong>非阻断式验收报告</strong>：汇总 Summary、Changes Made、Tests Run、Validation Output，可导出 PDF。</div>
      </div>
      <div class="card b-green">
        <div class="card-h"><span class="num n-green">5</span>Media &amp; Interactive</div>
        <div class="card-b">内嵌截图、浏览器录屏（最高 200 MB 流式播放）、Mermaid 架构图及 <code>/generative_ui</code> 交互式 HTML 组件。</div>
      </div>
    </div>

    <div class="zone t-blue mt14">
      <div class="zone-title"><div class="zleft">🔄 人机异步审阅闭环（Human-in-the-Loop at Milestones）</div><span class="pill p-blue">App / Mobile / CLI 三端同步</span></div>
      <div class="flex" style="align-items:center;gap:10px;">
        <div class="card b-purple" style="flex:1;">
          <div class="card-h"><code>/plan</code> 生成计划</div>
          <div class="card-b">只读勘察后落盘 <code>implementation_plan.md</code>，暂停写盘等待人类对齐。</div>
        </div>
        <div class="arr-r">➔<br>行内批注</div>
        <div class="card b-amber" style="flex:1;">
          <div class="card-h">2 Comments Chip</div>
          <div class="card-b">多条划线评论打包成 <code>Comments</code> 标签附着在输入框，可随时调整范围。</div>
        </div>
        <div class="arr-r">➔<br>点击放行</div>
        <div class="card b-blue" style="flex:1;">
          <div class="card-h">Proceed 授权执行</div>
          <div class="card-b">点击按钮或快捷键立即进入施工阶段，按清单逐项推进与验证。</div>
        </div>
        <div class="arr-r">➔<br>交付证据</div>
        <div class="card b-green" style="flex:1;">
          <div class="card-h"><code>walkthrough.md</code></div>
          <div class="card-b">不打断执行流，沉淀可审计证据；若证据不足可评论追测更新同一文件。</div>
        </div>
      </div>
    </div>

    <div class="grid g3 mt14">
      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft">🖥️ Antigravity App</div></div>
        <div class="card-b">右侧统一 Overview 面板集中展示 Plans / Diff / PDF / 视频 / 交互 HTML，支持 <code>Export as PDF</code> 与磁盘刷新。</div>
      </div>
      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft">📱 Antigravity Mobile</div></div>
        <div class="card-b">原生渲染 Markdown、LaTeX、PDFKit/Jetpack PDF 与统一 Diff；折叠屏与 iPad 自动双栏对照，支持 <code>Quote</code> 回传。</div>
      </div>
      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft">⌨️ Antigravity CLI</div></div>
        <div class="card-b"><code>/artifacts</code>（或 <code>Ctrl+R</code>）键盘浏览，<code>t</code> 打开标题大纲；Kitty/Ghostty 终端直接渲染 Mermaid 图像。</div>
      </div>
    </div>
    """
    return wrap_sheet(
        "04 · Artifacts 透明协作层：用结构化交付物替代“肉眼盯日志”",
        "将思考计划、代码变更、实测证据固化为可评论、可批注、跨端同步的 Markdown 与富媒体交付物",
        "人机协作 UX",
        body,
        "Implementation Plan 是“施工前门禁”（阻断式），Walkthrough 是“竣工验收单”（非阻断式）——二者共同支撑长程异步自治。",
        SRC_TAG,
        AGY_CSS,
    )


def d05_discovery() -> str:
    body = """
    <div class="grid g2" style="gap:16px;align-items:start;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">🏔️ 同名冲突优先级栈（Priority 1 → 5，由高到低）</div></div>
        <div class="col" style="gap:8px;">
          <div class="card b-purple"><div class="card-h"><span class="num n-purple">1</span>仓库内个人目录 <span class="chip c-purple">最高</span></div><div class="card-b">由仓库根 <code>.gemini/config.json</code> 的 <code>personal_customization_dir: "people/{user}"</code> 声明，加载 <code>people/&lt;user&gt;/.agents/</code>。</div></div>
          <div class="card b-blue"><div class="card-h"><span class="num n-blue">2</span>Workspace 向上回溯链</div><div class="card-b">从当前工作目录逐级向上扫描至仓库根（<code>.git</code> 或 <code>.jj</code>），读取 <code>AGENTS.md</code>、<code>GEMINI.md</code> 与 <code>.agents/</code>；<strong>绝不越过仓库根，也不向下钻子目录</strong>。</div></div>
          <div class="card b-teal"><div class="card-h"><span class="num n-teal">3</span>个人全局配置 <span class="chip c-teal">App + CLI 通用</span></div><div class="card-b"><code>~/.gemini/config/</code>（Windows 为 <code>%USERPROFILE%\\.gemini\\config\\</code>），含规则、技能、Agent、插件、Hooks、MCP。</div></div>
          <div class="card b-amber"><div class="card-h"><span class="num n-amber">4</span>跨工具 Agent Skills</div><div class="card-b"><code>~/.agents/skills/</code>（仅 Skills）：兼容开放标准，同名冲突时 <code>~/.gemini/config/skills/</code> 胜出。</div></div>
          <div class="card b-slate"><div class="card-h"><span class="num n-slate">5</span>Built-in 内置目录 <span class="chip">最低</span></div><div class="card-b">如内置 <code>agy-customizations</code>、<code>run-workflow</code>、<code>research</code>、<code>browser</code> 等基础能力。</div></div>
        </div>
        <div class="card b-red mt10">
          <div class="card-h">⚠️ CLI 专属补充层</div>
          <div class="card-b">Antigravity CLI 还会读取 <code>~/.gemini/antigravity-cli/skills/</code> 与 <code>~/.gemini/skills/</code>，且在 CLI 内优先级高于上述 5 层（App 不读取这两个目录）。</div>
        </div>
      </div>

      <div class="col" style="gap:12px;">
        <div class="zone t-blue">
          <div class="zone-title"><div class="zleft">🔎 一级扁平扫描与 Manifest 扩展</div></div>
          <div class="card-b">
            <p style="margin-bottom:8px;">默认仅扫描<strong>一级子项</strong>：<code>rules/*.md</code> 与 <code>skills/&lt;name&gt;/SKILL.md</code>。更深嵌套会被跳过，除非用 JSON 发现清单显式挂载：</p>
            <div style="background:#0F172A;color:#E2E8F0;border-radius:8px;padding:10px 12px;font-family:'SF Mono',monospace;font-size:10.5px;line-height:1.5;">
              {<br>
              &nbsp;&nbsp;"inherits": [{ "path": "/team/.agents/skills.json" }],<br>
              &nbsp;&nbsp;"entries": [<br>
              &nbsp;&nbsp;&nbsp;&nbsp;{ "path": "tools/agent-skills", "exclude": ["load-test"] },<br>
              &nbsp;&nbsp;&nbsp;&nbsp;{ "path": ".agents/skills", "include_only": ["db/migrate"] }<br>
              &nbsp;&nbsp;]<br>
              }
            </div>
            <p class="mt8">支持 <code>skills.json</code> / <code>rules.json</code> / <code>agents.json</code> / <code>plugins.json</code>，路径支持相对路径、绝对路径与 <code>~/</code> 展开。</p>
          </div>
        </div>

        <div class="zone t-green">
          <div class="zone-title"><div class="zleft">🧹 路径归一化去重 &amp; 合并语义差异</div></div>
          <table class="dtbl">
            <thead><tr><th>定制类型</th><th>同名冲突规则</th><th>去重机制</th></tr></thead>
            <tbody>
              <tr><td><strong>Skills</strong></td><td>高优先级覆盖低优先级；插件技能带 <code>&lt;plugin&gt;:&lt;skill&gt;</code> 命名空间免冲突</td><td>按解析后的绝对真实路径（<code>realpath</code>）去重</td></tr>
              <tr><td><strong>Custom Agents</strong></td><td>同 5 层优先级单胜出</td><td>同真实路径去重</td></tr>
              <tr><td><strong>Rules</strong></td><td><strong>累加不覆盖</strong>：所有发现的规则合并进预算池</td><td>同真实路径去重，防符号链接双倍计入</td></tr>
            </tbody>
          </table>
        </div>

        <div class="zone t-amber">
          <div class="zone-title"><div class="zleft">🔐 受限模式边界（Workspace Trust）</div></div>
          <div class="card-b">未信任仓库时：<strong>Rules / Skills / 旧版 Markdown Workflows</strong> 可正常加载；但<strong>可执行定制</strong>（MCP、JSON Hooks、自定义 Agent、Python Workflows、插件可执行体）一律拦截。</div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "05 · 5 层定制发现机制：向上回溯、优先级覆盖与真实路径去重",
        "精准解答“我放的规则或技能到底被谁加载了、同名时听谁的、为什么深层子目录没生效”三大高频疑问",
        "发现与加载",
        body,
        "Rules 累加合并，Skills 与 Agents 按 5 层优先级单胜出；所有条目先做 realpath 去重，且每轮对话前自动热重读。",
        SRC_TAG,
        AGY_CSS,
    )


def d06_progressive_disclosure() -> str:
    extra = AGY_CSS + """
    .bar-bg { background: #E2E8F0; border-radius: 999px; height: 22px; overflow: hidden; display: flex; margin: 6px 0 4px; }
    .seg { height: 100%; display: flex; align-items: center; justify-content: center; font-size: 10px; font-weight: 800; color: #FFFFFF; }
    """
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">📊 双独立 20,000-Token 预算池（相互隔离，绝不互相挤爆）</div><span class="pill p-navy">单文件 24,000 字节上限</span></div>
      <div class="grid g2">
        <div class="card b-blue">
          <div class="card-h">预算池 A：Rules Budget（20,000 tokens）</div>
          <div class="bar-bg">
            <div class="seg" style="width:36%;background:#2563EB;">AGENTS.md</div>
            <div class="seg" style="width:28%;background:#3B82F6;">always_on</div>
            <div class="seg" style="width:18%;background:#0D9488;">glob 命中</div>
            <div class="seg" style="width:18%;background:#94A3B8;">溢出降级</div>
          </div>
          <div class="card-b">只计入全局与当前激活的 <code>always_on</code> 规则；超出 20K 时，最大的规则自动<strong>降级为轻量指针</strong>（<code>- path: description</code>），供模型按需读取。</div>
        </div>
        <div class="card b-purple">
          <div class="card-h">预算池 B：Customization Budget（20,000 tokens）</div>
          <div class="bar-bg">
            <div class="seg" style="width:30%;background:#7C3AED;">Skills 索引</div>
            <div class="seg" style="width:25%;background:#8B5CF6;">Subagents</div>
            <div class="seg" style="width:25%;background:#0891B2;">MCP 工具</div>
            <div class="seg" style="width:20%;background:#F59E0B;">驱逐摘要</div>
          </div>
          <div class="card-b">内置技能<strong>不占预算</strong>。每个用户技能仅计入 <code>name + path + description</code>；超额时优先驱逐最大条目，仅保留名称。</div>
        </div>
      </div>
    </div>

    <div class="grid g2 mt14">
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">📏 Rules 四种触发模式（trigger）</div></div>
        <table class="dtbl">
          <thead><tr><th>模式</th><th>常驻注入</th><th>适用场景</th></tr></thead>
          <tbody>
            <tr><td><code>always_on</code></td><td>正文全量注入</td><td>全仓库不可违背的铁律（如 <code>AGENTS.md</code>）</td></tr>
            <tr><td><code>model_decision</code></td><td><strong>仅路径 + description</strong></td><td>数据库迁移、架构规范等按需精读长文</td></tr>
            <tr><td><code>glob</code></td><td>命中文件模式时注入</td><td><code>"*.proto, **/*.pb.go"</code> 语言/目录专规</td></tr>
            <tr><td><code>manual</code></td><td>默认不注入，仅 <code>@</code> 引用</td><td>发版检查单、安全审计量表（App 支持）</td></tr>
          </tbody>
        </table>
        <div class="card b-red mt10">
          <div class="card-h">常见静默丢失坑</div>
          <div class="card-b"><code>.agents/rules/*.md</code> 若缺失 YAML Frontmatter 或写成驼峰（如 <code>alwaysOn</code>），会被<strong>静默丢弃</strong>。</div>
        </div>
      </div>

      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">🎓 Skills 三阶段渐进披露（Agent Skills 标准）</div></div>
        <div class="col" style="gap:9px;">
          <div class="card b-purple"><div class="card-h"><span class="num n-purple">1</span>Discovery（每轮可见 · 极轻量）</div><div class="card-b">上下文中只挂目录：<code>name</code> + 简短 <code>description</code>（建议含 <strong>Negative Triggers</strong> 如 “Don't use for…” 防误触发）+ 文件路径。</div></div>
          <div class="card b-teal"><div class="card-h"><span class="num n-teal">2</span>Activation（命中才读 · 单次 800 行/45 KiB）</div><div class="card-b">模型判定相关或用户敲 <code>/&lt;skill-name&gt;</code> 时，才按需读取 <code>SKILL.md</code> 正文（预加载模式截断上限 24,000 字节）。</div></div>
          <div class="card b-green"><div class="card-h"><span class="num n-green">3</span>Execution（黑盒脚本 &amp; 副文档按需挂）</div><div class="card-b">把冗长表格移入 <code>references/</code>，把固定逻辑封入 <code>scripts/</code>（鼓励先跑 <code>--help</code> 而非读全源码），上下文永远保持清爽。</div></div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "06 · 渐进披露与双 20K 预算池：不让上下文窗口被“规范文档”撑爆",
        "Rules 与 Skills 各享独立 20,000-Token 预算：日常只挂“目录卡片”，真正用到哪份才翻开哪份正文",
        "Token 工程",
        body,
        "Rule 管“不变量与约束”，Skill 管“多步流程与手册”；渐进披露让挂载上百个技能时，每轮固定开销依然可控。",
        SRC_TAG,
        extra,
    )


def d07_five_types() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">🧩 五大定制原语全景对比矩阵（何时用哪一个？）</div><span class="pill p-purple">可由 Plugin 一键打包分发</span></div>
      <table class="dtbl">
        <thead>
          <tr>
            <th style="width:120px;">原语类型</th>
            <th style="width:190px;">标准位置 / 配置</th>
            <th>本质与执行时机</th>
            <th style="width:165px;">是否执行任意代码</th>
            <th style="width:190px;">典型落地场景</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><span class="pill p-blue">Rules</span></td>
            <td><code>AGENTS.md</code><br><code>rules/*.md</code></td>
            <td>声明式约束与不变量；按 <code>always_on</code> / <code>model_decision</code> / <code>glob</code> / <code>manual</code> 注入 Prompt</td>
            <td>否（纯文本）<br>受限模式可加载</td>
            <td>禁止跨包引用、SQL 零停机迁移铁律、Walkthrough 证据清单</td>
          </tr>
          <tr>
            <td><span class="pill p-purple">Skills</span></td>
            <td><code>skills/&lt;name&gt;/SKILL.md</code><br>(+ <code>scripts/</code>, <code>references/</code>)</td>
            <td>开放标准可复用流程手册；默认只露索引，命中任务或 <code>/&lt;name&gt;</code> 时激活</td>
            <td>正文否；附带脚本按需执行</td>
            <td>代码评审 SOP、数据库迁移向导、框架升级剧本</td>
          </tr>
          <tr>
            <td><span class="pill p-teal">Plugins</span></td>
            <td><code>plugins/&lt;name&gt;/</code><br><code>plugin.json</code></td>
            <td><strong>版本化分发包</strong>：把 Skills + MCP + Agents + Rules + Hooks + Sidecars 打包发布至 Marketplace</td>
            <td>取决于包内组件<br>（含权限审查）</td>
            <td>Firebase / Dart / Workspace / GitHub / Sentry 官方集成包</td>
          </tr>
          <tr>
            <td><span class="pill p-red">Hooks</span></td>
            <td><code>hooks.json</code><br>(含原生与 1.1.0 便携格式)</td>
            <td><strong>确定性事件拦截器</strong>：绑定 <code>SessionStart</code>、<code>PreToolUse</code>、<code>PostToolUse</code>、<code>Pre/PostInvocation</code>、<code>Stop</code></td>
            <td><strong>是</strong>（Shell 脚本）<br>需信任仓库</td>
            <td>提交前阻断密钥泄露、写文件后自动跑 <code>prettier</code>、审计日志</td>
          </tr>
          <tr>
            <td><span class="pill p-amber">Sidecars</span></td>
            <td><code>~/.gemini/config/sidecars/</code><br><code>sidecar.json</code></td>
            <td><strong>后台常驻进程 &amp; 定时自动化</strong>：支持 <code>restart_policy</code> 与内置 cron <code>schedule</code> + <code>agentapi</code></td>
            <td><strong>是</strong>（常驻进程）<br>仅 App 全局/插件</td>
            <td>每周一 9 点巡检失败 PR、持续监听 webhook 并触发新会话</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="grid g3 mt14">
      <div class="card b-blue">
        <div class="card-h">💡 决策口诀 1：文本约束 vs 确定性拦阻</div>
        <div class="card-b">希望模型“尽量遵守”规范 → 写 <strong>Rule</strong>；必须“100% 硬拦住”危险命令或写完必跑格式化 → 写 <strong>Hook</strong>。</div>
      </div>
      <div class="card b-purple">
        <div class="card-h">💡 决策口诀 2：按需触发 vs 后台定时</div>
        <div class="card-b">用户发起任务时临时教做法 → 写 <strong>Skill</strong>；无人值守按 Cron 自动启动新对话 → 配 <strong>Sidecar / Automation</strong>。</div>
      </div>
      <div class="card b-teal">
        <div class="card-h">💡 决策口诀 3：个人散件 vs 团队分发</div>
        <div class="card-b">单仓库自用散放在 <code>.agents/</code>；想跨项目、跨团队或上架 Marketplace 一键安装 → 打包成 <strong>Plugin</strong>。</div>
      </div>
    </div>
    """
    return wrap_sheet(
        "07 · 五大定制原语对比：Rules / Skills / Plugins / Hooks / Sidecars",
        "一张决策表彻底理清五种扩展机制的职责边界、安全等级与最佳组合方式",
        "扩展架构",
        body,
        "Plugin 是“打包箱”，里面装的是 Rules（规矩）、Skills（手册）、Hooks（安检门）、MCP（外设）与 Sidecars（值班员）。",
        SRC_TAG,
        AGY_CSS,
    )


def d08_mcp_apps() -> str:
    body = """
    <div class="zone t-teal">
      <div class="zone-title"><div class="zleft">🔌 MCP 协议接入 + MCP Apps（<code>io.modelcontextprotocol/ui</code> &amp; <code>com.google.antigravity/ui</code>）</div><span class="pill p-teal">App v2.34.0+ 渲染 UI</span></div>
      <div class="flex" style="align-items:stretch;gap:12px;">
        <div class="card b-slate" style="flex:1;">
          <div class="card-h">1. MCP Server / Plugin</div>
          <div class="card-b">
            <ul>
              <li>本地 <code>stdio</code> 或远程 Streamable HTTP</li>
              <li>工具名按 <code>&lt;plugin&gt;_&lt;server&gt;</code> 命名空间隔离</li>
              <li>返回双通道：纯文本 <code>content</code> + <code>structuredContent</code> + <code>ui://</code> HTML</li>
              <li>CLI/IDE 等非 UI 客户端自动回退纯文本</li>
            </ul>
          </div>
        </div>
        <div class="arr-r">➔<br><code>initialize</code><br>协商能力</div>
        <div class="card b-purple" style="flex:1.1;">
          <div class="card-h">2. 宿主能力协商 &amp; 隔离沙箱</div>
          <div class="card-b">
            <ul>
              <li>声明 <code>io.modelcontextprotocol/ui</code></li>
              <li>扩展 <code>com.google.antigravity/ui</code>：支持 <code>aux_pane</code> / <code>global</code> / <code>file</code></li>
              <li><strong>Default-Deny iframe</strong>：无持久存储，仅通过 CSP 白名单放行域</li>
              <li>默认懒加载：<code>call_mcp_tool</code> 统一网关</li>
            </ul>
          </div>
        </div>
        <div class="arr-r">➔<br>按 <code>_meta</code><br>路由挂载</div>
        <div class="card b-teal" style="flex:1.25;">
          <div class="card-h">3. 四大交互式渲染表层</div>
          <div class="card-b">
            <div class="grid g2" style="gap:6px;margin-top:4px;">
              <div style="background:#EFF6FF;border:1px solid #93C5FD;border-radius:7px;padding:6px 8px;"><strong>Inline Chat</strong><br>对话内卡片（≤800px）</div>
              <div style="background:#F5F3FF;border:1px solid #C4B5FD;border-radius:7px;padding:6px 8px;"><strong>Side Panel</strong><br><code>aux_pane</code> 并排看板</div>
              <div style="background:#F0FDF4;border:1px solid #86EFAC;border-radius:7px;padding:6px 8px;"><strong>Full Page</strong><br><code>global</code> 全宽应用页</div>
              <div style="background:#FFFBEB;border:1px solid #FCD34D;border-radius:7px;padding:6px 8px;"><strong>File Viewer</strong><br><code>file</code> 自定义后缀编辑器</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="grid g2 mt14">
      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft">📐 宿主硬限制与工程边界</div></div>
        <table class="dtbl">
          <thead><tr><th>指标</th><th>上限 / 行为</th></tr></thead>
          <tbody>
            <tr><td><code>ui://</code> HTML 与文件读写</td><td><strong>10 MiB</strong>（经由 <code>antigravity-file://&lt;uuid&gt;/</code> 匿名句柄）</td></tr>
            <tr><td>持久化 Tool Result</td><td><strong>1 MiB</strong>（大数据应通过 app-only 工具按需拉取）</td></tr>
            <tr><td>并发 <code>tools/call</code></td><td>每个视图最多 <strong>4 路并发</strong>，关闭视图立即中止在途请求</td></tr>
            <tr><td>后台隐藏帧缓存</td><td>LRU 保留最多 <strong>5 个</strong> <code>aux_pane</code> / <code>global</code> 帧</td></tr>
            <tr><td>Inline 卡片高度</td><td>自动伸缩至 <strong>800 px</strong>（100ms 无响应兜底 150 px）</td></tr>
          </tbody>
        </table>
      </div>
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">🔀 MCP Apps vs <code>/generative_ui</code> 选型</div></div>
        <div class="card b-teal">
          <div class="card-h">选 MCP Apps（可复用交互应用）</div>
          <div class="card-b">背后挂接真实 MCP 数据源与工具操作（如发布看板、Jira 面板、自定义 <code>.acmetopo</code> 拓扑编辑器），随插件长期复用并支持实时读写。</div>
        </div>
        <div class="card b-purple mt10">
          <div class="card-h">选 <code>/generative_ui</code>（一次性交互件）</div>
          <div class="card-b">仅服务于当前对话的一次性原型、计算器、图表或演示 HTML，无需部署任何 MCP Server，直接以 Artifact 方式在侧边栏呈现。</div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "08 · MCP 与 MCP Apps：把外部工具升级为对话内与侧边栏交互式 UI",
        "通过双通道返回与 iframe 隔离桥接，同一套 MCP 插件既能在桌面端呈现可视化看板，也能在 CLI 平滑退化为纯文本",
        "协议与 UI",
        body,
        "MCP 解决了“模型调工具”，MCP Apps 解决了“人怎么看得懂、点得动工具返回的结构化状态”——安全边界始终由宿主 CSP 把控。",
        SRC_TAG,
        AGY_CSS,
    )


def d09_browser_agent() -> str:
    body = """
    <div class="zone t-blue">
      <div class="zone-title"><div class="zleft">🌐 浏览器验证闭环：两种后端 + 并行标签页 + 零抢焦点</div><span class="pill p-blue">独立上下文隔离截图与日志</span></div>
      <div class="grid g4" style="align-items:stretch;">
        <div class="card b-blue">
          <div class="card-h"><span class="num n-blue">1</span>双模式启动</div>
          <div class="card-b"><strong>App 内置浏览器</strong>（v2.30+ 个人号免配置，自然语言自动唤起）；<br><strong>Chrome DevTools MCP</strong>（CLI/IDE/企业号敲 <code>/browser</code> 连接本地 Chrome 144+）。</div>
        </div>
        <div class="card b-purple">
          <div class="card-h"><span class="num n-purple">2</span>并发独立 Tab</div>
          <div class="card-b">可同时派发多个 <code>browser</code> 子代理审计多页面；各代理只控制自己的后台 Tab，<strong>不抢键盘焦点</strong>，不干扰用户正在阅读的前台页。</div>
        </div>
        <div class="card b-teal">
          <div class="card-h"><span class="num n-teal">3</span>实时感知与排错</div>
          <div class="card-b">驱动点击/表单/响应式视口，抓控制台报错、失败网络请求、视觉截图与录屏，默认运行在高速 <strong>Flash</strong> 级模型节省高阶配额。</div>
        </div>
        <div class="card b-green">
          <div class="card-h"><span class="num n-green">4</span>修复并复验闭环</div>
          <div class="card-b">发现金额计算错误或 UI 溢出错位后交回主代理改代码，再由浏览器重跑同路径确认 <strong>0 Console Errors</strong> 并嵌入 Walkthrough。</div>
        </div>
      </div>
    </div>

    <div class="grid g2 mt14">
      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft">⏸️ 登录态暂停接管（Pause-and-Resume Handoff）</div></div>
        <div class="col" style="gap:8px;">
          <div class="card b-amber"><div class="card-h">1. 命中认证壁垒自动停下</div><div class="card-b">遇到 Google 登录、OAuth/SSO（Microsoft/Apple/Okta/Auth0）、MFA、Passkey 或 CAPTCHA 时，代理立刻暂停并将页面留在当前标签页。</div></div>
          <div class="card b-blue"><div class="card-h">2. 人类接管完成认证</div><div class="card-b">桌面端直接在侧边栏登录（独立持久化 Cookie Profile）；Mobile 端可点 <code>Take control</code> 远程接管操作。</div></div>
          <div class="card b-green"><div class="card-h">3. 回复继续执行</div><div class="card-b">发送 <code>Signed in, continue</code>（或 <code>Hand back</code>），子代理从已鉴权页面无缝续跑。</div></div>
        </div>
      </div>

      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">🛡️ 常驻安全护栏（Turbo 模式下也不可关闭）</div></div>
        <table class="dtbl">
          <thead><tr><th>风险面</th><th>硬性边界机制</th></tr></thead>
          <tbody>
            <tr><td>身份与支付页面</td><td><code>accounts.google.com</code>、Stripe、PayPal、Adyen 等<strong>禁止自动操控</strong>，截图与快照中自动遮罩</td></tr>
            <tr><td>站点跳转 (<code>execute_url</code>)</td><td>每次跨域重定向均逐跳核验；<code>localhost</code> 按 <strong>端口隔离</strong>；Gmail/Drive/Cloud Console 需显式授权</td></tr>
            <tr><td>文件上传</td><td>仅限任务暂存文件（≤20 个 / 50 MiB 单件）；<strong>即便 Turbo 也每次必问</strong></td></tr>
            <tr><td>文件下载 (<code>download_url</code>)</td><td>严禁可执行体与活跃标记（<code>.exe/.sh/.dmg/.html/.svg/.wasm</code> 等）；<code>data:/blob:</code> 必问</td></tr>
            <tr><td>凭证与劫持防护</td><td>日志自动脱敏 Cookie / <code>Authorization</code> / JWT；拦截外站重定向至 LAN/元数据地址</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    """
    return wrap_sheet(
        "09 · 内置浏览器验证代理：闭环 UI 实测与不可逾越的凭证/支付边界",
        "让 Agent 不仅“能写代码”，还能像人类 QA 一样打开网页点按钮、看报错、抓截图，同时锁死高危金融与身份边界",
        "验证闭环",
        body,
        "浏览器子代理采用“隔离上下文 + 独立 Tab + 结构化动作 + 敏感情境硬阻断”，把认证权与支付权永远留在人类手中。",
        SRC_TAG,
        AGY_CSS,
    )


def d10_multi_agent_patterns() -> str:
    body = """
    <div class="grid g4">
      <div class="card b-slate">
        <div class="card-h"><span class="num n-slate">1</span>Single Thread</div>
        <div class="card-b">
          <div class="chip">1 代理 · 1 模型</div>
          <p class="mt8">单对话线性推进：读 → 改 → 测 → 完。最省配额、最易打断和回滚。</p>
          <p class="mt8"><strong>最适合：</strong>改文档、修小 typo、边界清晰的局部函数改动。</p>
        </div>
      </div>
      <div class="card b-blue">
        <div class="card-h"><span class="num n-blue">2</span>Subagents</div>
        <div class="card-b">
          <div class="chip c-blue">主从委派 · 深≤10层</div>
          <p class="mt8"><code>invoke_subagent</code> 派生独立上下文后台工人（<code>research</code>/<code>browser</code>/自定义 <code>.md</code>），支持 <code>inherit</code>/<code>branch</code>/<code>share</code> 工作区。</p>
          <p class="mt8"><strong>最适合：</strong>单项支线调研、并行只读扫盘、UI 验真。</p>
        </div>
      </div>
      <div class="card b-teal">
        <div class="card-h"><span class="num n-teal">3</span>Dynamic Workflows</div>
        <div class="card-b">
          <div class="chip c-teal"><code>/run-workflow</code> Python 编排</div>
          <p class="mt8">脚本驱动 <code>parallel()</code> 与 <code>pipeline()</code>，子代理<strong>互不聊天</strong>，只按 JSON Schema 把结构化结果交回脚本。</p>
          <p class="mt8"><strong>最适合：</strong>对 50 个文件跑同一检查表、固定阶段流水线。</p>
        </div>
      </div>
      <div class="card b-purple">
        <div class="card-h"><span class="num n-purple">4</span>Swarm</div>
        <div class="card-b">
          <div class="chip c-purple"><code>/swarm</code> 共享看板协作</div>
          <p class="mt8">Coordinator 拆分任务并加 <code>@verifier</code> 与 <code>@monitor</code>，各角色在公共看板通过 <code>@name</code> 沟通，闲置休眠<strong>0 Token</strong>。</p>
          <p class="mt8"><strong>最适合：</strong>模块互相关联、需要边做边对齐接口的横向大改。</p>
        </div>
      </div>
    </div>

    <div class="zone t-amber mt14">
      <div class="zone-title"><div class="zleft">🧭 补充进阶编排：当问题是“深”或“超长周期”时</div></div>
      <div class="grid g3">
        <div class="card b-blue">
          <div class="card-h">Orchestrator（双模型单会话）</div>
          <div class="card-b">无需多代理协作开销，在单个对话里用 Planner + Executor 解决中等规模跨文件开发。</div>
        </div>
        <div class="card b-red">
          <div class="card-h">Boost（<code>/boost</code> · 深度攻坚）</div>
          <div class="card-b">针对<strong>难而非宽</strong>的问题（竞态条件、隐蔽算法 Bug）：多轮“实现 → 挑战找茬 → 修复 → 复验”。</div>
        </div>
        <div class="card b-green">
          <div class="card-h">Teamwork（<code>/teamwork</code> · 长程项目）</div>
          <div class="card-b">针对多日/多里程碑迁移与研究：先做范围访谈，再按专业角色推进并设里程碑审计闸门。</div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">⚡ 三秒选型决策口诀</div></div>
      <div class="grid g3" style="text-align:center;">
        <div class="card"><strong>Orchestrator vs <code>/boost</code></strong><br><span style="color:#475569;font-size:11px;">常规跨文件选前者；棘手 Bug 要多轮互搏选后者</span></div>
        <div class="card"><strong><code>/boost</code> vs <code>/swarm</code></strong><br><span style="color:#475569;font-size:11px;">纵向深度（耦合紧）选前者；横向宽度（可拆分）选后者</span></div>
        <div class="card"><strong><code>/run-workflow</code> vs <code>/swarm</code></strong><br><span style="color:#475569;font-size:11px;">固定剧本/批量同质检查选前者；同事动态对齐接口选后者</span></div>
      </div>
    </div>
    """
    return wrap_sheet(
        "10 · 多智能体编排四象限：Single / Subagents / Dynamic Workflows / Swarm",
        "不要为小任务动用“航母舰队”，也不要指望单条长对话扛下全仓库并行重构——按问题形状选模式",
        "多代理模式",
        body,
        "子代理隔离上下文防止记忆污染，嵌套上限 10 层；可确定流程用脚本（Workflow），需动态协商上看板（Swarm）。",
        SRC_TAG,
        AGY_CSS,
    )


def d11_dynamic_workflows() -> str:
    body = """
    <div class="flex" style="align-items:stretch;gap:12px;">
      <div class="zone t-slate" style="flex:0.95;">
        <div class="zone-title"><div class="zleft">📝 Step 1 · 生成并审批脚本</div></div>
        <div class="card b-purple">
          <div class="card-h"><code>/run-workflow</code></div>
          <div class="card-b">主代理读取内置技能生成短 Python 脚本；除非预设已放行，否则弹出 <strong>Allow running this workflow script?</strong> 供人工审阅。</div>
        </div>
        <div class="card b-slate mt10" style="background:#0F172A;color:#E2E8F0;font-family:'SF Mono',monospace;font-size:10.3px;line-height:1.5;">
          phase("Discover")<br>
          files = await agent("List changed .py",<br>
          &nbsp;&nbsp;schema={"type":"array"})<br><br>
          phase("Review")<br>
          revs = await parallel(files, lambda f:<br>
          &nbsp;&nbsp;agent(f"Audit {f}", model="flash",<br>
          &nbsp;&nbsp;&nbsp;&nbsp;schema={"type":"string"}))<br>
          for r in revs: log(r)
        </div>
      </div>

      <div class="arr-r">➔<br>隔离<br>Python 进程</div>

      <div class="zone t-teal" style="flex:1.5;">
        <div class="zone-title"><div class="zleft">🔀 Step 2 · 双核心控制流原语</div><span class="pill p-teal">独立上下文 · 零串扰</span></div>
        <div class="card b-teal">
          <div class="card-h"><code>parallel(items, fn)</code> 并发扇出（Fan-out）</div>
          <div class="grid g3 mt8" style="gap:6px;">
            <div style="background:#FFFFFF;border:1px solid #5EEAD4;border-radius:7px;padding:6px;text-align:center;font-size:10.5px;"><strong>Worker A</strong><br><code>auth.py</code><br><span class="chip c-teal">flash</span></div>
            <div style="background:#FFFFFF;border:1px solid #5EEAD4;border-radius:7px;padding:6px;text-align:center;font-size:10.5px;"><strong>Worker B</strong><br><code>db.py</code><br><span class="chip c-teal">flash</span></div>
            <div style="background:#FFFFFF;border:1px solid #5EEAD4;border-radius:7px;padding:6px;text-align:center;font-size:10.5px;"><strong>Worker C</strong><br><code>billing.py</code><br><span class="chip c-teal">flash</span></div>
          </div>
          <div class="card-b mt8">并发运行并<strong>严格按原顺序</strong>返回结果；任一失败则取消其余任务。可选 <code>workspace="branch"</code> 为每个工人建独立 Git worktree。</div>
        </div>
        <div class="card b-blue mt10">
          <div class="card-h"><code>pipeline(items, fn)</code> 串行流水线（Sequential）</div>
          <div class="flex mt8" style="align-items:center;gap:6px;">
            <div style="flex:1;background:#EFF6FF;border:1px solid #93C5FD;border-radius:7px;padding:6px;text-align:center;font-size:10.5px;"><strong>Stage 1</strong><br>写失败单测</div>
            <span>➔</span>
            <div style="flex:1;background:#EFF6FF;border:1px solid #93C5FD;border-radius:7px;padding:6px;text-align:center;font-size:10.5px;"><strong>Stage 2</strong><br>修复实现代码</div>
            <span>➔</span>
            <div style="flex:1;background:#EFF6FF;border:1px solid #93C5FD;border-radius:7px;padding:6px;text-align:center;font-size:10.5px;"><strong>Stage 3</strong><br>复审归档</div>
          </div>
          <div class="card-b mt8">逐项顺序执行；同一多轮 Agent 实例（<code>a = agent(...)</code>）跨阶段保留记忆。</div>
        </div>
      </div>

      <div class="arr-r">➔<br><code>finish</code><br>Schema 校验</div>

      <div class="zone t-purple" style="flex:0.85;">
        <div class="zone-title"><div class="zleft">📦 Step 3 · 聚合回传</div></div>
        <div class="card b-purple">
          <div class="card-h">主会话永远清爽</div>
          <div class="card-b">子代理内部的读文件、搜索、构建噪音全留在各自会话中；只有符合 <strong>JSON Schema</strong> 的精炼结论与 <code>log()</code> 摘要回传主代理。</div>
        </div>
        <div class="card b-green mt10">
          <div class="card-h">可复用脚本资产</div>
          <div class="card-b">将验证好的脚本存为项目内 <code>scripts/review.py</code>，下次用 <code>/run-workflow</code> 直接复用。</div>
        </div>
      </div>
    </div>

    <div class="grid g4 mt14">
      <div class="card"><strong><code>phase(name)</code></strong><br><span style="font-size:11px;color:#475569;">划分可视化阶段分组与日志树</span></div>
      <div class="card"><strong><code>trajectory(...)</code></strong><br><span style="font-size:11px;color:#475569;">只读读取主会话历史步骤用于回顾审计</span></div>
      <div class="card"><strong><code>args</code> / <code>WORKSPACES</code></strong><br><span style="font-size:11px;color:#475569;">注入运行参数与多工作区路径</span></div>
      <div class="card"><strong><code>ANTIGRAVITY_PYTHON</code></strong><br><span style="font-size:11px;color:#475569;">自带 Python 环境，亦可覆盖指向自定义解释器</span></div>
    </div>
    """
    return wrap_sheet(
        "11 · Dynamic Workflows 流水线：用确定性 Python 代码编排并发智能体",
        "把“控制流（循环、并行、汇总）”交还给靠谱的 Python 代码，把“语义理解与改动”交给 Schema 约束的隔离智能体",
        "代码化编排",
        body,
        "用代码控制流程 + 用模型处理非结构化步骤 + 用 JSON Schema 守住交接契约，是批量自动化最稳健的工程范式。",
        SRC_TAG,
        AGY_CSS,
    )


def d12_permissions_sandbox() -> str:
    body = """
    <div class="grid g3">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">🏛️ 支柱 1 · Workspace Trust</div><span class="pill p-purple">仓库级入口闸门</span></div>
        <div class="card b-purple">
          <div class="card-h">Restricted Mode（未信任）</div>
          <div class="card-b">
            <p><strong>允许加载：</strong></p>
            <ul><li>Rules（<code>AGENTS.md</code> / <code>rules/*.md</code>）</li><li>Skills（静态手册）</li><li>旧版 Markdown Workflows</li></ul>
            <p class="mt8"><strong>一律拦截：</strong></p>
            <ul><li>仓库 MCP Server / JSON Hooks</li><li>自定义 Agent / Python Workflows</li><li>插件可执行组件与环境变量</li></ul>
          </div>
        </div>
      </div>

      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft">📦 支柱 2 · OS 原生 Terminal Sandbox</div><span class="pill p-teal">零 VM 零启动延迟</span></div>
        <table class="dtbl">
          <thead><tr><th>操作系统</th><th>底层原语</th></tr></thead>
          <tbody>
            <tr><td><strong>Linux</strong></td><td>Kernel Namespaces（隔离 FS/PID/网络）</td></tr>
            <tr><td><strong>macOS</strong></td><td><code>sandbox-exec</code> Seatbelt (SBPL)</td></tr>
            <tr><td><strong>Windows</strong></td><td>AppContainer 进程安全环境 (11 24H2+)</td></tr>
          </tbody>
        </table>
        <div class="card b-teal mt10">
          <div class="card-h">默认隔离边界</div>
          <div class="card-b">可写：工作区/临时目录/构建缓存。<br>阻断：<code>~/.ssh</code>、<code>.env</code>、<code>~/.git-credentials</code>、用户配置目录与<strong>未批准出站网络</strong>。</div>
        </div>
      </div>

      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">⚖️ 支柱 3 · 统一权限评估引擎</div><span class="pill p-red">Deny &gt; Ask &gt; Allow</span></div>
        <div class="card b-red">
          <div class="card-h">格式：<code>action(target)</code></div>
          <div class="card-b">覆盖 7 类动作：<code>read_file</code>、<code>write_file</code>、<code>read_url</code>、<code>execute_url</code>、<code>download_url</code>、<code>command</code>（支持 <code>regex:</code>）、<code>mcp</code>。</div>
        </div>
        <div class="card b-slate mt10">
          <div class="card-h">三大隐含铁律</div>
          <div class="card-b">
            <ul>
              <li>冲突严格按 <strong>Deny &gt; Ask &gt; Allow</strong> 裁决</li>
              <li><code>allow write_file</code> 隐含 <code>read_file</code></li>
              <li><code>deny read_file</code> 隐含 <code>deny write_file</code></li>
              <li>含 <code>$(...)</code> / <code>LD_*</code> / <code>GIT_SSH_COMMAND</code> 时禁用前缀匹配，强制精确匹配或询问</li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">🎚️ 三档权限预设对比（v2.39.0 合并 Default → Request Review）</div></div>
      <table class="dtbl">
        <thead><tr><th>预设档位</th><th>Terminal Sandbox</th><th>终端命令执行</th><th>文件访问</th><th>MCP &amp; Web</th></tr></thead>
        <tbody>
          <tr><td><strong>Request Review</strong>（默认）</td><td>启用</td><td>沙箱内放行；出沙箱询问</td><td>工作区 + 临时目录</td><td>Ask</td></tr>
          <tr><td><strong>Auto</strong></td><td>启用</td><td>沙箱内放行；出沙箱<strong>自动评估可逆性</strong></td><td>工作区 + 安全 VCS / 非覆盖新增</td><td>Ask</td></tr>
          <tr><td><strong>Turbo</strong></td><td>关闭</td><td>直接放行（无限制）</td><td>全盘文件系统</td><td>Allowed</td></tr>
        </tbody>
      </table>
    </div>
    <div class="zone t-blue mt12" style="padding:10px 16px;">
      <div class="card-b"><strong>🔑 进阶隔离 · Pinned Trusted CLIs（v2.38.0+）：</strong>认证插件（如 Google Workspace）的 CLI 经摘要校验后运行在独立沙箱中，仅持有该插件专属凭据；主终端沙箱无权直接读取这些 Token 或直连对应服务域。</div>
    </div>
    """
    return wrap_sheet(
        "12 · 三大安全支柱：Workspace Trust + OS 原生终端沙箱 + 细粒度权限引擎",
        "先防陌生仓库偷跑代码，再把命令关进操作系统级牢笼，最后用 Deny > Ask > Allow 精细控制每次敏感操作",
        "安全与信任",
        body,
        "权限规则直接编译进沙箱边界（read_file→只读挂载、write_file→读写挂载、read_url→出站白名单），实现策略与内核强一致。",
        SRC_TAG,
        AGY_CSS,
    )


def d13_python_sdk() -> str:
    body = """
    <div class="grid g2" style="gap:16px;align-items:stretch;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">🏗️ 开源 Python SDK 三层架构（<code>google-antigravity v0.1.24</code>）</div></div>
        <div class="col" style="gap:8px;">
          <div class="card b-purple">
            <div class="card-h">Layer 1 · Simplified（应用入口）</div>
            <div class="card-b"><code>async with Agent(config) as agent:</code> — 管理生命周期、校验安全策略底线（传空 <code>policies=[]</code> 配写工具直接抛 <code>ValueError</code>）。</div>
          </div>
          <div class="arr-d" style="padding:2px 0;">▼</div>
          <div class="card b-blue">
            <div class="card-h">Layer 2 · Session（会话与观测）</div>
            <div class="card-b"><code>Conversation</code> / <code>ChatResponse</code> / <code>Step</code> / <code>ToolCall</code> / <code>HookRunner</code> / <code>ToolRunner</code> / <code>TriggerRunner</code>。独立流式游标追踪 Token 用量与上下文压缩事件。</div>
          </div>
          <div class="arr-d" style="padding:2px 0;">▼ 本地 WebSocket（JSON-serialized protobuf）</div>
          <div class="card b-teal">
            <div class="card-h">Layer 3 · Adapter（传输与后端引擎）</div>
            <div class="card-b">拉起打包在 wheel 内的 Go <code>localharness</code> 二进制；统一适配 <code>LocalAgentConfig</code>（Gemini / Vertex）、<code>LiteRTAgentConfig</code>（离线端侧 Gemma 4）、<code>LocalOpenAIAgentConfig</code>（Ollama/vLLM）。</div>
          </div>
        </div>
      </div>

      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft">🧰 五大核心工程能力</div></div>
        <div class="col" style="gap:8px;">
          <div class="card b-green"><div class="card-h">1. Async 生命周期与多会话租赁</div><div class="card-b">标准上下文管理器自动起停与清理；<code>BudgetConfig</code> 主动限制模型调用次数、工具次数与 Token 预算。</div></div>
          <div class="card b-blue"><div class="card-h">2. 结构化输出（Structured Output）</div><div class="card-b">传入 Pydantic 模型或 JSON Schema（<code>response_schema</code>），最终响应强制校验返回强类型对象。</div></div>
          <div class="card b-red"><div class="card-h">3. 声明式策略（<code>google.antigravity.policy</code>）</div><div class="card-b"><code>deny_all()</code>、<code>allow()</code>、<code>ask_user()</code>、<code>confirm_run_command()</code>（默认），支持 <code>when</code> 条件谓词与 MCP 规则重载，并自动继承至子代理。</div></div>
          <div class="card b-teal"><div class="card-h">4. <code>@workflows.define</code>（Beta）</div><div class="card-b">装饰器在导入期提取 AST 改写为隔离工作流脚本，直接获得 IDE 补全、静态类型检查与快速失败。</div></div>
          <div class="card b-amber"><div class="card-h">5. 可观测性 &amp; OpenTelemetry</div><div class="card-b"><code>UsageMetadata</code> 支持 <code>+ / - / * / sum()</code> 与 <code>trajectory_usages</code> 分轨迹统计；<code>otel.get_otel_hooks()</code> 输出完整父子 Span 树。</div></div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14" style="background:#0F172A;border-color:#334155;color:#E2E8F0;">
      <div style="font-size:12px;font-weight:800;color:#C4B5FD;margin-bottom:6px;">最小安全可运行范例（官方 Quickstart · Least-Privilege Policy）</div>
      <div style="font-family:'SF Mono',monospace;font-size:11.5px;line-height:1.58;">
        <span style="color:#93C5FD;">from</span> google.antigravity <span style="color:#93C5FD;">import</span> Agent, LocalAgentConfig, policy<br>
        config = LocalAgentConfig(policies=[policy.deny_all(), policy.allow(<span style="color:#86EFAC;">"view_file"</span>)])<br>
        <span style="color:#93C5FD;">async with</span> Agent(config) <span style="color:#93C5FD;">as</span> agent:<br>
        &nbsp;&nbsp;&nbsp;&nbsp;resp = <span style="color:#93C5FD;">await</span> agent.chat(<span style="color:#86EFAC;">"Summarize README.md and highlight the main entry points."</span>)<br>
        &nbsp;&nbsp;&nbsp;&nbsp;<span style="color:#FCD34D;">print</span>(<span style="color:#93C5FD;">await</span> resp.text(), resp.usage_metadata.total_token_count)
      </div>
    </div>
    """
    return wrap_sheet(
        "13 · Antigravity Python SDK 架构：把官方 Harness 嵌入你的应用与 CI",
        "三层解耦设计 + Go localharness 内核 + 声明式策略 + OTel 追踪，Apache-2.0 开源可直连云端或纯离线端侧模型",
        "SDK 编程",
        body,
        "SDK 默认安全姿态极严：Shell 命令默认封锁、工作区路径默认隔离、传入空策略配写工具直接拒绝启动。",
        SRC_TAG,
        AGY_CSS,
    )


def d14_four_way() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">⚔️ 四大代表性 Agent 架构横向深度对比</div><span class="pill p-purple">各自解决不同核心矛盾</span></div>
      <table class="dtbl">
        <thead>
          <tr>
            <th style="width:138px;">对比维度</th>
            <th style="background:#4C1D95;">🪐 Google Antigravity</th>
            <th style="background:#1E3A8A;">☤ Hermes Agent · v1.0.6</th>
            <th style="background:#0F766E;">◈ OpenAI Codex · 968b740</th>
            <th style="background:#334155;">π Pi · v1.8.0</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>核心定位</strong></td>
            <td>多端 Agent-First 协作平台（App / Mobile / Web / CLI / IDE / SDK）</td>
            <td>全天候自进化 Agent · <code>43</code> 个 <code>turn_*.py</code> 阶段 + <strong>21</strong> 个平台网关</td>
            <td><strong>Rust 177 crates</strong> 本地优先工程编码内核（强沙箱与 Patch 闭环）</td>
            <td>极简可扩展 <strong>TypeScript monorepo</strong> 编码内核（克制内置工具与 Prompt）</td>
          </tr>
          <tr>
            <td><strong>推理与循环策略</strong></td>
            <td><strong>Orchestrator 双模型</strong>（Neon/Carbon 规划 + Helium/Hydrogen 快执）</td>
            <td><strong>37 个 Provider 插件</strong> + 强保 Prompt Caching 前缀稳定</td>
            <td>多档 reasoning effort + <strong><code>guardian-v2/v3</code></strong> 审查 + V8 <code>code-mode</code></td>
            <td>透明直连多厂商循环 + <strong>QuickJS/WASM</strong> <code>pi-codemode</code> 扩展</td>
          </tr>
          <tr>
            <td><strong>人机协作界面</strong></td>
            <td><strong>Artifacts 交付层</strong>（Plan 门禁、Diff、Walkthrough、内置浏览器、MCP Apps）</td>
            <td>21 平台网关适配器消息路由 + <code>Curator</code> 自动策展互动</td>
            <td>终端 TUI / App + PR/Diff 审查流 + <strong><code>apply-patch</code> V4A</strong></td>
            <td>纯净终端流式输出，最小化抽象与界面噪音，全程透明可见</td>
          </tr>
          <tr>
            <td><strong>记忆与定制体系</strong></td>
            <td>5 层发现 + 双 20K 预算池 + <code>AGENTS.md</code> / Skills / Plugins / Hooks / Sidecars</td>
            <td><strong>SQLite WAL (Schema v35) + FTS5</strong> · <code>MEMORY.md</code> / <code>USER.md</code> / <code>SKILL.md</code></td>
            <td>分层 <code>AGENTS.md</code> + 本地会话日志 + 仓库配置</td>
            <td><strong>JSONL tree sessions</strong> 分支会话 + <strong><code>pi-durable</code></strong> 持久化扩展</td>
          </tr>
          <tr>
            <td><strong>多智能体编排</strong></td>
            <td>Subagents（深≤10）+ <code>/run-workflow</code> + <code>/swarm</code> + <code>/boost</code> + <code>/teamwork</code></td>
            <td>子代理委托 + 多 Profile 隔离网关 + 后台定时任务调度</td>
            <td>本地 <strong><code>agent-message-board</code></strong> 多代理总线 + 并行子代理协同</td>
            <td>单线程优先，按需通过外部组合与插件扩展多代理能力</td>
          </tr>
          <tr>
            <td><strong>安全与沙箱</strong></td>
            <td>Workspace Trust + OS 沙箱（Seatbelt / NS / AppContainer）+ <code>Deny&gt;Ask&gt;Allow</code></td>
            <td><strong>7 种内置终端后端（含 <code>device</code>）</strong>+ 安全审批与路径隔离</td>
            <td>本地 <strong><code>bwrap + seccomp</code></strong>（Landlock 为 legacy）/ Seatbelt <code>(deny default)</code> / Windows ACL</td>
            <td>透明可见本地执行，依赖显式工具审阅与外部容器隔离</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="grid g4 mt14">
      <div class="card b-purple"><div class="card-h">学 Antigravity</div><div class="card-b">透明 Artifacts 门禁、双模型 Orchestrator、MCP Apps 富交互与企业级多端信任边界。</div></div>
      <div class="card b-blue"><div class="card-h">学 Hermes</div><div class="card-b">43 阶段管线、Prompt Cache 保鲜、Schema v35 记忆策展与 7 种后端 + 21 网关。</div></div>
      <div class="card b-teal"><div class="card-h">学 Codex</div><div class="card-b">Rust 本地原生沙箱（bwrap+seccomp / Seatbelt / ACL）、多代理总线与 <code>apply-patch</code> V4A。</div></div>
      <div class="card b-slate"><div class="card-h">学 Pi</div><div class="card-b">TS monorepo 极简哲学：JSONL 树状会话、QuickJS/WASM <code>pi-codemode</code> 与显式扩展。</div></div>
    </div>
    """
    return wrap_sheet(
        "14 · 四大架构横向对比：Google Antigravity vs Hermes vs Codex vs Pi",
        "对齐公开基线（Hermes v1.0.6 / Codex 968b740 / Pi v1.8.0）：每套顶级 Harness 都针对核心瓶颈做了精准权衡",
        "横向对比",
        body,
        "Antigravity 赢在“平台化透明协作”，Hermes 赢在“自进化与 43 阶段管线”，Codex 赢在“Rust 本地沙箱与总线”，Pi 赢在“极简掌控感”。",
        SRC_TAG,
        AGY_CSS,
    )


def d15_design_patterns() -> str:
    items = [
        ("1", "b-purple", "n-purple", "双模型协作而非入口路由", "单 Turn 内由强模型规划+复核、快模型执行，失败两次自动回交，兼顾质量与配额。"),
        ("2", "b-blue", "n-blue", "Artifacts 里程碑异步审阅", "把黑盒工具流变成 Plan 门禁与 Walkthrough 验收单，让人从盯梢变为批注。"),
        ("3", "b-teal", "n-teal", "5 层发现 + Realpath 去重", "从仓库个人目录到内置目录严格排序，Rules 累加、Skills 单胜出，杜绝双倍加载。"),
        ("4", "b-amber", "n-amber", "双独立 20K 预算渐进披露", "Rules 与 Customizations 各自控账，日常只挂摘要索引，正文与大文档按需翻开。"),
        ("5", "b-green", "n-green", "Negative Triggers 防误触发", "在 Skill description 末尾写明“Don't use for…”，降低技能库膨胀后的路由误判。"),
        ("6", "b-red", "n-red", "Deny &gt; Ask &gt; Allow 与隐含规则", "策略引擎严格偏安全；策略规则直接编译为 OS 沙箱挂载与出站网络白名单。"),
        ("7", "b-purple", "n-purple", "仓库信任门（Workspace Trust）", "静态规则可先读，可执行 Hooks/MCP/Agents 必须显式信任，阻断恶意仓库偷跑。"),
        ("8", "b-blue", "n-blue", "确定性流程交还代码", "/run-workflow 用 Python 控并行与串行，模型只填 JSON Schema 表单，主会话零噪音。"),
        ("9", "b-teal", "n-teal", "Swarm 闲置休眠零消耗", "协作团队走公共看板 @mention，无事者挂起不耗 Token，附带 @verifier 与 @monitor。"),
        ("10", "b-amber", "n-amber", "认证与支付权永留人类", "浏览器代理遇 SSO/MFA/CAPTCHA 自动停下交人接管，支付与上传即使 Turbo 也硬拦。"),
    ]
    cards = "\n".join(
        f'<div class="card {bc}"><div class="card-h"><span class="num {nc}">{n}</span>{t}</div><div class="card-b">{d}</div></div>'
        for n, bc, nc, t, d in items
    )
    body = f'<div class="grid g2" style="gap:11px;">{cards}</div>'
    return wrap_sheet(
        "15 · 从 Google Antigravity 提炼的 10 条黄金 Agent 平台设计模式",
        "直接可抄作业的工程清单：无论你自研内部 Coding Agent 还是业务智能体平台，都能立刻套用",
        "设计模式",
        body,
        "伟大的 Agent 平台设计核心只有一句话：让模型负责模糊推理，让确定性代码、沙箱与结构化门禁负责所有可靠性底线。",
        SRC_TAG,
        AGY_CSS,
    )


def d16_evolution() -> str:
    body = """
    <div class="grid g3" style="gap:12px;">
      <div class="card b-slate">
        <div class="card-h"><span class="num n-slate">0</span>骨架与契约</div>
        <div class="card-b">明确零依赖纯 Python 3.9+ 标准库底线与 6 大模块职责，设计 <code>--demo</code> 无 Key 端到端演示脚本。</div>
      </div>
      <div class="card b-blue">
        <div class="card-h"><span class="num n-blue">1</span>Artifacts 透明层</div>
        <div class="card-b">实现 <code>ArtifactStore</code>：落盘 <code>implementation_plan.md</code>、强制审批门禁、行内批注、清单同步与 <code>walkthrough.md</code>。</div>
      </div>
      <div class="card b-purple">
        <div class="card-h"><span class="num n-purple">2</span>5 层发现与渐进披露</div>
        <div class="card-b">实现 <code>customizations.py</code>：向上扫至 <code>.git/.jj</code>、5 层覆盖优先级、符号链接 <code>realpath</code> 去重、Skill 正文懒加载与 20K 降级。</div>
      </div>
      <div class="card b-red">
        <div class="card-h"><span class="num n-red">3</span>Hooks 与权限引擎</div>
        <div class="card-b">实现 <code>hooks_policy.py</code>：<code>PreToolUse</code> 拦截 / <code>PostToolUse</code> 审计 + <code>Deny &gt; Ask &gt; Allow</code> 与隐含读写规则。</div>
      </div>
      <div class="card b-teal">
        <div class="card-h"><span class="num n-teal">4</span>双模型 Orchestrator</div>
        <div class="card-b">实现 <code>orchestrator.py</code>：Planner 出计划，Executor 跑步骤；遇策略阻断、Hook 拦截或连续失败 2 次自动回交重规划。</div>
      </div>
      <div class="card b-green">
        <div class="card-h"><span class="num n-green">5</span>并发与 Swarm 看板</div>
        <div class="card-b">实现 <code>workflow.py</code>：保序 <code>parallel()</code>、串行 <code>pipeline()</code>、深度≤10 子代理隔离器与 <code>@mention</code> 自动唤醒 <code>SwarmBoard</code>。</div>
      </div>
    </div>

    <div class="zone t-purple mt14">
      <div class="zone-title"><div class="zleft">Stage 6 · 集成验证与 13 项行为契约测试全绿闭环</div><span class="pill p-green">python3 -m unittest · 0.019s OK</span></div>
      <div class="flex" style="align-items:center;gap:10px;">
        <div class="card" style="flex:1;text-align:center;"><strong>1. 发现</strong><br><span style="font-size:11px;color:#475569;">5 层覆盖 + 去重</span></div>
        <span>➔</span>
        <div class="card" style="flex:1;text-align:center;"><strong>2. 计划门禁</strong><br><span style="font-size:11px;color:#475569;">评论 + Proceed</span></div>
        <span>➔</span>
        <div class="card" style="flex:1;text-align:center;"><strong>3. 执行与拦阻</strong><br><span style="font-size:11px;color:#475569;">Hook 拦截 .env</span></div>
        <span>➔</span>
        <div class="card" style="flex:1;text-align:center;"><strong>4. 回交重规划</strong><br><span style="font-size:11px;color:#475569;">plan v1 → v2</span></div>
        <span>➔</span>
        <div class="card" style="flex:1;text-align:center;"><strong>5. 并发与看板</strong><br><span style="font-size:11px;color:#475569;">3 并发 + @verifier</span></div>
        <span>➔</span>
        <div class="card" style="flex:1;text-align:center;"><strong>6. 竣工报告</strong><br><span style="font-size:11px;color:#475569;">walkthrough.md</span></div>
      </div>
    </div>
    """
    return wrap_sheet(
        "16 · Mini-Antigravity 6 阶段渐进构建路线图（Stage 0 → Stage 6）",
        "把宏大的多端平台拆成 6 个低耦合、可单测的小模块，每走一步都能跑通并亲眼验证核心不变量",
        "实战路线",
        body,
        "造轮子不是复制所有 UI，而是用 1,307 行纯净标准库代码锁死“透明计划、分层发现、渐进披露、硬拦截、双模型回交、并行编排”六大灵魂。",
        SRC_TAG,
        AGY_CSS,
    )


def d17_blueprint() -> str:
    body = """
    <div class="grid g3" style="gap:12px;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft">📦 <code>orchestrator.py</code></div><span class="chip c-purple">核心状态机</span></div>
        <div class="card-b">
          <ul>
            <li><code>Plan</code> / <code>PlanStep</code> / <code>ExecutionResult</code></li>
            <li><code>OrchestratorEngine</code></li>
            <li><code>_apply_replan()</code> 统一同步产物</li>
            <li>触发回交：策略阻断 / Hook 拦截 / 连续失败 2 次 / 定期复核</li>
          </ul>
        </div>
      </div>
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">📄 <code>artifacts.py</code></div><span class="chip c-blue">透明协作</span></div>
        <div class="card-b">
          <ul>
            <li><code>ArtifactStore</code> / <code>ChecklistItem</code></li>
            <li><code>FeedbackGateError</code> 阻断越权执行</li>
            <li><code>implementation_plan.md</code> 实时清单回写</li>
            <li><code>walkthrough.md</code> 证据汇总落盘</li>
          </ul>
        </div>
      </div>
      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft">🧩 <code>customizations.py</code></div><span class="chip c-teal">发现与披露</span></div>
        <div class="card-b">
          <ul>
            <li><code>discover_customizations()</code> 5 层扫描</li>
            <li><code>find_repo_root()</code> 识别 <code>.git/.jj</code></li>
            <li><code>realpath</code> 去重防双倍加载</li>
            <li><code>build_prompt_context()</code> 懒加载 + 预算降级</li>
          </ul>
        </div>
      </div>
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">🛡️ <code>hooks_policy.py</code></div><span class="chip c-red">安全护栏</span></div>
        <div class="card-b">
          <ul>
            <li><code>HookRegistry</code> 正则匹配器 + 审计日志</li>
            <li><code>PreToolUse</code> 阻断 / <code>PostToolUse</code> 记录</li>
            <li><code>PermissionEngine</code> <code>Deny &gt; Ask &gt; Allow</code></li>
            <li>隐含规则：<code>write→read</code> / <code>deny read→deny write</code></li>
          </ul>
        </div>
      </div>
      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft">🔀 <code>workflow.py</code></div><span class="chip c-amber">多代理原语</span></div>
        <div class="card-b">
          <ul>
            <li><code>parallel()</code> 线程池保序并发扇出</li>
            <li><code>pipeline()</code> 串行阶段编排</li>
            <li><code>SubagentRunner</code> 隔离空上下文 + 深≤10</li>
            <li><code>SwarmBoard</code> <code>@name/@all</code> 自动唤醒</li>
          </ul>
        </div>
      </div>
      <div class="zone t-green">
        <div class="zone-title"><div class="zleft">🖥️ <code>cli.py</code></div><span class="chip c-green">零依赖演示</span></div>
        <div class="card-b">
          <ul>
            <li><code>python3 -m mini_antigravity.cli --demo</code></li>
            <li>内置临时仓库模拟 5 层目录与符号链接</li>
            <li>完整串起：发现→审批→拦截→重规划→并行→看板→报告</li>
            <li>0 API Key · 0 第三方依赖</li>
          </ul>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">✅ 13 项行为契约测试矩阵（<code>tests/test_mini_antigravity.py</code>）</div><span class="pill p-green">13 / 13 PASS</span></div>
      <div class="grid g3" style="font-size:11px;line-height:1.55;">
        <div>
          • <code>test_01</code> 5 层优先级覆盖（T1→T5）<br>
          • <code>test_02</code> 符号链接 realpath 去重<br>
          • <code>test_03</code> Skill 正文懒加载未提前注入<br>
          • <code>test_04</code> Rules 四种 trigger 与无效丢弃<br>
          • <code>test_05</code> 预算溢出自动降级为指针
        </div>
        <div>
          • <code>test_06</code> 连续失败 2 次回交重规划<br>
          • <code>test_07</code> Hook PreTool 阻断与 Post 审计<br>
          • <code>test_08</code> Deny&gt;Ask&gt;Allow 与隐含规则<br>
          • <code>test_09</code> Plan 审批门与清单同步<br>
          • <code>test_10</code> parallel 保序与 pipeline 串行
        </div>
        <div>
          • <code>test_11</code> 子代理上下文隔离与深≤10<br>
          • <code>test_12</code> Swarm @提及唤醒与 killed 屏蔽<br>
          • <code>test_13</code> CLI <code>--demo</code> 端到端全链路
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "17 · Mini-Antigravity 模块蓝图与 13 项自动化契约测试",
        "每个模块都一一映射公开官方架构文档中的核心契约，并用可重复执行的 unittest 把边界条件焊死",
        "代码蓝图",
        body,
        "阅读架构图只是第一步；跑通 <code>test_mini_antigravity.py</code> 和 <code>--demo</code>，这些抽象概念才真正长在你的手上。",
        SRC_TAG,
        AGY_CSS,
    )


DIAGRAMS = [
    ("00-cover.png", d00_cover),
    ("01-antigravity-panorama.png", d01_panorama),
    ("02-antigravity-e2e-swimlane.png", d02_e2e_swimlane),
    ("03-orchestrator-dual-model.png", d03_orchestrator_dual),
    ("04-artifacts-verification-ux.png", d04_artifacts_ux),
    ("05-customization-discovery.png", d05_discovery),
    ("06-progressive-disclosure.png", d06_progressive_disclosure),
    ("07-five-customization-types.png", d07_five_types),
    ("08-mcp-and-mcp-apps.png", d08_mcp_apps),
    ("09-browser-verification-agent.png", d09_browser_agent),
    ("10-multi-agent-patterns.png", d10_multi_agent_patterns),
    ("11-dynamic-workflows-pipeline.png", d11_dynamic_workflows),
    ("12-permissions-sandbox-trust.png", d12_permissions_sandbox),
    ("13-antigravity-python-sdk.png", d13_python_sdk),
    ("14-four-way-comparison.png", d14_four_way),
    ("15-antigravity-design-patterns.png", d15_design_patterns),
    ("16-mini-antigravity-evolution.png", d16_evolution),
    ("17-mini-antigravity-blueprint.png", d17_blueprint),
]


def _render_one(item: tuple[str, object]) -> tuple[str, int, int, int]:
    fname, fn = item
    html = fn()
    w, h, sz = render_html_to_png(html, OUT_DIR / fname)
    return fname, w, h, sz


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Use max_workers=1 to avoid Headless Chrome contention
    with ThreadPoolExecutor(max_workers=1) as pool:
        for fname, w, h, sz in pool.map(_render_one, DIAGRAMS):
            print(f"[ok] {fname:38s} {w}x{h}  ({sz / 1024:.1f} KB)")
    print(f"Rendered {len(DIAGRAMS)} diagrams to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
