#!/usr/bin/env python3
"""Render all 18 2x Retina PNG architecture diagrams for 02-openai-codex.

Uses shared/diagram_kit.py and runs strictly sequentially (max_workers=1)
to avoid Headless Chrome contention.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "shared"))

from diagram_kit import render_html_to_png, wrap_raw_page, wrap_sheet  # noqa: E402

OUT_DIR = ROOT / "assets" / "diagrams"
SOURCE_TAG = "openai/codex @ 968b740 · codex-rs"

# Slight emerald accent override matching 02-openai-codex theme
EMERALD_CSS = """
.hdr-bar { background: linear-gradient(180deg, #065F46 0%, #059669 100%); }
.hdr-badge { background: #ECFDF5; color: #065F46; border-color: #A7F3D0; }
.takeaway .tk-tag { color: #6EE7B7; }
"""


def sheet(title: str, subtitle: str, badge: str, body_html: str, takeaway: str, extra_css: str = "") -> str:
    return wrap_sheet(
        title=title,
        subtitle=subtitle,
        badge=badge,
        body_html=body_html,
        takeaway=takeaway,
        source_tag=SOURCE_TAG,
        extra_css=EMERALD_CSS + "\n" + extra_css,
    )


def d00_cover() -> str:
    css = """
html, body { background: #071318; }
.cover {
  width: 1440px;
  min-height: 760px;
  padding: 58px 72px 54px 72px;
  background:
    radial-gradient(ellipse 900px 520px at 88% 12%, rgba(5, 150, 105, 0.34) 0%, rgba(5, 150, 105, 0) 70%),
    radial-gradient(ellipse 760px 460px at 14% 88%, rgba(15, 118, 110, 0.28) 0%, rgba(15, 118, 110, 0) 72%),
    linear-gradient(135deg, #06141C 0%, #0B192C 48%, #06211B 100%);
  color: #F8FAFC;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.grid-bg {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(167, 243, 208, 0.045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(167, 243, 208, 0.045) 1px, transparent 1px);
  background-size: 48px 48px;
  pointer-events: none;
}
.top-row {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(16, 185, 129, 0.16);
  border: 1px solid rgba(110, 231, 183, 0.38);
  color: #A7F3D0;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.9px;
}
.sha-pill {
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.65);
  border: 1px solid rgba(148, 163, 184, 0.32);
  color: #CBD5E1;
  font-family: "SF Mono", "JetBrains Mono", Menlo, monospace;
  font-size: 12.5px;
}
.hero {
  position: relative;
  margin-top: 38px;
}
.kicker {
  color: #34D399;
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 2.2px;
  margin-bottom: 14px;
}
.hero h1 {
  font-size: 56px;
  line-height: 1.18;
  font-weight: 900;
  letter-spacing: -1px;
  color: #FFFFFF;
  max-width: 1180px;
}
.hero p {
  margin-top: 22px;
  font-size: 20px;
  line-height: 1.62;
  color: #CBD5E1;
  max-width: 1140px;
}
.tags {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 30px;
}
.tag {
  padding: 7px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #E2E8F0;
  font-size: 13px;
  font-weight: 600;
}
.stats {
  position: relative;
  margin-top: 38px;
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 16px;
}
.stat {
  background: rgba(15, 23, 42, 0.62);
  border: 1px solid rgba(110, 231, 183, 0.22);
  border-radius: 14px;
  padding: 20px 22px;
}
.stat-v {
  font-size: 31px;
  font-weight: 900;
  color: #FFFFFF;
  letter-spacing: -0.5px;
  line-height: 1.15;
}
.stat-v.em { color: #6EE7B7; }
.stat-l {
  margin-top: 7px;
  font-size: 12.5px;
  color: #94A3B8;
  line-height: 1.4;
}
"""
    body = """
<div class="cover canvas">
  <div class="grid-bg"></div>
  <div class="top-row">
    <div class="eyebrow">⚡ ARCHITECTURAL DEEP DIVE &amp; BUILD GUIDE</div>
    <div class="sha-pill">openai/codex @ 968b740 · Edition 2024 · 2026.12</div>
  </div>
  <div class="hero">
    <div class="kicker">FROM RUST WORKSPACE ANATOMY TO YOUR OWN MINI-CODEX</div>
    <h1>一文读懂 OpenAI Codex CLI (Rust) 架构设计：<br>深度拆解与手搓实战</h1>
    <p>穿越 177 个 Cargo Workspace Crate 的工业级源码：彻底拆解 SQ/EQ 异步队列、Responses API 上下文分片、apply-patch V4A 原子引擎、三大 OS 原生沙箱（Seatbelt / bwrap+seccomp / Windows ACL）、ExecPolicy 审批规则、V8 Code Mode、Guardian 安全评审与 App-Server 统一协议，并附带零依赖可运行的 Mini-Codex 完整实战框架。</p>
  </div>
  <div class="tags">
    <span class="tag">177 个 Cargo Crates</span>
    <span class="tag">SQ / EQ 双队列解耦</span>
    <span class="tag">apply-patch V4A 语法</span>
    <span class="tag">Seatbelt / bwrap+seccomp / ACL</span>
    <span class="tag">ExecPolicy Starlark 规则</span>
    <span class="tag">V8 Code Mode 运行时</span>
    <span class="tag">Guardian v2 / v3 安全评审</span>
    <span class="tag">零依赖 Mini-Codex 源码</span>
  </div>
  <div class="stats">
    <div class="stat"><div class="stat-v">10 章</div><div class="stat-l">前言 + 10 章深度拆解与实战</div></div>
    <div class="stat"><div class="stat-v">18 张</div><div class="stat-l">2x Retina 高清架构信息图</div></div>
    <div class="stat"><div class="stat-v em">24,000+</div><div class="stat-l">纯汉字白话精讲 · 源码级锚定</div></div>
    <div class="stat"><div class="stat-v">7 模块</div><div class="stat-l">纯标准库可跑 Mini-Codex</div></div>
    <div class="stat"><div class="stat-v">14 项</div><div class="stat-l">自动化行为契约测试全绿验证</div></div>
  </div>
</div>
"""
    return wrap_raw_page(body, css)


def d01_workspace() -> str:
    body = """
<div class="col" style="gap:11px;">
  <div class="zone t-slate">
    <div class="zone-title"><div class="zleft"><span class="pill p-navy">L1 接入与前端层</span> 统一多端入口 · 全部通过 App-Server / 协议通信</div><span class="chip">CLI / TUI / IDE / Desktop / Remote</span></div>
    <div class="grid g5">
      <div class="card b-slate"><div class="card-h">cli / arg0</div><div class="card-b">命令行入口、多合一二进制自调用（<span class="mono">--codex-run-as-apply-patch</span>）</div></div>
      <div class="card b-slate"><div class="card-h">tui</div><div class="card-b">全屏终端 UI，消费 Event 流、渲染 Diff、审批弹窗、语音交接</div></div>
      <div class="card b-slate"><div class="card-h">app-server</div><div class="card-b">统一宿主服务进程，驱动 IDE、桌面端、Web 与远程客户端</div></div>
      <div class="card b-slate"><div class="card-h">app-server-protocol</div><div class="card-b">无 jsonrpc 字段的精简 RPC，导出 TS 与 JSON Schema</div></div>
      <div class="card b-slate"><div class="card-h">app-server-daemon</div><div class="card-b">托管后台守护进程、线程恢复、远程控制与自动更新</div></div>
    </div>
  </div>

  <div class="zone t-green">
    <div class="zone-title"><div class="zleft"><span class="pill p-green">L2 核心引擎与协议层</span> 会话调度、模型通信、上下文装配与工具路由</div><span class="chip c-green">6,727 个 .rs 文件</span></div>
    <div class="grid g4">
      <div class="card b-green"><div class="card-h">core</div><div class="card-b">Session / Turn 状态机、SQ/EQ 通道（容量 512）、<span class="mono">ModelClient</span>、安全决策</div></div>
      <div class="card b-green"><div class="card-h">protocol</div><div class="card-b"><span class="mono">Op</span> / <span class="mono">Event</span> / <span class="mono">EventMsg</span> / <span class="mono">SandboxPolicy</span> / <span class="mono">AskForApproval</span></div></div>
      <div class="card b-green"><div class="card-h">context-fragments</div><div class="card-b"><span class="mono">RenderedFragment</span>、世界状态增量、侧边对话与引用</div></div>
      <div class="card b-green"><div class="card-h">models-manager / codex-api</div><div class="card-b">Responses API HTTP/WebSocket 客户端、重试与缓存键</div></div>
    </div>
  </div>

  <div class="zone t-amber">
    <div class="zone-title"><div class="zleft"><span class="pill p-amber">L3 执行、补丁、沙箱与安全层</span> 将大模型意图关进操作系统笼子</div><span class="chip c-amber">防逃逸 · 原子回滚</span></div>
    <div class="grid g5">
      <div class="card b-amber"><div class="card-h">apply-patch</div><div class="card-b">V4A 补丁文法解析、流式 parser、4 级模糊行匹配</div></div>
      <div class="card b-amber"><div class="card-h">execpolicy (+rules)</div><div class="card-b">Starlark 声明式规则引擎：<span class="mono">Allow / Prompt / PromptUser / Forbidden</span></div></div>
      <div class="card b-amber"><div class="card-h">sandboxing</div><div class="card-b">跨平台抽象：<span class="mono">SandboxManager</span> + Seatbelt <span class="mono">.sbpl</span></div></div>
      <div class="card b-amber"><div class="card-h">linux-sandbox / bwrap</div><div class="card-b">内置 bubblewrap 挂载隔离 + seccomp BPF 过滤</div></div>
      <div class="card b-amber"><div class="card-h">windows-sandbox-* / mxc</div><div class="card-b">ACL、受限令牌、DPAPI、ConPTY 与 MXC 隔离服务</div></div>
    </div>
  </div>

  <div class="zone t-purple">
    <div class="zone-title"><div class="zleft"><span class="pill p-purple">L4 代码模式与 AI 安全审查层</span> 进程隔离的 V8 执行与独立 Guardian 哨兵</div><span class="chip c-purple">Host / Protocol / Runtime</span></div>
    <div class="grid g4">
      <div class="card b-purple"><div class="card-h">code-mode / host</div><div class="card-b">gRPC 宿主持有工具目录，隔离管理运行时生命周期</div></div>
      <div class="card b-purple"><div class="card-h">code-mode-protocol</div><div class="card-b">JSON Schema → TypeScript 签名生成器与消息契约</div></div>
      <div class="card b-purple"><div class="card-h">code-mode-runtime</div><div class="card-b">嵌入式 V8 Isolate，支持 <span class="mono">V8JitMode::Disabled</span></div></div>
      <div class="card b-purple"><div class="card-h">guardian-context</div><div class="card-b">证据裁剪、预算控制、Action 呈现与审计轨迹</div></div>
    </div>
  </div>

  <div class="zone t-teal">
    <div class="zone-title"><div class="zleft"><span class="pill p-teal">L5 多智能体、扩展与持久化层</span> 17 个 <span class="mono">ext/</span> 插件 + 31 个 <span class="mono">utils/</span> 基础件</div><span class="chip c-teal">ext/* + rollout + state</span></div>
    <div class="grid g4">
      <div class="card b-teal"><div class="card-h">agent-graph-store / roles</div><div class="card-b">父子线程拓扑图（<span class="mono">Open/Closed</span>）、角色配置发现加载</div></div>
      <div class="card b-teal"><div class="card-h">message-board*</div><div class="card-b">本地/远程代理留言板与协作消息调度</div></div>
      <div class="card b-teal"><div class="card-h">ext/* (17 个)</div><div class="card-b">guardian-v2/v3、memories、mcp、skills、connectors、web-search、goal</div></div>
      <div class="card b-teal"><div class="card-h">rollout / config / keyring</div><div class="card-b">JSONL 反向扫描 + SQLite 索引、JSON Schema、系统钥匙串</div></div>
    </div>
  </div>

  <div class="grid g4" style="margin-top:2px;">
    <div class="card" style="background:#0F172A;color:#F8FAFC;border-color:#1E293B;"><div style="font-size:22px;font-weight:900;color:#6EE7B7;">177</div><div style="font-size:11.5px;color:#CBD5E1;">Cargo Workspace 成员 Crate</div></div>
    <div class="card" style="background:#0F172A;color:#F8FAFC;border-color:#1E293B;"><div style="font-size:22px;font-weight:900;color:#6EE7B7;">3,959 / 6,727</div><div style="font-size:11.5px;color:#CBD5E1;">非测试 / 全部 Rust 源文件</div></div>
    <div class="card" style="background:#0F172A;color:#F8FAFC;border-color:#1E293B;"><div style="font-size:22px;font-weight:900;color:#6EE7B7;">17 ext · 31 utils</div><div style="font-size:11.5px;color:#CBD5E1;">扩展包与复用工具库拆分</div></div>
    <div class="card" style="background:#0F172A;color:#F8FAFC;border-color:#1E293B;"><div style="font-size:22px;font-weight:900;color:#6EE7B7;">Rust 2024</div><div style="font-size:11.5px;color:#CBD5E1;">Apache-2.0 协议 · Workspace 统一管理</div></div>
  </div>
</div>
"""
    return sheet(
        "codex-rs 工作区全景与分层架构图",
        "真实拆解 openai/codex @ 968b740：177 个 Crate 如何按职责切出清晰的 5 层边界",
        "01 · Workspace 全景",
        body,
        "先分协议与边界，再堆能力——protocol/app-server-protocol 定契约，core 管状态机，sandboxing/apply-patch 管副作用，ext/ 管业务扩展。",
    )


def d02_swimlane() -> str:
    css = """
.lane-tbl { width:100%; border-collapse:separate; border-spacing:6px; }
.lane-hdr {
  background:#0F172A; color:#F8FAFC; font-weight:800; font-size:12px;
  text-align:center; padding:8px 6px; border-radius:8px;
}
.lane-hdr.h-green { background:#065F46; }
.lane-hdr.h-blue { background:#1E3A8A; }
.lane-hdr.h-amber { background:#92400E; }
.lane-hdr.h-purple { background:#5B21B6; }
.lane-hdr.h-teal { background:#115E59; }
.step-row-lbl {
  font-size:11px; font-weight:800; color:#475569; text-align:center;
  background:#F1F5F9; border-radius:7px; padding:6px 4px; width:56px;
}
.cell { min-height:38px; padding:6px 8px; border-radius:7px; font-size:11px; line-height:1.38; color:#0F172A; }
.c-empty { background:#F8FAFC; border:1px dashed #E2E8F0; }
.c-act { background:#FFFFFF; border:1.5px solid #94A3B8; font-weight:600; box-shadow:0 1px 3px rgba(15,23,42,0.05); }
.c-g { background:#ECFDF5; border:1.5px solid #34D399; }
.c-b { background:#EFF6FF; border:1.5px solid #60A5FA; }
.c-a { background:#FFFBEB; border:1.5px solid #FBBF24; }
.c-p { background:#F5F3FF; border:1.5px solid #A78BFA; }
.c-t { background:#F0FDFA; border:1.5px solid #2DD4BF; }
.c-r { background:#FEF2F2; border:1.5px solid #F87171; }
"""
    body = """
<table class="lane-tbl">
  <thead>
    <tr>
      <th style="width:56px;font-size:11px;color:#64748B;">步骤</th>
      <th class="lane-hdr" style="width:15%;">👤 用户 / TUI</th>
      <th class="lane-hdr h-blue" style="width:14%;">App-Server</th>
      <th class="lane-hdr h-green" style="width:16%;">SQ / EQ 通道</th>
      <th class="lane-hdr h-green" style="width:18%;">codex-core</th>
      <th class="lane-hdr h-purple" style="width:14%;">Responses API</th>
      <th class="lane-hdr h-amber" style="width:14%;">Sandbox / Patch</th>
      <th class="lane-hdr h-teal" style="width:13%;">Rollout 持久化</th>
    </tr>
  </thead>
  <tbody>
    <tr><td class="step-row-lbl">01</td><td class="cell c-act">输入需求：“修复解析越界并跑单测”</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">02</td><td class="cell c-empty"></td><td class="cell c-b">封装 <span class="mono">TurnInput</span> 与环境权限配置</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">03</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g">写入有界 SQ (<span class="mono">cap=512</span>) 分配 <span class="mono">id</span></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">04</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g">拉取 Submission，触发 <span class="mono">UserPromptSubmit</span> Hook</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">05</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g">装配 <span class="mono">WorldState</span> + 上下文分片 + 工具 Schema</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-t">追加用户消息 JSONL</td></tr>
    <tr><td class="step-row-lbl">06</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-p">流式推理（WS/SSE + Prompt Cache Key）</td><td class="cell c-empty"></td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">07</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g">发射 <span class="mono">EventMsg</span> 文本/推理增量</td><td class="cell c-g">收集完整 <span class="mono">apply_patch</span> 工具调用</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">08</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g"><span class="mono">execpolicy</span> + <span class="mono">Guardian</span> 预检风险</td><td class="cell c-empty"></td><td class="cell c-a">解析 V4A Hunk + 检查工作区边界</td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">09</td><td class="cell c-act">（如需审批）用户按下 Allow</td><td class="cell c-b">回传 <span class="mono">ReviewDecision</span></td><td class="cell c-g">通过 <span class="mono">Answer</span> 唤醒挂起 Turn</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-a">原子写入文件（失败则全量回滚）</td><td class="cell c-empty"></td></tr>
    <tr><td class="step-row-lbl">10</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g">第二轮请求执行 <span class="mono">cargo test</span></td><td class="cell c-p">返回 shell 调用</td><td class="cell c-a">Seatbelt / bwrap+seccomp 沙箱内跑测试</td><td class="cell c-t">追加工具输出与耗时</td></tr>
    <tr><td class="step-row-lbl">11</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-g">汇总测试通过结果，收口 Turn</td><td class="cell c-p">生成最终人类可读答复</td><td class="cell c-empty"></td><td class="cell c-t">记录 Turn 完结与 token 用量</td></tr>
    <tr><td class="step-row-lbl">12</td><td class="cell c-act">渲染 Diff 摘要与绿灯结果</td><td class="cell c-b">广播线程状态更新</td><td class="cell c-g">输出 <span class="mono">TaskComplete</span> 事件</td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-empty"></td><td class="cell c-t">同步 SQLite 会话索引</td></tr>
  </tbody>
</table>
"""
    return sheet(
        "一次真实编码任务的 12 步端到端泳道图",
        "从用户输入到测试通过并落盘：7 个泳道各自只干一件事，所有跨层交互都经过强类型消息",
        "02 · E2E 泳道图",
        body,
        "UI 从不直接跑命令或改文件，它只向 SQ 投递意图并订阅 EQ 事件；真正产生副作用的永远是被策略和沙箱双重包夹的执行层。",
        extra_css=css,
    )


def d03_sq_eq() -> str:
    body = """
<div class="col" style="gap:14px;">
  <div class="flex" style="align-items:stretch;gap:12px;">
    <div class="zone t-blue" style="width:23%;">
      <div class="zone-title"><div class="zleft"><span class="pill p-blue">前端 / 宿主</span></div></div>
      <div class="col">
        <div class="card b-blue"><div class="card-h">TUI 终端界面</div><div class="card-b">渲染键盘输入、流式 Markdown、Diff 预览与审批弹窗</div></div>
        <div class="card b-blue"><div class="card-h">App-Server RPC</div><div class="card-b">承接 IDE / 桌面端 / 远程客户端连接</div></div>
        <div class="card b-blue"><div class="card-h">父 Agent / Subagent</div><div class="card-b">通过 <span class="mono">codex_delegate</span> 桥接子会话</div></div>
      </div>
    </div>

    <div class="col" style="width:26%;justify-content:space-between;">
      <div class="zone t-green" style="flex:1;">
        <div class="zone-title"><div class="zleft"><span class="pill p-green">SQ · 提交队列</span></div><span class="chip c-green">cap = 512</span></div>
        <div class="card b-green">
          <div class="card-h"><span class="mono">tx_sub → rx_sub</span></div>
          <div class="card-b">
            <span class="mono">async_channel::bounded(512)</span><br>
            承载 <span class="mono">SubmissionOp</span>：
            <ul>
              <li><span class="mono">Protocol(Box&lt;Op&gt;)</span></li>
              <li><span class="mono">TurnInput</span>（附带 reply oneshot）</li>
              <li><span class="mono">Answer(QueuedAnswer)</span></li>
              <li><span class="mono">AttachEnvironment</span> / <span class="mono">StopWorker</span></li>
            </ul>
          </div>
        </div>
        <div style="font-size:11px;color:#065F46;font-weight:700;margin-top:8px;text-align:center;">→ 单向背压输入 · 每条携带唯一 id →</div>
      </div>

      <div class="zone t-purple" style="flex:1;">
        <div class="zone-title"><div class="zleft"><span class="pill p-purple">EQ · 事件队列</span></div><span class="chip c-purple">关联 id</span></div>
        <div class="card b-purple">
          <div class="card-h"><span class="mono">tx_event → rx_event</span></div>
          <div class="card-b">
            输出强类型 <span class="mono">Event { id, msg: EventMsg }</span>：
            <ul>
              <li><span class="mono">Error</span> / <span class="mono">Warning</span> / <span class="mono">AuthRecovery</span></li>
              <li>文本与推理流式增量 Delta</li>
              <li>审批请求 / 文件改动 / 终端输出</li>
              <li>Turn 开始、中断与完结里程碑</li>
            </ul>
          </div>
        </div>
        <div style="font-size:11px;color:#5B21B6;font-weight:700;margin-top:8px;text-align:center;">← 异步广播事件 · 断线可重放 ←</div>
      </div>
    </div>

    <div class="zone t-slate" style="width:51%;">
      <div class="zone-title"><div class="zleft"><span class="pill p-navy">Session Core · 单写者状态机</span></div><span class="chip">core/src/session/</span></div>
      <div class="grid g2">
        <div class="card b-slate"><div class="card-h">Submission Dispatcher</div><div class="card-b">循环消费 <span class="mono">rx_sub</span>，决定启动新 Turn、向当前 Turn 注入纠偏（Steer）或立即 Interrupt。</div></div>
        <div class="card b-slate"><div class="card-h">Turn Actor &amp; 挂起恢复</div><div class="card-b">遇到审批/用户输入时释放执行锁，等待 <span class="mono">SubmissionOp::Answer</span> 投递后精准恢复。</div></div>
        <div class="card b-teal"><div class="card-h">Cancel Token &amp; 生命周期</div><div class="card-b">随时响应 <span class="mono">Op::Interrupt</span> 与 <span class="mono">Op::Shutdown</span>，取消在飞网络流和子进程。</div></div>
        <div class="card b-amber"><div class="card-h">Turn Recording &amp; Rollout</div><div class="card-b">每次事件与工具输出旁路落盘，与 UI 渲染速度解耦。</div></div>
      </div>
      <div class="card mt10" style="background:#FFFBEB;border-color:#FCD34D;">
        <div class="card-h" style="color:#92400E;">⚡ 为什么容量必须有界（512）而不是无界队列？</div>
        <div class="card-b" style="color:#78350F;">
          无界通道在恶意脚本/失控客户端狂发请求时会吃光内存（OOM）。<strong>bounded(512)</strong> 提供了天然背压（Backpressure），同时 <span class="mono">Submission</span> 的 <span class="mono">id</span> 让并发事件在前端可以精确对号入座，彻底消除“竞态串台”。
        </div>
      </div>
    </div>
  </div>

  <div class="grid g3">
    <div class="card b-green"><div class="card-h">好处 1：随时打断不卡死</div><div class="card-b">模型输出跑到一半，用户敲 Esc 或发新指示，TUI 直接向 SQ 塞入 <span class="mono">Op::Interrupt</span>，无需等待 HTTP 流结束。</div></div>
    <div class="card b-blue"><div class="card-h">好处 2：多端复用零改动</div><div class="card-b">TUI、桌面 App、IDE 插件、云端 Runner 看到的都是同一套 <span class="mono">Op / Event</span> 协议，核心代码一行不用改。</div></div>
    <div class="card b-purple"><div class="card-h">好处 3：天然可测试与可回放</div><div class="card-b">测试脚本直接向 SQ 喂指令并断言 EQ 事件序列，不用启动终端界面或真实模型即可验证状态机契约。</div></div>
  </div>
</div>
"""
    return sheet(
        "SQ / EQ 异步双队列解耦架构",
        "对标 core/src/session/submission.rs 与 mod.rs（SUBMISSION_CHANNEL_CAPACITY = 512）",
        "03 · SQ / EQ 架构",
        body,
        "把“发起命令”和“渲染结果”拆成两条单向有界管道，是 Codex 能在高并发工具执行与流式交互下依然不卡顿、不串台的根基。",
    )


def d04_responses_context() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-slate">
    <div class="zone-title"><div class="zleft"><span class="pill p-navy">Responses API 上下文组装流水线</span> 稳定前缀优先 · 易变尾巴殿后</div><span class="chip">core/src/client.rs + context-fragments</span></div>
    <div class="flex" style="align-items:stretch;gap:6px;">
      <div class="card b-green" style="width:19%;">
        <div class="card-h">① 系统指令前缀</div>
        <div class="card-b">模型基础指令 + 工具 Schema JSON（长期固定不变）<br><span class="chip c-green mt8">Cache 命中率极高</span></div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-green" style="width:19%;">
        <div class="card-h">② Developer 上下文</div>
        <div class="card-b">沙箱策略、权限档案、<span class="mono">AGENTS.md</span> 与角色指令<br><span class="chip c-green mt8">Session 内稳定</span></div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-blue" style="width:20%;">
        <div class="card-h">③ WorldState 快照</div>
        <div class="card-b">通过 <span class="mono">split_prefix_updates</span> 将变化与固定前缀切开<br><span class="chip c-blue mt8">只追加变化增量</span></div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-amber" style="width:20%;">
        <div class="card-h">④ 对话历史与压缩</div>
        <div class="card-b">工具输出保留预算 + 远端/本地压缩摘要 + 媒体预算控制<br><span class="chip c-amber mt8">compact_remote_v2</span></div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-purple" style="width:20%;">
        <div class="card-h">⑤ Contextual 尾巴</div>
        <div class="card-b"><span class="mono">RenderedFragment</span>、当前时间提醒、用户新输入<br><span class="chip c-purple mt8">永远放在最尾部</span></div>
      </div>
    </div>
  </div>

  <div class="grid g2">
    <div class="zone t-purple">
      <div class="zone-title"><div class="zleft"><span class="pill p-purple">传输通道与关键 HTTP / WS 头</span></div><span class="chip c-purple">Responses API</span></div>
      <table class="dtbl">
        <thead><tr><th>机制 / Header</th><th>真实作用与源码锚点</th></tr></thead>
        <tbody>
          <tr><td><span class="mono">PromptCacheKey</span></td><td>会话级稳定缓存路由键，最大化 KV Cache 前缀复用</td></tr>
          <tr><td><span class="mono">responses_websockets=2026-02-06</span></td><td>支持 WebSocket v2 持久连接，大幅降低多轮工具调用首包延迟</td></tr>
          <tr><td><span class="mono">x-responsesapi-include-timing-metrics</span></td><td>返回服务端推理耗时指标，支撑可观测性与重试调优</td></tr>
          <tr><td><span class="mono">x-openai-internal-codex-responses-lite</span></td><td>精简 Responses 协议模式，配合 <span class="mono">create_tools_json_for_responses_lite</span></td></tr>
        </tbody>
      </table>
    </div>

    <div class="zone t-blue">
      <div class="zone-title"><div class="zleft"><span class="pill p-blue">Prompt Cache 保鲜 vs 常见踩坑</span></div><span class="chip c-blue">工程铁律</span></div>
      <div class="grid g2">
        <div class="card" style="border-top:3.5px solid #16A34A;background:#F0FDF4;">
          <div class="card-h" style="color:#166534;">✅ 正确做法（Codex 模式）</div>
          <div class="card-b">
            <ul>
              <li>工具定义按稳定顺序序列化</li>
              <li>把动态时间戳、文件变动作为独立尾部分片注入</li>
              <li>模型切换时单独插入 <span class="mono">ModelSwitchInstructions</span></li>
              <li>保留会话级 <span class="mono">ModelClient</span> 复用连接与元数据</li>
            </ul>
          </div>
        </div>
        <div class="card" style="border-top:3.5px solid #DC2626;background:#FEF2F2;">
          <div class="card-h" style="color:#991B1B;">❌ 致命踩坑（前缀雪崩）</div>
          <div class="card-b">
            <ul>
              <li>把 <span class="mono">now()</span> 秒级时钟塞进 System Prompt 第一行</li>
              <li>每次请求随机打乱工具列表顺序</li>
              <li>每轮重写历史 <span class="mono">Developer</span> 指令文本</li>
              <li>工具报错就把整段历史丢掉重拼</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>
"""
    return sheet(
        "Responses API 上下文分片与 Prompt Cache 保鲜设计",
        "解析 core/src/client.rs、context-fragments/src/fragment.rs 与 WorldState 前缀切分策略",
        "04 · 上下文与缓存",
        body,
        "Prompt Caching 的本质是字节前缀匹配：任何发生在头部 1 个字符的抖动，都会让后面数万 Token 的缓存全部作废。",
    )


def d05_apply_patch() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="grid g2">
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft"><span class="pill p-navy">V4A 补丁文法（Lark 规范）</span></div><span class="chip">apply-patch/src/parser.rs</span></div>
      <div class="card" style="background:#0F172A;color:#E2E8F0;border-color:#334155;">
        <pre class="mono" style="font-size:11.5px;line-height:1.58;white-space:pre-wrap;">*** Begin Patch
*** Add File: src/guard.py
+def check_bounds(idx: int, size: int) -&gt; bool:
+    return 0 &lt;= idx &lt; size
*** Update File: src/parser.py
*** Move to: src/core_parser.py
@@ def parse_line(lines, i):
-    return lines[i]
+    if i &gt;= len(lines): return None
+    return lines[i]
*** End of File
*** Delete File: src/old_tmp.py
*** End Patch</pre>
      </div>
      <div class="mt8" style="font-size:11.5px;color:#334155;line-height:1.5;">
        <strong>为什么不用传统 unified diff（<span class="mono">@@ -12,7 +12,9 @@</span>）？</strong><br>
        因为大模型对<strong>行号计数极不擅长</strong>！V4A 用语义锚点（<span class="mono">@@ def parse_line</span>）和上下文行定位，把出错率从“算错一行全盘失败”降到最低。
      </div>
    </div>

    <div class="zone t-green">
      <div class="zone-title"><div class="zleft"><span class="pill p-green">解析 → 定位 → 校验 → 原子应用流水线</span></div><span class="chip c-green">全成功或全回滚</span></div>
      <div class="col">
        <div class="card b-green"><div class="card-h"><span class="num n-green">1</span> Parser / StreamingPatchParser</div><div class="card-b">将文本解析为强类型 <span class="mono">Vec&lt;Hunk&gt;</span>：<span class="mono">AddFile</span> / <span class="mono">DeleteFile</span> / <span class="mono">UpdateFile</span>（含可选 <span class="mono">move_path</span>）。支持宽容模式兼容不同模型。</div></div>
        <div class="card b-blue"><div class="card-h"><span class="num n-blue">2</span> seek_sequence 4 级渐进匹配</div><div class="card-b">
          ① <strong>Exact</strong> 逐字符精确匹配 →
          ② <strong>trim_end</strong> 忽略行尾空白 →
          ③ <strong>trim</strong> 忽略首尾缩进差异 →
          ④ <strong>Unicode Normalize</strong> 统一弯引号/破折号等标点。
        </div></div>
        <div class="card b-amber"><div class="card-h"><span class="num n-amber">3</span> 边界与策略预检</div><div class="card-b">解析所有路径为 <span class="mono">PathUri</span>，拒绝 <span class="mono">..</span> 逃逸与越界符号链接，经由 <span class="mono">PatchPolicyMatcher</span> 核对沙箱与审批策略。</div></div>
        <div class="card b-purple"><div class="card-h"><span class="num n-purple">4</span> 先在内存中算完，再事务级落盘</div><div class="card-b">任何 Hunk 匹配失败立即中止，不留下“改了一半的破损代码库”；同时输出 Unified Diff 供展示审计。</div></div>
      </div>
    </div>
  </div>

  <div class="zone t-teal">
    <div class="zone-title"><div class="zleft"><span class="pill p-teal">自调用隐藏入口设计</span> 同一份 Codex 二进制如何充当独立 patch 工具？</div><span class="chip c-teal">CODEX_CORE_APPLY_PATCH_ARG1</span></div>
    <div class="flex" style="align-items:center;gap:10px;">
      <div class="card b-teal" style="flex:1;"><div class="card-h">模型调用 shell</div><div class="card-b"><span class="mono">apply_patch &lt;&lt;'EOF' ... EOF</span> 或直接调用工具函数</div></div>
      <div class="arr-r">→</div>
      <div class="card b-teal" style="flex:1;"><div class="card-h">codex-arg0 拦截</div><div class="card-b">识别 <span class="mono">--codex-run-as-apply-patch</span> 标志，无需额外分发独立二进制</div></div>
      <div class="arr-r">→</div>
      <div class="card b-teal" style="flex:1;"><div class="card-h">保留行尾 &amp; 边界防御</div><div class="card-b">始终保留 CRLF/LF 行尾；防御 <span class="mono">pattern.len() &gt; lines.len()</span> 历史越界 Bug</div></div>
    </div>
  </div>
</div>
"""
    return sheet(
        "apply-patch V4A 补丁文法与原子应用引擎",
        "拆解 codex-rs/apply-patch：为什么大模型不需要算行号，也能安全原子地重构多文件代码",
        "05 · apply-patch 引擎",
        body,
        "针对 LLM 弱点重新设计 DSL：去掉易错行号，用语义上下文 + 4 级容错匹配 + 内存预演事务落盘，让编辑可靠度跃升一个量级。",
    )


def d06_sandbox_matrix() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-slate">
    <div class="zone-title"><div class="zleft"><span class="pill p-navy">三大操作系统原生沙箱对比矩阵</span> 不用 Docker 也能做到内核级强制隔离</div><span class="chip">codex-rs/sandboxing + linux-sandbox + windows-sandbox-*</span></div>
    <table class="dtbl">
      <thead>
        <tr>
          <th style="width:15%;">维度</th>
          <th style="width:28%;">🍎 macOS · Seatbelt</th>
          <th style="width:30%;">🐧 Linux · bubblewrap + seccomp</th>
          <th style="width:27%;">🪟 Windows · ACL / Restricted Token</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>核心 crate</strong></td>
          <td><span class="mono">sandboxing/src/seatbelt.rs</span> + 4 个 <span class="mono">.sbpl</span></td>
          <td><span class="mono">linux-sandbox</span> + 内置 <span class="mono">bwrap</span> + <span class="mono">seccompiler</span></td>
          <td><span class="mono">windows-sandbox-rs</span> + <span class="mono">service</span> + <span class="mono">mxc-sandbox</span></td>
        </tr>
        <tr>
          <td><strong>默认姿态</strong></td>
          <td><span class="mono">(deny default)</span> 闭锁白名单（灵感来自 Chrome 沙箱）</td>
          <td><span class="mono">bwrap</span> 只读挂根 + 按需可写绑定；<span class="mono">no_new_privs</span></td>
          <td>低权限令牌 + 显式目录 ACL + 隐藏用户目录</td>
        </tr>
        <tr>
          <td><strong>文件系统隔离</strong></td>
          <td>按路径授权写根目录，强制剔除只读子路径</td>
          <td>Mount Namespace 隔离（保留 <span class="mono">--use-legacy-landlock</span> 兼容）</td>
          <td>deny-read / allow-write ACL 规则与 DPAPI 凭据隔离</td>
        </tr>
        <tr>
          <td><strong>网络与防逃逸</strong></td>
          <td><span class="mono">seatbelt_network_policy.sbpl</span> + 托管代理路由</td>
          <td>seccomp BPF 屏蔽危险 syscall 与 WSL2 VSOCK 宿主桥</td>
          <td>托管代理模式 + Elevated 服务拆分与 MXC 隔离</td>
        </tr>
        <tr>
          <td><strong>启动开销</strong></td>
          <td>极低（毫秒级 <span class="mono">sandbox-exec</span> 参数拼接）</td>
          <td>极低（内置 <span class="mono">bwrap_main</span> C FFI 直接执行）</td>
          <td>低~中（ConPTY + WindowsSandboxService IPC）</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="grid g4">
    <div class="card b-green">
      <div class="card-h">read-only（默认最安全）</div>
      <div class="card-b">只读工作区与系统库；默认禁止外网（可显式开启 <span class="mono">network_access</span>）。适合代码问答与审计。</div>
    </div>
    <div class="card b-amber">
      <div class="card-h">workspace-write（日常主力）</div>
      <div class="card-b">仅允许写入工作区（可选 <span class="mono">TMPDIR</span> / <span class="mono">/tmp</span> 与额外根目录）；网络默认关闭。</div>
    </div>
    <div class="card b-red">
      <div class="card-h">danger-full-access（高危）</div>
      <div class="card-b">取消全部 OS 沙箱限制，仅建议在已容器化/一次性 CI 环境中配合严格策略使用。</div>
    </div>
    <div class="card b-purple">
      <div class="card-h">external-sandbox（嵌套模式）</div>
      <div class="card-b">声明进程已处于外部容器或 VM 沙箱内，磁盘全放开但仍遵守 <span class="mono">NetworkAccess</span> 开关。</div>
    </div>
  </div>

  <div class="card" style="background:#FEF2F2;border:1.5px solid #FCA5A5;">
    <div class="card-h" style="color:#991B1B;">🛡️ 容易被 90% 开发者忽略的提权漏洞：WritableRoot.read_only_subpaths</div>
    <div class="card-b" style="color:#7F1D1D;">
      即使在 <span class="mono">workspace-write</span> 模式下，Codex 仍会把工作区内的 <strong><span class="mono">.codex</span></strong>、<strong><span class="mono">.git</span></strong>（尤其是 <strong><span class="mono">.git/hooks</span></strong>）强行降级为只读！否则模型只要往 <span class="mono">.git/hooks/pre-commit</span> 写一段木马脚本，就能在用户下次手工提交代码时以宿主权限逃逸执行。
    </div>
  </div>
</div>
"""
    return sheet(
        "三大操作系统原生沙箱矩阵与提权防护",
        "对标 protocol/src/protocol.rs、seatbelt_base_policy.sbpl、linux-sandbox/src/seccomp.rs 与 windows-sandbox-rs",
        "06 · 原生 OS 沙箱",
        body,
        "别靠 Prompt 祈求模型“不要删我根目录”——真正的边界必须下沉到内核：macOS Seatbelt、Linux bwrap+seccomp、Windows ACL。",
    )


def d07_execpolicy() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-slate">
    <div class="zone-title"><div class="zleft"><span class="pill p-navy">ExecPolicy + AskForApproval 联合决策流水线</span></div><span class="chip">execpolicy + execpolicy-rules + core/src/safety.rs</span></div>
    <div class="flex" style="align-items:stretch;gap:8px;">
      <div class="card b-slate" style="width:18%;">
        <div class="card-h"><span class="num n-slate">1</span> 待执行命令</div>
        <div class="card-b"><span class="mono">["git", "push", "--force"]</span><br>或补丁路径清单</div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-blue" style="width:22%;">
        <div class="card-h"><span class="num n-blue">2</span> Starlark 规则匹配</div>
        <div class="card-b">解析 <span class="mono">PrefixRule</span> 与 <span class="mono">NetworkRuleProtocol</span>；多条命中取<strong>最严格</strong>（<span class="mono">Ord</span> 排序）。</div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-amber" style="width:24%;">
        <div class="card-h"><span class="num n-amber">3</span> Decision 四档判定</div>
        <div class="card-b">
          <span class="chip c-green">Allow</span> 直接放行<br>
          <span class="chip c-amber">Prompt</span> 交审批器评审<br>
          <span class="chip c-purple">PromptUser</span> 必须人类确认<br>
          <span class="chip c-red">Forbidden</span> 硬阻断不可提权
        </div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-purple" style="width:18%;">
        <div class="card-h"><span class="num n-purple">4</span> AskForApproval</div>
        <div class="card-b">结合会话策略决定问人、自动拒绝还是交由 Guardian 评审</div>
      </div>
      <div class="arr-r">→</div>
      <div class="card b-green" style="width:18%;">
        <div class="card-h"><span class="num n-green">5</span> 执行或反馈模型</div>
        <div class="card-b">通过则进 OS 沙箱；拒绝则把清晰原因作为工具错误回传</div>
      </div>
    </div>
  </div>

  <div class="grid g2">
    <div class="zone t-amber">
      <div class="zone-title"><div class="zleft"><span class="pill p-amber">AskForApproval 四大审批模式</span></div><span class="chip c-amber">protocol.rs:1167</span></div>
      <table class="dtbl">
        <thead><tr><th>模式</th><th>行为特征</th><th>适用场景</th></tr></thead>
        <tbody>
          <tr><td><span class="mono">untrusted</span><br>(UnlessTrusted)</td><td>除非显式规则 Allow，否则全部要求确认</td><td>不信任的第三方仓库</td></tr>
          <tr><td><span class="mono">on-request</span><br>(默认)</td><td>模型或策略需要突破边界时请求批准</td><td>日常本地开发</td></tr>
          <tr><td><span class="mono">granular</span></td><td>5 个独立布尔开关：sandbox、rules、skill、permissions、mcp</td><td>企业精细化治理</td></tr>
          <tr><td><span class="mono">never</span></td><td>永不弹窗；失败或需审批直接退回模型</td><td>CI / 无头自动化</td></tr>
        </tbody>
      </table>
    </div>

    <div class="zone t-green">
      <div class="zone-title"><div class="zleft"><span class="pill p-green">失败后提权（Escalation）与“记住允许”</span></div><span class="chip c-green">amend.rs</span></div>
      <div class="card b-green">
        <div class="card-h">Starlark 策略文件示例</div>
        <pre class="mono" style="font-size:11px;line-height:1.5;background:#0F172A;color:#E2E8F0;padding:10px;border-radius:7px;margin-top:6px;">prefix_rule(pattern=["cargo", "test"], decision="allow")
prefix_rule(pattern=["git", "push"], decision="prompt")
prefix_rule(pattern=["rm", "-rf", "/"], decision="forbidden")</pre>
      </div>
      <div class="card b-teal mt10">
        <div class="card-h">白名单自进化（不降低安全下限）</div>
        <div class="card-b">用户在弹窗点击“以后允许此类前缀”后，<span class="mono">blocking_append_allow_prefix_rule</span> 原子追加规则到策略文件；但 <strong>Forbidden</strong> 与 <strong>PromptUser</strong> 永远受保护，不会被误覆写。</div>
      </div>
    </div>
  </div>
</div>
"""
    return sheet(
        "ExecPolicy 声明式规则引擎与审批提权流程",
        "拆解 codex-rs/execpolicy 与 execpolicy-rules：用可审计的 Starlark 规则代替散落代码里的 if/else",
        "07 · ExecPolicy 引擎",
        body,
        "安全策略必须“声明式 + 最严优先 + 人机可审计”：一条规则文件就能让开发、安全团队和 CI 共用同一套红线。",
    )


def d08_code_mode() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-purple">
    <div class="zone-title"><div class="zleft"><span class="pill p-purple">Code Mode 四 Crate 分离架构</span> 让大模型写一段 JS/TS 编排多个工具调用，而不是 15 次往返 RTT</div><span class="chip c-purple">code-mode · host · protocol · runtime</span></div>
    <div class="flex" style="align-items:stretch;gap:10px;">
      <div class="card b-green" style="width:24%;">
        <div class="card-h">codex-core</div>
        <div class="card-b">持有会话上下文、工具注册表与权限边界；只向模型暴露 <span class="mono">exec</span> / <span class="mono">wait</span> 入口，大幅压缩 Schema Token。</div>
      </div>
      <div class="arr-r">gRPC<br>↔</div>
      <div class="card b-purple" style="width:24%;">
        <div class="card-h">code-mode-host</div>
        <div class="card-b">独立托管进程入口（<span class="mono">grpc_stdio</span> / <span class="mono">grpc_transport</span>），采集进程内存与指标 <span class="mono">process_metrics</span>。</div>
      </div>
      <div class="arr-r">协议<br>↔</div>
      <div class="card b-blue" style="width:24%;">
        <div class="card-h">code-mode-protocol</div>
        <div class="card-b">核心黑科技：<span class="mono">render_json_schema_to_typescript</span>，将 JSON Schema 自动转为模型最擅长的 TS 类型定义！</div>
      </div>
      <div class="arr-r">Isolate<br>↔</div>
      <div class="card b-amber" style="width:28%;">
        <div class="card-h">code-mode-runtime (V8)</div>
        <div class="card-b">嵌入式 V8 引擎 + <span class="mono">cell_actor</span>，执行用户脚本中的异步嵌套工具调用（<span class="mono">CodeModeNestedToolCall</span>）。</div>
      </div>
    </div>
  </div>

  <div class="grid g3">
    <div class="card b-blue">
      <div class="card-h">🚀 为什么比传统 Function Calling 快？</div>
      <div class="card-b">搜索 20 个文件 → 过滤 → 汇总：传统模式需要 20 次 LLM 往返烧 Token；Code Mode 让模型一次写一段循环脚本，在 V8 里并发调完，只把最终精简结果回传模型。</div>
    </div>
    <div class="card b-amber">
      <div class="card-h">🔒 V8 JIT 安全开关</div>
      <div class="card-b"><span class="mono">initialize_v8(V8JitMode::Disabled)</span> 可在严苛安全环境中彻底关闭运行时动态机器码生成；配合 <span class="mono">OnceLock</span> 锁定进程级模式，防止运行期被篡改。</div>
    </div>
    <div class="card b-teal">
      <div class="card-h">⏱️ 输出截断与 Yield 机制</div>
      <div class="card-b">通过 <span class="mono">DEFAULT_EXEC_YIELD_TIME_MS</span> 与 <span class="mono">DEFAULT_MAX_OUTPUT_TOKENS_PER_EXEC_CALL</span> 控制长脚本中断让出与输出预算，绝不撑爆上下文窗口。</div>
    </div>
  </div>

  <div class="card" style="background:#0F172A;color:#E2E8F0;border-color:#334155;">
    <div style="font-size:11.5px;color:#6EE7B7;font-weight:800;margin-bottom:6px;">💡 JSON Schema → TypeScript 签名示例（减少 60%+ Token 且显著降低幻觉参数）</div>
    <pre class="mono" style="font-size:11px;line-height:1.5;white-space:pre-wrap;">// 由 code-mode-protocol 自动生成给模型看的工具声明
declare function search_files(args: { pattern: string; max_results?: number }): Promise&lt;string[]&gt;;
// 模型只需提交一段简短异步代码，结果由 runtime 回调 host 鉴权执行
const hits = await search_files({ pattern: "TODO", max_results: 20 });
console.log(hits.filter(p =&gt; p.endsWith(".rs")).join("\n"));</pre>
  </div>
</div>
"""
    return sheet(
        "Code Mode 运行时架构（Host / Protocol / Runtime）",
        "拆解 code-mode 四件套：用进程隔离的 V8 Isolate + TypeScript 签名把工具调用从“串行对讲机”升级成“可编程脚本”",
        "08 · Code Mode",
        body,
        "让代码编排工具、让工具回调宿主鉴权——既保留了宿主全部安全边界，又砍掉了大量无效的 LLM 多轮往返延迟与中间 Token。",
    )


def d09_guardian() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-slate">
    <div class="zone-title"><div class="zleft"><span class="pill p-navy">Guardian 三代演进与上下文隔离架构</span> 用一个独立“安全审查官”把守每一次危险副作用</div><span class="chip">guardian-context + ext/guardian-*</span></div>
    <div class="grid g4">
      <div class="card b-blue">
        <div class="card-h">guardian-context（共享底座）</div>
        <div class="card-b">独立构造审查上下文，控制 Token 预算；<strong>任一证据贡献者失败立即中止，绝不返回残缺上下文</strong>。核心类型：<span class="mono">PlannedAction</span>、<span class="mono">TranscriptHistory</span>。</div>
      </div>
      <div class="card b-amber">
        <div class="card-h">ext/guardian-reviewer</div>
        <div class="card-b">同步评审核心：带<strong>熔断器（circuit_breaker）</strong>、截止时间（deadline）、重试、MCP Elicitation 评审与影子指标（shadow_metrics）。</div>
      </div>
      <div class="card b-purple">
        <div class="card-h">ext/guardian-v2</div>
        <div class="card-b">双轨注册：<strong>sync_reviewer</strong>（同步拦截）+ <strong>async_scorer</strong>（异步风险打分与本地 skill 信任评估），通过 <span class="mono">ExtensionRegistry</span> 挂载。</div>
      </div>
      <div class="card b-teal">
        <div class="card-h">ext/guardian-v3（前沿演进）</div>
        <div class="card-b">基于消息板的证据架构：<span class="mono">Housekeeper</span> 将原始证据路由至主题频道，<span class="mono">ActorReviewer</span> 按需检索与订阅，支持 Shadow 对照实验。</div>
      </div>
    </div>
  </div>

  <div class="zone t-red">
    <div class="zone-title"><div class="zleft"><span class="pill p-red">同步安全审查拦截流程（在真正落盘 / 跑命令之前）</span></div><span class="chip c-red">Fail-Closed 宁可拦错不可放过</span></div>
    <div class="flex" style="align-items:stretch;gap:8px;">
      <div class="card b-slate" style="flex:1;"><div class="card-h">主 Agent 发起高危动作</div><div class="card-b">如：提权 shell、外发 HTTP、删除目录、非信任 MCP 工具调用</div></div>
      <div class="arr-r">→</div>
      <div class="card b-blue" style="flex:1;"><div class="card-h">打包证据快照</div><div class="card-b">只取“用户真实意图 + 当前动作 + 必要历史”，隔离被污染的网页/文件 Prompt Injection</div></div>
      <div class="arr-r">→</div>
      <div class="card b-purple" style="flex:1;"><div class="card-h">Guardian 独立评判</div><div class="card-b">输出结构化风险等级（Low / Medium / High / Critical）+ 人类可读理由</div></div>
      <div class="arr-r">→</div>
      <div class="card b-red" style="flex:1;"><div class="card-h">执行裁决</div><div class="card-b">低危自动放行；中危转交人类确认；高危直接阻断并记录审计证据板</div></div>
    </div>
  </div>

  <div class="grid g3">
    <div class="card b-green"><div class="card-h">防 Prompt Injection 混淆</div><div class="card-b">审查官不与主 Agent 共享随意篡改的草稿区，而是通过 <span class="mono">MANUAL_APPROVAL_CONTENT_KIND</span> 等标记严格区分“用户亲口授权”与“外部不可信数据”。</div></div>
    <div class="card b-amber"><div class="card-h">Shadow Mode 灰度对比</div><div class="card-b">v2/v3 都内置 <span class="mono">shadow_metrics</span> 与 <span class="mono">install_shadow</span>：新评审器先旁路打分不拦流量，确认误报率达标再接管决策。</div></div>
    <div class="card b-teal"><div class="card-h">熔断与超限保护</div><div class="card-b">当审查服务超时或连续故障时，熔断器防止整条编码会话无限卡死，同时坚持 fail-safe 策略而非静默全放行。</div></div>
  </div>
</div>
"""
    return sheet(
        "Guardian AI 安全审查员架构与三代演进",
        "拆解 guardian-context 与 ext/guardian-{reviewer, v2, v3}：静态规则挡不住语义攻击，所以需要独立的 AI 评审官",
        "09 · Guardian 安全评审",
        body,
        "静态 ExecPolicy 挡不住“用 python 一行代码偷传 ~/.ssh/id_rsa”这类语义绕过；Guardian 把“干活的”和“审稿的”彻底分离。",
    )


def d10_app_server() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-blue">
    <div class="zone-title"><div class="zleft"><span class="pill p-blue">App-Server 统一协议：一核驱动所有端</span></div><span class="chip c-blue">app-server + protocol + transport + daemon + client</span></div>
    <div class="flex" style="align-items:center;gap:12px;">
      <div class="col" style="width:24%;">
        <div class="card b-slate"><div class="card-h">终端 CLI / TUI</div><div class="card-b">本地进程内或 UDS 直连</div></div>
        <div class="card b-slate"><div class="card-h">IDE 插件（VS Code 等）</div><div class="card-b">stdio / TS 生成类型直调</div></div>
        <div class="card b-slate"><div class="card-h">Desktop App / Web</div><div class="card-b">可视化审批、Diff 与语音</div></div>
        <div class="card b-slate"><div class="card-h">Remote / Cloud Client</div><div class="card-b"><span class="mono">app-server-remote-client</span></div></div>
      </div>
      <div class="arr-r" style="min-width:66px;color:#1E40AF;">精简 JSON<br>RPC ↔<br>(无 jsonrpc 字段)</div>
      <div class="zone t-green" style="width:42%;">
        <div class="zone-title"><div class="zleft"><span class="pill p-green">app-server 宿主中枢</span></div></div>
        <div class="grid g2">
          <div class="card b-green"><div class="card-h">message_processor</div><div class="card-b">请求路由、工作区与线程生命周期</div></div>
          <div class="card b-green"><div class="card-h">turn_admission</div><div class="card-b">准入控制、并发排队与鉴权校验</div></div>
          <div class="card b-teal"><div class="card-h">config_manager</div><div class="card-b">多层配置合并、模型供应商热更新与凭据编辑</div></div>
          <div class="card b-amber"><div class="card-h">thread_state &amp; cost</div><div class="card-b">会话投影、实时费用估算 worker、断线恢复</div></div>
        </div>
        <div class="card mt10 b-purple"><div class="card-h">codex-core + app-server-daemon</div><div class="card-b">支持托管后台守护、自动更新策略与崩溃后线程恢复（<span class="mono">daemon_thread_recovery</span>）。</div></div>
      </div>
      <div class="arr-r" style="min-width:56px;color:#065F46;">契约导出<br>→</div>
      <div class="col" style="width:22%;">
        <div class="card b-purple"><div class="card-h">generate_ts()</div><div class="card-b">直接从 Rust 结构体生成 TypeScript 类型定义，杜绝前后端字段漂移</div></div>
        <div class="card b-amber"><div class="card-h">generate_json()</div><div class="card-b">导出 JSON Schema 夹具（fixture），CI 强校验协议兼容性</div></div>
      </div>
    </div>
  </div>

  <div class="card" style="background:#FFFBEB;border:1.5px solid #FCD34D;">
    <div class="card-h" style="color:#92400E;">🔍 源码冷知识：app-server-protocol/src/rpc.rs 第 1–2 行</div>
    <div class="card-b" style="color:#78350F;">
      原文注释直接坦白：<em>“We do not do true JSON-RPC 2.0, as we neither send nor expect the &quot;jsonrpc&quot;: &quot;2.0&quot; field.”</em><br>
      它采用更轻量的 untagged 枚举 <span class="mono">JSONRPCMessage { Request | Notification | Response | Error }</span>，保留 <span class="mono">RequestId</span>（字符串或整数）与 <span class="mono">W3cTraceContext</span> 链路追踪——务实、精简、类型唯一真源在 Rust。
    </div>
  </div>
</div>
"""
    return sheet(
        "App-Server 统一协议与多端驱动架构",
        "拆解 codex-rs/app-server 系列 6 个 Crate：一套核心进程 + 自动导出 TS/JSON Schema，终结多端逻辑重复",
        "10 · App-Server 协议",
        body,
        "不要把 Agent 逻辑写死在终端 UI 里：先把 core 包成带强类型 RPC 的 app-server，CLI、IDE、桌面端和云端就都只是薄皮肤。",
    )


def d11_multi_agent() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-teal">
    <div class="zone-title"><div class="zleft"><span class="pill p-teal">多智能体协作三驾马车</span> 拓扑存储 + 角色分工 + 留言板通信</div><span class="chip c-teal">agent-graph-store · agent-roles · message-board</span></div>
    <div class="flex" style="align-items:stretch;gap:14px;">
      <div class="card b-teal" style="width:36%;">
        <div class="card-h">1. agent-graph-store（父子拓扑图）</div>
        <div class="card-b">
          存储中立 Trait：<span class="mono">AgentGraphStore</span><br>
          每个子线程最多只有一个持久化父线程，边状态只有两个：
          <ul>
            <li><span class="chip c-green">open</span> 子线程存活或可恢复</li>
            <li><span class="chip">closed</span> 已从拓扑视角关闭</li>
          </ul>
          <div style="margin-top:8px;padding:8px;background:#F0FDFA;border-radius:7px;font-size:11px;">
            Parent Thread (root)<br>
            ├── Child A [researcher · open]<br>
            ├── Child B [implementer · open]<br>
            └── Child C [reviewer · closed]
          </div>
        </div>
      </div>

      <div class="card b-purple" style="width:30%;">
        <div class="card-h">2. agent-roles（角色模板加载）</div>
        <div class="card-b">
          <ul>
            <li><span class="mono">AgentRoleConfig</span>：定义角色专属指令、模型/工具子集</li>
            <li><span class="mono">discovery.rs</span>：按工作区与全局目录自动发现</li>
            <li><span class="mono">loader.rs</span>：解析并校验 TOML 角色文件</li>
            <li><span class="mono">MultiAgentRoleInstructions</span>：精准注入角色上下文</li>
          </ul>
        </div>
      </div>

      <div class="card b-blue" style="width:34%;">
        <div class="card-h">3. message-board 通信生态</div>
        <div class="card-b">
          <ul>
            <li><span class="mono">message-board</span>：存储抽象（Local / InMemory）、权限与工具</li>
            <li><span class="mono">ext/agent-message-board</span>：命名空间 <span class="mono">agent_message_board</span>，向 Agent 暴露发帖/读帖工具</li>
            <li><span class="mono">agent-message-board-host</span>：桥接 Core 通知调度，不强制唤醒离线接收者</li>
            <li><span class="mono">agent-message-board-client</span>：远端共享留言板客户端</li>
          </ul>
        </div>
      </div>
    </div>
  </div>

  <div class="grid g3">
    <div class="card b-amber"><div class="card-h">为什么不让子 Agent 直接互调 RPC？</div><div class="card-b">网状点对点调用极易形成死锁与爆炸式 Token 消耗；<strong>树形拓扑 + 持久化留言板</strong>让协作可追踪、可重放、可清理。</div></div>
    <div class="card b-green"><div class="card-h">永久删除清理契约</div><div class="card-b"><span class="mono">agent-message-board-host</span> 复用线程存储的宿主清理回调，确保删除会话时留言板与图边数据同步回收，无孤儿脏数据。</div></div>
    <div class="card b-slate"><div class="card-h">Guardian V3 也复用同一套 Board</div><div class="card-b">令人拍案叫绝的复用：<span class="mono">ext/guardian-v3</span> 直接把 <span class="mono">LocalBoard</span> 当作安全审查证据板——基础组件一次写好，多处复用。</div></div>
  </div>
</div>
"""
    return sheet(
        "多智能体协作：拓扑图 + 角色 + 消息板",
        "拆解 agent-graph-store、agent-roles、message-board 与 ext/agent-message-board",
        "11 · 多智能体协作",
        body,
        "多智能体工程最难的不是“再起一个模型”，而是拓扑可追踪、权限可回收、消息异步解耦与避免网状死锁。",
    )


def d12_extensions() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-teal">
    <div class="zone-title"><div class="zleft"><span class="pill p-teal">17 个 ext/ 扩展 crate + hooks / skills 核心插槽</span> 通过 ExtensionRegistry 动态装配，core 不被业务污染</div><span class="chip c-teal">ext/extension-api</span></div>
    <div class="grid g3">
      <div class="card b-amber">
        <div class="card-h">🪝 Hooks 生命周期钩子（14 个事件）</div>
        <div class="card-b">
          <span class="mono">codex-rs/hooks</span> 暴露完整拦截面：<br>
          <span class="chip">SessionStart/End</span> <span class="chip">UserPromptSubmit</span><br>
          <span class="chip">Pre/PostModelRequest</span> <span class="chip">Pre/PostToolUse</span><br>
          <span class="chip">PermissionRequest</span> <span class="chip">Pre/PostCompact</span><br>
          <span class="chip">SubagentStart/Stop</span> <span class="chip">Stop</span> <span class="chip">Interrupt</span><br>
          输出过大自动 spill 落盘，支持插件信任门控。
        </div>
      </div>

      <div class="card b-green">
        <div class="card-h">📚 Skills 技能系统</div>
        <div class="card-b">
          <span class="mono">skills</span> + <span class="mono">ext/skills</span>：<br>
          按需发现与缓存 <span class="mono">SkillRootSnapshots</span>；<br>
          自动检测命令中的隐式技能调用（<span class="mono">detect_implicit_skill_invocation</span>）；<br>
          支持 <span class="mono">skill_approval</span> 细粒度脚本审批与 <span class="mono">$</span> 工具提及解析。
        </div>
      </div>

      <div class="card b-purple">
        <div class="card-h">🧠 Memories 跨会话记忆</div>
        <div class="card-b">
          <span class="mono">ext/memories</span> 暴露 4 个标准工具：<br>
          <span class="mono">memories.add_ad_hoc_note</span><br>
          <span class="mono">memories.list</span>（上限 2,000 条）<br>
          <span class="mono">memories.search</span>（上限 200 条）<br>
          <span class="mono">memories.read</span>（默认 20,000 tokens）<br>
          配合摘要指令预算 2,500 tokens。
        </div>
      </div>

      <div class="card b-blue">
        <div class="card-h">🔌 MCP 与插件生态</div>
        <div class="card-b">
          <span class="mono">ext/mcp</span> + <span class="mono">codex-mcp</span> + <span class="mono">rmcp-client</span>：<br>
          实现 <span class="mono">McpServerContributor</span> 接口，支持动态工具目录、托管插件运行时、<span class="mono">McpEventStreamManager</span> 与审批模板。
        </div>
      </div>

      <div class="card b-teal">
        <div class="card-h">🌐 Connectors &amp; Web Search</div>
        <div class="card-b">
          <span class="mono">ext/connectors</span> 负责加载插件应用声明（<span class="mono">PluginAppProvider</span>）；<br>
          <span class="mono">ext/web-search</span> 独立封装搜索工具 Schema、输出格式化与历史记录。
        </div>
      </div>

      <div class="card b-slate">
        <div class="card-h">🧩 其余垂直 ext/ 扩展</div>
        <div class="card-b">
          <span class="chip">ext/goal</span> <span class="chip">ext/queue</span> <span class="chip">ext/items</span><br>
          <span class="chip">ext/history-notes</span> <span class="chip">ext/git-attribution</span><br>
          <span class="chip">ext/image-generation</span> <span class="chip">ext/multi-env-copy-file</span><br>
          <span class="chip">ext/guardian-reviewer/v2/v3</span><br>
          每个新能力都像插件一样可开关、可单测。
        </div>
      </div>
    </div>
  </div>
</div>
"""
    return sheet(
        "扩展体系全景：Hooks / Skills / Memories / MCP / Connectors",
        "拆解 codex-rs/hooks、skills 与 17 个 ext/ crate 的统一插件化边界",
        "12 · 扩展生态",
        body,
        "核心越小越长寿：Codex 把 17 类可演化功能全部放到 ext/ 目录，通过 ext/extension-api 的契约注册进 core，避免大泥球。",
    )


def d13_rollout_config() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="grid g2">
    <div class="zone t-teal">
      <div class="zone-title"><div class="zleft"><span class="pill p-teal">JSONL Rollout 持久化与加速索引</span></div><span class="chip c-teal">rollout + rollout-trace</span></div>
      <div class="col">
        <div class="card b-teal"><div class="card-h">append-only JSONL 会话流水</div><div class="card-b">每行一个 <span class="mono">RolloutLine</span>（含 <span class="mono">RolloutItem</span> 与递增序号 ordinal），写入通过 <span class="mono">writer_lock.rs</span> 防并发写坏。</div></div>
        <div class="card b-blue"><div class="card-h">大文件毫秒级读取</div><div class="card-b"><span class="mono">reverse_jsonl_scanner.rs</span> 倒序扫尾部恢复最近状态；<span class="mono">seekable_reader.rs</span> 按字节偏移随机读取，不把 200MB 历史全塞进内存。</div></div>
        <div class="card b-amber"><div class="card-h">压缩 + SQLite 状态索引</div><div class="card-b"><span class="mono">compression.rs</span> 自动压冷会话；<span class="mono">state_db.rs</span> + <span class="mono">session_index.rs</span> 支撑跨会话搜索、列表与指标统计。</div></div>
        <div class="card b-purple"><div class="card-h">图片信封与降级占位</div><div class="card-b"><span class="mono">image_envelope.rs</span> 剥离超大 base64；图片丢失时替换为 <span class="mono">UNAVAILABLE_IMAGE_TEXT</span> 保证历史回放。</div></div>
      </div>
    </div>

    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft"><span class="pill p-navy">配置 Schema 与系统钥匙串凭据存储</span></div><span class="chip">config-schema · keyring-store</span></div>
      <div class="col">
        <div class="card b-green">
          <div class="card-h">config-schema（Single Source of Truth）</div>
          <div class="card-b">独立二进制 <span class="mono">codex-write-config-schema</span> 直接从 Rust 配置结构体生成 <span class="mono">core/config.schema.json</span>，给编辑器自动补全和 CI 校验提供唯一真源。</div>
        </div>
        <div class="card b-amber">
          <div class="card-h">多层配置覆盖栈</div>
          <div class="card-b">系统托管策略 → 全局 <span class="mono">config.toml</span> → 命名的 <span class="mono">ProfileV2Name</span> → 项目级覆盖 → 单次命令行参数，逐层校验。</div>
        </div>
        <div class="card b-red">
          <div class="card-h">keyring-store（绝不把秘钥明文打印到日志）</div>
          <div class="card-b">
            调用 OS 原生钥匙串（macOS Keychain / Linux Secret Service）；<br>
            <span class="mono">CredentialStoreError::failure_reason()</span> <strong>只提取类型化错误码，绝不读取凭据内容</strong>（如 macOS <span class="mono">-25299</span> duplicate、<span class="mono">-25308</span> interaction_not_allowed、<span class="mono">-128</span> user_canceled）。
          </div>
        </div>
      </div>
    </div>
  </div>
</div>
"""
    return sheet(
        "Rollout 持久化、Config Schema 与 Keyring 凭据安全",
        "拆解 codex-rs/rollout、config-schema 与 keyring-store：如何做到崩溃可恢复、历史可搜索、秘钥零泄露",
        "13 · 存储与配置",
        body,
        "Append-only JSONL 负责“真相不丢失”，SQLite 索引负责“查得快”，config-schema 负责“配置不写错”，Keyring 负责“秘钥不落地明文”。",
    )


def d14_three_way() -> str:
    body = """
<div class="zone t-slate">
  <div class="zone-title"><div class="zleft"><span class="pill p-navy">三大代表性 Coding Agent 架构横向对比</span> 没有银弹，只有最贴合目标的工程取舍</div><span class="chip">Rust vs Python vs TypeScript</span></div>
  <table class="dtbl">
    <thead>
      <tr>
        <th style="width:16%;">核心维度</th>
        <th style="width:28%;background:#065F46;">⚡ OpenAI Codex CLI (Rust)</th>
        <th style="width:28%;background:#1E3A8A;">☤ Hermes Agent v1.0.6 (Python)</th>
        <th style="width:28%;background:#6D28D9;">π Pi Coding Agent v1.8.0 (TypeScript)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>核心哲学</strong></td>
        <td>工业级安全边界、多端统一 App-Server 与极致性能</td>
        <td>可自进化通用 Agent、多平台 IM 网关与闭环学习</td>
        <td>极简克制内核、强类型扩展生态与开发者秒改</td>
      </tr>
      <tr>
        <td><strong>运行时与并发</strong></td>
        <td>Rust Edition 2024 · 177 Crates · SQ/EQ（cap=512）</td>
        <td>Python 异步/同步混合 · 43 个 <span class="mono">turn_*.py</span> 阶段</td>
        <td>TS Monorepo（pi-ai / agent-core / coding-agent / durable / env）</td>
      </tr>
      <tr>
        <td><strong>代码修改策略</strong></td>
        <td>专属 <span class="mono">apply-patch</span> V4A 语法 + 4 级匹配 + 事务回滚</td>
        <td>多工具文件编辑 + 补丁/命令行灵活组合</td>
        <td>极简 read/write/edit/bash + QuickJS/WASM <span class="mono">pi-codemode</span></td>
      </tr>
      <tr>
        <td><strong>安全隔离强度</strong></td>
        <td><strong>最高</strong>：内置 bwrap+seccomp（Landlock 兼容）/ Seatbelt / Windows ACL + .codex/.git 只读 + guardian-v2/v3</td>
        <td><strong>高</strong>：7 大内置终端后端（local/docker/ssh/modal/daytona/vercel_sandbox/device）</td>
        <td><strong>轻量可控</strong>：依赖工具钩子、用户确认与宿主容器</td>
      </tr>
      <tr>
        <td><strong>记忆与自进化</strong></td>
        <td><span class="mono">ext/memories</span> 笔记 + <span class="mono">rollout</span> JSONL 回放</td>
        <td><strong>极强</strong>：SQLite WAL (v35) + FTS5 + MEMORY/USER/SKILL + Curator</td>
        <td>JSONL 树形会话 + 简洁上下文压缩</td>
      </tr>
      <tr>
        <td><strong>扩展与多端</strong></td>
        <td>17 个 <span class="mono">ext/</span> + 14 个 Hooks + <span class="mono">agent-message-board</span> + App-Server</td>
        <td>37 个 Provider 插件 + 21 个平台适配器 + <span class="mono">delegate_task</span></td>
        <td>TS Extension / Skill / Prompt 模板热加载</td>
      </tr>
      <tr>
        <td><strong>最适合抄什么</strong></td>
        <td>SQ/EQ 解耦、V4A 补丁、原生 OS 沙箱、Guardian 分离</td>
        <td>Prompt Cache 铁律、FTS5 检索、闭环记忆演化与流式网关</td>
        <td>极小核心循环、干净的扩展 API 与低心智负担开发体验</td>
      </tr>
    </tbody>
  </table>
</div>
"""
    return sheet(
        "三强横评：OpenAI Codex (Rust) vs Hermes (Python) vs Pi (TS)",
        "跳出单一源码视角，看懂三种语言、三种产品定位下的架构必然性",
        "14 · 横向对比",
        body,
        "造企业级 IDE/CLI 底座抄 Codex 的安全与协议；造全天候私人学习助手抄 Hermes 的记忆与网关；造极客可扩展工具抄 Pi 的极简内核。",
    )


def d15_patterns() -> str:
    items = [
        ("01", "n-green", "SQ / EQ 有界双队列", "发命令与收事件完全解耦，512 容量提供天然背压与打断能力。"),
        ("02", "n-blue", "唯一 id 关联所有事件", "并发流式增量、审批回复与错误都按 id 精确归位不串台。"),
        ("03", "n-amber", "V4A 无行号语义补丁", "顺应 LLM 擅长语义上下文、不擅长算行号的特性，显著提高编辑成功率。"),
        ("04", "n-purple", "4 级渐进模糊匹配", "Exact → trim_end → trim → Unicode 归一化，兼顾严格与容错。"),
        ("05", "n-red", "OS 沙箱 + 只读子路径", "在 workspace-write 下依然锁死 .git/hooks 与 .codex，封堵间接提权。"),
        ("06", "n-slate", "声明式 ExecPolicy", "Starlark 规则 + 最严优先，安全红线可读、可审计、可共享。"),
        ("07", "n-teal", "独立 Guardian 评审", "干活模型与审稿模型彻底分离，阻断语义绕过与 Prompt Injection。"),
        ("08", "n-blue", "Schema → TS 自动生成", "code-mode-protocol 用 TypeScript 声明替代冗长 JSON Schema。"),
        ("09", "n-green", "前缀稳定保 KV Cache", "WorldState 拆分固定前缀与增量变化，把动态内容锁在最尾部。"),
        ("10", "n-purple", "Append-only + 倒序扫", "JSONL 确保真相不丢，reverse_jsonl_scanner + SQLite 确保秒开历史。"),
    ]
    cards = "\n".join(
        f'<div class="card"><div class="card-h"><span class="num {cls}">{n}</span> {title}</div><div class="card-b">{desc}</div></div>'
        for n, cls, title, desc in items
    )
    body = f'<div class="grid g2" style="gap:11px;">{cards}</div>'
    return sheet(
        "可直接照抄的 10 个 Codex 黄金工程模式",
        "不论你用 Python、TypeScript 还是 Go 开发下一个 Agent，这 10 条设计都能直接落地",
        "15 · 黄金模式",
        body,
        "伟大的架构不是堆名词，而是每一条规则都在精准对抗一个真实线上事故：OOM、串台、算错行号、提权逃逸、缓存雪崩。",
    )


def d16_evolution() -> str:
    body = """
<div class="col" style="gap:12px;">
  <div class="grid g3">
    <div class="card b-slate"><div class="card-h"><span class="num n-slate">S0</span> 30 行极简循环</div><div class="card-b">用户提问 → 调模型 → 调函数 → 回传结果。跑通闭环，但无取消、无安全、无持久化。</div></div>
    <div class="card b-green"><div class="card-h"><span class="num n-green">S1</span> 加上 SQ / EQ 双队列</div><div class="card-b">引入 <span class="mono">protocol.py</span>：线程安全有界队列、<span class="mono">Submission</span> / <span class="mono">Event</span>、<span class="mono">SandboxMode</span> 与 <span class="mono">ApprovalPolicy</span>。</div></div>
    <div class="card b-blue"><div class="card-h"><span class="num n-blue">S2</span> 加上 V4A 原子补丁引擎</div><div class="card-b">引入 <span class="mono">apply_patch.py</span>：解析 Add/Update/Delete、4 级匹配、工作区边界校验、失败全量回滚。</div></div>
    <div class="card b-amber"><div class="card-h"><span class="num n-amber">S3</span> 加上 ExecPolicy 策略墙</div><div class="card-b">引入 <span class="mono">exec_policy.py</span>：前缀规则返回 <span class="mono">allow / prompt / forbidden</span>，叠加三档沙箱模式拦截写操作。</div></div>
    <div class="card b-red"><div class="card-h"><span class="num n-red">S4</span> 加上 Guardian 安全评审</div><div class="card-b">引入 <span class="mono">guardian.py</span>：独立分类危险删除、外传密钥、提权绕过，给出风险等级与可读理由。</div></div>
    <div class="card b-teal"><div class="card-h"><span class="num n-teal">S5</span> 加上 Rollout 持久化回放</div><div class="card-b">引入 <span class="mono">rollout.py</span>：append-only JSONL 写入 + 全量/倒序重放，支持崩溃审计与测试断言。</div></div>
  </div>
  <div class="zone t-green">
    <div class="zone-title"><div class="zleft"><span class="pill p-green">S6 · 装配成完整可运行 Mini-Codex</span></div><span class="chip c-green">engine.py + cli.py + 14 项契约测试</span></div>
    <div class="flex" style="align-items:center;gap:8px;font-size:11.5px;">
      <div class="card" style="flex:1;text-align:center;"><strong>cli.py --demo</strong><br>零 API Key 完整演示</div>
      <div class="arr-r">→</div>
      <div class="card" style="flex:1;text-align:center;"><strong>SQ Queue</strong><br>投递 Submission</div>
      <div class="arr-r">→</div>
      <div class="card" style="flex:1;text-align:center;"><strong>MiniCodexEngine</strong><br>Mock / OpenAI 兼容</div>
      <div class="arr-r">→</div>
      <div class="card" style="flex:1;text-align:center;"><strong>Policy + Guardian</strong><br>双重安全把关</div>
      <div class="arr-r">→</div>
      <div class="card" style="flex:1;text-align:center;"><strong>V4A / Exec + Rollout</strong><br>原子执行与落盘</div>
      <div class="arr-r">→</div>
      <div class="card" style="flex:1;text-align:center;"><strong>EQ Queue</strong><br>事件流渲染</div>
    </div>
  </div>
</div>
"""
    return sheet(
        "从 30 行循环到 Mini-Codex：6 阶段渐进手搓路线图",
        "每一步只引入一个核心抽象，每一步都可以用单元测试立刻验证行为契约",
        "16 · 演进路线",
        body,
        "学会大型系统最好的方式不是死记 177 个 Crate，而是亲手从 S0 搭到 S6，把每一道安全防线和并发队列自己写一遍。",
    )


def d17_blueprint() -> str:
    body = """
<div class="col" style="gap:13px;">
  <div class="zone t-slate">
    <div class="zone-title"><div class="zleft"><span class="pill p-navy">mini_codex/ 7 模块零依赖蓝图（纯 Python 标准库）</span></div><span class="chip c-green">Zero Third-Party Deps</span></div>
    <div class="grid g4">
      <div class="card b-green"><div class="card-h"><span class="mono">protocol.py</span></div><div class="card-b"><span class="mono">Submission</span> / <span class="mono">Event</span> / <span class="mono">SandboxMode</span> / <span class="mono">ApprovalPolicy</span> / 线程安全有界 <span class="mono">SQ / EQ</span></div></div>
      <div class="card b-blue"><div class="card-h"><span class="mono">apply_patch.py</span></div><div class="card-b">V4A 解析器、4 级 <span class="mono">seek_sequence</span>、工作区越界拒绝、内存预演 + 失败全量回滚</div></div>
      <div class="card b-amber"><div class="card-h"><span class="mono">exec_policy.py</span></div><div class="card-b">声明式前缀规则引擎（<span class="mono">allow/prompt/forbidden</span>）+ 沙箱写保护与 <span class="mono">.git</span> 防护</div></div>
      <div class="card b-red"><div class="card-h"><span class="mono">guardian.py</span></div><div class="card-b">独立安全审查员：识别删库、凭证外传、管道执行等风险，输出等级与理由</div></div>
      <div class="card b-teal"><div class="card-h"><span class="mono">rollout.py</span></div><div class="card-b">append-only JSONL 写入器（含线程锁）+ 完整重放与摘要读取器</div></div>
      <div class="card b-purple"><div class="card-h"><span class="mono">engine.py</span></div><div class="card-b"><span class="mono">MiniCodexEngine</span>：后台线程消费 SQ，串联 Mock / OpenAI 兼容 Responses 驱动 Turn</div></div>
      <div class="card b-slate"><div class="card-h"><span class="mono">cli.py</span></div><div class="card-b">支持 <span class="mono">--demo</span> 零 Key 一键跑通全链路演示，以及连接 OpenAI 兼容端点的交互 REPL</div></div>
      <div class="card" style="background:#ECFDF5;border:1.5px solid #34D399;"><div class="card-h" style="color:#065F46;"><span class="mono">tests/test_mini_codex.py</span></div><div class="card-b" style="color:#065F46;"><strong>14 项行为契约测试</strong>：覆盖补丁、回滚、越界、规则、沙箱、Guardian、队列、Rollout 与 E2E Demo</div></div>
    </div>
  </div>

  <div class="zone t-green">
    <div class="zone-title"><div class="zleft"><span class="pill p-green">14 项行为契约测试覆盖清单</span></div><span class="chip c-green">python3 -m unittest discover -s tests</span></div>
    <div class="grid g3" style="font-size:11px;">
      <div class="card"><span class="chip c-blue">01–05</span> V4A 新增/修改/移动/删除、4 级模糊匹配、坏 Hunk 零副作用、故障<strong>原子回滚</strong>、逃逸 &amp; <span class="mono">.git/hooks</span>/<span class="mono">.codex</span> 拦截</div>
      <div class="card"><span class="chip c-amber">06–08</span> ExecPolicy <span class="mono">allow/prompt/forbidden</span> 最严优先、<span class="mono">never</span> 拒审策略、<span class="mono">read-only</span> 阻断写 &amp; <span class="mono">.git/</span> 保护</div>
      <div class="card"><span class="chip c-red">09–14</span> Guardian 拦截删库/外传 &amp; 放行单测/强推升级、Rollout 写入回放、SQ/EQ 异步往返、端到端 <span class="mono">--demo</span> 闭环</div>
    </div>
  </div>
</div>
"""
    return sheet(
        "mini_codex/ 7 模块代码蓝图与测试契约",
        "02-openai-codex/mini_codex/：用约 1,434 行纯标准库 Python（核心 7 模块 1,380 行）复刻 Codex 最硬核的架构不变量",
        "17 · 代码蓝图",
        body,
        "最小可行复刻不是阉割核心——Mini-Codex 完整保留了 SQ/EQ、V4A 原子回滚、ExecPolicy、Guardian 和 JSONL Rollout 五大骨架。",
    )


DIAGRAMS: list[tuple[str, Callable[[], str]]] = [
    ("00-cover.png", d00_cover),
    ("01-codex-rust-workspace.png", d01_workspace),
    ("02-codex-e2e-swimlane.png", d02_swimlane),
    ("03-sq-eq-queue-architecture.png", d03_sq_eq),
    ("04-responses-api-context.png", d04_responses_context),
    ("05-apply-patch-v4a-engine.png", d05_apply_patch),
    ("06-os-sandbox-matrix.png", d06_sandbox_matrix),
    ("07-execpolicy-approval-flow.png", d07_execpolicy),
    ("08-code-mode-runtime.png", d08_code_mode),
    ("09-guardian-safety-reviewer.png", d09_guardian),
    ("10-app-server-protocol.png", d10_app_server),
    ("11-multi-agent-message-board.png", d11_multi_agent),
    ("12-hooks-skills-memories-mcp.png", d12_extensions),
    ("13-rollout-and-config-schema.png", d13_rollout_config),
    ("14-codex-vs-hermes-vs-pi.png", d14_three_way),
    ("15-codex-design-patterns.png", d15_patterns),
    ("16-mini-codex-evolution.png", d16_evolution),
    ("17-mini-codex-blueprint.png", d17_blueprint),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Render 02-openai-codex diagrams sequentially (max_workers=1).")
    parser.add_argument("--only", nargs="*", help="Optional filename prefixes to render, e.g. 00 06")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    selected = DIAGRAMS
    if args.only:
        prefixes = tuple(args.only)
        selected = [(name, fn) for name, fn in DIAGRAMS if name.startswith(prefixes)]

    print(f"Rendering {len(selected)} diagrams sequentially (max_workers=1) -> {OUT_DIR}")
    for name, fn in selected:
        out_path = OUT_DIR / name
        w, h, size = render_html_to_png(fn(), out_path)
        print(f"  [OK] {name:<34} {w}x{h}  {size // 1024:>4} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
