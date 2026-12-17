<div align="center">

<img src="./assets/banner.svg" alt="overlord-mode：面向 AI 编程智能体的 L1、L2、L3 分级对抗工程与确定性种子验证横幅" width="1200" />

# overlord-mode

**按任务风险在 L1、L2、L3 三级间按需加严 AI 编程验证，用 0-Token 确定性模糊测试、属性测试棘轮、冷启动红队审计与变绿后代码减法拦下真实缺陷。**

[![CI](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml/badge.svg)](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](./LICENSE)

[English](./README.md) · 简体中文

[为什么需要它](#why-overlord-mode) · [快速上手](#first-success) · [工作机制](#how-it-works) · [深入配置与速查](#deep-dives)

</div>

---

<a id="why-overlord-mode"></a>
## 为什么需要 overlord-mode

`overlord-mode` 是一个采用 MIT 许可证开源的跨宿主智能体技能（Agent Skill，即由各类 AI 编程 CLI 按需加载的工程规范与验证工具包），内置纯 Python `3.10+` 标准库实现的确定性门禁脚本（`scripts/overlord_check.py`）。它面向用 AI 编程助手写生产代码的工程师与团队，按风险在 `L1`、`L2`、`L3` 三个级别之间匹配验证强度，防止智能体跑通几条顺风单测就草率宣布“已经可用”。

**适用边界**：它专注分级验证与领域品味约束，不做特定模型或厂商封装，不用烧 Token 的大模型假装压测流量，也不会给日常小改动硬套繁琐流程（常规修改默认走精简的 `L1` 单路径）。

### 一个真实可复现的漏洞场景（`examples/quickstart-demo/`）

仓库自带的 [`examples/quickstart-demo/`](./examples/quickstart-demo/)（英文）复现了 AI 写代码时常见的一类漏网缺陷：智能体实现了一个整数余额转账账本（`ledger.py`，8 个账户各初始 `100`，总供给 `800`），要求守住两条不变量——任意账户余额 `>= 0`，总供给恒等于 `800`。不同账户之间的普通转账单测全绿，但 `--buggy` 模式下隐藏着“给自己转账（`src == dst`）”漏洞：代码先同时读出转出与转入余额再依次写回，导致加款覆盖扣款，凭空多出余额。

跑一遍纯标准库确定性闭环，几秒就能把这类隐患彻底闭环：

1. **抓出失败种子（`fuzz`）**：`0-Token` 确定性模糊测试（不调用大模型，而是用整数种子驱动本地脚本批量打边界和乱序操作）针对 `--buggy` 扫完 20 个种子，立刻退出码 `1`（`total=20 passed=6 failed=14`），并将全部 14 个失败种子（`0, 1, 2, 4, 6, 7, 8, 9, 10, 11, 13, 14, 15, 18`）落盘到 JSON 重放清单。种子 `0` 第 1 步的 stderr 直接指明现场：
   `INVARIANT VIOLATION seed=0 step=1 transfer=(grace->grace, 3): total supply mismatch: actual=803 expected=800`。
2. **重放证明修好（`--replay`）**：切回修复版账本，只重放刚才记录的 14 个失败种子，全部变绿（退出码 `0`，`total=14 passed=14 failed=0`），清单自动把它们迁入 `resolved_seeds`。
3. **永久锁死防回退（`ratchet`）**：属性测试棘轮（用生成式测试把随机操作序列持续砸向不变量，防止修完一次后被后续改动改坏）核验清单里已无未解失败种子，并确认 `examples/quickstart-demo/test_ledger.py` 中存在真实的 `@given` 属性测试标记。
4. **变绿后做减法（`snapshot` + `subtract`）**：测试全绿后，`snapshot` 拍下当前代码行数（`files=3 code_lines=212`）与测试中位耗时基线；随后精简多余包装与死代码，`subtract` 强制校验行数不膨胀（`code_lines 212 -> 212`）、测试全过、性能不超出回归阈值。

在 [`examples/quickstart-demo/`](./examples/quickstart-demo/) 实跑得到的原始终端回执：

```text
[FAIL] overlord fuzz (fuzz): total=20 passed=6 failed=14
  # seed 0 stderr: INVARIANT VIOLATION seed=0 step=1 transfer=(grace->grace, 3): total supply mismatch: actual=803 expected=800
[PASS] overlord fuzz (replay): total=14 passed=14 failed=0
[PASS] overlord ratchet: seeds_passed=True property_markers=1/1
[PASS] overlord subtract: code_lines 212 -> 212 (delta=0, reduction=0.0%)
```

---

<a id="first-success"></a>
## 快速上手

**前置条件**：Python `3.10+`（仅依赖标准库，零第三方 Python 包）与 `git`。

### 方式一：先用 10 秒演示跑通完整闭环

先在独立克隆目录里试跑验证闭环，不改动任何本机全局 CLI 配置；演示产生的清单仅写入已加入 `.gitignore` 的 `overlord-artifacts/` 目录：

```sh
git clone https://github.com/Loveacup/overlord-mode.git
cd overlord-mode

# 1. 捕获自带 --buggy 模式的自转账余额复制漏洞（预期退出码 1，20 颗种子中 14 颗失败）
python3 scripts/overlord_check.py fuzz \
  --seeds 20 \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 2. 针对修复后的账本仅重放历史失败种子（预期退出码 0，14/14 全部通过）
python3 scripts/overlord_check.py fuzz \
  --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 3. 核验未解种子清零与真实 @given 属性测试覆盖（预期退出码 0）
python3 scripts/overlord_check.py ratchet \
  --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo \
  --tests-glob 'test_*.py' \
  --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}
```

完整的 `unittest`、`snapshot` 与 `subtract` 演示步骤见 [`examples/quickstart-demo/README.md`](./examples/quickstart-demo/README.md)（英文）。

### 方式二：安装到本机 CLI 或当前项目

可任选标准 `skills` CLI（需 Node.js / `npx`）或零 Node 依赖的跨平台 Python 安装器（支持 19+ 独立 CLI，含 DeepSeek Harness `dsh`）：

```sh
# A. 使用标准 skills CLI（可先只读列出，再正式安装）
npx skills add Loveacup/overlord-mode --list
npx skills add Loveacup/overlord-mode
```

```sh
# B. 零 Node 跨平台安装器（在已克隆的 overlord-mode 目录内执行）
python3 scripts/setup.py --list-agents
python3 scripts/setup.py --all-detected --install-bin --dry-run
python3 scripts/setup.py --all-detected --install-bin --yes
```

直接运行无参数的 `python3 scripts/setup.py` 会进入交互式终端向导。安装完成后，既可在任意目标仓库中只读运行 `overlord-check doctor --project .`，也可以展开下方[给 AI 助手的配置引导提示词](#deep-dives)，让你的编程智能体先体检、再 `--dry-run` 预览，经你确认后再写入项目配置。

---

<a id="how-it-works"></a>
## 工作机制

<p align="center">
  <img src="./assets/architecture.svg" alt="overlord-mode 控制流架构图：入口 Risk Triage 按风险直达 L1 Lean（直接实证启动与驱动至 PASS）、L2 Ratchet（0-Token 种子模糊测试含 FAIL 到 Fix 与 replay 回环、属性测试棘轮、冷启动红队、代码做减法至 PASS）或 L3 Overlord（并排 Arena 隔离工作树、异构评审与手动嫁接、TLA+ 或 Lean 形式化不变量证明，随后汇入 L2 门禁）" width="1100" />
</p>

*概念控制流图：任务在入口的风险分诊（Risk Triage）处按需直达 `L1`、`L2` 或 `L3` 轨道；日常小改动直接走 `L1` 通道，不会强行经过并行工作树或形式化证明。*

### 三级强度门禁（`L1` / `L2` / `L3`）

**各强度级别**都应保持调用接口稳定。各模块自行定义模型、其他依赖、环境和策略的默认值，只开放实际需要变化的参数，不另加配置层。

- **决策调用**（含轻量分类）默认使用成员动态调整的模型组。禁止固定成员或自动直连成员。独立部署仅在必要时使用显式适配器。保留响应来源、字段概率、安全阈值、超时处理和租户隔离。访问被拒绝或服务被手动停用时，立即停止并报告。
- **普通 LLM 调用**默认继承主 Agent 的模型，用户手选优先。仅在模块内覆盖默认值。只有主 Agent 可用且允许回退时，才能回退到主 Agent。无宿主时须显式指定模型。

| 级别 | 模式 | 适用场景 | 必须交付的实证 |
| :--- | :--- | :--- | :--- |
| **`L1`** | **默认精简（Lean）** | 常规功能、局部修复、低爆炸半径改动 | 单路径实现 + 真实进程启动、真实输入驱动与输出回读验证；零多余仪式，零拍脑袋包装层。 |
| **`L2`** | **对抗棘轮（Adversarial Ratchet）** | 状态机、解析器、并发、协议、关键缺陷修复 | 显式不变量提取 + 永久属性测试棘轮 + `0-Token` 确定性种子模糊测试 + 冷启动红队审计 + 变绿后代码做减法。 |
| **`L3`** | **全量霸主（Full Overlord）** | 高模糊度 `0->1` 架构、高风险核心系统 | 2–4 路并排 `Arena` 隔离工作树擂台（异构评审、手动嫁接亮点、淘汰分支清理）+ 形式化/有界状态证明（`TLA+` / `Lean`）+ 大规模种子横扫 + `hyperfine` 剖析 + `L2` 全门禁。 |

### 六大核心对抗回路

| 核心回路 | 防什么坑 | 可核查产物 |
| :--- | :--- | :--- |
| **1. 并行 `Arena` 擂台与手动嫁接**（基于中立四段式任务书在独立 Git 工作树并排探索） | 在高模糊度 `0->1` 设计里对着薄弱初稿一路沉没成本打补丁 | 2–4 个候选的显式评分表、手动嫁接亮点后的胜出分支、清理干净的淘汰工作树 |
| **2. `0-Token` 确定性模糊测试与重放**（通过 `OVERLORD_SEED` / `{seed}` 跑本地种子压测） | 偶发状态/时序漏洞溜过静态单测，或花大量大模型 Token 模拟假流量 | 版本化 JSON 重放清单（失败种子迁入 `resolved_seeds`）+ 退出码 `0` 的 `--replay` 回执 |
| **3. 零上下文冷启动红队审计（“Disgusting Rat”）**（新开干净上下文，优先换用异构模型） | 软锁死、状态复制漏洞、`limit ± 1` 边界悬崖，以及未改动调用方的静默连带破坏 | 带最小复现路径的攻击面审查记录与未改动调用方影响追踪 |
| **4. 隐式不变量提取与形式化证明**（显式锁定守恒律、单调性、幂等性与无死锁） | 藏在代码字里行间的隐含前提在后续迭代里悄然漂移 | 运行时/模糊测试断言（`L2`），或 `TLA+` / `Lean` / 有界穷举证明及最小反例（`L3`） |
| **5. 属性测试棘轮**（用 `hypothesis`、`fast-check`、`proptest`、`quickcheck`、`rapid` 锁死问题空间） | 只补一条静态样例掩盖同类缺陷，后续多人或并行改代码再度回退 | `overlord_check.py ratchet` 通过回执（确认未解种子归零且存在真实属性测试标记） |
| **6. 实证启动驱动 + 变绿后做减法**（跑通真进程、拍基线快照，再删除多余包装与死代码） | 交付“编译过了但跑不通”的代码，或在修 Bug 过程中越叠越厚的防御性冗余 | 真实进程回读输出 + `snapshot` 基线 JSON + `overlord_check.py subtract` 通过回执（行数不涨、测试全绿、耗时在阈值内） |

运行时采用严格渐进式披露：`SKILL.md` 每次任务**至多加载一个**宿主适配器与**至多一张**领域品味卡（浓缩领域设计检查项，并附带机制冲突警告，避免把互相打架的做法硬堆在一起），不占用无关上下文窗口。

---

<a id="deep-dives"></a>
## 深入配置与参考速查

AI 引导提示词、19+ 独立 CLI 兼容矩阵、完整 CLI 参数速查与仓库目录树收纳在下方折叠区，正文保持清爽易读。

<details>
<summary>给 AI 助手的配置引导提示词（直接粘贴到任意编程 CLI）</summary>

在你需要配置的业务项目目录中，将下方提示词直接粘贴给任意编程 CLI（`dsh`、Claude Code、Codex、Cursor、OpenCode、Gemini CLI、Hermes、Antigravity 等）。它会先自动查找本机已安装的 `overlord-mode` 位置，不会在你的业务仓里盲目运行不存在的相对路径 `scripts/`：

```text
请帮我为当前仓库配置 overlord-mode。

1. 先自动发现本机已安装的 overlord-mode 目录或 $PATH 中的 `overlord-check`（检查当前项目与全局技能目录，例如 `.dsh/skills/overlord-mode`、`.claude/skills/overlord-mode`、`.agents/skills/overlord-mode`、`~/.dsh/skills/overlord-mode`、`~/.claude/skills/overlord-mode`、`~/.codex/skills/overlord-mode`、`~/.agents/skills/overlord-mode` 或本地克隆目录）。不要假设当前项目下存在 `./scripts/overlord_check.py`。
2. 阅读 `<overlord-mode-dir>/setup/GUIDED-SETUP.md`，随后针对当前项目运行严格只读的环境体检（`overlord-check doctor --project . --json` 或 `python3 <overlord-mode-dir>/scripts/overlord_check.py doctor --project . --json`）。严禁自动安装系统包，严禁触碰 `~/.omp/**` 或 `.system/**`。
3. 用简洁中文汇总 L1/L2/L3 工具就绪度与已检测到的 CLI，然后在一轮对话里只问我 2–3 个简短偏好：选择哪一张领域品味卡、默认强度级别（L1 还是 L2），以及安装范围和是否生成 `.overlord.json` / CI / `AGENTS.md` 脚手架。
4. 在写入任何字节前，先运行 `--dry-run` 展示完整目标路径与变更计划（`setup.py ... --dry-run` 与 `overlord_check.py init ... --dry-run`），等我明确确认后再执行落盘。
5. 落盘完成后，使用临时目录（`mktemp -d`）存放清单，在 `<overlord-mode-dir>/examples/quickstart-demo/` 上跑通 10 秒冒烟闭环（保持技能安装目录洁净），并汇报实际执行的命令、退出码与结果。
```

完整 4 步引导手册：[`setup/GUIDED-SETUP.md`](./setup/GUIDED-SETUP.md)（英文）。

</details>

<details>
<summary>支持的 19+ 独立 CLI 兼容清单（含 DeepSeek Harness dsh）</summary>

`scripts/cli_registry.py` 是 `scripts/setup.py` 与 `scripts/overlord_check.py doctor` 共享的唯一真源。所有探测严格只读，闭锁路径守卫绝不访问、修改或删除 `~/.omp/**` 及 DSH `.system/**`（`$DSH_HOME/skills/.system/**` 或 `~/.dsh/skills/.system/**`）。

| 规范 ID | CLI / 运行时 | 全局技能目录（支持环境变量覆盖） | 项目级目录 |
| :--- | :--- | :--- | :--- |
| `dsh` | DeepSeek Harness | `$DSH_HOME/skills` 或 `~/.dsh/skills` *（绝不触碰 `.system`）* | `.dsh/skills` *（同步探测 `.agents/skills`）* |
| `claude-code` | Claude Code | `$CLAUDE_CONFIG_DIR/skills` 或 `~/.claude/skills` | `.claude/skills` |
| `codex` | Codex CLI | `$CODEX_HOME/skills` 或 `~/.codex/skills` | `.agents/skills` |
| `cursor` | Cursor | `~/.cursor/skills` | `.agents/skills` *（同步探测 `.cursor/skills`）* |
| `antigravity` | Antigravity (`agy`) | `~/.gemini/config/skills` | `.agents/skills` |
| `gemini-cli` | Gemini CLI | `~/.gemini/skills` | `.agents/skills` |
| `opencode` | OpenCode | `$XDG_CONFIG_HOME/opencode/skills` 或 `~/.config/opencode/skills` | `.agents/skills` |
| `pi` | Pi | `~/.pi/agent/skills` | `.agents/skills` |
| `omp` | Oh My Pi | `~/.agents/pools/omp`（否则 `~/.agents/skills`；*绝不触碰 `~/.omp`*） | `.agents/skills` |
| `kiro` | Kiro CLI | `~/.kiro/skills` | `.kiro/skills` |
| `hermes` | Hermes Agent | `$HERMES_HOME/skills` 或 `~/.hermes/skills` | `.hermes/skills` |
| `github-copilot` | GitHub Copilot | `~/.copilot/skills` | `.agents/skills` |
| `windsurf` | Windsurf | `~/.codeium/windsurf/skills` | `.windsurf/skills` |
| `cline` | Cline | `~/.agents/skills` | `.agents/skills` |
| `roo` | Roo Code | `~/.roo/skills` | `.roo/skills` |
| `goose` | Goose | `$XDG_CONFIG_HOME/goose/skills` 或 `~/.config/goose/skills` | `.agents/skills` |
| `kimi-code` | Kimi Code CLI | `~/.agents/skills` | `.agents/skills` |
| `qwen-code` | Qwen Code | `~/.qwen/skills` | `.qwen/skills` |
| `universal` | Universal (`.agents/skills`) | `~/.agents/skills` | `.agents/skills` |
| *自定义* | 任意其他运行时 | `--target-dir <dir>` -> `<dir>/overlord-mode` | `--target-dir <dir>` |

</details>

<details>
<summary>完整命令速查（scripts/overlord_check.py 与 scripts/setup.py）</summary>

两套脚本均基于纯 Python `3.10+` 标准库实现：全程 `shell=False`、POSIX 与 Windows 跨平台进程组有界超时回收、原子文件写入；退出码 `0` 表示通过，`1` 表示门禁未过，`2` 表示非法输入或受保护路径闭锁拒绝。

**1. `doctor` —— 只读环境与 19 个 CLI 就绪体检**

```sh
python3 scripts/overlord_check.py doctor --project .
python3 scripts/overlord_check.py doctor --project . --json
```

分级检查 `L1`（`python3 >= 3.10`、`git`）、`L2`（`uv`、`pytest`、`hypothesis`、`node`、`npm`、`cargo`、`tokei`、`hyperfine`）与 `L3`（`tlc`/`java`、`lean`、`call-cli`、`orca`），只读扫描 19 个规范 CLI 并输出按操作系统定制的安装提示（不自动运行包管理器）。

**2. `init` —— 安全幂等的项目脚手架**

```sh
# 先零写入预览全部计划动作
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui \
  --with-ci --inject-agent-doc AGENTS.md --dry-run

# 写入 .overlord.json、.gitignore（overlord-artifacts/）、可选 CI 工作流与带锚点 Agent 文档块
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui \
  --with-ci --inject-agent-doc AGENTS.md

# 仅移除带锚点的 overlord-mode 块，保留周围原有文档内容
python3 scripts/overlord_check.py init --root . --remove-agent-doc AGENTS.md
```

**3. `fuzz`、`ratchet`、`snapshot` 与 `subtract` —— 确定性门禁命令**

```sh
# 0-Token 确定性种子横扫（支持 --seeds N、--start-seed S --count N、--jobs、--timeout、--json）
python3 scripts/overlord_check.py fuzz --seeds 20 --jobs 4 --timeout 5.0 \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 仅重放既有清单中的历史失败种子
python3 scripts/overlord_check.py fuzz --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 核验未解种子归零 + 真实属性测试标记（@given、fc.assert(、proptest!、quickcheck!、rapid.Check(、Prop.forAll(）
python3 scripts/overlord_check.py ratchet --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo --tests-glob 'test_*.py' --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 拍摄修改前后的代码行数与中位耗时快照（省略 --no-tokei 时若本机装有 tokei 会自动调用）
python3 scripts/overlord_check.py snapshot --root examples/quickstart-demo \
  --out overlord-artifacts/demo-before.json --no-tokei --runs 3 \
  -- python3 -m unittest discover -s examples/quickstart-demo
python3 scripts/overlord_check.py snapshot --root examples/quickstart-demo \
  --out overlord-artifacts/demo-after.json --no-tokei --runs 3 \
  -- python3 -m unittest discover -s examples/quickstart-demo

# 验收变绿后代码做减法（可选 --min-reduction-pct；--max-regression-pct 默认 5.0）
python3 scripts/overlord_check.py subtract --before overlord-artifacts/demo-before.json \
  --after overlord-artifacts/demo-after.json --max-regression-pct 25.0 \
  -- python3 -m unittest discover -s examples/quickstart-demo
```

**4. `scripts/setup.py` —— 跨平台安装与卸载器**

```sh
# 只读列出全部 19 个规范独立 CLI 的检测与安装状态
python3 scripts/setup.py --list-agents

# 预览或全局安装到所有已检测 CLI，并安装 ~/.local/bin/overlord-check 入口脚本
python3 scripts/setup.py --all-detected --install-bin --dry-run
python3 scripts/setup.py --all-detected --install-bin --yes

# 安装到指定 CLI 的项目目录或任意自定义目录（先 --dry-run 预览）
python3 scripts/setup.py --agents dsh,claude-code,codex --scope project --project /path/to/repo --dry-run
python3 scripts/setup.py --target-dir /path/to/custom/skills --mode copy --dry-run

# 卸载受管安装（附带 --install-bin 时同步移除入口脚本）
python3 scripts/setup.py --all-detected --install-bin --uninstall --dry-run
```

**5. 自检测试套件**

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s examples/quickstart-demo -v
```

</details>

<details>
<summary>领域品味卡（5 张卡）、多宿主适配器与仓库目录树</summary>

*注：下列仓内技能正本、适配器与领域品味卡均为英文原版，便于跨模型稳定执行。*

**核心技能与引导手册**
- [`SKILL.md`](./SKILL.md)（英文）—— 三级强度契约（`L1` / `L2` / `L3`）、四段式任务书协议与按需路由表
- [`setup/GUIDED-SETUP.md`](./setup/GUIDED-SETUP.md)（英文）—— 4 步对话式引导配置手册

**多宿主执行适配器（每次任务至多加载一个）**
- [`adapters/standalone-cli.md`](./adapters/standalone-cli.md)（英文）—— 面向 19+ 独立 CLI（含 `dsh`）的原生 Git 工作树、子智能体与冷启动审计指南
- [`adapters/hermes-call-cli.md`](./adapters/hermes-call-cli.md)（英文）—— 基于 `call-cli` v2（`@botiverse/oar`）的跨运行时异构编排指南
- [`adapters/orca-bots.md`](./adapters/orca-bots.md)（英文）—— 面向多角色协作与配对主机 CPU 模糊测试卸载的编排指南

**领域品味原语卡（每次任务至多加载一张）**
- [`references/taste-primitives/software-and-ui.md`](./references/taste-primitives/software-and-ui.md)（英文，*13 项原语*）—— 分布式系统、API、CLI 与产品 UI
- [`references/taste-primitives/game-and-simulation.md`](./references/taste-primitives/game-and-simulation.md)（英文，*28 项原语*）—— 实时游戏、物理手感、空间架构与经济平衡（附流派冲突警告）
- [`references/taste-primitives/visual-and-infographics.md`](./references/taste-primitives/visual-and-infographics.md)（英文，*12 项原语*）—— 架构图、信息图与定量数据视觉设计
- [`references/taste-primitives/writing-and-social.md`](./references/taste-primitives/writing-and-social.md)（英文，*10 项原语*）—— 技术 RFC、深度长文、文档与高信号传播
- [`references/taste-primitives/cad-and-3d-printing.md`](./references/taste-primitives/cad-and-3d-printing.md)（英文，*12 项原语*）—— 参数化 CAD 与 FDM/SLA 3D 打印工艺

**仓库目录树**

```text
overlord-mode/
├── .github/
│   └── workflows/
│       └── ci.yml                                  # 跨平台 CI（Linux/macOS/Windows x Py 3.10/3.12）
├── .gitignore                                      # 忽略 __pycache__、overlord-artifacts/、.agents/
├── LICENSE                                         # MIT 开源许可证
├── README.md                                       # 英文首页文档
├── README.zh-CN.md                                 # 简体中文首页文档
├── SKILL.md                                        # 分级对抗核心技能与按需路由契约
├── adapters/
│   ├── hermes-call-cli.md                          # call-cli v2 跨运行时异构编排指南
│   ├── orca-bots.md                                # Orca 多角色协作与配对主机算力卸载指南
│   └── standalone-cli.md                           # 19+ 独立 CLI（含 dsh）与原生 Git 工作树指南
├── assets/
│   ├── architecture.svg                            # L1 / L2 / L3 控制流架构图
│   └── banner.svg                                  # 首屏横幅（1200x340，明暗背景双适配）
├── examples/
│   └── quickstart-demo/
│       ├── README.md                               # 10 秒冒烟演示指南
│       ├── ledger.py                               # 余额守恒账本（含 --buggy 漏洞模式）
│       ├── sim_driver.py                           # 0-Token 确定性模糊测试驱动器
│       └── test_ledger.py                          # unittest + @given 属性测试套件
├── references/
│   └── taste-primitives/
│       ├── cad-and-3d-printing.md                  # 12 项参数化 CAD 与 3D 打印原语
│       ├── game-and-simulation.md                  # 28 项游戏与实时仿真设计原语
│       ├── software-and-ui.md                      # 13 项分布式系统与产品 UI 原语
│       ├── visual-and-infographics.md              # 12 项图表与定量信息设计原语
│       └── writing-and-social.md                   # 10 项技术写作与论证结构原语
├── scripts/
│   ├── cli_registry.py                             # 共享 19-CLI 注册表与受保护路径守卫
│   ├── overlord_check.py                           # 确定性验证门禁 CLI（fuzz/snapshot/subtract/ratchet/doctor/init）
│   └── setup.py                                    # 跨平台自动化安装/卸载器
├── setup/
│   └── GUIDED-SETUP.md                             # 4 步对话式引导配置手册
└── tests/
    ├── __init__.py                                 # 测试包标记文件
    ├── test_overlord_check.py                      # 验证门禁、doctor、init 与演示端到端测试套件
    └── test_setup.py                               # 自动化安装器与 CLI 注册表安全/行为测试套件
```

</details>

---

<a id="acknowledgments"></a>
## 致谢

本项目在对抗式工程工作流与高压缩领域术语提示词方面受到 Lauren Tan（`@poteto`）开源分享的启发。`overlord-mode` 中的所有文案、视觉图形、宿主适配器、领域品味原语卡片及确定性验证工具代码均为从零独立原创编写。

<a id="license"></a>
## 许可证

本项目基于 [MIT License](./LICENSE)（英文）开源发布。Copyright (c) 2026 Alex Cai。
