# overlord-mode

[English](./README.md) | [简体中文](./README.zh-CN.md)

**面向 AI 编程智能体的分级对抗式工程与高压缩领域品味技能库（跨宿主开源版）**

`overlord-mode` 是一个采用 MIT 许可证开源的跨宿主智能体技能（Agent Skill）。它将传统的“单次生成 + 肉眼觉得可行”升级为按风险分级的实证对抗工程体系：分级强度门禁（`L1` / `L2` / `L3`）、隔离式 Git 工作树并行 `Arena` 擂台赛与手动嫁接、`0-Token` 无头确定性种子模糊测试、永久属性测试棘轮（Property-Test Ratchet）、测试变绿后的代码做减法（Post-Green Subtraction），以及按需加载的高压缩领域品味原语卡片。

---

## 设计初衷

复杂工程任务中，AI 智能体最常见的三类质量退化分别是：
1. **沉没成本式修补**：在架构走偏的第一版草稿上反复打补丁，而不是通过隔离工作树并行探索不同方案并手动嫁接优胜机制。
2. **消耗大量 Token 伪造压测**：用并发大模型对话充当压力流量，而非使用 `0-Token` 确定性种子脚本驱动真实进程并固化重放清单（Replay Manifest）。
3. **变绿后代码膨胀与机制冲突**：盲目堆叠彼此冲突的设计原语，或在功能跑通后留下大量单调用方包装层、死分支与冗余兼容胶水。

`overlord-mode` 将上述对抗闭环浓缩为紧凑的渐进式技能入口（`SKILL.md`），并配套零第三方依赖的 Python 3.10+ 标准库验证工具 `scripts/overlord_check.py`。

---

## 三级对抗强度（`L1` / `L2` / `L3`）

| 级别 | 模式名称 | 适用场景 | 强制验证门禁 |
| :--- | :--- | :--- | :--- |
| **`L1`** | **默认精简（Lean）** | 常规功能、局部修复、低爆炸半径改动 | 单路径实现 + 真实进程启动、真实输入驱动与输出回读验证；零形式主义开销，零过度抽象与无用包装层。 |
| **`L2`** | **对抗棘轮（Adversarial Ratchet）** | 状态机、解析器、并发协议、关键缺陷修复 | 显式提取核心不变量 + 非平凡缺陷转化为永久属性测试棘轮 + `0-Token` 确定性种子模糊测试 + 零上下文异构红队刁钻走查 + 变绿后代码做减法。 |
| **`L3`** | **全量霸主（Full Overlord）** | 高模糊度 `0->1` 架构、核心分布式系统、高风险交付 | 多隔离工作树并行 `Arena` 擂台赛（显式评分标准、异构交叉评审、手动机制嫁接、淘汰分支清理）+ 形式化/有界穷举验证（`TLA+` / `Lean` / 反例生成）+ 大规模确定性种子横扫 + `hyperfine` 基准剖析 + 激进代码做减法。 |

---

## 六大跨宿主核心对抗闭环

1. **并行 `Arena` 擂台与手动嫁接**：基于不含作者预设方案的四段式任务书（4-Part Brief），在独立 Git 工作树中并行运行 `2–4` 个候选方案，依据评分细则选出胜出骨架，手动嫁接其他候选的亮点处理并清理淘汰工作树。
2. **`0-Token` 无头确定性模糊测试与重放种子**：通过 `scripts/overlord_check.py fuzz` 注入 `OVERLORD_SEED` 与 `{seed}` 驱动乱序/故障注入测试，将崩溃与进程组超时固化为 JSON 重放清单，并通过 `--replay` 持续回归直至全部变绿。
3. **退化策略与恶意破坏者红队审计（“Disgusting Rat” Audit）**：在全新的零历史上下文（优先选用异构模型家族）中扮演最刁钻的恶意用户，专门猎杀软锁死、状态/物品复制、退化最优解、`limit ± 1` 边界悬崖，以及未改动调用方的连带破坏。
4. **隐式不变量提取与形式化证明**：挖掘代码隐含的守恒律、单调性、幂等性与无死锁约束；在 `L2` 固化为运行时与模糊测试断言，在 `L3` 通过 `TLA+`、`Lean` 或有界模型检验给出证明或最小反例。
5. **属性测试棘轮（Property-Test Ratchet）**：拒绝仅用单一静态样例掩盖缺陷，使用 `hypothesis`、`fast-check`、`proptest`、`quickcheck` 等生成式属性测试锁死问题空间，并由 `overlord_check.py ratchet` 强制校验。
6. **实证启动驱动 + 变绿后做减法**：拒绝把“编译通过”等同于“软件可用”；实证跑通真实进程后，用 `snapshot` 记录代码行数与基准中位耗时，大胆删除死代码与单调用方薄包装，并用 `subtract` 严控行数不膨胀、测试全过、性能不退化。

---

## 安装与跨宿主快速接入

将 `Loveacup/overlord-mode` 克隆至对应智能体运行时的技能目录即可使用：

```sh
git clone https://github.com/Loveacup/overlord-mode.git overlord-mode
```

`SKILL.md` 遵循严格的**按需渐进式披露**——每次任务仅加载**一个**宿主适配器与**一张**领域品味卡片：

- **独立命令行智能体（`agy`、`pi`、`kiro`、`omp`、`codex`、`claude`、`cursor`、`hermes`）**：[`adapters/standalone-cli.md`](./adapters/standalone-cli.md)
- **Hermes 与跨 CLI 异构编排（`call-cli` v2 / `@botiverse/oar`）**：[`adapters/hermes-call-cli.md`](./adapters/hermes-call-cli.md)
- **Orca 多角色与工作树运行时（`orca orchestration`）**：[`adapters/orca-bots.md`](./adapters/orca-bots.md)（采用通用角色拓扑：`Coordinator`、`Engineering Lead`、`Read-only Heterogeneous Reviewer`）

### 五大领域高压缩品味原语卡片
每条原语均包含**一句话精确工程定义**、**激活时机**、**体裁/权衡冲突警告**，并在卡尾附带**组合与冲突矩阵**：
- [`references/taste-primitives/software-and-ui.md`](./references/taste-primitives/software-and-ui.md) —— 分布式软件系统与交互界面（13 项原语）
- [`references/taste-primitives/game-and-simulation.md`](./references/taste-primitives/game-and-simulation.md) —— 实时游戏手感、空间引导与经济仿真（完整覆盖 28 项核心原语）
- [`references/taste-primitives/visual-and-infographics.md`](./references/taste-primitives/visual-and-infographics.md) —— 架构图表、数据看板与信息设计（12 项原语）
- [`references/taste-primitives/writing-and-social.md`](./references/taste-primitives/writing-and-social.md) —— 技术写作、RFC 论证与社交传播（10 项原语）
- [`references/taste-primitives/cad-and-3d-printing.md`](./references/taste-primitives/cad-and-3d-printing.md) —— 参数化 CAD 与 FDM/SLA 3D 打印结构（12 项原语）

---

## 确定性门禁 CLI（`scripts/overlord_check.py`）

纯 Python 3.10+ 标准库实现：全程强制 `shell=False`、独立会话进程组有界超时回收（杜绝后台孙进程挂起管道）、同目录临时文件原子写入 JSON，且对任何参数或 Schema 异常一律闭锁失败（退出码 `2`）。

### 1. `fuzz` —— 确定性种子横扫与失败重放
```sh
# 8 线程并发运行 100 个确定性种子，单种子 5 秒进程组超时保护
./scripts/overlord_check.py fuzz \
  --seeds 100 \
  --jobs 8 \
  --timeout 5.0 \
  --manifest overlord-artifacts/fuzz.json \
  -- python3 tests/sim_driver.py --seed {seed}

# 仅重放历史失败种子，修复通过的种子自动迁入 resolved_seeds
./scripts/overlord_check.py fuzz \
  --replay overlord-artifacts/fuzz.json \
  --manifest overlord-artifacts/fuzz.json \
  -- python3 tests/sim_driver.py --seed {seed}
```

### 2. `ratchet` —— 重放清零与真实属性测试标记校验
```sh
./scripts/overlord_check.py ratchet \
  --manifest overlord-artifacts/fuzz.json \
  --root . \
  --tests-glob 'tests/**/test_*.py' \
  --min-property-tests 2 \
  -- python3 -m unittest discover -s tests
```

### 3. `snapshot` 与 `subtract` —— 变绿后代码做减法门禁
```sh
# 记录精简前代码行数（优先调用 tokei，无 tokei 自动回退纯 Python 统计）及基准中位耗时
./scripts/overlord_check.py snapshot \
  --root . \
  --out overlord-artifacts/before.json \
  --runs 5 \
  -- python3 -m unittest discover -s tests

# 删除死代码与冗余包装后采集新快照
./scripts/overlord_check.py snapshot \
  --root . \
  --out overlord-artifacts/after.json \
  --runs 5 \
  -- python3 -m unittest discover -s tests

# 基于精确 Decimal 算术校验：零代码膨胀、测试全绿、基准中位耗时退化不超过 5.0%
./scripts/overlord_check.py subtract \
  --before overlord-artifacts/before.json \
  --after overlord-artifacts/after.json \
  --max-regression-pct 5.0 \
  --min-reduction-pct 0.0 \
  -- python3 -m unittest discover -s tests
```

### 运行自检单元测试套件
```sh
python3 -m unittest discover -s tests -v
```

---

## 仓库目录结构

```text
overlord-mode/
├── LICENSE                                         # MIT 开源许可证
├── README.md                                       # 英文说明文档
├── README.zh-CN.md                                 # 简体中文说明文档
├── SKILL.md                                        # 分级对抗核心技能与按需路由表
├── adapters/
│   ├── standalone-cli.md                           # 独立 CLI 与原生 Git 工作树指南
│   ├── hermes-call-cli.md                          # call-cli v2 跨运行时异构编排指南
│   └── orca-bots.md                                # Orca 多角色协作与配对主机算力卸载指南
├── references/
│   └── taste-primitives/
│       ├── software-and-ui.md                      # 软件系统与产品 UI 品味卡片
│       ├── game-and-simulation.md                  # 28 项游戏与仿真设计品味卡片
│       ├── visual-and-infographics.md              # 视觉图表与定量信息设计卡片
│       ├── writing-and-social.md                   # 技术写作与高信号传播卡片
│       └── cad-and-3d-printing.md                  # 参数化 CAD 与 3D 打印工艺卡片
├── scripts/
│   └── overlord_check.py                           # Python 3.10+ 纯标准库验证门禁工具
└── tests/
    ├── __init__.py                                 # 测试包标记文件
    └── test_overlord_check.py                      # 完整 unittest 单元测试套件
```

---

## 致谢（Acknowledgments）

本项目在开放式对抗工程理念与高压缩领域术语工作流方面受到 Lauren Tan（`@potetotes`）开源分享的启发。`overlord-mode` 中的所有文档、宿主适配器、领域品味原语卡片及确定性验证工具代码均为从零独立原创编写。

---

## 许可证（License）

本项目基于 [MIT License](./LICENSE) 开源发布。Copyright (c) 2026 Alex Cai。
