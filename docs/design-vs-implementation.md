# 设计文档与实际实现的差异说明（v1.0.0）

> 两份设计文档（`docs/overall-design.md` 450 行、`docs/detailed-design.md` 921 行）写于 2026-12-22，是**编码前的计划稿**，其中包含若干“计划但未落地”的技术项。
> 本文件逐项对齐“文档写的”与“代码实际做的”，避免答辩时把计划当实现。精简答辩版见 `docs/overall-design-brief.md`、`docs/detailed-design-brief.md`。

## 1. 已按计划实现

| 设计项 | 实现位置 | 状态 |
|---|---|---|
| 身份级划分（70/30，不重叠断言） | `domain/splits.py` | ✅ |
| 按目标 FAR 取满足约束的**最小**阈值（文档初版方向写反，已修正） | `domain/calibration.py::select_threshold_by_far` | ✅ |
| 灰区 `[τ−δ, τ)` 复核与预算 | `domain/calibration.py::select_gray_zone`、`domain/decision.py` | ✅ |
| 1:N 识别 + top1−top2 margin + 未知判定 | `domain/decision.py`、`eval/identification.py`、`eval/sweep.py` | ✅ |
| 按身份聚类 bootstrap（1,000 次，阈值不重调） | `domain/calibration.py` | ✅ |
| 指标：FAR/FRR/准确率/AUC/EER/TAR@FAR、Rank-1/5 | `domain/metrics.py`、`eval/runner.py` | ✅ |
| 数据源注册表（13 个源，许可/门控/预设） | `dataset/registry.py` | ✅ |
| 导入器：CASIA-HF（只取 5 张基础图）、identity_folder（ORL/DigiFace/LFW）、rfw_dir、synthfaces_tar | `dataset/builders.py` | ✅ |
| 预处理 112×112、灰度/RGB、`(x−127.5)/127.5`、NCHW、L2 归一 | `ml/preprocess.py`、`ml/arcface.py` | ✅ |
| 质量软标志（亮度/模糊/分辨率等） | `ml/quality.py` | ✅ |
| 模型推理（ArcFace R50 ONNX CPU、sha256 锁定）+ 第二主干 R100 | `ml/arcface.py`、`ml/factory.py`、`models.lock.json` | ✅ |
| 复核库与 API（runs/images/errors/verify/identify/reviews） | `api/app.py`、`store/reviews.py` | ✅ |
| 前端四页（总览/比对与识别/误判画廊/复核记录），印花集主题 | `apps/web/src/App.vue` | ✅ |
| 压力退化 8 因子（冻结阈值、单模板/多模板双口径） | `dataset/stress.py`、`eval/stress.py` | ✅ |
| CI（ruff + pytest + 前端 build）与真模型冒烟 | `.github/workflows/ci.yml`、`model-smoke.yml` | ✅ |
| 关键改动 KC-1 与对应测试 | `docs/detailed-design.md` §14；`tests/` | ✅ |

## 2. 计划了但未实现（已在报告/答辩中如实说明）

| 设计文档中的计划 | 实际实现 | 原因与处置 |
|---|---|---|
| SCRFD / RetinaFace 检测 + 5 点仿射对齐（`ml.detect`、`ml.align`） | OpenCV Haar 级联（可选）+ 中心方形裁剪 + `--detector none` | CASIA/ORL/DigiFace 已是 112×112 对齐图；接入 SCRFD 需额外模型与许可，两周内性价比低。文档中标注为后续工作 |
| 跨家族对比模型 InceptionResnetV1（facenet-pytorch）、Dlib 128-d | 仅同族第二主干 GlintR100（R100） | 依赖 torch/dlib 且权重下载受阻；已用 R50↔R100 同协议对照替代，跨家族登记为后续 |
| Arc2Face GPU 生成同身份多表情/相似身份 | 无 | 无 GPU 且需大权重；按设计文档“可选”不启用 |
| 存储：Parquet + DuckDB；分析：Pandas/PyArrow | `pairs.csv` + NumPy/Python | 数据量（≤65 万对）用 CSV/NumPy 足够，少两个重依赖 |
| SQLite：SQLAlchemy 2 + 8 张业务表 + 设置表 + 审计日志 | 标准库 `sqlite3`，仅 `reviews` 一张表；评测产物为 JSON/CSV/NPY 文件 | 评测产物文件化更利于复算与 diff；审计日志未做 |
| 前端：Pinia、Element Plus、ECharts、Axios、独立设置页/数据集页/模型对比页 | Vue 3 + TypeScript + Vite + `fetch`，四个页签，纯 CSS 主题（无图表库） | 控制包体与构建时间（JS ≈90 kB gzip 34 kB）；ROC 图、设置页未做 |
| 后台任务与状态轮询（网页发起评测） | 评测由 CLI 运行，网页只读已完成 run | 单机评测 16–34 分钟，放后台线程收益低、复杂度高 |
| 登录与权限（`FACESYNTH_AUTH`）、操作审计 | 无鉴权（本地演示定位），只记录复核结论 | 定位为离线教学演示，不做门禁 |
| 测试：pytest-cov、mypy、Playwright E2E | pytest 137 条 + pytest-cov（总 85%，domain 93–98%、eval 85–97%，ml/arcface 24% 由 model-smoke 覆盖）、ruff；无 mypy、无 E2E | 覆盖率已接入本地与 CI（只提示不设 fail-under）；mypy 与 E2E 未做 |
| `requirements.lock` | `pyproject.toml` + `requirements.txt`；模型哈希在 `models.lock.json` | 未冻结全部 Python 依赖哈希 |
| 任务书日期计划（M1–M4 为 10.12–10.23） | 实际 2026-12-22～12-25 | 实际排期差异见 `docs/progress.md` §3 |

## 3. 答辩口径（一句话）

“两份设计文档是编码前的基线，主干协议（身份隔离、FAR 标定、灰区、1:N margin、聚类 bootstrap、复核）全部按设计落地；检测对齐为了离线与许可证约束降级为 Haar/中心裁剪，图形界面收敛为四个核心页签，跨家族模型与图表库列为后续工作——这些差异在 `docs/design-vs-implementation.md` 里逐条列出，没有把计划写成已完成。”
