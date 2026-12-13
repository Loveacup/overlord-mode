# overlord-mode

[![CI](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml/badge.svg)](https://github.com/Loveacup/overlord-mode/actions/workflows/ci.yml)

[English](./README.md) | [简体中文](./README.zh-CN.md)

**面向 AI 编程智能体的分级对抗式工程与高压缩领域品味技能库（跨宿主开源版）**

`overlord-mode` 是一个采用 MIT 许可证开源的跨宿主智能体技能（Agent Skill）。它将传统的“单次生成 + 肉眼觉得可行”升级为按风险分级的实证对抗工程体系：分级强度门禁（`L1` / `L2` / `L3`）、隔离式 Git 工作树并行 `Arena` 擂台赛与手动嫁接、`0-Token` 无头确定性种子模糊测试、永久属性测试棘轮（Property-Test Ratchet）、测试变绿后的代码做减法（Post-Green Subtraction），以及按需加载的高压缩领域品味原语卡片。

---

## 零阻力快速上手（三条路径）

全程零第三方 Python 依赖（纯 Python 3.10+ 标准库），任选其一即可立即启用：

| 路径 | 启动方式 | 适用场景 |
| :--- | :--- | :--- |
| **1. 一键技能安装** | `npx skills@1 add Loveacup/overlord-mode` | 快速接入标准 Agent 技能目录 |
| **2. 对话式 AI 引导配置** | 将下方 3 行提示词粘贴进任意独立 CLI（`dsh`、Claude Code、Codex、Cursor、OpenCode、Gemini CLI 等） | 只读体检（`doctor`）、领域品味卡片选择，以及 `--dry-run` 预览确认后再写入 |
| **3. 克隆 + 跨平台安装器** | `git clone https://github.com/Loveacup/overlord-mode.git && cd overlord-mode && python3 scripts/setup.py` | 交互式或脚本化安装至 19+ 独立 CLI（全面支持 macOS、Linux、Windows） |

### 路径 2 —— 3 行对话式引导配置提示词
```text
请阅读 overlord-mode 中的 setup/GUIDED-SETUP.md，带我完成当前仓库的配置。
先只读运行 `python3 scripts/overlord_check.py doctor --project . --json` 检查环境，
并在写入任何文件前用 `setup.py` / `overlord_check.py init --dry-run` 展示完整变更预览。
```

### 路径 3 —— 安装器常用命令（`scripts/setup.py`）
```sh
# 只读列出全部 19 个规范独立 CLI 及其检测/安装状态
python3 scripts/setup.py --list-agents

# 安装到所有已检测到的 CLI 并安装 ~/.local/bin/overlord-check 入口脚本（先预览）
python3 scripts/setup.py --all-detected --install-bin --dry-run
python3 scripts/setup.py --all-detected --install-bin --yes

# 按需指定特定 CLI 或任意自定义技能目录
python3 scripts/setup.py --agents dsh,claude-code,codex --scope project --project /path/to/repo --yes
python3 scripts/setup.py --target-dir /path/to/custom/skills --mode copy --yes
```

---

## 支持的独立 CLI 清单（19+，含 `dsh`）

`scripts/cli_registry.py` 是 `scripts/setup.py` 与 `scripts/overlord_check.py doctor` 共享的唯一真源。所有探测严格只读，并闭锁保护 `~/.omp/**` 与 DSH `.system/**` 目录。

| 规范 ID | CLI / 运行时 | 全局技能目录（支持环境变量覆盖） | 项目级目录 |
| :--- | :--- | :--- | :--- |
| `dsh` | DeepSeek Harness | `$DSH_HOME/skills` 或 `~/.dsh/skills` *（绝不触碰 `.system`）* | `.dsh/skills` |
| `claude-code` | Claude Code | `$CLAUDE_CONFIG_DIR/skills` 或 `~/.claude/skills` | `.claude/skills` |
| `codex` | Codex CLI | `$CODEX_HOME/skills` 或 `~/.codex/skills` | `.agents/skills` |
| `cursor` | Cursor | `~/.cursor/skills` | `.agents/skills` |
| `antigravity` | Antigravity (`agy`) | `~/.gemini` -> `config/skills` | `.agents/skills` |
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
| `universal` | 标准 `.agents/skills` | `~/.agents/skills` | `.agents/skills` |
| *自定义* | 任意其他运行时 | `--target-dir <dir>` -> `<dir>/overlord-mode` | `--target-dir <dir>` |

---

## 三级对抗强度（`L1` / `L2` / `L3`）与六大核心闭环

| 级别 | 模式名称 | 适用场景 | 强制验证门禁 |
| :--- | :--- | :--- | :--- |
| **`L1`** | **默认精简（Lean）** | 常规功能、局部修复、低爆炸半径改动 | 单路径实现 + 真实进程启动、真实输入驱动与输出回读验证；零形式主义开销，零过度抽象与无用包装层。 |
| **`L2`** | **对抗棘轮（Adversarial Ratchet）** | 状态机、解析器、并发协议、关键缺陷修复 | 显式提取核心不变量 + 非平凡缺陷转化为永久属性测试棘轮 + `0-Token` 确定性种子模糊测试 + 零上下文异构红队刁钻走查 + 变绿后代码做减法。 |
| **`L3`** | **全量霸主（Full Overlord）** | 高模糊度 `0->1` 架构、核心分布式系统、高风险交付 | 多隔离工作树并行 `Arena` 擂台赛（显式评分标准、异构交叉评审、手动机制嫁接、淘汰分支清理）+ 形式化/有界穷举验证（`TLA+` / `Lean` / 反例生成）+ 大规模确定性种子横扫 + `hyperfine` 基准剖析 + 激进代码做减法。 |

1. **并行 `Arena` 擂台与手动嫁接**：基于不含作者预设方案的四段式任务书（4-Part Brief），在独立 Git 工作树中并行运行 `2–4` 个候选方案，依据评分细则选出胜出骨架，手动嫁接其他候选的亮点处理并清理淘汰工作树。
2. **`0-Token` 无头确定性模糊测试与重放种子**：通过 `scripts/overlord_check.py fuzz` 注入 `OVERLORD_SEED` 与 `{seed}` 驱动乱序/故障注入测试，将崩溃与进程组超时固化为 JSON 重放清单，并通过 `--replay` 持续回归直至全部变绿。
3. **退化策略与恶意破坏者红队审计（“Disgusting Rat” Audit）**：在全新的零历史上下文（优先选用异构模型家族）中扮演最刁钻的恶意用户，专门猎杀软锁死、状态/物品复制、退化最优解、`limit ± 1` 边界悬崖，以及未改动调用方的连带破坏。
4. **隐式不变量提取与形式化证明**：挖掘代码隐含的守恒律、单调性、幂等性与无死锁约束；在 `L2` 固化为运行时与模糊测试断言，在 `L3` 通过 `TLA+`、`Lean` 或有界模型检验给出证明或最小反例。
5. **属性测试棘轮（Property-Test Ratchet）**：拒绝仅用单一静态样例掩盖缺陷，使用 `hypothesis`、`fast-check`、`proptest`、`quickcheck` 等生成式属性测试锁死问题空间，并由 `overlord_check.py ratchet` 强制校验。
6. **实证启动驱动 + 变绿后做减法**：拒绝把“编译通过”等同于“软件可用”；实证跑通真实进程后，用 `snapshot` 记录代码行数与基准中位耗时，大胆删除死代码与单调用方薄包装，并用 `subtract` 严控行数不膨胀、测试全过、性能不退化。

---

## 10 秒冒烟演示（`examples/quickstart-demo/`）

零第三方依赖，直接体验完整的确定性门禁闭环（`fuzz` -> `--replay` -> `ratchet` -> `snapshot` / `subtract`）：

```sh
# 1. 捕获自带 --buggy 模式的自转账余额凭空复制漏洞（预期退出码 1）
python3 scripts/overlord_check.py fuzz --seeds 20 --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --buggy --seed {seed}

# 2. 针对修复后的账本仅重放历史失败种子（预期退出码 0，种子自动迁入 resolved_seeds）
python3 scripts/overlord_check.py fuzz --replay overlord-artifacts/demo-fuzz.json \
  --manifest overlord-artifacts/demo-fuzz.json \
  -- python3 examples/quickstart-demo/sim_driver.py --seed {seed}

# 3. 校验棘轮清零状态与真实 @given 属性测试标记（预期退出码 0）
python3 scripts/overlord_check.py ratchet --manifest overlord-artifacts/demo-fuzz.json \
  --root examples/quickstart-demo --tests-glob 'test_*.py' --min-property-tests 1 \
  --verify-cmd python3 examples/quickstart-demo/sim_driver.py --seed {seed}
```

完整步骤（含 `snapshot` 与 `subtract`）详见 [`examples/quickstart-demo/README.md`](./examples/quickstart-demo/README.md)。

---

## 确定性门禁 CLI（`scripts/overlord_check.py`）

纯 Python 3.10+ 标准库实现：全程 `shell=False`、POSIX 与 Windows 跨平台进程组有界超时回收、原子文件写入、任何非法输入闭锁失败（退出码 `2`）。

### 1. `doctor` —— 只读环境与 19 个 CLI 就绪体检
```sh
python3 scripts/overlord_check.py doctor --project .
python3 scripts/overlord_check.py doctor --project . --json
```
分级检查 `L1`（`python3 >= 3.10`、`git`）、`L2`（`uv`、`pytest`、`hypothesis`、`node`、`npm`、`cargo`、`tokei`、`hyperfine`）、`L3`（`tlc`/`java`、`lean`、`call-cli`、`orca`），只读扫描全部 19 个独立 CLI，并输出按操作系统定制的可复制安装提示（绝不自动执行包管理器）。

### 2. `init` —— 安全幂等的项目脚手架初始化
```sh
# 先零写入预览
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui --with-ci --inject-agent-doc AGENTS.md --dry-run

# 写入 .overlord.json、.gitignore（overlord-artifacts/）、可选 CI 工作流与带锚点 Agent 文档块
python3 scripts/overlord_check.py init --root . --tier L2 --domain software-and-ui --with-ci --inject-agent-doc AGENTS.md

# 无损移除带锚点的 overlord-mode 文档块，保留周围原有内容
python3 scripts/overlord_check.py init --root . --remove-agent-doc AGENTS.md
```

### 3. `fuzz`、`ratchet`、`snapshot` 与 `subtract`
```sh
./scripts/overlord_check.py fuzz --seeds 100 --jobs 8 --timeout 5.0 --manifest overlord-artifacts/fuzz.json -- python3 tests/sim_driver.py --seed {seed}
./scripts/overlord_check.py fuzz --replay overlord-artifacts/fuzz.json --manifest overlord-artifacts/fuzz.json -- python3 tests/sim_driver.py --seed {seed}
./scripts/overlord_check.py ratchet --manifest overlord-artifacts/fuzz.json --root . --tests-glob 'tests/**/test_*.py' --min-property-tests 2 -- python3 -m unittest discover -s tests
./scripts/overlord_check.py snapshot --root . --out overlord-artifacts/before.json --runs 5 -- python3 -m unittest discover -s tests
./scripts/overlord_check.py subtract --before overlord-artifacts/before.json --after overlord-artifacts/after.json --max-regression-pct 5.0 -- python3 -m unittest discover -s tests
```

### 按需渐进式披露入口
- **对话式引导手册**：[`setup/GUIDED-SETUP.md`](./setup/GUIDED-SETUP.md)
- **宿主适配器（每次任务仅加载一个）**：[`adapters/standalone-cli.md`](./adapters/standalone-cli.md) | [`adapters/hermes-call-cli.md`](./adapters/hermes-call-cli.md) | [`adapters/orca-bots.md`](./adapters/orca-bots.md)
- **五大领域品味卡片（每次任务仅加载一张）**：[`software-and-ui.md`](./references/taste-primitives/software-and-ui.md) | [`game-and-simulation.md`](./references/taste-primitives/game-and-simulation.md) *（完整 28 项原语）* | [`visual-and-infographics.md`](./references/taste-primitives/visual-and-infographics.md) | [`writing-and-social.md`](./references/taste-primitives/writing-and-social.md) | [`cad-and-3d-printing.md`](./references/taste-primitives/cad-and-3d-printing.md)

### 运行自检单元测试套件
```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s examples/quickstart-demo -v
```

---

## 仓库目录结构

```text
overlord-mode/
├── .github/
│   └── workflows/
│       └── ci.yml                                  # 跨平台 CI（Linux/macOS/Windows x Py 3.10/3.12）
├── LICENSE                                         # MIT 开源许可证
├── README.md                                       # 英文说明文档
├── README.zh-CN.md                                 # 简体中文说明文档
├── SKILL.md                                        # 分级对抗核心技能与按需路由表
├── adapters/
│   ├── standalone-cli.md                           # 19+ 独立 CLI（含 dsh）与原生 Git 工作树指南
│   ├── hermes-call-cli.md                          # call-cli v2 跨运行时异构编排指南
│   └── orca-bots.md                                # Orca 多角色协作与配对主机算力卸载指南
├── examples/
│   └── quickstart-demo/
│       ├── README.md                               # 10 秒冒烟演示指南
│       ├── ledger.py                               # 余额守恒账本（含 --buggy 漏洞模式）
│       ├── sim_driver.py                           # 0-Token 确定性模糊测试驱动器
│       └── test_ledger.py                          # unittest + @given 属性测试套件
├── references/
│   └── taste-primitives/
│       ├── software-and-ui.md                      # 软件系统与产品 UI 品味卡片
│       ├── game-and-simulation.md                  # 28 项游戏与仿真设计品味卡片
│       ├── visual-and-infographics.md              # 视觉图表与定量信息设计卡片
│       ├── writing-and-social.md                   # 技术写作与高信号传播卡片
│       └── cad-and-3d-printing.md                  # 参数化 CAD 与 3D 打印工艺卡片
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

---

## 致谢（Acknowledgments）

本项目在开放式对抗工程理念与高压缩领域术语工作流方面受到 Lauren Tan（`@potetotes`）开源分享的启发。`overlord-mode` 中的所有文档、宿主适配器、领域品味原语卡片及确定性验证工具代码均为从零独立原创编写。

---

## 许可证（License）

本项目基于 [MIT License](./LICENSE) 开源发布。Copyright (c) 2026 Alex Cai。
