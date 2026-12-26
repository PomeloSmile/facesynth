# 实现状态（v1.0.0：交付版）

> 更新：2026-12-26  
> 对应版本：v1.0.0（课程实训交付版；v0.3.0 为 M3 里程碑，v1.0.0 补齐交付文档、复跑记录与 GitHub 同步）  
> 原则：stub 管线只验证工程链路，**不得**把它的指标写进报告第 6 章。真实数据/模型的运行数字以 `artifacts/runs/<run_id>/metrics.json` 为准。

## 0-a-8. 最终同步与质量补强（2026-12-26）

GitHub 链路恢复后完成收尾，并补了两项此前列为局限的质量证据：

| 项 | 结果 | 证据 |
|---|---|---|
| GitHub 推送与发布 | 本地 `main` 推送到远端（含交付文档、S08/S09 截图、最终报告）；`v1.0.0` 标签移到交付提交并推送；**Release v1.0.0 已发布** | `evidence/github-state.md`；`evidence/screenshots/E6_github_release_v100.png` |
| Issue / PR / 里程碑 | #10 关闭并留完成说明；#9 关闭并留收尾说明；PR #11 提交作者审查意见（`pullrequestreview-6512540785`）；M1–M4 全部关闭并补 due date | `evidence/screenshots/E2_github_milestones.png`、`E3_github_issues.png`、`E5_github_pr11_review.png` |
| Projects 看板 | 令牌仅有 `repo`/`user`/`workflow`，`createProjectV2` 返回 `INSUFFICIENT_SCOPES`，未能经 API 创建；以 `docs/board.md` 三列镜像 + Milestones/Issues 状态呈现 | `docs/board.md`；`docs/progress.md` §4 |
| 测试覆盖率 | `pytest-cov` 接入 `dev` 依赖与 CI：总覆盖率 **85%**（2,893 语句 / 440 未命中）；`domain` 93–98%、`eval` 85–97%、`store` 86%、`ml/quality` 97%、`ml/arcface` 24%（真实权重路径由 model-smoke 覆盖） | `evidence/coverage-v1.0.0.txt`；`pyproject.toml`；`.github/workflows/ci.yml` |
| 异常用例实跑 | 从 137 条测试中筛出 42 条异常/边界用例单独执行：**42 passed in 7.62s** | `evidence/ai-test-review-run.txt`；`docs/ai-test-review.md` |
| 同题双模型对比 | 同一提示词：DeepSeek-V4.1-Flash 12.93 s 三点准确；本机 Ollama `deepseek-r1:8b` 91.34 s（eval_count 527），两点存在概念混淆（标定≠训练、划分理由漏泄漏） | `evidence/ai-model-comparison.md`；`evidence/ai-model-comparison/` |
| 远端克隆复跑 | 从 GitHub 远端 `v1.0.0` 标签克隆到新目录重跑 `casia-hf-mini`，指标与入库 run 逐项相等 | `evidence/replay-v1.0.0-remote.txt` |
| 已补 / 仍待 | 已补（2026-12-26）：① 模型名界面截图 `evidence/screenshots/E4_workbuddy_model_name.png`（底部选择器显示 DeepSeek-V4.1-Flash）与放大图，已作为图7-20、图7-21 嵌入报告；② 第二工具实跑：Claude Code CLI 2.1.346 只读核查 58.49 s（`evidence/ai-tool-comparison.md`；原计划 VS Code + CodeBuddy 未安装）。仍待：GitHub Projects 看板（令牌缺 `project` 权限） | `docs/progress.md` §5 |

---

## 0-a-7. v1.0.0 交付补全（2026-12-25）

任务书新增要求（AI 工具/智能体/大模型选择、人机分工、项目管理、系统设计、开发管理、质量控制、项目交付、现场答辩验证）逐项补齐，全部有仓库内材料：

| 项目 | 交付物 | 说明 |
|---|---|---|
| 进度与偏差 | `docs/progress.md` | M1–M4 计划（任务书模板 10.12–10.23）vs 实际（2026-12-22～12-25）、偏差、阻碍与应对、剩余人工项 |
| 代码审查与质量 | `docs/code-review.md` | 12 项审查清单、6 个发现并修复的问题、40+ 异常用例清单、137 条回归、结果回算表、局限 |
| 看板 | `docs/board.md` | Todo / In progress / Done 三列镜像；GitHub Projects 因令牌缺 `project` 权限未创建（见 §0-a-8） |
| 设计精简版与差异 | `docs/overall-design-brief.md`、`docs/detailed-design-brief.md`、`docs/design-vs-implementation.md` | 计划 vs 实现逐条对齐（SCRFD、ECharts、DuckDB、8 表、跨家族模型等未实现项如实登记） |
| 答辩准备 | `docs/defense-prep.md` | 现场答辩 5 问成稿 + 现场改需求演练（target-far 0.001 重跑 8.6 s，τ 0.277389→0.428324；margin 0.15 使 ORL 未知误识 17.50%→1.67%） |
| AI 工具/模型 | `evidence/ai-collaboration.md` §0-A/B/C；报告表 15 | 实际模型 **DeepSeek-V4.1-Flash**；工具四维对比（含成本/耗时）；智能体职责/权限/人工审批；12-26 补做与 `deepseek-r1:8b` 的同题对比（`evidence/ai-model-comparison.md`） |
| 版本与复跑 | 标签 `v1.0.0`；`evidence/replay-v1.0.0.txt` | 全新目录克隆、新建 venv 安装 `.[ml]`、复制公开数据与权重后复跑 `casia-hf-mini`，τ/δ/FAR/FRR/AUC/EER 与 2026-12-23 入库 run 完全一致（`ALL_EQUAL = True`） |
| 报告更新 | `docs/实训报告_基于深度学习的人脸识别系统.docx` | 测试数 125→137、表 15 模型名、新增表 17–20（偏差/质量控制/交付/答辩）、修正“第二主干与 Stress-240 未完成”的过时表述 |
| 同步脚本 | `scripts/sync_github_finalize.py` | 网络可达时：关闭 #10、评论 #9、PR #11 追加作者审查意见、更新里程碑 due date 并关闭 M1–M3、创建 Projects 看板、发布 Release v1.0.0 |

**演练新增运行**：`casia-hf-mini-far0001`（target-far 0.001，τ=0.428324，8.6 s）、`casia-hf-mini-margin015`（margin 0.15）。两者产物在 `artifacts/runs/`（不入 Git）。

**报告格式对齐模板（2026-12-26）**：按 `实训报告模板.doc` 的格式说明调整——A4、四边 2 cm（左侧装订）；结构为封面 → 目录 → 七个部分（一、实训时间 … 七、指导教师评阅（手写），章标题与模板一致，删去模板没有的摘要页）；目录域与正文标题一致（正文自动更新）；四、实训内容下按 4.1 / 4.1.1 点号分级编号（第三级后不加点）；正文小四宋体 + Times New Roman、1.5 倍行距、首行缩进 2 字符、两端对齐；21 张三线表；图表按章编号；参考文献 GB/T 7714-2015。姓名张传宇、学号 2023102481、AMD Ryzen 7 6800H / 15.2 GB / RTX 3060 Laptop 6 GB 已回填，报告无占位符。

**S08/S09 已归档（2026-12-26）**：`evidence/screenshots/E4_ai_design_S08.png`（设计对话：缺陷判定拆解 + 合成数据选型，1200×8012）与 `evidence/screenshots/E4_ai_test_S09.png`（实现/测试对话：KC-1 清单 + 指标核对与误判定位，1200×8206），17 张分片与 2 张整理表在 `evidence/screenshots/ai_dialogue/`；报告按顺序完整嵌入 S08/S09 共 18 张图（图7-2 至图7-19，含 2 张整理表）。仍只提示：若要求两工具各真实使用一次，需在 VS Code + CodeBuddy 补跑一轮（方案 B 未实际调用，已在报告如实说明）。

## 0-a-6. 前端界面改为「印花集（Printstream）」风格（2026-12-25 00:22，替换 CS2 深色版）

- 用户先要 Claude 风、再改 CS2 深色、最后定为 **印花集（Printstream）**：珍珠白纸面（`#e9e9e6` 底 + 白色渐变面板）、黑色油墨线条（1px `#111` 描边、黑底反白表头）、品红 `#e4007f` 点缀（第三个品牌斜条、标签方块、badge.bad、τ 游标、τ−δ 虚线）、顶边 4px CMYK 印刷色标条（`body::before` repeating-linear-gradient：青/品红/黄/黑）、角部裁切标记（composer 四角 8 段渐变 L 形 marks）、右上角半调网点（radial-gradient 8px 栅格）、卡片顶部黑-品红分段色条、hover 硬投影 `4-5px 4-5px 0`。
- 功能与字段不变；`App.vue` 的 `<style>` 整段替换（约 700 行），`index.html` 主题色改白 + 新 favicon（白底黑条 + 品红第三根）；`apps/web/README.md` 同步描述与变量名（`--ink`、`--accent`、`--bg`、`--line`）。`npm run build` 通过（CSS 13.07 kB / JS 90 kB）。
- `docs/ui-preview/` 8 张预览再次用新皮肤重拍，实训报告 docx 重生成（图 1–4 为印花集界面）。

## 0-a-5. 前端界面改版为 CS2 风格 + 补拍证据截图（2026-12-25 凌晨）

- **UI 改版**（`apps/web/src/App.vue`、`index.html`、`README.md`）：由原来的浅色卡片式改为 **CS2（Counter-Strike 2）风格**——深色战术面板（`#0e1012` 底 + 橙 `#f0a21c` / 钢蓝 `#5e9ed6` 点缀）、顶部 sticky 导航（品牌斜条标记 + 四个大写标签 + 右侧 RUN 选择器与 STUB 标签）、斜切角按钮与徽章（`clip-path`）、HUD 四角括号的比对面板、菱形分数游标与红-橙-绿刻度条、等宽数字与大写小标题。功能与字段不变（总览 / 比对与识别 / 误判画廊 / 复核记录），`npm run build` 通过（CSS 12.5 kB / JS 90 kB gzip 34 kB）。
- **预览截图全部用新 UI 重拍**：`docs/ui-preview/` 的 8 张（overview/gallery × digiface1200、casia500、orl40、stub）已覆盖替换；实训报告 docx 里的图 1–4 随之重生成。
- **补拍 GitHub 证据**（`evidence/screenshots/`）：`E1_github_commits.png`（提交历史）、`E2_github_overall_design.png`（GitHub 渲染总体设计）、`E2_github_detailed_design.png`（详细设计）、`E5_github_pr11_files.png`（PR #11 Files changed）；另把 `evidence/ai-collaboration.md` 渲染为 HTML 截图存为 `E4_ai_records_S10.png`（S10 两次决策记录页）。
- **补记（2026-12-26）**：S08/S09 对话截图已归档并完整嵌入报告（图7-2–图7-19，共 18 张）；跨家族模型（InceptionResnetV1/Dlib）仍未适配（见 `docs/design-vs-implementation.md`）；另补做了同题双模型对比（DeepSeek-V4.1-Flash vs 本机 `deepseek-r1:8b`，`evidence/ai-model-comparison.md`）。

## 0-a-4. Stress-240 退化因子、第二对比模型与 CI 真模型冒烟（2026-12-24 深夜）

- **Stress-240**：新增 `dataset/stress.py`（8 个确定性退化：blur/jpeg/dark/bright/occlusion/lowres/rotate/noise；每测试身份取 index=中位的一张原图）与 `eval/stress.py`（对同身份其余原图取 max 作对本人分数、对其他身份取 max 作 top-impostor，阈值沿用 run 的冻结 τ/δ，不重调），CLI `python -m facesynth stress --run-id <id> [--model path] [--factors ...] [--json]`，产物 `artifacts/runs/<run_id>/stress.json` + `stress_probes/<factor>/*.png`（按 run 目录 artifact 忽略，不入 Git）。新增 `tests/unit/test_stress.py` 12 条测试（退化确定性/尺寸/异常因子、生成计数与 calib 跳过、冻结阈值三态、排除源图、baseline）。
  - digiface-1200（30 身份×8=240 探针）：基线 gallery-max 0.6902 / 单模板 0.4990，单模板 FRR 10.00%；退化后单模板 FRR：lowres 33.33% > jpeg/noise/rotate 23.33% > blur 20.00% > occlusion 13.33% > dark/bright 10.00%；平均分下降排序 lowres −0.168 > jpeg −0.127 > noise −0.108 > blur −0.065 > rotate −0.061 > occlusion −0.058 > dark −0.011 > bright −0.002。
  - casia-hf-500（90 身份×8=720 探针）与 orl-40（8×8=64）：同序下降但 FRR 全 0（受控对齐，阈值余量大）。
- **第二对比模型**：`ml/factory.py` 新增 `arcface_r100`（别名 glintr100），`ArcFaceOnnxEmbedder` 支持 `model_id/note` 覆盖；`scripts/fetch_glintr100.py` 从 ModelScope 拉 glintr100.onnx（260,665,334 B，sha256 4ab1d643…）；`models.lock.json` 增加 `comparison_models`。同协议评测：
  - `digiface-1200-r100`：τ=0.315504（δ=0.08），测试 FAR 1.44% / FRR 5.00%，AUC 0.9947 / EER 3.43%，TAR@FAR=1% 94.14%，复核 7.82%，1:N Rank-1 95.76%，未知误识 18.33%，耗时 15m56s（R50：1.50%/5.96%、0.9932/3.59%、92.83%、8.72%、94.24%、16.67%、16m05s）——方向一致、幅度 0.1–0.7pp，瓶颈在数据域而非主干容量。
  - `orl-40-r100`：τ=0.195580，FAR 0% / FRR 0% / AUC 1.0，1:N 未知误识 9.17%（R50 17.50%）。
- **CI 真模型任务**：新增 `.github/workflows/model-smoke.yml`（workflow_dispatch + push paths 触发）与 `scripts/model_smoke.py`（两张程序化纹理图走真实 ONNX 推理，校验 512 维/L2 归一/确定性/有限值/sha256；**只证明推理接线，不声称精度**）。本机对 R50 与 R100 均输出 `model-smoke OK ... dim=512 norm=1.000000 deterministic=True`。
- **测试**：`pytest` 137 passed；ruff/format 通过；`npm run build` 不变。
- **CI 实测（2026-12-24 23:45 +08:00，commit 62609ab）**：`ci` run 51617648545 success（python：ruff + pytest 137；web：npm ci + build）；`model-smoke` run 51617648682 success（48s；日志 `models/buffalo_l/w600k_r50.onnx: OK`、`model-smoke OK: model_id=arcface_r50 dim=512 norm=1.000000 deterministic=True finite=True cosine(p0,p1)=0.9474`）；截图 `evidence/screenshots/E6_github_ci_modelsmoke.png`。README/CHANGELOG 已记录。
- **GitHub 网页截图补拍**：2026-12-24 23:25–23:30 网关于该时段可访问 github.com，已补 6 张（仓库首页、Milestones、Issues、PR #11、CI（PR 触发）、Release v0.3.0）+ model-smoke 运行页 1 张；清单见 `evidence/README.md` §8。S08/S09/S10（AI 对话与决策记录页）仍需在 WorkBuddy 界面自行截取。

## 0-a-3. 合成样本首次实测：DigiFace-1M via OpenXLab（run `digiface-1200`，2026-12-24 晚）

题目原话"用合成样本演示匹配及误判"已闭环。数据来自 **OpenXLab 国内镜像**（匿名 + Range，解决校园网封锁 HF/Azure）：
- 数据集 `OpenDataLab/DigiFace1M`，解析地址 `https://openxlab.org.cn/datasets/resolve/5523/main/raw/DigiFace1M.tar.gz`（整包 24,669,205,185 B；tar 首个成员 `DigiFace1M/subjects_0-1999_72_imgs.zip` = 2,938,553,163 B，2,000 身份 × 72 张 112×112 RGBA PNG）。
- 新增 `scripts/fetch_digiface_openxlab.py`（标准库，流式读 tar.gz 前缀 + Range 续传）：`--verify` 实测 **12m09s**（下载 4.0–7.6 MiB/s，约 2.7 GiB 走完即停；CRC 全过；抽 120 身份 × 12 张均匀抽样 = 1,440 张，32 MB，落到 `data/raw/digiface/<id>/00..11.png`；中间 zip/part 已删）。3 条单测（`tests/unit/test_fetch_digiface_script.py`）。

| 项 | 内容 |
|---|---|
| 清单 `digiface-1200-v1` | 120 身份 = 70 标定 + 30 测试 + 20 未知；1,440 张（840 / 360 / 240）；sha `a7cfb055…`；`ethnicity=unspecified`（DigiFace 无族裔标注）；`--detector none`（112×112 已对齐、alpha 全 255） |
| 标定（目标 FAR 1%） | 70 身份（4,620 同人 / 347,760 异人）→ **τ=0.292715**（达成 FAR 1.00%、FRR 5.87%）；**δ=0.08**（首次出现非零灰区！τ_lo=0.212715，标定复核率 6.78%） |
| 测试 30 身份（1,980 同人 / 62,640 异人） | **FAR 1.50%（942 FA）**、**FRR 5.96%（118 = 38 硬拒 + 80 复核）**、自动 FAR 1.65% / 自动 FRR 2.00%、AUC **0.9932**、EER 3.59%、准确率 0.9836、TAR@FAR=1% 92.83%、TAR@FAR=10% 98.08%；灰区复核 **5,634 对（8.72%）**，自动覆盖率 91.28% |
| 分数与误判形态 | 同人平均 0.5364（最低 0.0131）、异人平均 0.1119（最高 0.4334），分布重叠；942 FA 分布 134 组身份对（最高一组 47 对，30/30 身份均涉及；分数 0.2928–0.4334 中位 0.3170）；38 FR 集中 9 个身份（`digiface_72` 11、`digiface_11` 10、`digiface_75` 7；分数 0.0131–0.2110） |
| 身份级 bootstrap（1000 次） | FAR 95% CI [0.75%, 2.53%]；FRR CI [2.83%, 9.95%] |
| 切片 | 全 `unspecified`：同人 1,980 FRR 5.96%（auto 2.00%）复核 4.04%；异人 62,640 FAR 1.50%（auto 1.65%）复核 8.87%；`asian`/`non_asian`/跨族 `n_pairs=0` |
| 1:N（margin 0.05） | 库 100；已知探针 330：正确 295（89.39%）/ 误识 6（1.82%）/ 复核 28（8.48%）/ 未识 1（0.30%）；未知探针 240：误识 40（16.67%）/ 复核 190（79.17%）/ 未识 10（4.17%）；Rank-1 94.24%、Rank-5 99.09%、open-set 准确率 51.75% |
| margin 扫描（已做成 CLI：`python -m facesynth sweep-margin --run-id digiface-1200`；产物 `artifacts/runs/digiface-1200/margin_sweep.json`） | 0.03 / 0.05 / 0.08 / 0.10 / 0.12 / 0.15 / 0.20 → 未知误识 27.9% / 16.7% / 8.75% / 3.75% / 2.92% / 0.83% / 0%；已知识别率 91.2% / 89.4% / 87.6% / 84.9% / 80.0% / 72.4% / 61.2%（margin 0.08 起已知误识 0→0.3%） |
| 耗时 | 16m05s（1,440 张 ArcFace R50 CPU + 65 万对打分；对比 CASIA 2,000 张 33m45s，本次无 Haar 检测更快） |
| 文件/截图 | `docs/report-chapters.md` 表 6-8b / 6-9b / 6-9c + 写法示例；`docs/ui-preview/overview-digiface1200.png`、`gallery-digiface1200.png`（真实合成人脸对的 FA 画廊） |
| 价值 | 第一次让**灰区 δ>0 生效**并把误判形态完整展示：CASIA（对齐受控）AUC=1.0、δ=0；DigiFace 近距渲染+姿态/配饰/遮挡变化导致分数重叠 → 就是"匹配会错在哪"的直接演示；FA/FR 可在网页逐对复核 |
| 仍缺 | DigiFace **无族裔标注**，无 `non_asian`/跨族异人对（表 6-8 后两行仍空）；带族裔的 SynthFaces、RFW 仍受外网封锁未下（ModelScope 无其镜像） |

## 0-a-2. 亚洲真实人脸首次实测：CASIA-FaceV5 HF（2026-12-24 凌晨）

数据：`data\raw\casia_hf`（Clean & Augmented CASIA-FaceV5，ModelScope 镜像 zip 138 MB 下载；500 身份 × 5 张基础图 112×112；增强副本由导入器排除；全部 `asian`）。
模型：`models/buffalo_l/w600k_r50.onnx`（sha256 `4c06341c…c619e43`，未变）。

| 项 | 内容 |
|---|---|
| 运行 `casia-hf-mini` | 24 身份（16 已知 + 8 未知）× 5 张 = 120 张；τ=0.277389（标定 FAR 0.970%）；测试 4 身份（40 同人 / 150 异人）：FAR 0%、FRR 0%、AUC 1.0、复核 0；1:N 已知 16/16 识别、未知 0 误识；耗时数十秒 |
| 运行 `casia-hf-500`（正式） | 300 已知 + 100 未知 × 5 张 = 2,000 张；标定 210 身份（2,100 同人 / 548,625 异人）→ **τ=0.259592**（达成 FAR 1.000%、FRR 0%）；测试 90 身份（900 同人 / 100,125 异人）：**FAR 0.94%（946 对，bootstrap 95% CI [0.57%, 1.43%]）、FRR 0%（0/900）、AUC 1.0000、EER 0、准确率 0.9906、复核率 0%**；同人平均分 0.7703（最低 0.5101）、异人平均分 0.0538（最高 0.4375）；FA 分散在 209 组身份对（最高 22 对）、涉及 78/90 测试身份 |
| 亚洲切片 | 全部身份 `asian`；`genuine_asian` 900 对 FRR 0%、`impostor_within_asian` 100,125 对 FAR 0.94%、AUC 1.0、TAR@FAR=1% 100%（阈值 0.5101）；`non_asian` / 跨族 `n_pairs=0` |
| 1:N 开集（`casia-hf-500`，margin 0.05） | 注册库 300；已知探针 360 全部正确（Rank-1 100%、误识 0）；未知探针 500：**误识 112（22.40%）**、复核 266（53.20%）、未识别 122（24.40%）；开集准确率 41.86% |
| margin 扫描（同 embeddings、同 τ，写入 `artifacts/runs/casia-hf-500/margin_sweep.json`） | margin 0.03 / 0.05 / 0.08 / 0.10 / 0.12 / 0.15 对应未知误识率 36.8% / 22.4% / 7.8% / 4.8% / 2.2% / 1.4%，已知识别率保持 100%；margin 0.20 时 0.8% 误识但已知识别率降到 99.72%（1 漏识） |
| 耗时（本机 CPU） | `casia-hf-500` 实测 **33m45s**（2,000 张 ArcFace R50 推理 + 65 万对打分 + 1:N）；`casia-hf-mini` 数十秒。后续可用 `--detector none`（CASIA 已对齐 112×112）或缓存 embeddings 提速 |
| 文档与截图 | `docs/report-chapters.md` 表 6-8 / 6-9 / 6-9a 实测值；`docs/ui-preview/overview-casia500.png`、`gallery-casia500.png`（serve 8000 端口） |
| 局限 | CASIA-FaceV5 为 500 名中国受试者受控采集、112×112 已对齐、5 张/人 → AUC=1.0、τ 偏低（0.2596），属"偏易"数据集；无 `non_asian` / 跨族子集，不能当族裔公平性结论；`delta=0`（标定集 FRR=0，灰区预算未触发）；1:N 未知误识 22.4% 是 1:1 阈值外推到开集识别的真实风险 |
| 仍缺 | "合成样本演示匹配及误判"的实跑：SynthFaces（HF 502 网关）与 DigiFace-1M（Azure 超时）在本校园网均不可达（无系统代理，hf-mirror 也超时）；待手机热点、外网机器拷贝或 OpenXLab 镜像（需注册）补齐；LFW、RFW 未下 |

## 0-a. v0.2.2 增量（ORL 真实人脸首次实测，2026-12-23）

本地真实数据：`E:\ShiXun\deeplearn\shuju\02ae2-main\train_faces\train_faces`（AT&T/ORL，40 身份 × 10 张，92×112 灰度 PGM）。
权重：`models/buffalo_l/w600k_r50.onnx`（174,383,860 B，SHA256 `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43`，经 ModelScope 镜像下载，`models.lock.json` 已记录）。

| 项 | 内容 |
|---|---|
| 数据源 | 新增 `att_orl`（identity_folder；`.pgm` 加入导入扩展名）；预设 `orl-40`（28 已知 + 12 未知）与 `orl-mini` |
| 评测参数 | `--model arcface_r50 --model-path models/buffalo_l/w600k_r50.onnx --detector none --target-far 0.01` |
| 运行 `orl-40` | 标定 20 身份（900 同人 / 19,000 异人）→ τ=0.171781（达成 FAR 1.00%）；测试 8 身份（360 / 2,800）：**FAR 0.64%（18 FA）、FRR 0%（0/360）、AUC 1.0000、EER 0、准确率 0.9943、复核率 0**；同人平均分 0.7458（min 0.3493），异人平均分 0.0188（max 0.2283）；18 个 FA 集中在 5 组相似身份：28↔37(8)、25↔38(4)、22↔25(3)、36↔38(2)、09↔22(1) |
| 运行 `orl-40-margin` | 同数据同 τ，仅 `--margin 0.15`：1:N 未知探针误识率 **17.50% → 1.67%**（21/120 → 2/120），未知复核率 30.0% → 45.8%，已知探针识别率保持 100%（72/72） |
| 1:N（`orl-40`，margin 0.05） | 注册库 28 身份；已知探针 72、未知探针 120；Rank-1/Rank-5 100%；已知识别率 100%、误识 0；未知误识 17.5%（21：01→38 ×10、34→32 ×4、04→38 ×3 等）、复核 30.0%、未识别 52.5% |
| 代码改动 | `att_orl` 注册表项；`.pgm` 导入；`eval --detector auto\|center\|none`；`eval --out` 默认 `artifacts/runs/<run-id>`；API 将 `.pgm` 也转码 PNG；Web 支持 `?run=<run_id>`；ONNX 日志级别调到 ERROR 消除 batch 形状告警 |
| 截图 | `docs/ui-preview/overview-orl40.png`、`gallery-orl40.png`（真实人脸误接受画廊） |
| 局限 | ORL 仅 40 人、灰度 92×112、1992 年受控采集；无民族标注，切片全部 `unspecified`，不能替代 CASIA-HF/RFW 作亚洲切片结论；τ 很小（0.17）说明 ORL 与 ArcFace 训练域差异大，分数尺度不可与 LFW 直接比较 |

### 0-a-1. 下载排障工具（2026-12-23 晚）

用户端 `hf download` 报 `[SSL: CERTIFICATE_VERIFY_FAILED] ... unable to get local issuer certificate`（TLS 校验失败，非命令写错；同时 `--include "labels.jsonl" "data/..."` 的第二个文件被当成位置参数，实际只请求了 tar）。新增 `scripts/fetch_synthfaces.py`（仅标准库）：
- 依次尝试 `huggingface.co` → `hf-mirror.com`，支持 Range 断点续传（1 GB 分卷中断不用重下）与 416 已完整判断；
- SSL 失败时用不校验证书的方式探测并打印服务器实际证书 subject/issuer，区分“校园网/杀软拦截”与“缺 CA”；
- 选项：`--endpoint`、`--cafile <pem>`、`--insecure`（最后手段）、`--quiet`；
- 单测 `tests/unit/test_fetch_script.py`（4 条：URL 形状、镜像回落、insecure 上下文、全部失败报错）；本地 HTTP 服务手工验证了续传（Range 206）与已完整文件（416）。

## 0. v0.2.1 增量（真实人脸数据集优先，2026-12-23）

> 用户明确要求：自行搜索真实人脸数据集，不自行生成数据。本轮把默认路径从 SynthFaces 换成真实公开数据集。

| 项 | 内容 | 测试 |
|---|---|---|
| 数据源注册表 | 新增 `casia_facev5_hf`（HF 镜像，500 身份，112×112，~138 MB，默认亚洲主源）、`lfw`（真实通用基准）、`agedb`、`celeba`、`afad`（后三者 reference-only）；共 13 个源 | `tests/unit/test_registry.py` |
| CASIA-HF 导入器 | `dataset/builders.py::_import_casia_hf`：只匹配 `\d+_[0-4]\.(jpg|jpeg|png)` 基础图，忽略 `_blured/_flip/_rotated` 等增强副本；支持解压多一层 `Cleaned_CASIA_FaceV5/`；`selection.augmented_images_excluded` 记录排除数 | `test_casia_hf_uses_only_base_images_not_augmented_copies`、`test_casia_hf_handles_nested_extracted_folder`、`test_casia_hf_requires_real_face_opt_in` |
| LFW 导入 | 复用 `identity_folder` 导入器，自动过滤只有 1 张图的身份（5,749 → 1,680 可用）；预设 `lfw-verify-200` / `lfw-mini` | `test_lfw_import_skips_single_image_identities_and_needs_opt_in` |
| 预设 | `casia-hf-500`（300 已知 + 100 未知 × 5 = 2,000 张；标定 210/测试 90 身份）、`casia-hf-mini`（16 + 8 × 5 = 120 张） | 同上 |
| 文档 | `docs/dataset-sources.md`（真实优先三梯队，下载命令）、`docs/asian-dataset-design.md`（§0 修订、§2 表、§3 预设、§6 命令、§7 合规）、README §0/§6.1/§9.2、`docs/operating-manual.md` §13 | — |

**为什么只用基础图**：CASIA HF 镜像每身份 65 张 = 5 张原图 + 60 张增强副本。增强副本与原图高度相似，若混入探针会使同人对分数虚高、掩盖真实误拒；因此导入器只取 `NNN_0..4.jpg`，并在 manifest 记录被排除的增强图数量。**stub 彩色色块仍只用于 CI 测试夹具，不是数据集，不进入报告；项目代码不生成人脸。**

**未完成**：真实数据与 ArcFace 权重在本环境仍无法下载（代理封锁 HF/GitHub），所以 `casia-hf-*`、`lfw-*`、`rfw-*` 的真实指标仍为空；AgeDB/CelebA 的导入器（布局/CSV 适配）未实现；AFAD/FairFace 仅属性级参考。

## 1. 本轮（v0.2）新增

| 模块 | 文件 | 内容 | 测试 |
|---|---|---|---|
| 数据源注册表 | `dataset/registry.py` | 8 个数据源：SynthFaces（合成亚洲主源）、DigiFace-1M、RFW、CASIA-FaceV5、CASIA-WebFace、Asian-Celeb、FairFace、SynthPar-Zero；含规模、许可、链接、预设、`real_faces` 门控；`normalize_ethnicity` | `tests/unit/test_registry.py` |
| 导入器 | `dataset/builders.py` | `synthfaces_tar`（Hugging Face tar 分卷 + labels.jsonl，tar 内 JSON 回退）、`identity_folder`（CASIA/DigiFace 等）、`rfw_dir`（四族目录）；身份级采样、民族映射、sha256、真实人脸门控 | `tests/integration/test_importers.py` |
| 民族切片 | `eval/slices.py` | 7 类 pair 切片；固定 τ 下按 asian / non_asian / 跨族异人对汇总，同时给 conservative 与 auto 口径 | `tests/unit/test_slices.py` |
| 1:N 识别评测 | `eval/identification.py` | 画廊=已知身份首图；已知探针=测试身份其余图；未知探针=unknown 身份；Rank-1/5、识别/误识/复核率、未知误识率；错误探针清单 | `tests/unit/test_identification.py` |
| 成对抽样 | `eval/pairs.py` | `max_impostor_pairs` 确定性抽样（仅异人对，同人对不变） | `tests/unit/test_pairs_sampling.py` |
| 真实模型 | `ml/arcface.py`、`ml/factory.py` | ArcFace R50 ONNX（`w600k_r50.onnx`）CPU 推理、批量、L2 归一化、sha256 锁定；`stub`/`arcface_r50` 工厂 | 由 `test_preprocess.py` + 手动实跑覆盖 |
| 预处理与质量 | `ml/preprocess.py`、`ml/quality.py` | RGB 读图、Haar/中心裁剪（记录方法）、112×112 `(x−127.5)/127.5` NCHW；亮度/模糊/分辨率软标志 | `tests/unit/test_preprocess.py` |
| 评测管线 v2 | `eval/runner.py`、`eval/artifacts.py` | NumPy 向量化打分、切片与识别写入 metrics、`embeddings.npy`、`slices.json`、`identification.json`、run.json 记录 data_root/manifest_path | `tests/integration/test_stub_pipeline.py`、`test_importers.py::test_imported_asian_manifest_...` |
| 复核存储 | `store/reviews.py` | SQLite `reviews` 表（upsert、列表、汇总；三种结论 confirmed_error / false_alarm / inconclusive） | `tests/integration/test_api.py` |
| 完整 API | `api/app.py` | `/health`、`/api/v1/meta`、`/datasets`、`/runs`、`/runs/{id}`、`/runs/{id}/images[/{image_id}]`、`/errors`、`/identification`、`POST /verify`、`POST /identify`、`GET/POST /reviews`；可选挂载 `apps/web/dist` 到 `/app` | `tests/integration/test_api.py` |
| 前端页面 | `apps/web/src/App.vue`、`api.ts` | 评测总览（指标卡 + 民族切片 + 1:N）、比对与识别（选图/分数标尺/三态/候选）、误判画廊（FA/FR/REVIEW + 复核按钮）、复核记录 | `npm run build` 通过 |
| CLI | `cli.py` | 新增 `datasets`、`import`、`serve`；`eval` 支持 `--model/--model-path/--data-root/--margin/--max-impostor-pairs/--skip-slices/--skip-identification/--target-far`（默认随模型） | 冒烟 + `test_stub_pipeline.py::test_cli_smoke` |
| 模型脚本 | `scripts/fetch_models.py` | 下载官方 buffalo_l.zip、解出 `w600k_r50.onnx`、写 `models.lock.json`（sha256/URL/时间） | `--dry-run` |

## 2. 仍待补齐（M3 收尾 / M4）

- **真实数据实跑**：本会话网络无法直连 Hugging Face / GitHub，SynthFaces 与 ArcFace 权重尚未在本机下载；`synthfaces-asian-1200`、RFW-Asian、CASIA-FaceV5 的指标均为空，需在有网环境按 `docs/asian-dataset-design.md` §6 跑一次并回填报告。
- **第二对比模型**：InceptionResnetV1（facenet-pytorch）与 Dlib 128 维适配器未写；当前只有 ArcFace + stub。
- **Stress-240 退化集**：质量标志已有，但离线评测尚未把退化因子纳入切片；可按剩余时间做。
- **检测器升级**：离线默认只有 OpenCV 4.x Haar + 中心裁剪；SCRFD/RetinaFace 检测与 5 点对齐未接入（需要额外 ONNX 模型）。
- **模型对比页、ROC 曲线图、审计表**：前端目前是指标表 + 切片表 + 画廊，没有 ECharts 曲线；数据库只有 reviews 一张表（其余仍为文件产物）。
- **CI 真模型任务**：`.github/workflows/ci.yml` 仍只跑 stub/单测/前端构建；`integration-model` 与 e2e 未启用。

## 3. 当前可运行命令（v0.2）

```bash
# 在 facesynth/ 下；Windows 下把 python 换成本地 .venv/Scripts/python.exe
python -m pip install -e ".[dev,ml,api]"
python -m facesynth datasets                      # 看数据源、许可、预设
python -m facesynth synth --preset stub-mini --out data/stub-mini --seed 7
python -m facesynth validate --manifest data/stub-mini/manifest.json
python -m facesynth eval --manifest data/stub-mini/manifest.json --out artifacts/runs/demo \
  --target-far 0.2 --bootstrap 500 --run-id stub-demo
# 导入亚洲人脸（示例：SynthFaces mini）
python -m facesynth import --source synthfaces --root data/raw/synthfaces \
  --out data/synthfaces-asian-mini --preset synthfaces-asian-mini
python scripts/fetch_models.py --dry-run
python -m facesynth eval --manifest data/synthfaces-asian-mini/manifest.json \
  --model arcface_r50 --model-path models/buffalo_l/w600k_r50.onnx --run-id sf-asian-mini
python -m facesynth serve --port 8000             # 页面 /app/，接口文档 /docs
python -m pytest
ruff check apps/api scripts && ruff format --check apps/api scripts
```

`artifacts/runs/demo/` 是 stub 运行样例（含 `embeddings.npy`、`slices.json`、`identification.json`），只证明管线、字段与产物结构可用。

## 4. 代码导览（答辩顺序）

1. `dataset/registry.py`：为什么是 SynthFaces（合成 + 身份 + 民族 + 免申请），哪些源被门控。
2. `dataset/builders.py::_import_synthfaces`：只解出选中身份、民族映射、身份级采样。
3. `domain/splits.py::split_by_identity`、`assert_no_identity_overlap`：划分与泄漏断言。
4. `domain/calibration.py::select_threshold_by_far` / `select_gray_zone` / `fit_calibrator`：FAR 约束取最小阈值、灰区预算、冻结对象。
5. `eval/runner.py::run_verification`：先标定、冻结、再评测试；切片与 1:N 都吃冻结 τ。
6. `eval/slices.py::summarize_slices`：同一 τ 下的 asian / non_asian / 跨族异人对。
7. `eval/identification.py::evaluate_identification`：注册库/探针规则与开集误识率。
8. `ml/arcface.py::ArcFaceOnnxEmbedder`：预处理、ONNX 会话、L2 归一化、sha256 锁定。
9. `api/app.py::create_app`：verify/identify/reviews 与证据接口。
10. `tests/`：`test_frozen_thresholds_do_not_depend_on_test_data`、`test_bootstrap_is_identity_cluster_resampling_not_pair_level`、`test_imported_asian_manifest_runs_slices_and_identification`。

## 5. 本轮自测记录

- `ruff check`：通过；`ruff format --check`：通过。
- `pytest`：**113 passed**（v0.2.1 新增 4 条、v0.2.2 新增 1 条 ORL/PGM 导入测试）（`-W ignore` 下无警告；默认有一条 TestClient 第三方弃用警告）。
- CLI：`synth` / `validate` / `eval` / `datasets` 返回 0；`import` 由 3 个导入器集成测试（合成 tar、RFW、CASIA-FaceV5 夹具）覆盖；`serve` 启动后 `/health`、`/api/v1/runs`、`/app/` 已实测。
- 前端：`npm run build` 通过（Vite 6，`vue-tsc` 无错）。
- 可选依赖实装：`onnxruntime 1.32.0`、`opencv-python-headless 4.14.0`（4.x 才有 Haar 级联）、`numpy 2.5.5`、`uvicorn`（本机另装）。
- **未执行**：SynthFaces / RFW / CASIA 下载、ArcFace 权重下载与真实推理（网络受限）；因此 report 中所有真实指标仍是占位。
