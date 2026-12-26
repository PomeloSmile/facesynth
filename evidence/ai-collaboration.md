# AI 协作决策记录（AI-01 设计环节 / AI-02 实现与测试环节）

> 对应任务书：比较两种 AI 协作方案，实际用于**设计**和**实现（测试）**两个环节，各留一次决策记录（提示词、AI 回复要点、人的判断、验证方式）。
> 原则：只记录真实发生过的交互与可复核的产物（提交、测试、运行 id）；不编造工具、模型或截图。
> 记录日期：2026-12-22 ～ 2026-12-24。仓库：`https://github.com/PomeloSmile/facesynth`。

## 0. 两种协作方案对比（本项目怎么选）

| 维度 | 方案 A：对话式 AI 助手（本次实际主力） | 方案 B：IDE 内仓库级编码智能体（备选/对照） |
|---|---|---|
| 形态 | WorkBuddy 桌面版对话，助手可直接读写本机 `E:\ShiXun\deeplearn\facesynth` 文件、执行命令 | 原计划 VS Code + CodeBuddy；本机未安装，改用终端内 Claude Code CLI 2.1.346（只读实跑） |
| 上下文 | 多轮任务上下文 + 本地文件读取；每次落盘由人确认 | 需 `/init` 生成规则文件，靠仓库文档承接上下文；改动以 diff 形式待接受 |
| 权限/风险 | 能改仓库文件、运行命令；需人审查后再 `git commit`；证据链靠人工提交记录 | 自主循环跑命令，适合批改；但易大范围改动，KC-1 核心文件需人盯 diff |
| 本项目用法 | 设计调研、文档与代码生成、排错与数据方案（AI-01、AI-02 均来自此方案） | 2026-12-26 以 Claude Code CLI 只读实跑仓库证据核查任务（58.49 s，输出与文件一致，见 `evidence/ai-tool-comparison.md`）；原计划插件形态未用，已在报告中如实写明 |

> **实际使用的 AI 工具与大模型**：`WorkBuddy 桌面版 · 模型：DeepSeek-V4.1-Flash`（界面模型选择器实际显示，2026-12-26 补截 `evidence/screenshots/E4_workbuddy_model_name.png` 及底部放大图 `E4_workbuddy_model_name_bar.png`）。已在报告表7-2、`docs/defense-prep.md` 与本章节统一填写。S08/S09 截图由本人在 WorkBuddy 对话界面截取（含提问与回复；模型名以 12-26 补截与表7-2 为准），其余内容均为真实发生的交互摘要，可在提交记录与 Git 历史中复核。

## 0-A. AI 工具选择（能力 / 成本 / 便利性 / 适用场景）

| 维度 | 方案 A：WorkBuddy 桌面版（**主力**） | 方案 B：Claude Code CLI 2.1.346（**第二工具，已实跑**） |
|---|---|---|
| 能力 | 读写本地仓库、执行终端命令、检索资料、生成文档/代码/测试/脚本；能读 `metrics.json` 等真实产物再下结论 | 仓库内自主改文件、跑测试，适合密集小步修改 |
| 成本 | 使用现有桌面端额度，无额外按量 API 费用；主要成本是人工核验时间（全流程按任务书 10 个工作日推进，约 1 天用于校园网封锁后的数据换源排障） | 使用已登录 CLI 额度；2026-12-26 只读核查 **58.49 s** 完成（原计划 VS Code + CodeBuddy 未安装未用） |
| 便利性 | 对话即用，无需搬代码；写操作经我确认后落盘；报错可直接贴回让它诊断（HF 502/SSL、FastAPI 422 等） | 终端命令即用，本次只开 Read/Grep/Glob；回答列出所读文件，核对结果与仓库一致 |
| 适用场景 | 设计调研、方案对比、文档与报告、跨文件排错、一次性脚本 | 反复修改同一模块、批量重构 |
| 结论 | 本项目设计+排错+文档占大头，选 A；核心文件（`domain/`、`eval/`）改动逐段审查 | 第二工具实跑用于仓库核查，记录在 `evidence/ai-tool-comparison.md`；插件形态未用如实写明 |

## 0-B. AI 智能体选择（职责 / 权限 / 人工审批范围）

| 项 | 约定 |
|---|---|
| 职责 | 调研与资料整理、起草设计与报告、生成代码与测试初稿、诊断报错、给出候选方案（每个方案附代价） |
| 权限 | 可读写工作区文件、执行终端命令（本机 Python/Node/Git）；不直接改 GitHub 远端、不删除仓库历史、不访问个人隐私目录 |
| 人工审批范围 | ① 所有落盘改动由我确认后提交；② `git commit/push`、PR/Issue/Release 由我拍板；③ 数据源与许可、是否使用真实人脸、阈值/划分协议、报告最终数字由我签字；④ 核心逻辑（划分、标定、判定、Stress 掩码）必须提供测试并用真实产物对账 |
| 风险控制 | AI 建议可能顺着语气给方案（如“自生成数据”“最大阈值”），一律用单测、真实 run 与产物复算核验，不凭语气采信 |

## 0-C. AI 大模型选择（DeepSeek-V4.1-Flash）

- **实际模型**：DeepSeek-V4.1-Flash（WorkBuddy 桌面版界面顶栏显示）。
- **选择理由**：① 中文技术文档与代码生成质量满足课程项目，跨文件能保持同一字段/run_id/证据编号；② Flash 档响应快、成本低，适合长对话里反复改文档、跑命令、读长报错；③ 支持工具调用，可读本地真实产物（如 `metrics.json`、pytest 输出）后再回答；④ 能给出可执行的替代路径（OpenXLab 流式下载方案）。
- **已知风险**：会顺着用户语气给看似合理的建议，必须用测试或数据核验（AI-01 两处纠偏即例）。
- **同任务跨模型对比（2026-12-26 补做）**：同一提示词（1:1 最小阈值、身份级划分、1:N margin 三点设计判断，限 250 字）分别问了 DeepSeek-V4.1-Flash 与本机 Ollama 的 `deepseek-r1:8b`（Q4_K_M，离线）。Flash **12.93 s** 三点均准确（最小阈值=预算内最大化 TAR、同一人多图相关会造成身份泄漏、假正随库规模累积约 `1−(1−p)^N` 并需 margin 转复核）；R1-8B **91.34 s**（eval_count 527，含思考草稿），方向大体正确，但把标定集说成“训练集”、把身份划分理由答成“保持分布均匀”，未点出泄漏，1:N 也未给出组合放大。结论：协议与指标口径用 Flash，小模型可离线打草稿但结论需回查代码与测试。原始提示词、两份回答、耗时与评估见 `evidence/ai-model-comparison.md` 与 `evidence/ai-model-comparison/`。局限：两者同属 DeepSeek 家族，未比较 GPT/Claude/Qwen 等跨厂商模型，单题单次、温度 0。

---

## AI-01（设计环节）：任务书 → 系统方案与数据/阈值路线

| 字段 | 内容 |
|---|---|
| 编号 / 时间 | AI-01 · 2026-12-22 |
| 工具/方案 | 方案 A：WorkBuddy 桌面版对话助手 · 大模型 DeepSeek-V4.1-Flash（可读写本地仓库，人工确认落盘） |
| 任务 | 按任务书设计“基于深度学习的人脸识别系统（用合成样本演示匹配及误判）”：硬件选型、算法 8 段流程、合成数据方案、阈值与复检、报告结构 |
| 我的提示词（真实，节选） | “请帮我设计并整理一份基于深度学习的人脸识别系统 用合成样本演示匹配及误判，用于实训报告。严格遵循任务书及红色标注要求……内容包括：总体架构与应用场景，相机、镜头、光源、控制器、算力平台等硬件选型及依据，图像采集、预处理、定位、分割/特征提取、缺陷判定、结果输出与复检的算法流程，并整理成可直接放入报告的结构化章节……未确定的型号或参数请标明需补充的信息，不要编造。”；随后补充：“2.之后你要告诉我基于深度学习的人脸识别系统……涉及的原理以及涉及的项目开发流程要求和这个项目我需要做些什么” |
| AI 回复要点 | ① 把“缺陷判定”拆成采集/成像/姿态/遮挡/欺骗缺陷与比对判定，质量门控只分流；② 给出身份隔离 70/30、目标 FAR 选阈值、灰区 `[τ−δ, τ)` 复检、1:N top1−top2 margin、按身份聚类 bootstrap；③ 列出 36 个 GitHub 同类项目按 Star 排序并选型（ArcFace R50 为主模型）；④ 提示硬件型号/参数不编造、指标留占位待实测。 |
| **我的判断/纠偏（关键）** | ① AI 最初建议“程序化生成合成人脸样本”作为演示数据，并起草过一份样本生成脚本——我否决：“数据集自行从 github 上寻找，或者网路中寻找，不要自行生成数据集”。AI 随后撤销自生成脚本与 `data/sample_gallery`，改为公开数据集路线（真实人脸优先 + 合成对照），并写入 `docs/dataset-sources.md`。② AI 设计文档初版写“取满足 FAR ≤ 目标的最大阈值”，我在实现与复核时发现数学上不成立（任何更大阈值也满足约束），改为“满足 FAR 约束的**最小**阈值（即在预算内尽量多接受）”，同步修正 `docs/detailed-design.md`、`docs/report-chapters.md` 与代码/测试。 |
| 验证方式 | 文档落盘并提交：`git log`（2026-12-22 设计文档提交、2026-12-23 数据集优先改动 `2924c42`）；`pytest` 全过；`docs/dataset-sources.md` 列出每个数据源的许可与获取方式；`docs/github-project-research.md` 的 Star 数逐个来自当日 GitHub API 查询。 |
| 产物 | `README.md`、`docs/overall-design.md`、`docs/detailed-design.md`、`docs/github-project-research.md`、`docs/report-chapters.md`、`docs/dataset-sources.md`、`docs/principles-and-action-guide.md` |
| 对应证据 | S08（在 WorkBuddy 界面截取含该提示词、回复与人工纠偏的对话，文件名 `evidence/screenshots/E4_ai_design_S08.png`）；本文件 |

---

## AI-02（实现与测试环节）：校园网下载合成数据受阻 → OpenXLab 流式方案

| 字段 | 内容 |
|---|---|
| 编号 / 时间 | AI-02 · 2026-12-24 晚 |
| 工具/方案 | 方案 A：WorkBuddy 桌面版对话助手 · 大模型 DeepSeek-V4.1-Flash（读写仓库 + 运行本地命令 + 查询曲线） |
| 任务 | 题目要求“用合成样本演示匹配及误判”，但校园网封了 Hugging Face（网关 502）/ hf-mirror（超时）/ Azure（超时），需要把合成数据拿到并跑出真实指标 |
| 我的提示词（真实，节选） | “校园网封锁 Hugging Face / hf-mirror / Azure，SynthFaces 与 DigiFace 数据没到位；现有结果全是真实人脸（CASIA/ORL）+ stub。→ 手机热点跑 scripts\fetch_synthfaces.py，或外网拷 labels.jsonl+train-00000-of-00061.tar 到 data\raw\synthfaces\，或 OpenXLab 注册下载。数据一到我 1 分钟内跑完 synthfaces-asian-40/synthfaces-mixed-80 并补 non_asian/跨族切片现在解决这个功能” |
| AI 回复要点 / 方案 | ① 排查 HF 直链 502 为网关拦截（`--insecure` 也无效）、ModelScope 无 SynthFaces/DigiFace 镜像；② 在 OpenXLab 找到 `OpenDataLab/DigiFace1M` 镜像（匿名 + HTTP Range；数据集 API 用 `OpenDataLab,DigiFace1M` 逗号编码），整包 tar.gz 24.7 GB、首个成员 `subjects_0-1999_72_imgs.zip` 2.94 GB；③ 编写 `scripts/fetch_digiface_openxlab.py`：用 `RangeStream` 只流式读取 tar.gz 前缀（约 2.7 GiB）解出 zip、CRC 校验（`--verify`）、按身份均匀抽 12 张/身份，抽完清理 2.9 GB 中间文件；④ 复用既有 `digiface` 导入器 + `--detector none` 跑 `digiface-1200`。 |
| **我的判断/核验** | 采纳方案并实跑：先看脚本本地模拟测试（本地 HTTP 服务验证 302 + Range + 断点续传，3 条 pytest），再真跑下载并核对产物：120 目录 × 12 张 = 1,440 张、单张 112×112 RGBA、alpha 全 255；`manifest_sha256=a7cfb055…`；评测完成后核对 `metrics.json`/`slices.json`/`identification.json` 与报告中数字一致（FAR 1.50%、FRR 5.96%、AUC 0.9932、灰区 δ=0.08 复核 8.72%）；网页误判画廊抽查 FA/FR 对的人脸与分数。 |
| 实测输出 | 下载 12m09s（4.0–7.6 MiB/s，CRC 全过）；评测 16m05s；`artifacts/runs/digiface-1200/` 全产物；报告表 6-8b / 6-9b / 6-9c。 |
| 验证方式 | `pytest`（137 passed，含新增 3+5 条测试及后续 Stress/R100 用例）；`ruff check`/`format --check`；`python -m facesynth validate --manifest data/raw/digiface/manifest.json`；GitHub Actions CI 在 PR #11 上绿（run 51608496037）。 |
| 产物/提交 | `scripts/fetch_digiface_openxlab.py`、`apps/api/facesynth/eval/sweep.py`、`docs/report-chapters.md` 附一-b、`docs/implementation-status.md` §0-a-3；提交 `1e7e9e4`、`f514b0d`、PR #11（合并 `386e3f8`） |
| 对应证据 | S09（截取包含该提示词/AI 方案/验证结论的对话）、S13/S14（误判画廊与评测总览截图 `gallery-digiface1200.png`、`overview-digiface1200.png`） |

---

## AI 协作分工与留痕索引（写报告第 7 章时可直接引用）

| 环节 | AI 做的事 | 人做的事 | 可复核痕迹 |
|---|---|---|---|
| 调研/设计 | 检索 36 个 GitHub 项目并排 Star、起草设计文档与数据许可说明 | 给定任务书约束；否决“自生成数据”；纠正阈值方向；确认数据/许可边界 | `docs/github-project-research.md`、提交 `2924c42`、`docs/detailed-design.md` 修订记录 |
| 实现 | 写 KC-1 模块、导入器、ArcFace 适配、API/UI、scripts 与测试 | 评审 diff、运行 pytest/ruff、本机真实数据实跑、决定取舍（如 mono 架构、跳过对比模型） | 源码与 `apps/api/tests/`、提交历史、`docs/implementation-status.md` |
| 测试/排错 | 定位 502/证书错误、镜像源切换（ModelScope CASIA、OpenXLab DigiFace）、修诊断 bug | 运行命令并贴回真实输出；核对产物与报告数字；决定是否继续等待/换路 | 对话回执、`artifacts/runs/`（本机，不进 Git）、PR #11 CI |
| 交付 | 生成报告表格、界面截图、证据清单与命令文档 | 最终确认、课堂答辩解释 | `docs/report-chapters.md`、`evidence/`、GitHub Issues #1–#10 |

## 截图清单（S08 / S09 已于 2026-12-26 归档）

1. 2026-12-26 归档：`evidence/screenshots/E4_ai_design_S08.png`（设计环节：缺陷判定拆解 + 合成数据选型两轮问答及两张整理表）；分片在 `evidence/screenshots/ai_dialogue/s08_design_*.png`。
2. 2026-12-26 归档：`evidence/screenshots/E4_ai_test_S09.png`（实现/测试环节：KC-1 实现与测试清单 + digiface-1200 指标核对与误判定位两轮问答）；分片在 `evidence/screenshots/ai_dialogue/s09_test_*.png`。
3. 决策记录表渲染页：`E4_ai_records_S10.png`（已有）。

> 以上三张截图须包含：工具界面、模型名称（可遮挡账号）、时间、提示词与回复要点；不要用修图或伪造时间。
