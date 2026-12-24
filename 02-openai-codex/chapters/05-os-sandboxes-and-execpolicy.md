# 第 5 章：三大原生 OS 沙箱与 ExecPolicy 审批规则

> **一句话心智模型**：永远不要靠 Prompt 求大模型“别删我根目录”——用 **OS 原生沙箱** 筑起物理围墙，再用 **Starlark ExecPolicy** 写死可审计的红绿灯审批规则。

![三大操作系统原生沙箱矩阵与提权防护](../assets/diagrams/06-os-sandbox-matrix.png)

## 一、生活类比：为什么光靠“贴标语”管不住实习生？

假如你给新来的实习生一把机房大门万能钥匙，然后在墙上贴了一张大字报：“请勿格式化生产数据库、请勿拷贝客户名单”。正常情况下他确实会很乖，但万一他照着网上一篇带毒脚本复制粘贴了一行命令，大字报连半毫秒的阻拦能力都没有。

真正靠谱的企业安全永远是 **两层纵深防御**：

1. **物理沙箱（内核级强制边界）**：哪怕实习生闭着眼睛敲下 `rm -rf /`，操作系统内核直接返回 `EPERM / Operation not permitted`。
2. **声明式审批规则（ExecPolicy）**：常规只读操作（`git status`、`cargo test`）绿灯直通；高影响动作（`git push`、`curl`）亮黄灯等人确认；绝对红线（`rm -rf /`、`sudo`）亮红灯直接拉闸。

## 二、不用 Docker，Codex 如何在三大系统做到毫秒级隔离？

很多 Agent 教程一讲沙箱就让你拉一个 2GB 的 Docker 镜像，但本地 CLI 用户根本受不了每次启动等好几秒、还要单独配 Docker Desktop。Codex 的做法极其硬核——在 [`codex-rs/sandboxing`](https://github.com/openai/codex/tree/968b740/codex-rs/sandboxing)、[`linux-sandbox`](https://github.com/openai/codex/tree/968b740/codex-rs/linux-sandbox)、[`bwrap`](https://github.com/openai/codex/tree/968b740/codex-rs/bwrap) 与 [`windows-sandbox-rs`](https://github.com/openai/codex/tree/968b740/codex-rs/windows-sandbox-rs) 里，直接调用三大操作系统的原生隔离原语：

| 维度 | macOS · Seatbelt | Linux · bubblewrap + seccomp | Windows · ACL / Restricted Token |
| --- | --- | --- | --- |
| **实现入口** | `sandboxing/src/seatbelt.rs` + `.sbpl` 策略文件 | `linux-sandbox/src/seccomp.rs` + 内置 `bwrap` | `windows-sandbox-rs` + `windows-sandbox-service` + `mxc-sandbox` |
| **默认姿态** | `(deny default)` 闭锁白名单 | 只读挂根 + 按需可写绑定 + `no_new_privs` | 受限令牌 + 显式 ACL + 隐藏用户目录 |
| **文件系统** | 按路径授权写根目录，强制剔除只读子路径 | Mount Namespace（保留 `--use-legacy-landlock` 兼容） | `deny_read_acl` / `allow` 规则与 DPAPI 隔离 |
| **网络防御** | `seatbelt_network_policy.sbpl` + 托管代理 | `seccompiler` BPF 拦截危险 syscall 与 WSL2 VSOCK | 托管代理 + Elevated 服务 IPC 隔离 |

打开 [`codex-rs/sandboxing/src/seatbelt_base_policy.sbpl`](https://github.com/openai/codex/blob/968b740/codex-rs/sandboxing/src/seatbelt_base_policy.sbpl)，第一句就很有 Chrome 安全工程师的风骨：

```scheme
(version 1)
; inspired by Chrome's sandbox policy
; start with closed-by-default
(deny default)

; child processes inherit the policy of their parent
(allow process-exec)
(allow process-fork)
(allow signal (target same-sandbox))
```

再看 Linux 侧 [`codex-rs/linux-sandbox/src/seccomp.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/linux-sandbox/src/seccomp.rs) 的一条极易被忽略的真实防护注释：

> 文件系统限制现已由内置 bubblewrap（`bwrap_main`）通过挂载命名空间执行，`seccomp` 负责 `no_new_privs`、网络与系统调用过滤——**甚至专门封堵了 WSL2 下通过 VM Socket（VSOCK）别名偷偷启动 Windows 宿主进程的逃逸通道！**

同时它依然保留了 `--use-legacy-landlock` 参数作为历史兼容路径。这就是阅读真实最新源码（而不是背诵一年前二手博客）的价值！

## 三、90% 开发者都会漏掉的提权漏洞：`WritableRoot.read_only_subpaths`

在 [`codex-rs/protocol/src/protocol.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/protocol/src/protocol.rs) 中，`SandboxPolicy` 定义了四档策略：`DangerFullAccess`、`ReadOnly`、`ExternalSandbox` 和日常最常用的 `WorkspaceWrite`。紧跟在它下面有一个非常值得抄进教材的结构体：

```rust
/// A writable root path accompanied by a list of subpaths that should remain
/// read-only even when the root is writable. This is primarily used to ensure
/// that folders containing files that could be modified to escalate the
/// privileges of the agent (e.g. `.codex`, `.git`, notably `.git/hooks`) under
/// a writable root are not modified by the agent.
pub struct WritableRoot {
    pub root: AbsolutePathBuf,
    pub read_only_subpaths: Vec<AbsolutePathBuf>,
}
```

你想想看这个攻击链有多阴险：哪怕沙箱把 Agent 死死关在项目目录里，只要允许它写 `.git/hooks/pre-commit`，它就可以悄悄写进一句恶意 shell 命令；等它乖乖结束任务后，你自己开心敲下 `git commit`，恶意脚本就立刻以你的**完整宿主权限**（绕过所有沙箱！）执行起来。同理，写 `.codex/` 配置也可以把审批模式改成 `never`。**Codex 强制把 `.codex` 和 `.git` 挖空成只读孤岛，直接堵死了这条间接提权链！**

## 四、ExecPolicy 声明式规则引擎与审批流

![ExecPolicy 声明式规则引擎与审批提权流程](../assets/diagrams/07-execpolicy-approval-flow.png)

光有物理笼子还不够——用户不想每跑一次 `cargo test` 就点一次回车。[`codex-rs/execpolicy`](https://github.com/openai/codex/tree/968b740/codex-rs/execpolicy) 与 [`codex-rs/execpolicy-rules`](https://github.com/openai/codex/blob/968b740/codex-rs/execpolicy-rules/src/decision.rs) 用 **Starlark 规则文件** 把决策逻辑从业务代码里抽离出来，核心枚举非常干净：

```rust
#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub enum Decision {
    Allow,
    Prompt,
    #[serde(rename = "prompt-user")]
    PromptUser,
    Forbidden,
}
```

注意到那个神奇的 `#[derive(Ord, PartialOrd)]` 了吗？**四档枚举按严格度从低到高排序**！如果一条命令（比如 `git push --force`）同时命中了 `git → Allow`、`git push → Prompt`、`git push --force → Forbidden`，引擎只需要取最大值 `max()`，就能确保**最严格的规则永远获胜**，彻底杜绝“一条宽规则不小心盖掉一条禁令”的安全事故。

再叠加 [`protocol.rs`](https://github.com/openai/codex/blob/968b740/codex-rs/protocol/src/protocol.rs) 里的 `AskForApproval` 四大模式：

- **`UnlessTrusted` (`untrusted`)**：不信任仓库模式，除非显式 `Allow` 规则放行，否则一律询问。
- **`OnRequest` (`on-request`，默认)**：常规开发模式，突破沙箱或命中 `Prompt` 规则时申请审批。
- **`Granular(GranularApprovalConfig)`**：企业精细治理模式，分别用 5 个布尔开关控制 `sandbox_approval`、`rules`、`skill_approval`、`request_permissions` 与 `mcp_elicitations`。
- **`Never` (`never`)**：无头 CI 模式，永不弹窗，需要审批的操作直接拒绝并把清晰原因退回模型。

当用户在终端确认“以后始终允许这类命令”时，`execpolicy/src/amend.rs` 的 `blocking_append_allow_prefix_rule` 会把新规则持久化写入策略文件——同时 `PromptUser` 和 `Forbidden` 永远保持独立红线，不会被随意越过。

## 五、常见误区与 FAQ

**Q1：如果我在 `workspace-write` 模式下执行 `rm -rf ./node_modules`，沙箱会拦吗？**
不会，因为 `node_modules` 在工作区可写范围内。这也是为什么沙箱只负责防“越界逃逸”，而“工作区内的语义破坏”还需要配合 Git 版本控制与第 6 章的 Guardian 评审。

**Q2：为什么 `Prompt` 和 `PromptUser` 要分成两个变体？**
`Prompt` 可以交给配置好的评审器（比如 Guardian）代为判断；而 `PromptUser` 明确要求**必须是真人在场做一次新鲜确认**，任何 AI 评审器都不能越俎代庖。

**Q3：为什么用 Starlark 而不是随便写个正则 YAML？**
因为命令参数本质上是 `argv` 前缀数组（如 `["git", "push"]`），正则匹配很容易被引号、空格和参数顺序绕过。Starlark 是确定性、无 IO、可静态校验的配置语言，天然适合写安全策略。

## 六、直接抄作业清单

- [ ] 把你的工具执行默认档位设为 `read-only` 或 `workspace-write`，禁止默认 `danger-full-access`。
- [ ] 在可写工作区检查里强制把 `.git`、`.git/hooks` 和配置目录（如 `.codex` / `.mini_codex`）标为只读禁止写入。
- [ ] 用 `ALLOW < PROMPT < FORBIDDEN` 的有序枚举实现前缀规则引擎（真实 Codex 中还细分出必须真人确认的 `PromptUser`），多规则命中一律取 `max()`（最严优先）。
- [ ] 在无头 CI 场景强制启用 `approval_policy = never`，让未授权动作立刻 fail-fast 并把原因反馈给模型。

## 七、实战拆解：当沙箱挡住正常开发命令时，优雅的“提权闭环”怎么走？

初学者经常担心一个现实问题：“你们把默认沙箱锁得这么死，万一某次开发真的需要跑 `npm install` 联网拉包，或者往工作区外写缓存，那岂不是什么都干不了了？”

Codex 的设计从来不是“一刀切卡死用户”，而是打造了一条非常丝滑的 **“先在笼子里试跑 → 撞墙了给清晰诊断 → 按需发起一次最小范围提权审批”** 的闭环：

1. **默认安全运行**：模型发起 `cargo test` 或 `npm run build`，优先在 `workspace-write` 无网沙箱内执行。你会惊讶地发现，只要依赖已经装好，90% 的代码修改、编译、格式化和单元测试都能在完全断网、完全隔离的笼子里丝滑跑通。
2. **精准识别沙箱拒绝**：如果确实撞墙了（比如报 `Operation not permitted` 或无法解析外网域名），`sandboxing/src/violation.rs` 会帮忙判断这是“普通代码报错”还是“疑似被沙箱策略拦截”，并把清晰线索反馈给模型。
3. **申请最小权限提权（Escalation）**：模型收到拒绝后，不能偷偷换个写法绕过沙箱，而是可以显式请求额外权限或批准，触发用户审批界面。界面上会清楚展示：**要执行的完整命令、为什么要突破沙箱、以及这次是“仅允许这一次”还是“记住这条前缀规则”**。
4. **受控收口**：如果是 `approval_policy = never` 的自动化 CI 环境，则不会卡住干等人类，而是立刻失败并返回原因，提醒人类运维去调整显式策略配置。

## 八、为什么说 `GranularApprovalConfig` 是企业落地的杀手锏？

很多公司想在内部推广 Coding Agent，安全部和研发部常常吵得不可开交：研发嫌每次确认弹窗太烦、打断心流；安全部又绝对不允许全自动放开 MCP 外部调用和技能脚本。

看看 `protocol.rs` 里 `GranularApprovalConfig` 的 5 个独立布尔开关，简直就是为了化解这场争执而生的谈判桌：

| 开关字段 | 控制什么 | 典型企业配置示例 |
| --- | --- | --- |
| `sandbox_approval` | 是否允许申请突破 OS 沙箱 | `false`（严禁逃出容器/沙箱） |
| `rules` | 是否允许 `execpolicy` 的 `prompt` 规则弹窗 | `true`（允许按需人工放行 `git push`） |
| `skill_approval` | 是否对技能自带脚本弹出确认 | `true`（防未知脚本混入） |
| `request_permissions` | 是否允许工具主动请求额外权限 | `false`（按最小权限锁死） |
| `mcp_elicitations` | 是否允许外部 MCP 服务发起交互提问 | `true`（视 MCP 白名单而定） |

以前只能二选一：“要么全拦烦死人，要么全放吓死人”。有了细粒度策略开关，企业安全团队就能精准地把高风险口子焊死，同时让低风险的日常开发保持丝滑流畅。

## 九、安全心法：把“最坏情况半径（Blast Radius）”压到最小

设计 Coding Agent 安全体系时，与其整天焦虑“能不能实现 100% 绝对不被攻破”，不如换一个更实用的工程视角：**假设大模型此刻已经被网页里的恶意提示词彻底洗脑，它最多能造成多大破坏？** 在没有沙箱的裸机环境里，破坏半径是“你的整个电脑、SSH 私钥、浏览器 Cookie 和云端凭证”；在 `workspace-write` + `read_only_subpaths`（封死 `.git` 与 `.codex`）+ 无网策略 + Starlark `ExecPolicy` 的组合防线里，它的破坏半径被死死压进了一个受 Git 版本控制的临时工作区目录里——哪怕最坏情况发生，你只需要一句 `git checkout -- .` 就能满血复活。控制爆炸半径，才是工业级安全最成熟、也最可落地的哲学。
