# 现场答辩准备（5 问成稿 + 现场改需求演练）

> 对应任务书“增加现场答辩验证”的 5 个问题，以及“现场改一个需求并重新测试”的演练记录。
> 所有数字来自本机真实运行：`artifacts/runs/` 与 `evidence/replay-v1.0.0.txt`。
> 日期：2026-12-25。

## 一、5 个答辩问题与回答要点

### Q1 为什么选择这个 AI 工具和大模型？

**工具：WorkBuddy 桌面版（对话式 AI 助手）**，理由按四个维度：

| 维度 | WorkBuddy 桌面版（主力） | Claude Code CLI 2.1.346（第二工具，已实跑） |
|---|---|---|
| 能力 | 读写本地仓库、执行终端命令、检索资料、生成文档/代码/脚本；可调用本机 Python/Node 跑测试 | 仓库内自主改文件、跑测试，适合密集小步修改 |
| 成本 | 使用现有桌面端额度，无额外按量 API 费用；主要成本是人工核验时间（全流程按任务书 10 个工作日推进，含约 1 天数据换源排障） | 使用已登录 CLI 额度；2026-12-26 只读核查 58.49 s 完成（原计划 VS Code + CodeBuddy 本机未安装，未使用） |
| 便利性 | 对话即用，无需把代码搬来搬去；写操作由我确认后落盘；出错可贴真实报错让它诊断 | 终端命令即用，本次只开 Read/Grep/Glob；输出附所读文件清单，核对结果与仓库一致 |
| 适用场景 | 设计调研、方案对比、文档与报告、跨文件排错（如 502/SSL 诊断、OpenXLab 镜像方案） | 仓库证据核对、终端流水线式批量说明与检查 |

结论：本项目是“设计+排错+文档”占大头、单人离线完成，主力选 WorkBuddy 桌面版；第二工具原计划 VS Code + CodeBuddy，本机未安装，改用同机 Claude Code CLI 2.1.346 以只读模式实跑了一轮仓库证据核查（58.49 s，九类异常用例/42 passed in 7.62s/覆盖率 85%/报告文件名三点与文件一致，无写操作），记录见 `evidence/ai-tool-comparison.md`；插件形态未用，报告已如实写明。

**大模型：DeepSeek-V4.1-Flash**（界面模型选择器显示，已写入表 15；界面截图为 `evidence/screenshots/E4_workbuddy_model_name.png`）。选择理由：
1. 中文技术文档与代码生成质量满足需要，能保持跨文件一致（同一套字段名、run_id、证据编号）；
2. Flash 档响应快、成本低，适合长对话里反复改文档、跑命令、读报错；
3. 支持工具调用（读文件、写文件、执行命令），可以“先看真实产物再下结论”，例如从 `metrics.json` 读数、从 pytest 输出确认 137 passed；
4. 风险也清楚：它会顺着用户语气给建议，所以每个结论都用测试或产物复核（见 Q3）。

> 如实说明：2026-12-26 已用同一设计判断提示词做了双模型对比——DeepSeek-V4.1-Flash 12.93 s 三点准确，本机 Ollama `deepseek-r1:8b` 91.34 s、两点概念混淆（`evidence/ai-model-comparison.md`）；两者同属 DeepSeek 家族，GPT/Claude/Qwen 等跨厂商模型未测，仍如实列为局限。

### Q2 为什么采用这种系统架构？

- **单体 FastAPI + 静态托管 Vue 3 + SQLite + 文件型评测产物**。规模上限：最大一次实测 400 身份 / 2,000 张图 / 约 55 万对分数，CPU-only。用微服务、消息队列、PostgreSQL、向量库属于过度设计，部署与排错成本反而拖垮两周工期。
- **分层清晰**：`domain`（划分/标定/指标/判定，纯函数可单测）→ `dataset`（来源/导入/清单/退化）→ `ml`（预处理/检测/质量/ArcFace）→ `eval`（评测/切片/1:N/扫描/压力）→ `api`/`store`（服务与复核）→ `web`（四页签）。评测核心可脱离网页用 CLI 复跑，CI 不依赖大模型权重。
- **为什么把力气放在评测协议而不是模型**：题目要求“演示匹配及误判”，模型精度无法在两周内从零训练；但“阈值从哪来、错误怎么分类、结果能否复算”是可以做扎实的。KC-1（身份隔离 → 按目标 FAR 取最小阈值 → 灰区 → 冻结测试 → 聚类 bootstrap）是程序不可绕过的链路。
- **为什么不用 Streamlit/纯前端 face-api.js**：误判画廊 + 复核工作流需要状态与接口校验；纯前端评测与复现弱。

### Q3 AI 给出的方案有没有错误？你是如何发现的？

有，至少三处，且都留下了修复与测试：

| # | AI 方案的问题 | 如何发现 | 最终处理 |
|---|---|---|---|
| 1 | 最初起草“程序化生成合成人脸样本”的脚本作为演示数据 | 对照任务书“从公开数据/网络获取”的要求与数据许可风险，人工否决 | 撤销自生成脚本；改为公开数据集（DigiFace-1M、CASIA-FaceV5、ORL），写入 `docs/dataset-sources.md`，真实数据加 `--allow-real-faces` |
| 2 | 设计初版写“取满足 FAR ≤ 目标的最大阈值” | 写 `select_threshold_by_far` 时推演边界：更大的阈值同样满足约束，方向反了；用单测暴露 | 改为“满足 FAR 约束的**最小**阈值”；补 `test_threshold_is_smallest_value_meeting_far_budget`、`test_threshold_moves_up_when_target_far_gets_stricter`；同步改设计文档、报告与代码 |
| 3 | Stress 评测把源图自身算进同人对/底库，分数虚高 | 审查 `eval/stress.py` 的掩码，逐行核对哪些图进入同人对 | 用 `~own_label_mask` 排除源图，增加单模板口径；补 `test_evaluate_stress_uses_frozen_tau_and_excludes_source_image` |

另外两处工程 bug 由测试/运行暴露：FastAPI 嵌套请求模型导致 422（改显式 JSON 校验）；`.ppm/.pgm` 在浏览器不显示（API 转 PNG，测试断言 PNG 魔数）。**核验方法统一是：单测 + 真实产物对账 + 网页抽查**，不凭 AI 语气判断对错。

### Q4 哪些关键功能是你亲自实现或修改的？

- **协议与判定口径**：KC-1 的“身份级划分、最小阈值方向、灰区 `[τ−δ, τ)`、1:N margin、聚类 bootstrap”由我定义并纠正（见 Q3 #2）；写进 `docs/detailed-design.md` §5/§14 与 `domain/`。
- **防泄漏断言与关键测试**：我要求并补充“把测试集分数整体平移，标定出的 τ/δ 不变”（`test_frozen_thresholds_do_not_depend_on_test_data`）和“bootstrap 按身份整组重采样而非按 pair”（`test_bootstrap_is_identity_cluster_resampling_not_pair_level`）；AI 负责把代码与夹具写出来，我审查并实跑。
- **数据边界与清洗**：决定不自行生成数据、真实数据必须 `--allow-real-faces`；CASIA-HF 只取每身份 5 张基础图、排除 60 张增强副本（`test_casia_hf_uses_only_base_images_not_augmented_copies`）；原图/权重不进 Git。
- **模型与结果核验**：把 digiface-1200 的 FAR 1.50%、FRR 5.96%、灰区复核 8.72% 等数字逐项回到 `metrics.json`/`slices.json`/`identification.json` 复算，并抽查网页画廊中的 FA/FR 对。
- **交付材料**：报告结构、证据索引、进度偏差与代码审查清单由我确定口径并逐项核对；AI 在草稿上生成，我用 `pytest`（137 passed）、`ruff`、CI 和全新克隆复跑验收。

代码量上 AI 承担了大部分初稿；但对“阈值/划分/泄漏/数据许可”这些决定结论是否成立的环节，我负责拍板、修改与验证，并能在现场指出对应文件与测试。

### Q5 如果现在改变一个需求，能否现场修改并重新测试？

能。已做两次真实演练（均在本机，不联网）：

**演练 A：把目标 FAR 从 1% 收紧到 0.1%**（改运行参数，不动数据/模型）

```bash
python -m facesynth eval --manifest data/raw/casia_hf/manifest.json \
  --model arcface_r50 --model-path models/buffalo_l/w600k_r50.onnx \
  --detector auto --target-far 0.001 --run-id casia-hf-mini-far0001
```

实际结果（8.6 s）：标定阈值 **τ = 0.277389 → 0.428324**（标定达成 FAR 0.06%），测试 FAR/FRR 仍为 0、AUC 1.0；原 `casia-hf-mini`（target-far 0.01）τ=0.277389。方向符合“目标越严，阈值越高”。

**演练 B：把 1:N 的 margin 从 0.05 提到 0.15**（`orl-40` 已有对照 run；同时实跑了 `casia-hf-mini-margin015` 验证参数生效）

| run | margin | 已知探针识别率 | 未知探针误识率 |
|---|---|---|---|
| `orl-40` | 0.05 | 100% | 17.50%（21/120） |
| `orl-40-margin` | 0.15 | 100% | **1.67%（2/120）** |

**演练 C（改代码）：改阈值规则/新增因子后回归** —— 改 `domain/calibration.py` 或 `dataset/stress.py` 后跑：
`pytest`（137 条，约 15 s）→ `ruff check apps/api scripts` → 必要时重跑 `sweep-margin`（不重算嵌入，秒级）。
10 秒内能给出 τ 变化，30 秒内能给出全量 1:N margin 结论。现场若只要求“改一个需求”，优先用演练 A 或 B，失败面最小、结果可对照。

## 二、答辩前 10 分钟检查清单

- [ ] 打开 GitHub 仓库首页、PR #11、Actions 最近一次绿、Release v1.0.0。
- [ ] 打开 `docs/overall-design-brief.md`、`docs/detailed-design-brief.md`（精简版）；完整版备查。
- [ ] 打开 `docs/progress.md`（进度偏差）、`docs/code-review.md`（审查/异常/回归/验证）、`docs/board.md`（看板）。
- [x] 打开 `evidence/ai-collaboration.md` 与 S08/S09 截图（已归档：`E4_ai_design_S08.png`、`E4_ai_test_S09.png`，报告图7-2–图7-19，完整 18 张）。
- [ ] 网页 `python -m facesynth serve --port 8000` → `/app/` 打开 `digiface-1200` 总览与误判画廊。
- [ ] 终端停在仓库根目录，`git rev-parse --short HEAD` 与 `git tag --points-at HEAD` 可见 `v1.0.0`。
- [ ] 记住三个数字：`digiface-1200` FAR 1.50% / FRR 5.96% / AUC 0.9932；`casia-hf-500` FAR 0.94% / FRR 0%；`orl-40` 未知误识 17.50%→margin 0.15 后 1.67%。

## 附一：双模型同题对比提示词（若临时要求补做）

> 1:1 比对评测里，阈值 τ 要从标定集选。若要求测试 FAR ≤ 1%，应该取“满足约束的最大阈值”还是“最小阈值”？灰区 [τ−δ, τ) 的 δ 怎么定？bootstrap 置信区间应按身份聚类还是按 pair 重采样？请给出步骤顺序，并说明如何测试“冻结阈值不依赖测试集”。

记录两张表：模型名、是否提到身份泄漏、是否建议在测试集调参、给出的验证方法、输出耗时/长度、我的判断。实际填入 `docs/report-chapters.md` 第 7 章表 7-1 之后。
