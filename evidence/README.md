# FaceSynth 项目真实性证据清单（E1–E6）

> 对应任务书：《实训报告》要求提供总体设计、详细设计、开发里程碑、项目进度、AI 工具使用等截图，证明项目从零到完成。
> 使用方式：按本清单逐项截图、命名、归档，再把索引表粘进报告第 7.5 节。
> 最后更新：2026-12-26

---

## 0. 红线与原则

1. **不伪造**：不修改系统时间，不 P 图，不虚构提交、Issue、PR、CI、运行结果。
2. **不复用**：给到的示例图（Hero 里程碑树，M1–M178）是另一个项目的界面，只能参考"里程碑树/进度截图"的样式，不能当作本项目的证据。
3. **能对上**：截图里的提交短哈希、时间、运行 ID 要能和仓库、Actions、`artifacts/runs/` 对上；对不上就重截。
4. **完整**：保留仓库名、分支、提交/运行标识、时间；不要只截一个数字或一小块表格。
5. **脱敏**：Token、邮箱、学号、本机用户名、桌面隐私信息要打码；打码不遮证据信息。
6. **缺失如实写**：某项没做或没截到，就写"未完成/未验证"，不要补一张假图。教师现场可以要求打开仓库复核。

**仓库信息（提交前把占位替换成真实值）**

| 项 | 填写 |
|---|---|
| 仓库地址 | `https://github.com/PomeloSmile/facesynth`（公开仓库，已推送） |
| 可见性 | 公开 / 私有（私有则给指导教师只读权限，或附 `git bundle`） |
| 默认分支 | `main` |
| 首个提交 | `<commit hash>`（M1） |
| 设计评审提交 | `<commit hash>`（M2） |
| 关键改动提交/PR | `#<PR 号> / <commit hash>`（M3） |
| 发布标签 | `v1.0.0` — `<commit hash>`（M4） |
| 仓库包含 | README、docs（4 份文档）、evidence、源码、tests、scripts、`models.lock.json`、`requirements.lock`、CHANGELOG、`artifacts/runs/demo` 摘要 |
| 仓库不包含 | 原始数据集、模型权重、真实人脸、上传文件、`.env`、本机绝对路径 |

---

## 1. 截图总清单（S01–S16）

拍摄顺序按时间走，每完成一个里程碑就截，不要最后一天补拍（补拍的时间戳会对不上）。文件名建议 `证据号-里程碑-内容-日期.png`，例如 `E3-M3-board-20261018.png`。

### E1 项目立项、代码仓库、初始提交

| 编号 | 截什么 | 必须出现 | 证明的进度 | 结论句式（示例） |
|---|---|---|---|---|
| S01 | GitHub 仓库首页（About、README 顶部、目录、最新提交） | 仓库名、About 里的题目与课程、默认分支、提交时间、许可证/无许可说明 | 仓库已建立，README 写明题目、数据来源与范围 | "截至【日期】，仓库已建立并有首个提交，题目与范围明确，满足 M1 立项条件。" |
| S02 | 初始提交详情页（或第一个 PR）与立项 Issue（需求初稿 + 验收要点） | 提交哈希、时间、改动文件（README、docs、.gitignore 等）、Issue 编号与状态 | 需求与预期结果在编码前形成 | "初始提交包含 README、目录与需求初稿，Issue #1 记录了用户、输入、输出和验收条件。" |

### E2 总体设计、详细设计及设计文档

| 编号 | 截什么 | 必须出现 | 证明的进度 | 结论句式 |
|---|---|---|---|---|
| S03 | GitHub 上渲染的 `docs/overall-design.md`（架构图、需求表、里程碑、决策表任选两屏） | 文件路径、提交时间、标题与版本、图示或表格 | M2 总体设计在编码前完成 | "总体设计于【日期】入库，确定了合成数据、单体架构、阈值与复检策略及 M1–M4 计划。" |
| S04 | `docs/detailed-design.md`（流程图、8 段流水线表、阈值/灰区规则、数据库 ER 或表结构） | 同上；能看到具体规则而非空目录 | M2 详细设计可指导实现 | "详细设计给出了 8 段流水线、质量门限、身份隔离划分与标定算法，并用 20 条测试用例约束实现。" |
| S05 | 设计评审 PR/提交（文档改动 + 评审意见 + 关联 Issue） | PR 编号、Files changed、评论/自查清单、合并时间 | 设计经过评审修改，不是一次生成直接使用 | "设计经 PR #【】评审，修改了【】后合并，评审记录可追溯。" |

### E3 项目看板、开发里程碑、实际进度

| 编号 | 截什么 | 必须出现 | 证明的进度 | 结论句式 |
|---|---|---|---|---|
| S06 | GitHub Milestones（M1–M4）或 Projects 看板（完成/进行中/未开始，关联 Issue 数） | 四个里程碑名称、开启/关闭状态、完成百分比、日期；也可截项目内的里程碑树（如实现后有） | 到截图日的实际进度 | "截至【日期】，M1、M2 已关闭，M3 完成【】%，M4 未开始；与计划偏差【】。" |
| S07 | 进度更新记录（Issue 评论或 `docs/progress.md` 提交）：计划 vs 实际、阻碍、下一步 | 日期、阶段、偏差、阻碍、下一步；与提交/看板能对上 | 每阶段真实更新，不是最后补写 | "【日期】更新：计划完成【】，实际完成【】，阻碍是【】，下一步【】，已调整【】。" |

> 里程碑树/看板截图如果拿不到 GitHub Projects 的权限，用 Milestones 页面 + Issue 列表也可以；关键是状态与日期真实。不要为了截图好看把未完成的勾成完成。

### E4 AI 使用截图、提示词、AI 回复、人工决策

| 编号 | 截什么 | 必须出现 | 证明的进度 | 结论句式 |
|---|---|---|---|---|
| S08 | 设计环节 AI 对话：提示词 + AI 回复 + 人工追问/修正（汇总与阈值标定相关） | 工具界面、模型名称（可脱敏账号）、时间、提示词要点、AI 回复要点、人的追问或否定 | AI 参与设计，但由人做出取舍 | "AI 提出【】方案，我指出【】风险并在追问后改为【】，最终写入总体设计 §【】，截图 S08。" |
| S09 | 实现或测试环节 AI 对话：让 AI 生成测试/改代码/查错，及人的核验 | 提示词、AI 输出、人运行的测试结果或 diff | AI 参与实现/测试，且经过验证 | "AI 生成的【】存在【】问题，我补充【】用例后测试通过，提交【】。" |
| S10 | 两次 AI 决策记录表（可截文档页，或整理为表格） | 编号 AI-01/AI-02、时间、工具/智能体/模型、任务、AI 建议、人工判断、核验方法、结果、对应提交 | 两次决策有完整链条 | "两次决策记录显示 AI 建议均经过人工判断与测试核验，不是直接粘贴。" |

### E5 代码修改前后差异、提交记录、审查记录

| 编号 | 截什么 | 必须出现 | 证明的进度 | 结论句式 |
|---|---|---|---|---|
| S11 | 关键改动 PR 页面（Conversation + Files changed 摘要 + Checks） | PR 号、标题、关联 Issue、文件数与增删行、Review 评论、CI 绿勾、合并提交 | M3 关键改动 KC-1 完成并被审查 | "PR #【】实现 KC-1，改动【】个文件（+【】/−【】），新增【】条测试，CI 全部通过，合并于【】。" |
| S12 | KC-1 关键 diff（`calibration.py` / `splits.py` 与对应测试）及本地/CI 测试输出 | 文件路径、函数名/关键断言、测试通过数与耗时、提交哈希 | 改动内容与测试能对应 | "diff 显示新增身份重叠断言与标定阶段隔离；对应测试【】条通过，证明阈值不随测试集变化。" |

### E6 系统运行、测试结果、最终发布版本

| 编号 | 截什么 | 必须出现 | 证明的进度 | 结论句式 |
|---|---|---|---|---|
| S13 | 比对页：一次正确匹配（D1）或 D2；另截一张误接受（D3）与一张灰区/误拒绝（D4/D5） | 原图、分数、τ/δ、判定徽章、质量标志、模型、耗时；样本 ID 可见 | 系统能演示匹配与误判 | "同一对不同人得分【】≥τ【】，被判误接受，质量标志【】，样本可在 run【】中复核。" |
| S14 | 评测中心：总体指标、ROC、分数分布、切片表（一屏或两屏） | run_id、数据集版本、模型、目标 FAR、指标卡与图 | 评测完成且结果可读 | "在【】测试协议上 TAR@FAR=1% 为【】，EER 为【】，误判集中在【】因子。" |
| S15 | 测试运行：pytest 摘要 + 覆盖率报告；GitHub Actions 最近一次运行页 | 测试通过/失败数、覆盖率、工作流名称、提交哈希、运行时间 | 自动化测试与 CI 真实执行 | "共【】条测试通过，核心域覆盖率【】%，CI 工作流【】在提交【】上通过。" |
| S16 | Release `v1.0.0` 页面 + 全新目录克隆后按 README 复跑的终端输出（含哈希与指标摘要） | 标签、发布日期、Release notes；终端里的 `git clone`、`git rev-parse HEAD`、命令、指标与 run_id | M4 交付版本可从零复现 | "从 `v1.0.0` 全新克隆执行【】条命令成功，指标与 run【】一致，证明交付可复现。" |

---

## 2. 截图与归档规范

- 原始截图保存为 PNG，放 `evidence/screenshots/`；不要用微信/QQ 压缩后的小图，文字要能看清。
- 每张图在报告附录索引里写：图号、文件名、证据编号（E?-S??）、拍摄时间、内容摘要、证明的进度、结论。
- 终端截图先用 `chcp 65001`（Windows）或 UTF-8 终端，避免中文乱码；同时显示 `pwd` / 当前目录与 `git rev-parse --short HEAD`。
- GitHub 页面截图建议开浅色主题、100% 缩放、浏览器窗口足够宽让 Files changed 与 Checks 都在画面内；必要时分两张，不要缩到看不清。
- 涉及模型名称/账号/邮箱时，打码账号部分但保留工具与模型标识，否则无法证明"工具/模型选择"。
- 本地路径中的 Windows 用户名尽量用相对路径重跑后再截；若已出现，打码。
- 如果某张图确实补不了（例如某天忘了截 AI 对话），在索引里标注"缺失：原因"，并补交可替代的材料（如提交 diff、决策记录），不要伪造。

---

## 3. 两次 AI 决策记录模板（可直接粘进报告或文档）

### AI-01（设计环节）

| 字段 | 填写 |
|---|---|
| 记录编号 / 时间 | AI-01 / 【YYYY-MM-DD HH:mm】 |
| 工具 | 【产品名、版本、入口】 |
| 智能体 | 【形态、权限、是否可读写/执行】 |
| 大模型 | 【实际模型名、模式/档位】 |
| 任务 | 【一句话，例如：确定 1:1 评测的划分与阈值标定流程】 |
| 提示词摘要 | 【用自己的话 2–3 句；原图见 S08】 |
| AI 建议要点 | 【原文摘录 2–4 条，不删改原意】 |
| 我最初的判断 | 【认同/怀疑，为什么】 |
| 核验方式 | 【查文档/写小测试/跑小样本/对比另一模型】 |
| 发现的问题 | 【AI 建议错、漏、或隐含假设不成立之处】 |
| 最终决定 | 【采纳/修改后采纳/拒绝，具体改成什么】 |
| 落点 | 【文档文件与章节、提交哈希】 |
| 证据 | 截图 S08；提交【】；PR【】 |

### AI-02（实现或测试环节）

| 字段 | 填写 |
|---|---|
| 记录编号 / 时间 | AI-02 / 【YYYY-MM-DD HH:mm】 |
| 工具 / 智能体 / 大模型 | 【同 AI-01 的格式】 |
| 任务 | 【例如：为标定模块补边界测试并找出实现错误】 |
| 提示词摘要 | 【；原图见 S09】 |
| AI 产出 | 【生成的测试列表/补丁摘要/命令】 |
| 我的审查 | 【读 diff；指出哪条测试可能永远通过；哪条断言缺失】 |
| 验证结果 | 【测试 前：X 通过 Y 失败 → 后：全部通过；覆盖率变化；CI 结果】 |
| 最终决定 | 【采纳/修改后采纳/拒绝；补充了哪些用例】 |
| 落点 | 【提交哈希、PR、文件】 |
| 证据 | 截图 S09、S11、S12、S15 |

**两方案的比较表（放报告 7.1）**：工具、智能体、大模型、用在哪、效果、问题、成本、结论。请按实际使用填写；没有用过的方案不要编，写"未实际使用，仅作为对照分析"并说明理由。

---

## 4. 里程碑进度表模板（`docs/progress.md` 或 Issue 置顶）

| 里程碑 | 计划时间 | 实际完成 | 计划交付 | 实际交付 | 偏差 | 阻碍 | 下一步 | 证据 |
|---|---|---|---|---|---|---|---|---|
| M1 | 10.12–10.13 | 【】 | 建仓、初始提交、mini 清单、需求草案 | 【】 | 【】天 | 【】 | 【】 | S01/S02 |
| M2 | 10.14–10.15 | 【】 | 两份设计、协议、stub 流程 | 【】 | 【】天 | 【】 | 【】 | S03–S05 |
| M3 | 10.16–10.21 | 【】 | 真实模型、评测、API、界面、测试、KC-1 | 【】 | 【】天 | 【】 | 【】 | S11/S12/S15 |
| M4 | 10.22–10.23 | 【】 | v1.0.0、复跑、报告、答辩 | 【】 | 【】天 | 【】 | 【】 | S16 |

> 日期用任务书计划做对照；实际日期以提交/CI 为准。偏差不是丢人的事，隐瞒偏差才是。

---

## 5. 测试记录表模板

| 用例 ID | 类型 | 输入/操作 | 预期 | 实际 | 通过 | 证据（截图/日志/run_id） |
|---|---|---|---|---|---|---|
| T-02 | 单元 | 构造身份重叠清单 | 抛 `DatasetSplitError` | 【】 | 【】 | pytest 输出 S15 |
| T-06 | 单元 | 改测试集分数后重新标定 | τ 不变 | 【】 | 【】 | 测试日志 |
| AC-04 | 验收 | 打开误接受样本 | 显示 FA 卡片 | 【】 | 【】 | S13 |
| AC-06 | 验收 | 目标 FAR 1%→0.1% 重跑 | 新 run，τ 上升 | 【】 | 【】 | S14 + run 对比 |

---

## 6. 现场答辩的证据定位表（提前打开这些页面/文件）

| 教师可能问 | 打开什么 | 说明 |
|---|---|---|
| 这是不是你自己做的？ | GitHub 仓库 → 提交历史 → PR/CI；`evidence/screenshots/` | 看提交节奏、评审记录、CI 运行与截图时间是否一致 |
| 设计文档呢？ | `docs/overall-design.md`、`docs/detailed-design.md` 的提交记录与 PR | 看设计是否早于代码、是否有修改痕迹 |
| AI 怎么用的？ | S08/S09 对话截图、AI-01/AI-02 决策记录 | 看提示词、AI 回复、人的判断与验证 |
| AI 有没有给错？ | 某次被拒绝/修改的 AI 建议 + 对应反例测试 | 讲清"怎么发现、怎么验证" |
| 关键改动是哪段？ | PR #KC-1 的 diff 与测试；`domain/calibration.py`、`domain/splits.py` | 讲身份隔离、标定、灰区与测试断言 |
| 结果能复算吗？ | `artifacts/runs/<run_id>/metrics.json` 与 `pairs.parquet` | 用脚本从 parquet 重算，对比 metrics |
| 现场改一个需求能跑吗？ | 修改目标 FAR（1%→0.1%）或模糊门限，重新评测 | 先预测方向（τ 上升、TAR 下降、复检率变化），再重跑对比两个 run |
| 为什么不用真实人脸？ | 任务书要求合成/脱敏；README 范围说明；DigiFace-1M 许可 | 说明隐私、许可与合成协议边界 |
| 为什么不用更大的模型/框架？ | 总体设计 §3.1 备选方案表、§5.1 模型比较 | 讲规模、算力、两周约束与取舍 |

---

## 7. 报告附录索引表（最终填好粘进报告）

| 图号 | 文件名 | 证据 | 拍摄日期 | 内容摘要 | 证明进度 | 结论 |
|---|---|---|---|---|---|---|
| 图 C-1 | `E1-M1-repo-YYYYMMDD.png` | E1-S01 | 【】 | 仓库首页与初始提交 | M1 | 【】 |
| 图 C-2 | `E1-M1-issue-YYYYMMDD.png` | E1-S02 | 【】 | 立项 Issue | M1 | 【】 |
| 图 C-3 | `E2-M2-overall-YYYYMMDD.png` | E2-S03 | 【】 | 总体设计渲染页 | M2 | 【】 |
| 图 C-4 | `E2-M2-detailed-YYYYMMDD.png` | E2-S04 | 【】 | 详细设计流水线与阈值规则 | M2 | 【】 |
| 图 C-5 | `E2-M2-review-YYYYMMDD.png` | E2-S05 | 【】 | 设计评审 PR | M2 | 【】 |
| 图 C-6 | `E3-M3-board-YYYYMMDD.png` | E3-S06 | 【】 | 里程碑/看板 | M1–M4 | 【】 |
| 图 C-7 | `E3-M3-progress-YYYYMMDD.png` | E3-S07 | 【】 | 进度更新记录 | M3 | 【】 |
| 图 C-8 | `E4-AI-design-YYYYMMDD.png` | E4-S08 | 【】 | 设计环节 AI 对话 | 设计 | 【】 |
| 图 C-9 | `E4-AI-test-YYYYMMDD.png` | E4-S09 | 【】 | 实现/测试环节 AI 对话 | 实现/测试 | 【】 |
| 图 C-10 | `E4-AI-records-YYYYMMDD.png` | E4-S10 | 【】 | 两次决策记录 | 全程 | 【】 |
| 图 C-11 | `E5-M3-pr-YYYYMMDD.png` | E5-S11 | 【】 | KC-1 PR 与 CI | M3 | 【】 |
| 图 C-12 | `E5-M3-diff-YYYYMMDD.png` | E5-S12 | 【】 | KC-1 diff 与测试 | M3 | 【】 |
| 图 C-13 | `E6-M4-verify-YYYYMMDD.png` | E6-S13 | 【】 | 比对/误判样本 | M4 | 【】 |
| 图 C-14 | `E6-M4-eval-YYYYMMDD.png` | E6-S14 | 【】 | 评测中心 | M4 | 【】 |
| 图 C-15 | `E6-M4-tests-YYYYMMDD.png` | E6-S15 | 【】 | 测试与覆盖率 | M4 | 【】 |
| 图 C-16 | `E6-M4-release-YYYYMMDD.png` | E6-S16 | 【】 | Release 与全新复跑 | M4 | 【】 |
| 图 C-17 | `E6-v02-overview-YYYYMMDD.png` | E6-S17 | 【】 | `/app/` 评测总览（指标卡 + 亚洲切片表 + 1:N） | M3（v0.2） | 【】 |
| 图 C-18 | `E6-v02-gallery-YYYYMMDD.png` | E6-S18 | 【】 | 误判画廊（FA/FR/复核按钮） | M3（v0.2） | 【】 |
| 图 C-19 | `E4-v02-import-YYYYMMDD.png` | E4-S19 | 【】 | `facesynth datasets` / `import` 终端输出（SynthFaces 亚洲预设） | M3（v0.2） | 【】 |
| 图 C-20 | `E5-v02-pr-YYYYMMDD.png` | E5-S20 | 【】 | v0.2 功能 PR 与 CI（108 tests） | M3（v0.2） | 【】 |


## 8. 已拍摄截图清单（2026-12-24 实际归档）

> 说明：GitHub 网页在 2026-12-24 23:25–23:30 可访问，批量截了 6 张；S08/S09（AI 对话）与 S10（决策记录页）需使用者在 WorkBuddy 界面自行截取；S13/S14 用 `docs/ui-preview/` 的页面截图（已随库提交）。

| 证据 | 文件（本目录 `screenshots/`） | 内容 | 证明的进度 | 结论 |
|---|---|---|---|---|
| E1-S01 | `E1_github_repo_home.png` | GitHub 仓库首页（README 顶部、目录、About） | M1/M4 | 仓库 `PomeloSmile/facesynth` 公开，代码与文档已推送 |
| E2-S03/S04 | 截图对应 GitHub 上 `docs/overall-design.md`、`docs/detailed-design.md` | 若需 GitHub 渲染页可在能访问时另截；本地文件已入库 | M2 | 设计先于编码入库 |
| E3-S06 | `E2_github_milestones.png` | 4 个 Milestones 的 open/closed issue 数 | M1–M4 | 里程碑与 issue 状态可追踪 |
| E3-S06 | `E3_github_issues.png` | 10 条 Issue（8 closed、2 open：证据与增强项） | M1–M4 | 进度如实记录，未完成项明确挂在 #9/#10 |
| E5-S11 | `E5_github_pr11.png` | PR #11 页面（+345/−2、1 commit、6 files、2 checks passed、merge 386e3f8） | M3 | 关键改动经 PR 与 CI 后合并 |
| E6-S15 | `E6_github_ci_pr11.png` | Actions run 51608496037（PR 触发，success） | M3 | CI 真实执行并通过 |
| E6-S16 | `E6_github_release_v030.png` | Release v0.3.0 页面与说明 | M4 | 交付版本已发布 |
| E6-S15 | `E6_github_ci_modelsmoke.png` | Actions run 51617648682（model-smoke，48s，success） | M3 | 真实模型推理接线在 CI 上验证通过 |
| E6-S14 | `../docs/ui-preview/overview-digiface1200.png`、`overview-casia500.png`、`overview-orl40.png` | 评测总览（指标卡、切片表、1:N） | M3/M4 | 真实结果可在页面查看 |
| E6-S13 | `../docs/ui-preview/gallery-digiface1200.png`、`gallery-casia500.png`、`gallery-orl40.png` | 误判画廊（FA/FR 对、分数、阈值、复核按钮） | M3/M4 | 误判可逐对复核 |
| E1-S01 | `E1_github_commits.png` | 提交历史（分阶段 feat/docs/fix 提交） | M1–M4 | 开发过程可追溯 |
| E2-S03 | `E2_github_overall_design.png` | GitHub 渲染 `docs/overall-design.md` | M2 | 总体设计已入库并在网页可读 |
| E2-S04 | `E2_github_detailed_design.png` | GitHub 渲染 `docs/detailed-design.md` | M2 | 详细设计可读（流水线、阈值、DB） |
| E5-S11 | `E5_github_pr11_files.png` | PR #11 Files changed（6 files、+345/−2） | M3 | 关键改动可逐文件审阅 |
| E4-S10 | `E4_ai_records_S10.png` | `evidence/ai-collaboration.md` 渲染页（AI-01/AI-02 两次决策记录表） | 全程 | 两次决策链条完整（工具、提示词、判断、核验、提交） |
| E4-S08/S09 | `E4_ai_design_S08.png`、`E4_ai_test_S09.png`（12-26 已归档）；17 张分片与 2 张整理表在 `ai_dialogue/` | WorkBuddy 对话界面（设计 2 轮 + 测试 2 轮，含提示词、AI 回复与整理表） | 设计 / 实现测试 | AI 建议来自真实对话；截图含专家回执与耗时，未截顶栏模型名（模型名以表 7-2 记录为准） |

## 9. 2026-12-25 补充材料（对应新任务书要求）

> 任务书新增“AI 工具/智能体/大模型选择、人机分工、项目管理、系统设计、开发管理、质量控制、项目交付、现场答辩验证”。以下为补齐后的材料位置与用途。

| 要求 | 材料 | 说明 |
|---|---|---|
| AI 工具选择 | `evidence/ai-collaboration.md` §0-A；报告表 15；`docs/defense-prep.md` Q1 | 能力/成本/便利性/适用场景四维对比；方案 B 未实际调用已如实标注 |
| AI 智能体选择 | `evidence/ai-collaboration.md` §0-B | 职责、权限、人工审批范围单独成段 |
| AI 大模型选择 | `evidence/ai-collaboration.md` §0-C；报告表 15 | 实际模型 `DeepSeek-V4.1-Flash`；跨模型同题横评未做（环境仅一个模型），已给替代证据与补做提示词 |
| 人机分工与人的作用 | 报告第五部分；`docs/defense-prep.md` Q3/Q4 | 含两处“否决 AI 建议”的真实例子（自生成数据、最大阈值方向） |
| 项目管理（GitHub/Git/Issue/看板/分支/版本） | `docs/board.md`（看板镜像）；`evidence/github-state.md`；`evidence/screenshots/E*.png` | 4 里程碑、10+ Issues、PR #11、main+feat 分支、标签 v0.3.0/v1.0.0；#10 完成状态与看板同步说明见 `docs/board.md` |
| 系统设计（总体/详细/架构图） | `docs/overall-design-brief.md`（精简版 ~80 行）、`docs/detailed-design-brief.md`（精简版 ~110 行）；完整版两份；`docs/design-vs-implementation.md`（计划 vs 实现差异） | 答辩用精简版，完整版备查；差异逐条列明，不把计划当实现 |
| 开发管理（里程碑、计划 vs 实际、偏差） | `docs/progress.md`（S07 正式进度记录） | M1–M4 实际日期、偏差、阻碍与应对；日历偏差约 10 周如实说明 |
| 质量控制（代码审查/异常测试/回归/结果验证） | `docs/code-review.md` | 12 项审查清单、6 个发现并修复的问题、40+ 异常用例清单、137 条回归、结果回算表；PR #11 审查意见已追加（pullrequestreview-6512540785） |
| 项目交付（可运行/可复现/可追溯） | `evidence/replay-v1.0.0.txt`（全新目录 clone 复跑日志）、`CHANGELOG.md` `[1.0.0]`、标签 `v1.0.0` | 从标签克隆、按 README 安装并跑 `casia-hf-mini`，指标与入库 run 一致 |
| 现场答辩 5 问与现场改需求 | `docs/defense-prep.md` | Q1–Q5 成稿；演练 A（target-far 0.01→0.001，8.6 s，τ 0.277389→0.428324）；演练 B（margin 0.05→0.15，ORL 未知误识 17.50%→1.67%）；演练 C（改代码后 pytest 137 条 15 s） |
| 报告数字与格式 | `docs/实训报告_基于深度学习的人脸识别系统.docx` | `125 passed`→`137 passed`；表 7-2 模型名填 `DeepSeek-V4.1-Flash`；姓名张传宇、学号 2023102481、机型 Ryzen 7 6800H / 15.2 GB / RTX 3060 6 GB 已回填（0 占位）；按论文格式重排：A4+2.54/2.5/3.0/2.5 cm、正文小四宋体/TNR 1.5 倍行距首行缩进、封面/前置大写罗马页码+正文阿拉伯页码、中英文摘要与关键词、三级标题黑体、21 张三线表、图表按章编号、GB/T 7714-2015 参考文献；**12-26 完整嵌入 S08/S09 截图（图7-2–图7-19，18 张）**；按 `实训报告模板.doc` 格式说明调整为 A4、四边 2cm、封面+目录+一～七章标题、4.1/4.1.1 级别编号；证据表与交付表同步改为“已全部回填/已归档” |

**关于旧截图的时效**：`E2_github_milestones.png` 抓取于 12-24 23:25（当时 M3 83%、M4 0%、无 due date）。网络可访问时应用 `scripts/sync_github_finalize.py` 关闭 #10、更新里程碑状态与 due date、给 #9 追加进度评论后重拍；若网络仍不可用，以 `docs/board.md` + `docs/progress.md` + `evidence/github-state.md` 为准，不修改旧图。S08/S09 截图后请保存为 `E4_ai_design_S08.png`、`E4_ai_test_S09.png`。


## 10. S08 / S09 对话截图归档（2026-12-26 本人截取）

> 来源：WorkBuddy 对话界面（专家显示名“机器视觉算法工程师”，回执显示“已完成 40s / 34s / 37s”等）；17 张原始分片 + `photo/table.png`、`photo/table2.png` 两张整理表，全部复制进 `evidence/screenshots/ai_dialogue/`。

| 证据 | 合并长图（主证据） | 分片（ai_dialogue/） | 内容 |
|---|---|---|---|
| **S08 设计环节** | `E4_ai_design_S08.png`（1200×8012） | `s08_design_01`…`s08_design_07` | ① 需求边界与“缺陷判定”拆解（采集/成像/姿态/遮挡/欺骗/比对）→ 六类表 + 未定参数 + 一句话总结；② 合成数据选型与合规（SynthFaces / DigiFace-1M / RFW）→ 对比表 + 120 身份建议 + `--allow-real-faces` 门控 |
| **S09 实现/测试环节** | `E4_ai_test_S09.png`（1200×8206） | `s09_test_01`…`s09_test_11` | ① KC-1 函数签名、实现要点、单元测试清单、两条重点测试夹具与断言、指标核对四步；② digiface-1200 的 metrics/slices/identification 自洽核对、误接受身份对定位与归因（134 组、最高 47 对、79.8% 在 τ+0.05 内） |

- 报告已按对话顺序完整嵌入 **图7-2 至图7-19**（S08 共 7 张：提示词、六类缺陷表、未定参数、选型提示词、选型建议、门控结论、数据源对比表；S09 共 11 张：KC-1 提示词、函数签名、实现要点、单测清单、两条重点测试、指标核对四步、指标核对提示词、metrics 复算、slices/identification、误接受定位、归因处置），无删节；长图另作归档证据。
- 注意：截图未包含顶栏模型名称，模型名以表 7-2 / `evidence/ai-collaboration.md` §0-C 的记录（DeepSeek-V4.1-Flash）为准；若答辩要求“截图里出现模型名”，补一张顶栏截图即可。


## 12. 最终交付同步与质量补强（2026-12-26）

GitHub 链路恢复后完成全部可在线闭环的收尾，并补两项质量证据：

| 证据 | 文件 | 内容 / 结论 |
|---|---|---|
| 里程碑（更新） | `screenshots/E2_github_milestones.png`（重拍） | M1–M4 全部 closed、due date 已补，进度 100% |
| Issue（更新） | `screenshots/E3_github_issues.png`（重拍） | #1–#10 全部 closed（#10 完成说明、#9 收尾说明） |
| PR 审查 | `screenshots/E5_github_pr11_review.png`（新增） | PR #11 已追加作者按 12 项清单的自查意见（`pullrequestreview-6512540785`） |
| CI 最新运行 | `screenshots/E6_github_ci_main.png`（新增，run 51903265681 / `76afcab` success，python+web 两个 job），`E6_github_ci_pr11.png`（保留历史） | CI 已执行 `pytest --cov=facesynth` 步骤；本地 137 passed + 覆盖率 85% |
| Release v1.0.0 | `screenshots/E6_github_release_v100.png`（新增） | `v1.0.0` 已发布（交付版），`v0.3.0` 保留为 M3 |
| 覆盖率 | `coverage-v1.0.0.txt` | pytest-cov：总 85%（2,893 语句 / 440 未命中）；domain 93–98%、eval 85–97%、store 86%、ml/quality 97%、ml/arcface 24%（由 model-smoke 覆盖） |
| 异常用例实跑 | `ai-test-review-run.txt`、`docs/ai-test-review.md` | 42 条异常/边界用例单独执行：42 passed in 7.62s |
| 双模型同题对比 | `ai-model-comparison.md`、`ai-model-comparison/` | DeepSeek-V4.1-Flash 12.93 s 三点准确；本机 `deepseek-r1:8b` 91.34 s，两点概念混淆 |
| 远端标签克隆复跑 | `replay-v1.0.0-remote.txt` | 从 GitHub `v1.0.0` 克隆重跑 `casia-hf-mini`，指标与入库 run 一致（`ALL_EQUAL = True`） |

**仍待权限**：GitHub Projects 看板——令牌缺 `project` 权限，`createProjectV2` 返回 `INSUFFICIENT_SCOPES`，以 `docs/board.md` 镜像与 Issues/Milestones 为准。

**2026-12-26 晚已补**：① 模型名界面截图 `E4_workbuddy_model_name.png`（底部模型选择器显示 DeepSeek-V4.1-Flash）与放大图 `E4_workbuddy_model_name_bar.png`，均已作为 **图7-20、图7-21** 嵌入报告 4.7.4 节（未改动原图号 图7-2–图7-19）；② 第二 AI 工具实跑——Claude Code CLI 2.1.346 只读核查 58.49 s，原始输出在 `ai-tool-comparison/`、说明 `ai-tool-comparison.md`（原计划 VS Code + CodeBuddy 未安装，未使用，已如实写明）。
