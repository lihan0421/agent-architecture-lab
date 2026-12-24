#!/usr/bin/env python3
"""Diagrams 00 - 11: Cover, Panorama, Core Principles, Providers, Loop, Context & Tools."""

from __future__ import annotations

from diagram_kit import wrap_raw_page, wrap_sheet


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
        f'<svg width="16" height="22" viewBox="0 0 16 22"><path d="M8 1v18m-5-5 5 5 5-5" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        f'{f"<span>{label}</span>" if label else ""}'
        f'</div>'
    )


def diag_00_cover() -> tuple[str, int]:
    extra = r"""
    .cover {
      width: 1440px;
      height: 760px;
      background:
        radial-gradient(circle at 18% 22%, rgba(37, 99, 235, 0.34), transparent 42%),
        radial-gradient(circle at 86% 78%, rgba(13, 148, 136, 0.28), transparent 40%),
        radial-gradient(circle at 75% 18%, rgba(124, 58, 237, 0.22), transparent 36%),
        linear-gradient(135deg, #071022 0%, #0E1F3E 48%, #0B1931 100%);
      position: relative;
      overflow: hidden;
      padding: 68px 80px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      color: #F8FAFC;
    }
    .grid-bg {
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(rgba(148, 163, 184, 0.08) 1px, transparent 1px),
        linear-gradient(90deg, rgba(148, 163, 184, 0.08) 1px, transparent 1px);
      background-size: 48px 48px;
      mask-image: linear-gradient(180deg, rgba(0,0,0,0.85), rgba(0,0,0,0.2));
    }
    .cover > * { position: relative; z-index: 2; }
    .top-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .brand-pill {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 9px 18px;
      border-radius: 999px;
      background: rgba(59, 130, 246, 0.16);
      border: 1px solid rgba(147, 197, 253, 0.4);
      color: #BFDBFE;
      font-size: 14px;
      font-weight: 700;
      letter-spacing: 0.4px;
    }
    .ver-pill {
      padding: 7px 14px;
      border-radius: 8px;
      background: rgba(15, 23, 42, 0.7);
      border: 1px solid rgba(148, 163, 184, 0.25);
      color: #94A3B8;
      font-size: 13px;
    }
    .hero { max-width: 1280px; margin-top: 10px; }
    .hero-kicker {
      font-size: 16px;
      font-weight: 700;
      color: #5EEAD4;
      letter-spacing: 2px;
      text-transform: uppercase;
      margin-bottom: 16px;
    }
    .hero-title {
      font-size: 54px;
      font-weight: 900;
      line-height: 1.18;
      letter-spacing: -0.8px;
      background: linear-gradient(90deg, #FFFFFF 0%, #E0F2FE 60%, #99F6E4 100%);
      -webkit-background-clip: text;
      color: transparent;
    }
    .hero-sub {
      font-size: 23px;
      color: #CBD5E1;
      line-height: 1.55;
      margin-top: 24px;
      max-width: 980px;
      font-weight: 400;
    }
    .tags {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 26px;
    }
    .tag {
      padding: 8px 16px;
      border-radius: 999px;
      font-size: 14px;
      font-weight: 700;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.16);
      color: #E2E8F0;
    }
    .metrics {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 16px;
      padding-top: 28px;
      border-top: 1px solid rgba(148, 163, 184, 0.22);
    }
    .metric {
      background: rgba(15, 23, 42, 0.55);
      border: 1px solid rgba(148, 163, 184, 0.2);
      border-radius: 14px;
      padding: 16px 20px;
    }
    .metric .mv {
      font-size: 28px;
      font-weight: 900;
      color: #FCD34D;
      line-height: 1.1;
    }
    .metric .ml {
      font-size: 13px;
      color: #94A3B8;
      margin-top: 6px;
      font-weight: 600;
    }
    """
    body = """
    <div class="cover">
      <div class="grid-bg"></div>
      <div class="top-meta">
        <div class="brand-pill">☤ ARCHITECTURAL DEEP DIVE &amp; BUILD GUIDE</div>
        <div class="ver-pill mono">NousResearch/hermes-agent @ v1.0.6 · 2026.12</div>
      </div>
      <div class="hero">
        <div class="hero-kicker">FROM SOURCE ANATOMY TO YOUR OWN AGENT HARNESS</div>
        <div class="hero-title">一文读懂 Hermes Agent 架构设计：<br>从源码拆解到亲手构建通用 &amp; Code Agent</div>
        <div class="hero-sub">超越概念概览的一线源码带读教程：深入剖析 43 个 Turn Loop 阶段、Prompt Cache 保鲜铁律、两层压缩、6 大终端沙箱、闭环自学习 Skills、多 Profile 隔离网关与流式交付契约，并附带纯标准库可运行的 <strong style="color:#FDE68A;">Mini-Hermes</strong> 完整实战框架。</div>
        <div class="tags">
          <span class="tag">37 个模型 Provider 插件</span>
          <span class="tag">43 个 Turn 阶段模块</span>
          <span class="tag">Prompt Caching 神圣铁律</span>
          <span class="tag">SQLite WAL + FTS5 检索</span>
          <span class="tag">MEMORY / SKILL / Curator</span>
          <span class="tag">21 个平台网关适配器</span>
          <span class="tag">可运行 Mini-Hermes 源码</span>
        </div>
      </div>
      <div class="metrics">
        <div class="metric"><div class="mv">12 章</div><div class="ml">由浅入深 + 渐进手搓实战</div></div>
        <div class="metric"><div class="mv">30 张</div><div class="ml">2x Retina 多样化高清配图</div></div>
        <div class="metric"><div class="mv">100,000+</div><div class="ml">总字符 · 33,000+ 纯汉字白话精讲</div></div>
        <div class="metric"><div class="mv">8 模块</div><div class="ml">零依赖可跑 Mini-Hermes</div></div>
        <div class="metric"><div class="mv">11 项</div><div class="ml">自动化契约测试全绿验证</div></div>
      </div>
    </div>
    """
    return wrap_raw_page(body, extra), 760


def diag_01_panorama() -> str:
    body = """
    <div class="grid" style="grid-template-columns: 1.55fr 1fr; gap: 14px;">
      <!-- Left: Runtime Spine -->
      <div class="zone t-slate">
        <div class="zone-title"><div class="zleft"><span class="pill p-navy">A</span> 主链路运行时脊柱（Ch.1 ~ Ch.5）</div><span class="chip">One Core, Many Surfaces</span></div>
        <div class="col">
          <div class="card b-slate">
            <div class="card-h"><span class="num n-slate">1</span> 交互入口与多端外壳 <span class="chip">Ch.8</span></div>
            <div class="card-b" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:4px;">
              <span class="chip">cli.py REPL</span>
              <span class="chip">ui-tui / tui_gateway</span>
              <span class="chip">apps/desktop (Electron)</span>
              <span class="chip">web/ Dashboard</span>
              <span class="chip">acp_adapter/ (IDE)</span>
              <span class="chip">gateway/ 21 平台</span>
            </div>
          </div>
          <div style="text-align:center;color:#64748B;font-size:11px;font-weight:700;">▼ 统一会话租约 + Profile Secret Scope 注入</div>
          <div class="card b-teal">
            <div class="card-h"><span class="num n-teal">2</span> 执行内核：AIAgent 与 43 阶段 Turn Loop <span class="chip c-teal">Ch.3</span></div>
            <div class="card-b">
              <span class="chip">run_agent.py (Facade + Mixins)</span>
              <span class="chip">agent/conversation_loop.py (2,000 行)</span>
              <span class="chip">agent/turn_*.py (43 个单职责模块)</span>
              <div class="mt8">职责：预检门控 → 装配请求 → API 重试与冷却 → 工具轮次调度 → 溢出压缩 → 终止门控 → 宽限轮收尾。</div>
            </div>
          </div>
          <div class="grid g2">
            <div class="card b-blue">
              <div class="card-h"><span class="num n-blue">3</span> 上下文与缓存引擎 <span class="chip c-blue">Ch.4</span></div>
              <div class="card-b">
                <ul>
                  <li>字节稳定 System Prompt</li>
                  <li>动态信息旁路注入（user/tool）</li>
                  <li>双层压缩（85% / 50%）</li>
                  <li><span class="chip">prompt_caching.py</span></li>
                </ul>
              </div>
            </div>
            <div class="card b-amber">
              <div class="card-h"><span class="num n-amber">4</span> 工具与沙箱执行面 <span class="chip c-amber">Ch.5</span></div>
              <div class="card-b">
                <ul>
                  <li><span class="chip">tools/registry.py</span> (300 文件)</li>
                  <li>Inline vs Registry 双分发</li>
                  <li>7 种终端后端 + Code Kernel RPC</li>
                  <li>MCP 信任门控 + 视觉历史预算</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="card b-blue">
            <div class="card-h"><span class="num n-blue">5</span> 模型协议与双路由层 <span class="chip c-blue">Ch.2</span></div>
            <div class="card-b">
              <span class="chip">providers/base.py (ProviderProfile)</span>
              <span class="chip">plugins/model-providers/* (37 插件)</span>
              <span class="chip">agent/transports/</span>
              <span class="chip">agent/auxiliary_client.py</span>
              <div class="mt8">统一屏蔽 Chat Completions / Responses / Anthropic / Bedrock 协议差异，主推理与压缩/总结/视觉辅模型彻底解耦。</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Self-Improvement, Orchestration, Reliability -->
      <div class="col" style="gap: 12px;">
        <div class="zone t-purple">
          <div class="zone-title"><div class="zleft"><span class="pill p-purple">B</span> 存储与闭环自学习引擎（Ch.6）</div></div>
          <div class="col" style="gap:8px;">
            <div class="card b-purple">
              <div class="card-h">持久化契约与 SQLite FTS5</div>
              <div class="card-b"><span class="chip">persistence/core/</span> Protocol 契约 + <span class="chip">sqlite/</span> (Schema v35, WAL, 189 文件)。跨会话检索 + <span class="chip">system_prompts</span> 哈希去重。</div>
            </div>
            <div class="card b-purple">
              <div class="card-h">Memory · Skills · Curator 闭环</div>
              <div class="card-b"><span class="chip">MEMORY.md</span> / <span class="chip">USER.md</span> 持久化偏好；<span class="chip">SKILL.md</span> 自主创建与修补；<span class="chip">agent/curator.py</span> 后台归档与快照回滚。</div>
            </div>
          </div>
        </div>

        <div class="zone t-teal">
          <div class="zone-title"><div class="zleft"><span class="pill p-teal">C</span> 多 Agent 编排与调度（Ch.7 ~ Ch.8）</div></div>
          <div class="col" style="gap:8px;">
            <div class="card b-teal">
              <div class="card-h">子代理委派 <span class="chip c-teal">agent/subagents/</span></div>
              <div class="card-b">隔离上下文 + 独立终端会话；<span class="chip">leaf</span> / <span class="chip">orchestrator</span> 双角色；异步 <span class="chip">group</span> 分批交付与进程 <span class="chip">handoff</span>。</div>
            </div>
            <div class="card b-slate">
              <div class="card-h">Cron 无人值守 &amp; 多 Profile 隔离</div>
              <div class="card-b"><span class="chip">cron/</span> (71 文件) 定时唤醒；<span class="chip">secret_scope.py</span> ContextVars 强隔离，杜绝多租户凭据串漏。</div>
            </div>
          </div>
        </div>

        <div class="zone t-red">
          <div class="zone-title"><div class="zleft"><span class="pill p-red">D</span> 护城河与质量验证（Ch.8 ~ Ch.10）</div></div>
          <div class="grid g2" style="gap:8px;">
            <div class="card b-red">
              <div class="card-h">静态边界与 Eval</div>
              <div class="card-b"><span class="chip">boundary_lint.py</span><br><span class="chip">prompt_surface</span><br><span class="chip">evals/</span> (178 文件)</div>
            </div>
            <div class="card b-green">
              <div class="card-h">实战交付物</div>
              <div class="card-b">Ch.9 横评 Pi v1.8<br>Ch.10 手搓 <span class="chip c-green">mini_hermes</span><br>10+ 契约测试全绿</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">推荐学习路径（12 章渐进式精读 · 由浅入深）</div><span class="chip">v2.0 典藏版 · 30 张高清配图 · 零基础友好</span></div>
      <div class="grid g6" style="gap:7px;">
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num">1</span>全景与12步</div><div class="card-b">总览 + 泳道串讲</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-blue">2</span>模型与协议</div><div class="card-b">Provider + 双路由</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-teal">3</span>执行循环</div><div class="card-b">43 阶段状态机</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-blue">4</span>缓存与压缩</div><div class="card-b">KV-Cache + 两阶段</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-amber">5</span>编辑与护栏</div><div class="card-b">V4A + 循环防死锁</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-amber">6</span>工具与生态</div><div class="card-b">沙箱/RPC/浏览器</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-purple">7</span>记忆与技能</div><div class="card-b">FTS5 + SKILL 闭环</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-teal">8</span>多代理编排</div><div class="card-b">Delegate + 隔离</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-slate">9</span>多端与网关</div><div class="card-b">RPC + 双守卫 + 流</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-red">10</span>隔离与RL</div><div class="card-b">Cron + Eval + 轨迹</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-slate">11</span>架构横评</div><div class="card-b">Hermes vs Pi</div></div>
        <div class="card" style="padding:8px;"><div class="card-h"><span class="num n-green">12</span>7步手搓</div><div class="card-b">Mini-Hermes 实战</div></div>
      </div>
    </div>
    """
    return wrap_sheet(
        "Hermes Agent v1.0.6 全局架构全景与 12 章学习路线图",
        "围绕「窄腰核心、边缘进化、闭环学习」三大支柱展开：6 大主干模块 + 4 个横向护城河",
        "FIG 01 · ARCHITECTURE MAP",
        body,
        "Hermes 不是单一聊天脚本，而是一套「一核多端 + 字节稳定缓存 + 闭环自进化 + 多租户强隔离」的通用 Agent 操作系统。",
    )


def diag_02_principles() -> str:
    body = """
    <div class="grid g3" style="gap: 16px;">
      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft"><span class="num n-teal">1</span> 窄腰核心（Narrow Waist）</div></div>
        <div class="card b-teal">
          <div class="card-h">为什么不能什么都塞进 Core？</div>
          <div class="card-b">Every model tool is sent on <b>every single API call</b>！每增加一个核心工具，所有会话、所有轮次都会固定消耗 Token 与模型注意力。</div>
        </div>
        <div class="card mt10">
          <div class="card-h">核心保持最小原语集</div>
          <div class="card-b"><ul>
            <li>文件读写与精准补丁（<code>read_file</code>/<code>patch</code>）</li>
            <li>终端执行与搜索（<code>terminal</code>/<code>search_files</code>）</li>
            <li>子代理委派与技能读取</li>
            <li>新增核心工具需修改 <code>tests/fixtures/prompt_surface/</code> 快照并获 core 团队批准</li>
          </ul></div>
        </div>
        <div class="card mt10" style="background:#CCFBF1;border-color:#5EEAD4;">
          <div class="card-b"><strong>核心收益：</strong>稳定、低成本、可预测；新能力像插件一样自由插拔，不污染基线 Prompt。</div>
        </div>
      </div>

      <div class="zone t-red">
        <div class="zone-title"><div class="zleft"><span class="num n-red">2</span> Prompt Cache 神圣不可破坏</div></div>
        <div class="card b-red">
          <div class="card-h">单次破缓存 = 成倍账单暴涨</div>
          <div class="card-b">只要会话中途篡改 System Prompt、动态增删 toolsets、或重写历史消息，云端 KV-Cache 前缀就会瞬间失效，用户 Token 成本暴增 3~10x。</div>
        </div>
        <div class="card mt10">
          <div class="card-h">三条工程死命令</div>
          <div class="card-b"><ul>
            <li><strong>字节级稳定：</strong>System Prompt 在整场会话生命周期内一字节不变</li>
            <li><strong>动态内容走旁路：</strong>Skill 命令进 <code>user</code> 消息，子目录 <code>AGENTS.md</code> 附在 <code>tool</code> 返回体</li>
            <li><strong>唯一合法豁免：</strong>只有上下文压缩（Compaction）被允许打破前缀缓存</li>
          </ul></div>
        </div>
        <div class="card mt10" style="background:#FEE2E2;border-color:#FCA5A5;">
          <div class="card-b"><strong>延迟生效：</strong>修改技能/工具集的斜杠命令默认下一会话生效，除非用户显式加 <code>--now</code>。</div>
        </div>
      </div>

      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft"><span class="num n-amber">3</span> Footprint Ladder 扩展阶梯</div></div>
        <div class="card b-amber">
          <div class="card-h">新功能先走最高层，最后才动 Core</div>
          <div class="card-b">按对核心 Prompt 面积与维护半径的侵入度从低到高排序：</div>
        </div>
        <div class="col mt10" style="gap:6px;">
          <div class="card" style="padding:8px 11px;display:flex;justify-content:space-between;align-items:center;"><span><strong>L1</strong> 扩展现有代码 / CLI 子命令</span><span class="pill p-green">首选</span></div>
          <div class="card" style="padding:8px 11px;display:flex;justify-content:space-between;align-items:center;"><span><strong>L2</strong> CLI 命令 + <code>SKILL.md</code> 技能</span><span class="pill p-green">零核心侵入</span></div>
          <div class="card" style="padding:8px 11px;display:flex;justify-content:space-between;align-items:center;"><span><strong>L3</strong> Service-Gated 工具 (<code>check_fn</code>)</span><span class="pill p-teal">按可达性门控</span></div>
          <div class="card" style="padding:8px 11px;display:flex;justify-content:space-between;align-items:center;"><span><strong>L4</strong> 独立 Plugin (<code>ctx.register_tool</code>)</span><span class="pill p-blue">边界隔离</span></div>
          <div class="card" style="padding:8px 11px;display:flex;justify-content:space-between;align-items:center;"><span><strong>L5</strong> Catalog MCP Server</span><span class="pill p-purple">外部协议</span></div>
          <div class="card" style="padding:8px 11px;display:flex;justify-content:space-between;align-items:center;border-color:#F87171;"><span><strong>L6</strong> 新增 Core Tool（极高门槛）</span><span class="pill p-red">最后手段</span></div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">静态 CI 护栏：把「架构纪律」写进测试与 Lint</div></div>
      <div class="grid g4" style="gap:10px;">
        <div class="card"><div class="card-h"><span class="chip c-red">HX001</span></div><div class="card-b">严禁硬编码 <code>~/.hermes</code>，必须通过 <code>get_hermes_home()</code> 支持多 Profile。</div></div>
        <div class="card"><div class="card-h"><span class="chip c-red">HX002/004/005</span></div><div class="card-b">回合外回调与线程必须显式绑定 Profile Scope，杜绝隐式读取默认环境变量。</div></div>
        <div class="card"><div class="card-h"><span class="chip c-amber">boundary_lint.py</span></div><div class="card-b">禁止 Core 反向 import 具体捆绑插件，插件只能调用已发布的 <code>plugin_api.json</code>。</div></div>
        <div class="card"><div class="card-h"><span class="chip c-blue">test_prompt_surface.py</span></div><div class="card-b">锁死默认 System Prompt 与 <code>tools[]</code> 快照，任何隐形膨胀都会立刻红灯拦截。</div></div>
      </div>
    </div>
    """
    return wrap_sheet(
        "Hermes Agent 三大架构铁律与静态护栏",
        "为什么大型 Agent 工程不会随功能膨胀失控？答案藏在可验证的不变量与扩展阶梯里",
        "FIG 02 · DESIGN PRINCIPLES",
        body,
        "优秀的 Agent Harness 不是靠「堆更多工具和 Prompt」变强，而是靠守住窄腰核心、字节稳定前缀与严格扩展边界实现长期演进。",
    )


def diag_03_one_core_surfaces() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft"><span class="pill p-navy">TOP</span> 6 类异构交互入口（薄外壳层 · Thin Surface Shells）</div><span class="chip">只管输入采集 / 权限判定 / 渲染交付</span></div>
      <div class="grid g6" style="gap:9px;">
        <div class="card b-slate"><div class="card-h">CLI REPL</div><div class="card-b"><span class="chip">cli.py</span><br><code>prompt_toolkit</code> 多行编辑、斜杠补全、Rich 流式渲染。</div></div>
        <div class="card b-slate"><div class="card-h">Terminal TUI</div><div class="card-b"><span class="chip">ui-tui/</span><br>通过 JSON-RPC 连接 <code>tui_gateway/</code>（142 文件）。</div></div>
        <div class="card b-slate"><div class="card-h">Desktop App</div><div class="card-b"><span class="chip">apps/desktop/</span><br>Electron + Nanostores，可连本地/SSH/云端后端。</div></div>
        <div class="card b-slate"><div class="card-h">Web Dashboard</div><div class="card-b"><span class="chip">web/</span><br>直接内嵌真实 TUI，避免维护第二套会话 UI。</div></div>
        <div class="card b-slate"><div class="card-h">IDE / ACP</div><div class="card-b"><span class="chip">acp_adapter/</span><br>面向编辑器的 Agent Client Protocol 服务。</div></div>
        <div class="card b-blue"><div class="card-h">Messaging 21+</div><div class="card-b"><span class="chip">gateway/</span><br>Telegram/Slack/Discord/WhatsApp/Signal/Email…</div></div>
      </div>
    </div>

    <div class="arr-d">统一收口协议：Session Lease（回合租约） · 共享 slash parser（<span class="chip">hermes_cli/goal_command.py</span>） · Surface-scoped Toolset</div>

    <div class="zone t-teal" style="padding:18px 20px;">
      <div class="zone-title"><div class="zleft"><span class="pill p-teal">CORE</span> 唯一大脑：AIAgent 执行引擎 + 共享业务服务层</div><span class="chip c-teal">platform = "cli" | "telegram" | "desktop" | "cron" ...</span></div>
      <div class="grid g4" style="gap:10px;">
        <div class="card b-teal"><div class="card-h">会话租约 &amp; 状态机</div><div class="card-b"><span class="chip">run_agent.py</span><br><span class="chip">turn_facade_lease.py</span><br>同一 session 同一时刻只有一个 turn 持有写入权。</div></div>
        <div class="card b-blue"><div class="card-h">统一压缩与斜杠</div><div class="card-b"><span class="chip">compress_now()</span><br>所有端共享同一解析器，各端仅负责渲染结果。</div></div>
        <div class="card b-amber"><div class="card-h">Surface 工具门控</div><div class="card-b">GUI 专用工具放在 <code>desktop_ui</code>/<code>project</code> toolset，由会话平台决定，<strong>绝不靠环境变量判断</strong>。</div></div>
        <div class="card b-purple"><div class="card-h">Profile 上下文隔离</div><div class="card-b"><span class="chip">secret_scope.py</span><br>单进程多租户服务多个 Profile，线程与子进程显式传递 scope。</div></div>
      </div>
    </div>

    <div class="arr-d">下层基础设施（全部面向抽象接口解耦）</div>

    <div class="grid g4" style="gap:12px;">
      <div class="card b-blue"><div class="card-h">模型推理层</div><div class="card-b"><span class="chip">providers/</span> + <span class="chip">agent/transports/</span><br>37 个内置模型插件 + 辅模型路由</div></div>
      <div class="card b-amber"><div class="card-h">工具与沙箱层</div><div class="card-b"><span class="chip">tools/</span> + <span class="chip">terminal_backends/</span><br>本地/Docker/SSH/Modal/Daytona/Vercel</div></div>
      <div class="card b-purple"><div class="card-h">持久化与检索层</div><div class="card-b"><span class="chip">persistence/</span> + <span class="chip">persistence_assembly.py</span><br>SQLite WAL + FTS5 + 记忆/技能</div></div>
      <div class="card b-slate"><div class="card-h">调度与运维层</div><div class="card-b"><span class="chip">cron/</span> + <span class="chip">hermes_platform/</span><br>定时任务、后台通知与平台探测</div></div>
    </div>

    <div class="zone t-amber mt12">
      <div class="card-b"><strong>拓扑关键洞察（Client ≠ Backend）：</strong>Hermes 的 Desktop 客户端可以驱动「本机进程 / SSH 远端 / URL+Token / Hermes Cloud」四种后端。只有在本地启动时才存在 <code>HERMES_DESKTOP=1</code>；如果错误地用环境变量门控 GUI 工具，远端桌面会话就会静默丢失能力。因此 Hermes 强制采用 <strong>Session-scoped Toolset</strong> 作为单一事实源。</div>
    </div>
    """
    return wrap_sheet(
        "一核多端拓扑：One Core, Many Surfaces",
        "同一份 AIAgent 内核如何在不复制业务逻辑的前提下，同时支撑 CLI、TUI、Desktop、Web、IDE 与 21 个聊天平台",
        "FIG 03 · MULTI-SURFACE TOPOLOGY",
        body,
        "交互表面越薄，跨端一致性越强；一切跨端行为（/compress、/goal、工具门控）都必须收口到单一共享解析器与会话元数据。",
    )


def diag_04_providers() -> str:
    body = """
    <div class="flex" style="align-items: stretch; gap: 0;">
      <!-- Left: Callers -->
      <div class="zone t-teal" style="width: 22%;">
        <div class="zone-title"><div class="zleft">上层调用方</div></div>
        <div class="col" style="gap:9px;">
          <div class="card b-teal"><div class="card-h">主推理回路</div><div class="card-b"><span class="chip">turn_api_call.py</span><br>高智商主模型<br>多轮 Tool Calling + 推理思考</div></div>
          <div class="card b-purple"><div class="card-h">辅助侧路任务</div><div class="card-b"><span class="chip">auxiliary_client.py</span><br><ul><li>上下文压缩摘要</li><li>标题生成 / 会话检索</li><li>视觉识图 / Embedding</li><li>Curator 技能审阅</li></ul></div></div>
          <div class="card b-slate"><div class="card-h">CLI / Doctor / Setup</div><div class="card-b"><code>hermes model</code> 列表<br><code>/models</code> 健康探测<br>向导自动注入 Env</div></div>
        </div>
      </div>

      {_arrow_r("统一请求")}

      <!-- Center: Registry & Profile -->
      <div class="zone t-blue" style="flex: 1;">
        <div class="zone-title"><div class="zleft"><span class="pill p-blue">SINGLE SOURCE</span> providers/ 声明式插件注册中心</div><span class="chip c-blue">lazy discovery</span></div>
        <div class="card b-blue">
          <div class="card-h">ProviderProfile ABC / Dataclass <span class="chip">providers/base.py (924 行)</span></div>
          <div class="grid g3 mt8" style="gap:7px;">
            <div style="background:#EFF6FF;border-radius:7px;padding:7px 9px;font-size:11px;"><strong><code>prepare_messages()</code></strong><br>厂商特定预处理（如 Qwen 注入 <code>cache_control</code>）</div>
            <div style="background:#EFF6FF;border-radius:7px;padding:7px 9px;font-size:11px;"><strong><code>build_extra_body()</code></strong><br>OpenRouter 偏好、Gemini <code>thinking_config</code></div>
            <div style="background:#EFF6FF;border-radius:7px;padding:7px 9px;font-size:11px;"><strong><code>build_api_kwargs_extras()</code></strong><br>Kimi 顶层推理参数、Qwen 思考预算拆分</div>
            <div style="background:#EFF6FF;border-radius:7px;padding:7px 9px;font-size:11px;"><strong><code>supported_reasoning_efforts()</code></strong><br>仅读缓存，将非法推理档位 Clamp 合法</div>
            <div style="background:#EFF6FF;border-radius:7px;padding:7px 9px;font-size:11px;"><strong><code>OMIT_TEMPERATURE</code></strong><br>哨兵对象，区分「默认温度」与「严禁传字段」</div>
            <div style="background:#EFF6FF;border-radius:7px;padding:7px 9px;font-size:11px;"><strong><code>fetch_models()</code></strong><br>兼容 REST / Bedrock / OAuth / 公开目录</div>
          </div>
        </div>

        <div class="grid g2 mt10" style="gap:10px;">
          <div class="card b-slate">
            <div class="card-h">Transport 协议适配层 <span class="chip">agent/transports/</span></div>
            <div class="card-b"><ul>
              <li><code>chat_completions.py</code>（OpenAI 兼容主线）</li>
              <li><code>codex_responses</code>（Responses API、线程安全）</li>
              <li>Native Anthropic / Bedrock 协议转换</li>
              <li>统一输出标准 <code>assistant</code> 消息 + <code>reasoning</code></li>
            </ul></div>
          </div>
          <div class="card b-purple">
            <div class="card-h">Aux 旁路隔离保护 <span class="chip">auxiliary_hooks.py</span></div>
            <div class="card-b"><ul>
              <li>独立触发 <code>pre/post_auxiliary_call</code></li>
              <li><strong>严禁误触发</strong>主回路的 <code>pre/post_api_request</code> (#79733)</li>
              <li>支持每个 aux 任务单独配置 fallback_chain</li>
              <li>主模型贵而强，辅模型快而便宜，成本降 60%+</li>
            </ul></div>
          </div>
        </div>
      </div>

      {_arrow_r("按协议派发")}

      <!-- Right: 37 Providers -->
      <div class="zone t-amber" style="width: 22%;">
        <div class="zone-title"><div class="zleft">37 个内置 Provider 插件</div></div>
        <div class="card b-amber" style="font-size:11px;line-height:1.55;">
          <div class="card-h">plugins/model-providers/</div>
          <div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;">
            <span class="chip">anthropic</span><span class="chip">openai-codex</span><span class="chip">openrouter</span>
            <span class="chip">deepseek</span><span class="chip">bedrock</span><span class="chip">vertex</span>
            <span class="chip">azure-foundry</span><span class="chip">nous</span><span class="chip">alibaba</span>
            <span class="chip">qwen-oauth</span><span class="chip">kimi-coding</span><span class="chip">minimax</span>
            <span class="chip">fireworks</span><span class="chip">nvidia</span><span class="chip">lmstudio</span>
            <span class="chip">ollama-cloud</span><span class="chip">stepfun</span><span class="chip">custom</span>
          </div>
          <div class="mt8" style="color:#92400E;">用户私有扩展放 <code>$HERMES_HOME/plugins/model-providers/</code> 自动覆盖。</div>
        </div>
        <div class="card mt8 b-slate">
          <div class="card-h">一次声明 · 七处复用</div>
          <div class="card-b">auth · models · doctor · config · runtime_provider · model_metadata · auxiliary_client</div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt12">
      <div class="card-b"><strong>真实踩坑记录（来源：<code>pyproject.toml</code> 注释）：</strong><code>pydantic-core 2.41.5</code> 在非主线程调用 OpenAI SDK Responses API（<code>codex_responses</code>）时会直接 <strong>segfault 段错误</strong>，Hermes 因此强制锁死精确依赖版本 <code>pydantic==2.14.4</code> 并用 <code>==X.Y.Z</code> 防御供应链投毒（如 Mini Shai-Hulud 事件）。</div>
    </div>
    """
    body = body.replace("{_arrow_r(\"统一请求\")}", _arrow_r("统一请求")).replace("{_arrow_r(\"按协议派发\")}", _arrow_r("按协议派发"))
    return wrap_sheet(
        "模型接入与双路由协议层：ProviderProfile + Transport + Aux 分离",
        "一次声明 Provider 特征，自动驱动鉴权、健康检查、参数归一、推理档位约束与主/辅模型分流",
        "FIG 04 · PROVIDER & TRANSPORT",
        body,
        "不要在业务代码里散落 if provider == 'xxx'；用 ProviderProfile 把厂商差异收敛成声明式插件，并将主推理与辅任务路由彻底解耦。",
    )


def diag_05_aiagent_anatomy() -> str:
    body = """
    <div class="grid" style="grid-template-columns: 1.05fr 1.65fr; gap: 14px;">
      <!-- Left: Facade & Init -->
      <div class="col" style="gap:12px;">
        <div class="zone t-teal">
          <div class="zone-title"><div class="zleft"><span class="pill p-teal">FACADE</span> run_agent.py (1,644 行)</div></div>
          <div class="card b-teal">
            <div class="card-h">对外暴露极简双入口</div>
            <div class="card-b">
              <div style="background:#0F172A;color:#E2E8F0;border-radius:8px;padding:10px 12px;font-family:SF Mono,Menlo,monospace;font-size:11px;line-height:1.6;">
                <span style="color:#93C5FD;"># 1. 极简同步问答</span><br>
                agent.chat(message) -&gt; str<br><br>
                <span style="color:#93C5FD;"># 2. 完整控制面（抢占会话租约）</span><br>
                agent.run_conversation(<br>
                &nbsp;&nbsp;user_message, system_message=None,<br>
                &nbsp;&nbsp;conversation_history=None, task_id=None<br>
                ) -&gt; dict  <span style="color:#6EE7B7;"># {final_response, messages}</span>
              </div>
            </div>
          </div>
          <div class="card mt10">
            <div class="card-h">启动安全自愈（Top of File）</div>
            <div class="card-b">在 import 任何模块之前先运行 <code>hermes_bootstrap</code>（UTF-8 stdio / PM 激活）与 <code>_early_recovery.restore_interrupted_pull()</code>，修复被强杀的 <code>hermes update</code>。</div>
          </div>
          <div class="card mt10 b-red">
            <div class="card-h">并发租约：turn_facade_lease.py</div>
            <div class="card-b">每个 <code>run_conversation()</code> 进入主循环前必须抢占 <strong>Session Turn Lease</strong>，防止用户快速连发或定时任务撞车导致消息交错与 DB 写冲突。</div>
          </div>
        </div>
      </div>

      <!-- Right: Mixin Assembly & Parameters -->
      <div class="col" style="gap:12px;">
        <div class="zone t-slate">
          <div class="zone-title"><div class="zleft"><span class="pill p-navy">COMPOSITION</span> AIAgent 的 6 大 Mixin 拼装骨架</div><span class="chip">agent/agent_init.py::init_agent</span></div>
          <div class="grid g3" style="gap:9px;">
            <div class="card b-teal"><div class="card-h">TurnFacadeMixin</div><div class="card-b"><span class="chip">agent/turn_facade.py</span><br>租约获取、转发 <code>run_conversation()</code>。</div></div>
            <div class="card b-blue"><div class="card-h">ReasoningParamsMixin</div><div class="card-b"><span class="chip">agent/reasoning_params.py</span><br>推理强度与思考预算计算。</div></div>
            <div class="card b-blue"><div class="card-h">VisionMessagePrepMixin</div><div class="card-b"><span class="chip">agent/vision_message_prep.py</span><br>图片消息编码与历史预算。</div></div>
            <div class="card b-purple"><div class="card-h">CompressionFacadeMixin</div><div class="card-b"><span class="chip">agent/compression_facade.py</span><br>桥接 <code>ContextCompressor</code>。</div></div>
            <div class="card b-purple"><div class="card-h">SessionPersistenceMixin</div><div class="card-b"><span class="chip">agent/session_persistence.py</span><br>与 <code>persistence_assembly</code> 同步。</div></div>
            <div class="card b-amber"><div class="card-h">ClientLifecycle &amp; Stream</div><div class="card-b"><span class="chip">client_lifecycle.py</span><br><span class="chip">stream_delivery.py</span><br>连接池、流式回调与取消。</div></div>
          </div>
        </div>

        <div class="zone t-blue">
          <div class="zone-title"><div class="zleft"><span class="pill p-blue">CONFIG</span> __init__ ~60 个参数的分层全景</div><span class="chip">常用核心子集</span></div>
          <div class="grid g4" style="gap:8px;">
            <div class="card"><div class="card-h" style="color:#1E40AF;">模型与认证</div><div class="card-b"><code>base_url</code><br><code>api_key</code><br><code>provider</code><br><code>api_mode</code><br><code>model</code><br><code>credential_pool</code></div></div>
            <div class="card"><div class="card-h" style="color:#0F766E;">预算与控制</div><div class="card-b"><code>max_iterations=500</code><br><code>iteration_budget</code><br><code>_budget_grace_call</code><br><code>_interrupt_requested</code><br><code>_MAX_TOOL_WORKERS=8</code></div></div>
            <div class="card"><div class="card-h" style="color:#B45309;">工具与上下文</div><div class="card-b"><code>enabled_toolsets</code><br><code>disabled_toolsets</code><br><code>skip_context_files</code><br><code>skip_memory</code><br><code>platform</code></div></div>
            <div class="card"><div class="card-h" style="color:#6D28D9;">会话与轨迹</div><div class="card-b"><code>session_id</code><br><code>quiet_mode</code><br><code>save_trajectories</code><br><code>stream_callbacks</code><br><code>_session_db</code></div></div>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt12">
      <div class="card-b"><strong>防泄漏细节（来自 <code>run_agent.py:148</code>）：</strong><code>_openrouter_prewarm_done = threading.Event()</code> —— 预热线程必须在<strong>进程级</strong>只启动一次，绝不能每个 <code>AIAgent</code> 实例启动一次；否则长驻 Gateway 进程会产生持续增长的僵尸线程泄漏！同样，<code>_quietly()</code> 确保单个 teardown 步骤异常不会阻塞其余资源回收。</div>
    </div>
    """
    return wrap_sheet(
        "run_agent.py 与 AIAgent 内部解剖",
        "如何把一个 60 参数的生产级智能体拆解为可读的 Facade、Mixin 切面与线程安全生命周期",
        "FIG 05 · AIAGENT ANATOMY",
        body,
        "对外暴露简洁的 chat() / run_conversation()，对内通过 Mixin 与状态机拆分复杂性，并由 Session Lease 守护单会话串行写入。",
    )


def diag_06_turn_loop() -> str:
    body = """
    <div class="zone t-teal">
      <div class="zone-title"><div class="zleft"><span class="pill p-teal">MAIN LOOP</span> agent/conversation_loop.py::run_conversation()（每轮迭代核心管线）</div><span class="chip c-teal">43 个 turn_*.py 单职责阶段</span></div>
      <div class="flex" style="align-items:stretch;gap:4px;">
        <div class="card b-slate" style="flex:1;padding:10px;"><div class="card-h"><span class="num n-slate">1</span>预检装配</div><div class="card-b"><code>begin_iteration</code><br><code>prepare_iteration</code><br><code>route_change_offload</code><br><code>assemble_api_request</code></div></div>
        {_arr}
        <div class="card b-red" style="flex:1;padding:10px;"><div class="card-h"><span class="num n-red">2</span>预检门控</div><div class="card-b"><code>run_preflight_gate</code><br>预算检查、中断探测、主动裁剪 <code>turn_proactive_prune</code></div></div>
        {_arr}
        <div class="card b-blue" style="flex:1;padding:10px;"><div class="card-h"><span class="num n-blue">3</span>API 调用重试</div><div class="card-b"><code>announce_api_call</code><br><code>_run_api_retry_loop</code><br><code>turn_api_call</code><br><code>turn_api_error</code></div></div>
        {_arr}
        <div class="card b-blue" style="flex:1;padding:10px;"><div class="card-h"><span class="num n-blue">4</span>响应归一化</div><div class="card-b"><code>apply_retry_restarts</code><br><code>normalize_model_response</code><br><code>turn_empty_response</code><br><code>turn_truncation</code></div></div>
        {_arr}
        <div class="card b-amber" style="flex:1;padding:10px;"><div class="card-h"><span class="num n-amber">5</span>双路分支</div><div class="card-b">有 tool_calls → <strong><code>run_tool_round</code></strong><br>无 tool_calls → <strong><code>finish_text_response</code></strong></div></div>
        {_arr}
        <div class="card b-green" style="flex:1;padding:10px;"><div class="card-h"><span class="num n-green">6</span>收尾落盘</div><div class="card-b"><code>turn_stop_gates</code><br><code>turn_usage</code><br><code>finalize_turn</code><br><code>turn_summary</code></div></div>
      </div>
    </div>

    <div class="grid g3 mt14" style="gap:12px;">
      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft"><span class="pill p-purple">PATH A</span> 上下文溢出自愈路径</div></div>
        <div class="card b-purple"><div class="card-b">
          <strong>触发：</strong>API 报错 context overflow 或预检超阈值<br>
          <div class="mt8" style="display:flex;flex-direction:column;gap:5px;">
            <div>① <code>turn_overflow.py</code> 识别厂商真实溢出</div>
            <div>② <code>turn_context_compaction.py</code> 调用压缩器（最多 <code>max_compression_attempts=3</code>）</div>
            <div>③ 若压缩超时仍超限 → 返回 <code>PRE_LLM_BLOCK_EXIT_REASON</code> 优雅停机，拒绝死循环发超长包</div>
            <div>④ 压缩成功 → <code>action = "continue"</code> 无缝重试</div>
          </div>
        </div></div>
      </div>

      <div class="zone t-red">
        <div class="zone-title"><div class="zleft"><span class="pill p-red">PATH B</span> 异常恢复与退避冷却梯</div></div>
        <div class="card b-red"><div class="card-b">
          <strong>触发：</strong>429 限流 / 5xx / 网络中断 / 空响应 / Token 耗尽<br>
          <div class="mt8" style="display:flex;flex-direction:column;gap:5px;">
            <div>① <code>turn_retry_state.py</code> 跟踪重试状态与凭证刷新</div>
            <div>② <code>turn_recovery.py</code> &amp; <code>turn_recovery_codex.py</code> 厂商专有修复</div>
            <div>③ <code>turn_recovery_autorecover.py</code> 耗尽后等待退避自动恢复阶梯</div>
            <div>④ <code>repetition_guard.py</code> 检测失控死循环重复输出并熔断</div>
          </div>
        </div></div>
      </div>

      <div class="zone t-amber">
        <div class="zone-title"><div class="zleft"><span class="pill p-amber">PATH C</span> 预算耗尽与宽限收尾轮</div></div>
        <div class="card b-amber"><div class="card-b">
          <strong>Loop 准入条件（真实源码）：</strong><br>
          <div class="mt8" style="background:#0F172A;color:#E2E8F0;padding:8px 10px;border-radius:7px;font-family:SF Mono,Menlo,monospace;font-size:10.5px;">
            allows_another_model_call(agent, s.api_call_count)
          </div>
          <div class="mt8" style="display:flex;flex-direction:column;gap:5px;">
            <div>• 正常：<code>api_call_count &lt; max_iterations</code> 且预算 &gt; 0</div>
            <div>• 耗尽：激活一次 <strong><code>_budget_grace_call = True</code></strong></div>
            <div>• 宽限轮：撤掉工具强迫模型用现有信息输出最终答复，告别「半截报错退出」</div>
          </div>
        </div></div>
      </div>
    </div>

    <div class="zone t-slate mt12">
      <div class="zone-title"><div class="zleft">Phase Dispatch 协议：统一动作返回值（杜绝面条式控制流）</div></div>
      <div class="grid g5" style="gap:8px;font-size:11.5px;">
        <div class="card"><strong><code>action="next"</code></strong><br>继续进入本轮下一个阶段</div>
        <div class="card"><strong><code>action="continue"</code></strong><br>跳过剩余阶段直接开始下一轮迭代</div>
        <div class="card"><strong><code>action="break"</code></strong><br>正常退出 while 循环进入 <code>finalize_turn</code></div>
        <div class="card"><strong><code>action="return"</code></strong><br>早退并直接返回 <code>phase.result</code></div>
        <div class="card b-teal"><strong><code>play_prelude()</code></strong><br>首轮 LLM 调用前支持脚本化预热工具轮</div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "Turn Loop 状态机全景：43 个 turn_*.py 如何编排一次完整回合",
        "把 2,000 行巨型循环拆成高内聚单职责阶段文件，通过统一 action 协议驱动正常主链与三路异常分支",
        "FIG 06 · TURN LOOP STATE MACHINE",
        body,
        "Agent Loop 的骨架永远只有 10 行 while，但生产级可靠性 90% 都在溢出压缩、重试退避、重复熔断与宽限收尾这四个角落里。",
    )


def diag_07_invariants() -> str:
    body = """
    <div class="grid g2" style="gap:14px;">
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft"><span class="num n-red">1</span> System Prompt 字节稳定铁律</div><span class="pill p-red">CACHE CRITICAL</span></div>
        <div class="card b-red">
          <div class="card-h">合法 ✅：会话全程同一份字节序列</div>
          <div class="card-b" style="font-family:SF Mono,Menlo,monospace;font-size:11px;background:#F0FDF4;border:1px solid #86EFAC;padding:8px 10px;border-radius:7px;margin-top:4px;">
            Turn 1: sys[sha256: 9f2a…] → user → assistant → tool<br>
            Turn 2: sys[sha256: 9f2a…] → user → assistant → tool<br>
            Turn 3: sys[sha256: 9f2a…] → … (prefix 100% cache hit!)
          </div>
          <div class="card-h mt10">非法 ❌：中途动态改写 / 重加载记忆</div>
          <div class="card-b" style="font-family:SF Mono,Menlo,monospace;font-size:11px;background:#FEF2F2;border:1px solid #FCA5A5;padding:8px 10px;border-radius:7px;margin-top:4px;">
            Turn 2: sys[sha256: c41b…] (added current time / new skill)<br>
            → 导致全部历史 KV-Cache 作废，重新计费 100% 输入 Token!
          </div>
        </div>
      </div>

      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft"><span class="num n-blue">2</span> 严格角色交替与合法 /steer 落位</div><span class="pill p-blue">ALL PROVIDERS</span></div>
        <div class="card b-blue">
          <div class="card-h">非法 ❌：连续同角色 或 篡改已落盘 tool 行</div>
          <div class="card-b" style="font-size:11.5px;">
            • <code>user → user</code>（Anthropic/Gemini 直接 400）<br>
            • 把 <code>/steer</code> 拼接到已落盘的 <code>tool</code> 行（造成内存请求与 DB 历史分裂！）
          </div>
          <div class="card-h mt10">唯一合法例外 ✅：/steer 独立 user 行落位</div>
          <div class="card-b" style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-top:6px;">
            <span class="pill p-navy">assistant(tool_calls)</span> →
            <span class="pill p-amber">tool(result)</span> →
            <span class="pill p-green">user(/steer 纠偏)</span> →
            <span class="pill p-navy">assistant</span>
          </div>
          <div class="card-b mt8" style="color:#475569;">这一序列在所有主流厂商（OpenAI / Anthropic / Gemini / Codex）上均 100% 合法且 append-only 一致。</div>
        </div>
      </div>

      <div class="zone t-teal">
        <div class="zone-title"><div class="zleft"><span class="num n-teal">3</span> 动态内容旁路注入通道</div><span class="pill p-teal">SIDE-CHANNEL</span></div>
        <table class="dtbl">
          <thead><tr><th>动态内容类型</th><th>错误位置</th><th>Hermes 合法注入位置</th><th>源码模块</th></tr></thead>
          <tbody>
            <tr><td>Skill 斜杠指令</td><td>改写 System Prompt</td><td><strong>user 消息</strong></td><td><code>agent/skill_commands.py</code></td></tr>
            <tr><td>子目录 <code>AGENTS.md</code></td><td>改写 System Prompt</td><td>附加到 <strong>tool 返回体</strong>（上限 32,000 字符）</td><td><code>agent/subdirectory_hints.py</code></td></tr>
            <tr><td>Cron 定时投递</td><td>插入主聊天会话</td><td><strong>独立隔离会话</strong>（不污染当前交替）</td><td><code>cron/scheduler.py</code></td></tr>
            <tr><td>工具超长报错</td><td>原样塞入上下文</td><td>头尾截断 <strong>2,048 字符</strong>，日志保留 8,192</td><td><code>tools/registry.py</code></td></tr>
          </tbody>
        </table>
      </div>

      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft"><span class="num n-purple">4</span> Tool Call ID 归一化与配对完整</div><span class="pill p-purple">MULTI-PROVIDER</span></div>
        <div class="card b-purple">
          <div class="card-b">
            <ul>
              <li><strong>唯一化：</strong><code>uniquify_tool_call_ids()</code> 消除跨模型切换或并行调用时的重复 call_id。</li>
              <li><strong>确定性回填：</strong><code>deterministic_call_id()</code> 为 Codex/Responses 缺失 ID 的记录生成稳定哈希 ID。</li>
              <li><strong>原子配对：</strong>任何裁剪、压缩、异常中断都<strong>绝不允许</strong>留下孤儿 <code>tool</code> 消息或无响应的 <code>assistant(tool_calls)</code>。</li>
              <li><strong>参数自愈：</strong><code>_repair_tool_call_arguments()</code> 与 <code>_sanitize_surrogates()</code> 在入库前修复坏 JSON 与非法 UTF-16 代理项。</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
    """
    return wrap_sheet(
        "消息流四大铁律：为什么 Hermes 能跨 37 个模型稳定运行？",
        "每条铁律都对应一次真实的线上 400 报错、缓存击穿或 append-only 历史分裂事故",
        "FIG 07 · MESSAGE INVARIANTS",
        body,
        "永远把 messages[] 当作不可变的 append-only 事实账本：不重写前缀、不分裂内存与数据库、不拆散 tool_call 与 tool result。",
    )


def diag_08_prompt_cache() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">一次 API 请求的字节布局：精确划分「静态缓存前缀」与「动态滚动后缀」</div><span class="chip c-blue">agent/prompt_caching.py::build_prompt_cache_plan()</span></div>
      <div class="flex" style="align-items:stretch;gap:8px;">
        <div class="zone t-blue" style="flex:1.15;padding:12px;">
          <div class="zone-title" style="margin-bottom:6px;"><span class="pill p-blue">🔒 静态前缀 (100% 命中)</span><span class="chip c-blue">cache_control</span></div>
          <div class="col" style="gap:6px;">
            <div class="card"><strong>① 身份与核心规则</strong><br><span class="card-b">Agent 人设、行为契约、安全底线（启动锁定）</span></div>
            <div class="card"><strong>② 工具 Schema 数组 <code>tools[]</code></strong><br><span class="card-b">末尾挂载 <code>cache_control</code> 断点（直连 Anthropic 时独立分段）</span></div>
            <div class="card"><strong>③ 项目级上下文快照</strong><br><span class="card-b">启动时从 CWD 读取的 <code>AGENTS.md</code>（绝不读取安装目录自身文档）</span></div>
            <div class="card"><strong>④ 持久化记忆与技能索引</strong><br><span class="card-b"><code>MEMORY.md</code> / <code>USER.md</code> + 技能 ≤60 字符简介列表</span></div>
          </div>
        </div>
        {_arr}
        <div class="zone t-teal" style="flex:1.1;padding:12px;">
          <div class="zone-title" style="margin-bottom:6px;"><span class="pill p-teal">📌 滚动检查点 (增量命中)</span><span class="chip c-teal">last 2 endpoints</span></div>
          <div class="col" style="gap:6px;">
            <div class="card"><strong>历史轮次 T1 … T(n-2)</strong><br><span class="card-b">严格 append-only，不修改历史任何字段。</span></div>
            <div class="card b-teal"><strong>断点 A：倒数第 2 个完成事务末尾</strong><br><span class="card-b"><code>_completed_transaction_endpoint_indexes()[-2]</code></span></div>
            <div class="card b-teal"><strong>断点 B：最近 1 个完成事务末尾</strong><br><span class="card-b">确保每一轮只需重新计算最新增长的一小段 Token。</span></div>
            <div class="card" style="font-size:11px;color:#0F766E;"><strong>兼容 LiteLLM 路线：</strong>设置 <code>tool_part_markers=False</code>，避免在 <code>role: tool</code> 分片上挂 marker 导致网关报错。</div>
          </div>
        </div>
        {_arr}
        <div class="zone t-amber" style="flex:0.9;padding:12px;">
          <div class="zone-title" style="margin-bottom:6px;"><span class="pill p-amber">⚡ 动态后缀 (每轮新增)</span></div>
          <div class="col" style="gap:6px;">
            <div class="card b-amber"><strong>最新用户提问 / <code>/steer</code></strong><br><span class="card-b">仅新增几十~几百 Token</span></div>
            <div class="card b-amber"><strong>工具执行返回结果</strong><br><span class="card-b">可附带子目录 <code>AGENTS.md</code> 提示</span></div>
            <div class="card b-amber"><strong>Volatile Suffix 分离</strong><br><span class="card-b">时间戳等易变信息绝不放在静态前缀里，防止连坐破缓存</span></div>
          </div>
        </div>
      </div>
    </div>

    <div class="grid g2 mt14" style="gap:14px;">
      <div class="zone t-green">
        <div class="zone-title"><div class="zleft">Copy-on-Write 缓存装饰（不污染原始历史）</div></div>
        <div class="card b-green"><div class="card-b">
          每次调用前，<code>build_prompt_cache_plan()</code> 先通过 <code>_strip_prior_decoration()</code> 清理旧标记，再对目标副本（<code>copy.deepcopy</code>）打上最新断点标记。<br>
          <strong>好处：</strong>同一份历史记录切换 Anthropic / OpenAI / OpenRouter / LiteLLM 时，不会把前一家供应商的 <code>cache_control</code> 垃圾字段泄漏给下一家！
        </div></div>
      </div>
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">可观测性：量化每次 Cache Break</div></div>
        <div class="card b-red"><div class="card-b">
          <code>conversation_loop.py</code> 直接接入：<br>
          • <code>record_cache_break()</code> —— 记录非压缩原因导致的意外前缀失效<br>
          • <code>record_prompt_rebuild()</code> —— 统计 System Prompt 重建次数<br>
          • <code>effective_cache_ttl()</code> —— 按模型/厂商自动选择 <code>5m</code> / <code>1h</code> TTL
        </div></div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "Prompt 组装与 KV-Cache 命中原理：把成本压低 5~10 倍的秘密",
        "静态前缀锁定、双滚动端点标记、Copy-on-Write 装饰与子目录上下文旁路注入",
        "FIG 08 · PROMPT CACHING",
        body,
        "Prompt Caching 不是打开一个 API 开关，而是一种严格的数据布局纪律：变化越慢放越前，易变信息永不污染静态前缀。",
    )


def diag_09_compression() -> str:
    body = """
    <div class="zone t-slate">
      <div class="zone-title"><div class="zleft">双层触发机制：Gateway 会话卫生 vs Agent 核心压缩器</div><span class="chip">唯一被允许打破 Prompt Cache 的操作</span></div>
      <div class="grid g2" style="gap:12px;">
        <div class="card b-slate"><div class="card-h"><span class="pill p-navy">外层</span> Gateway Session Hygiene（85% 阈值）</div><div class="card-b">在多平台长驻对话中兜底，避免会话在两轮用户消息间隙就已经逼近窗口上限。状态记录在 <code>gateway_hygiene_state</code> 表。</div></div>
        <div class="card b-purple"><div class="card-h"><span class="pill p-purple">内层</span> Agent ContextCompressor（50% 阈值，可配置）</div><div class="card-b">按模型上下文窗口动态触发，支持每模型覆盖与溢出后冷却（cooldown），避免对已知超限请求反复空转。</div></div>
      </div>
    </div>

    <div class="arr-d">触发后进入五步标准化压缩流水线（agent/conversation_compression.py）</div>

    <div class="flex" style="align-items:stretch;gap:4px;">
      <div class="card b-green" style="flex:1;">
        <div class="card-h"><span class="num n-green">1</span>零 LLM 裁剪旧工具</div>
        <div class="card-b">最先清理早期又长又旧的 <code>tool</code> 返回体，替换为紧凑占位符。<br><strong style="color:#15803D;">成本：0 API 调用，瞬间释放 40~70% Token！</strong></div>
      </div>
      {_arr}
      <div class="card b-blue" style="flex:1;">
        <div class="card-h"><span class="num n-blue">2</span>选择合法切分点</div>
        <div class="card-b">锁定头部保护区与尾部最近轮次，严格保证<strong>绝不切开</strong> <code>assistant(tool_calls) → tool</code> 原子配对。</div>
      </div>
      {_arr}
      <div class="card b-purple" style="flex:1;">
        <div class="card-h"><span class="num n-purple">3</span>Aux 模型结构化摘要</div>
        <div class="card-b">路由给 <code>auxiliary.compression</code>（快/便宜模型），保留：目标、已完成操作、修改文件、关键决策、待办事项。</div>
      </div>
      {_arr}
      <div class="card b-amber" style="flex:1;">
        <div class="card-h"><span class="num n-amber">4</span>Stall 降级兜底</div>
        <div class="card-b">摘要流卡死时：先重试一次 <code>fallback_chain</code>；再失败则启用<strong>确定性回退摘要</strong>，绝不无限卡死。</div>
      </div>
      {_arr}
      <div class="card b-teal" style="flex:1;">
        <div class="card-h"><span class="num n-teal">5</span>In-Place 原地延续</div>
        <div class="card-b">写入 <code>_compressed_summary=1</code> 标记，保持<strong>单一稳定 session_id</strong>（或沿谱系记录 continuation）。</div>
      </div>
    </div>

    <div class="grid g2 mt14" style="gap:12px;">
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft">全端统一手动压缩：/compress</div></div>
        <div class="card b-blue"><div class="card-b">
          CLI、Gateway、TUI、ACP 全部调用同一个 <code>agent/conversation_compression_manual.py::compress_now()</code>：<br>
          支持 <code>here [N]</code>、<code>focus</code> 聚焦指令、<code>--preview</code> 预览、<code>--aggressive</code> 激进模式。各端仅负责渲染结果与更新本地视图。
        </div></div>
      </div>
      <div class="zone t-red">
        <div class="zone-title"><div class="zleft">并发安全红线：租约与围栏（Lease / Fence）</div></div>
        <div class="card b-red"><div class="card-b">
          源码铁律：<strong>never a prune committed outside the lease/fence</strong>。所有裁剪与摘要提交都必须在当前会话租约保护下原子完成，防止后台压缩覆盖前台新写入的轮次。另外提供提供商原生路径（如 Codex Responses 原生 compaction）。
        </div></div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "两层上下文压缩引擎：让长任务连续跑几百轮而不爆窗",
        "先零成本裁剪旧工具输出、再安全切分、再用廉价辅模型摘要、最后用确定性兜底防卡死",
        "FIG 09 · CONTEXT COMPRESSION",
        body,
        "压缩策略的性价比顺序永远是：去重/截断（免费） &gt; 辅模型摘要（便宜） &gt; 确定性兜底（保命），绝不要上来就把整段历史丢给昂贵主模型重写。",
    )


def diag_10_tool_registry() -> str:
    body = """
    <div class="flex" style="align-items:stretch;gap:8px;">
      <div class="zone t-amber" style="width:28%;">
        <div class="zone-title"><div class="zleft"><span class="num n-amber">1</span> 声明式注册</div></div>
        <div class="card b-amber"><div class="card-b">
          每个 <code>tools/*.py</code> 在顶层调用：<br>
          <span class="chip c-amber">registry.register(...)</span><br>
          <div class="mt8" style="font-size:11px;">注册内容包含：<code>name</code>、<code>toolset</code>、<code>schema</code>、<code>handler</code>、<code>check_fn</code>、<code>requires_env</code>。</div>
          <div class="mt8"><strong>零漂移校验：</strong><code>scripts/check_tool_discovery.py</code> 强制所有注册文件必须列在 <code>_TOOL_MODULES</code> 中。</div>
        </div></div>
        <div class="card mt8"><div class="card-h">统一返回契约</div><div class="card-b">所有 handler 统一返回 JSON 字符串；多模态工具例外，返回 <code>{"_multimodal": True, "content": [...], "text_summary": ...}</code>。</div></div>
      </div>

      {_arr}

      <div class="zone t-blue" style="width:30%;">
        <div class="zone-title"><div class="zleft"><span class="num n-blue">2</span> Schema 装配与重写</div></div>
        <div class="card b-blue"><div class="card-b">
          <code>tools/toolsets.py</code> 维护单一 <code>TOOLSETS</code> 字典（25+ 工具集：<code>file</code>/<code>terminal</code>/<code>browser</code>/<code>delegation</code>/<code>skills</code>/<code>memory</code>/<code>cronjob</code>…）。<br>
          <div class="mt8"><strong>硬规则：</strong>静态 Schema 描述中<strong>严禁点名其他 toolset 的工具</strong>（防模型幻觉调用不可用工具）！</div>
          <div class="mt8">交叉引用由 <code>tools/schemas.py</code> 的 <code>_DYNAMIC_SCHEMA_REWRITERS</code> 在运行时按实际启用集合动态注入。</div>
        </div></div>
        <div class="card mt8"><div class="card-h">错误截断防护</div><div class="card-b"><code>_MAX_TOOL_ERROR_CHARS = 2048</code><br><code>_MAX_LOGGED_ERROR_CHARS = 8192</code><br>绝不让栈溢出文本炸穿上下文。</div></div>
      </div>

      {_arr}

      <div class="zone t-teal" style="flex:1;">
        <div class="zone-title"><div class="zleft"><span class="num n-teal">3</span> 双轨分发引擎（agent/tool_executor.py）</div></div>
        <div class="card b-purple">
          <div class="card-h"><span class="pill p-purple">Inline 轨道</span> agent/inline_tool_executors.py</div>
          <div class="card-b">需要直接操作<strong>活体 <code>AIAgent</code> 状态</strong>（内存 store、回调、session_db）的工具，拦截在普通 Registry 之前，统一走 <code>INLINE_TOOL_EXECUTORS</code> 派发表：<br>
          <div class="mt8" style="display:flex;flex-wrap:wrap;gap:4px;"><span class="chip">todo</span><span class="chip">memory</span><span class="chip">delegate_task</span><span class="chip">set_theme</span><span class="chip">tour</span><span class="chip">setup_mcp</span><span class="chip">video_read</span></div>
          </div>
        </div>
        <div class="card b-amber mt10">
          <div class="card-h"><span class="pill p-amber">Registry 轨道</span> handle_function_call()</div>
          <div class="card-b">无状态或可远程执行的工具（<code>read_file</code>/<code>patch</code>/<code>search_files</code>/<code>terminal</code>/<code>execute_code</code>/<code>browser_exec</code>/MCP 工具），统一经参数强转与校验（<code>coerce_tool_args</code> + <code>call_with_arg_checks</code>）后执行。</div>
        </div>
        <div class="card mt8" style="background:#F0FDFA;border-color:#5EEAD4;font-size:11px;">
          <strong>统一可观测性：</strong>双轨共享 <code>emit_on_tool_start</code> 与 <code>emit_terminal_post_tool_call</code>（fail-open 观察者钩子），以及 <code>hosted_tool_refusal</code> 安全白名单。
        </div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "工具系统全链路：从声明式注册到 Inline / Registry 双轨分发",
        "为什么 Hermes 把 if name == ... 阶梯彻底重构为两张声明式派发表？",
        "FIG 10 · TOOL REGISTRY & DISPATCH",
        body,
        "用表驱动消灭分支漂移，用动态重写消灭跨工具幻觉引用，用双轨分发清晰划开「进程内 Agent 状态工具」与「可沙箱化外部工具」。",
    )


def diag_11_tool_search_surface() -> str:
    body = """
    <div class="grid g3" style="gap:14px;">
      <div class="zone t-blue">
        <div class="zone-title"><div class="zleft"><span class="num n-blue">1</span> BM25 工具检索（tool_search）</div></div>
        <div class="card b-blue">
          <div class="card-h">解决「上百工具挤爆 Prompt」问题</div>
          <div class="card-b">
            基于 <strong>Snowball Stemming + BM25</strong> 相关性打分（<code>tools/tool_search.py</code>），不把所有边缘/MCP 工具 Schema 一次性塞入每轮请求，而是按需检索并按需加载。<br>
            <div class="mt8" style="background:#EFF6FF;border-radius:7px;padding:8px 10px;"><strong>效果：</strong>基础工具集维持极简窄腰，即使接入 50+ MCP Server，冷启动上下文成本也保持线性可控。</div>
          </div>
        </div>
      </div>

      <div class="zone t-purple">
        <div class="zone-title"><div class="zleft"><span class="num n-purple">2</span> Per-Profile check_fn TTL 缓存</div></div>
        <div class="card b-purple">
          <div class="card-h">tools/registry.py::_check_fn_cache</div>
          <div class="card-b">
            缓存 Key：<strong><code>(check_fn, hermes_home_key())</code></strong><br>
            <div class="mt8"><ul>
              <li>按 Profile 隔离探测结果，绝不把 A 租户的 API Key 探测状态缓存给 B 租户</li>
              <li><code>check_fn</code> 内<strong>必须</strong>调用 <code>agent.secret_scope.get_secret()</code>，严禁裸调 <code>os.getenv()</code></li>
              <li>遇到启动期无 Scope 场景捕获 <code>UnscopedSecretError</code> 降级为 DEBUG 日志</li>
              <li>支持 <code>invalidate_check_fn_cache()</code> 精准失效</li>
            </ul></div>
          </div>
        </div>
      </div>

      <div class="zone t-red">
        <div class="zone-title"><div class="zleft"><span class="num n-red">3</span> Session-Scoped Surface Gate</div></div>
        <div class="card b-red">
          <div class="card-h">能力属于「会话」，不属于「环境变量」</div>
          <div class="card-b">
            <table class="dtbl mt8">
              <thead><tr><th>部署拓扑</th><th>HERMES_DESKTOP</th><th>是否有 GUI</th></tr></thead>
              <tbody>
                <tr><td>本地桌面拉起后端</td><td><code>1</code></td><td>✅ 是</td></tr>
                <tr><td>桌面通过 SSH 连远端</td><td><code>1</code></td><td>✅ 是</td></tr>
                <tr><td>桌面连 URL + Token</td><td><strong style="color:#DC2626;">缺失!</strong></td><td>✅ 是</td></tr>
                <tr><td>桌面连 Hermes Cloud</td><td><strong style="color:#DC2626;">缺失!</strong></td><td>✅ 是</td></tr>
                <tr><td>桌面内嵌终端跑 TUI</td><td><code>1</code></td><td>❌ 否</td></tr>
              </tbody>
            </table>
            <div class="mt8"><strong>正确解法：</strong>由 GUI Gateway 根据会话源折叠进 <code>desktop_ui</code> / <code>project</code> toolset，并通过 <code>session_tool_scope</code> ContextVar 叠加到注册表。</div>
          </div>
        </div>
      </div>
    </div>

    <div class="zone t-slate mt14">
      <div class="zone-title"><div class="zleft">运行时工具可见性决策漏斗</div></div>
      <div class="flex" style="align-items:center;gap:6px;font-size:11.5px;">
        <div class="card" style="flex:1;text-align:center;"><strong>已注册全量工具</strong><br><span style="color:#64748B;">Built-in + Plugin + MCP</span></div>
        {_arr}
        <div class="card b-blue" style="flex:1;text-align:center;"><strong>Toolset 平台筛选</strong><br><span style="color:#1E40AF;">_HERMES_CORE + Surface</span></div>
        {_arr}
        <div class="card b-purple" style="flex:1;text-align:center;"><strong>check_fn 租户探测</strong><br><span style="color:#6D28D9;">keyed by hermes_home_key()</span></div>
        {_arr}
        <div class="card b-amber" style="flex:1;text-align:center;"><strong>动态 Schema 重写</strong><br><span style="color:#B45309;">剥离悬空跨工具引用</span></div>
        {_arr}
        <div class="card b-green" style="flex:1;text-align:center;"><strong>最终 tools[] 快照</strong><br><span style="color:#15803D;">会话期间字节锁定!</span></div>
      </div>
    </div>
    """
    body = body.replace("{_arr}", _arrow_r())
    return wrap_sheet(
        "动态工具治理：BM25 按需检索、多租户探测缓存与会话级门控",
        "如何同时做到「生态无限扩展」与「每轮 Prompt 瘦身 + 多租户零串号」？",
        "FIG 11 · DYNAMIC TOOL GOVERNANCE",
        body,
        "不要用进程环境变量猜客户端是谁，也不要把 100 个冷门工具全塞进每一轮；用 Toolset + 会话作用域 + 按需检索守住工具面卫生。",
    )


DIAGRAMS_PART1 = [
    ("00-cover.png", diag_00_cover),
    ("01-hermes-panorama.png", diag_01_panorama),
    ("02-design-principles.png", diag_02_principles),
    ("03-one-core-many-surfaces.png", diag_03_one_core_surfaces),
    ("04-provider-transport-layer.png", diag_04_providers),
    ("05-aiagent-anatomy.png", diag_05_aiagent_anatomy),
    ("06-turn-loop-20-phases.png", diag_06_turn_loop),
    ("07-message-flow-invariants.png", diag_07_invariants),
    ("08-prompt-assembly-cache.png", diag_08_prompt_cache),
    ("09-context-compression-pipeline.png", diag_09_compression),
    ("10-tool-registry-and-discovery.png", diag_10_tool_registry),
    ("11-tool-search-and-surface-gate.png", diag_11_tool_search_surface),
]
