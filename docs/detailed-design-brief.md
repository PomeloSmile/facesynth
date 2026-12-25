# 详细设计文档（精简版 · 答辩/报告用）

> 完整版：`docs/detailed-design.md`（921 行，编码前计划稿）。本精简版只描述**已实现**的流程、规则、接口与测试；与计划的差异见 `docs/design-vs-implementation.md`。
> 版本：v1.0.0 · 2026-12-25。

## 1. 仓库结构与模块

```
facesynth/
├─ apps/api/facesynth/
│  ├─ domain/     splits.py（身份划分/防泄漏断言）
│  │              calibration.py（FAR 阈值、灰区 δ、聚类 bootstrap）
│  │              metrics.py（FAR/FRR/AUC/EER/TAR/Rank）
│  │              decision.py（1:1 三态、1:N margin 判定）
│  ├─ dataset/    registry.py（13 数据源/许可/门控/预设）
│  │              builders.py（casia_hf/identity_folder/rfw_dir/synthfaces_tar 导入）
│  │              manifest.py（sha256、校验）、stub.py（CI 夹具）、stress.py（8 因子退化）
│  ├─ ml/         preprocess.py（112×112、检测/裁剪）、quality.py（质量软标志）
│  │              arcface.py（ONNX 推理、L2）、factory.py（stub/r50/r100）
│  ├─ eval/       runner.py（标定→冻结→测试）、pairs.py、slices.py
│  │              identification.py、sweep.py（margin 扫描）、stress.py（压力评测）、artifacts.py
│  ├─ store/reviews.py（SQLite 复核表）  api/app.py（FastAPI）  cli.py（命令行）
├─ apps/web/      Vue3 + TS + Vite 四页签前端
├─ scripts/       fetch_models.py / fetch_digiface_openxlab.py / fetch_synthfaces.py / model_smoke.py / build_report_docx.py
├─ tests/         137 条（unit + integration）
├─ docs/ evidence/ configs/ artifacts/(run 产物，不入 Git)
```

## 2. 八段流水线（实际实现）

| 段 | 做什么 | 关键规则 / 失败处置 |
|---|---|---|
| 1 读取 | 解码图片、转 RGB、透明通道铺白 | 非图片/损坏 → `INVALID_IMAGE` 4xx 或计入错误摘要，不中断批处理 |
| 2 预处理 | 保持原始退化，不做美化 | — |
| 3 检测/定位 | `--detector auto`：Haar 最大脸，未检出回退中心方形裁剪；`none`：已对齐数据集跳过 | 记录 `detector_used` |
| 4 对齐裁剪 | 统一 112×112 | 尺寸不足记 `LOW_RESOLUTION` |
| 5 质量/缺陷 | 拉普拉斯方差（模糊）、亮度均值（暗/亮）、短边分辨率 | 软标志可阻断自动接受转复核；硬失败直接拒识 |
| 6 特征 | ArcFace R50/R100，512 维，L2 归一；模型 sha256 校验 | 哈希不符即中止 |
| 7 比对/判定 | 余弦相似度；1:1 三态；1:N 候选 + margin | 阈值只用 run 冻结的 τ/δ |
| 8 输出/复核 | 产物落盘；网页画廊展示；复核写 SQLite | 复核结论三种：confirmed_error / false_alarm / inconclusive |

## 3. 数据、划分与阈值（KC-1 核心）

- 划分：以身份为单位 70/30 到 calib/test，其余 unknown；`assert_no_identity_overlap` 发现重叠直接报错。
- 阈值 τ：在 calib 异人对分数上取**满足 FAR ≤ target_far 的最小阈值**：
  `τ = min{ s : FAR_calib(s) ≤ target_far }`；若并列/目标为 0 则取严格大于并记 warning。
- 灰区：`τ_lo = τ − δ`，δ 从 `{0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08}` 中选“满足标定复核率 ≤ 预算（默认 10%）的最大值”；未触发则 δ=0。
- 三态：`s ≥ τ` 接受；`s < τ_lo` 拒绝；`τ_lo ≤ s < τ` 复核。硬失败优先拒识；软质量标志阻断自动接受。
- 冻结：`calibration.json` 只记录标定计数；测试集只评一次；测试 `test_frozen_thresholds_do_not_depend_on_test_data` 平移测试分数断言 τ/δ 不变。
- 1:N：注册库 = 已知身份首图；探针 = 其余图（已知）与 unknown 图；命中需 `top1 ≥ τ` 且 `top1−top2 ≥ margin`；否则 REVIEW/UNKNOWN。`sweep-margin` 在已有 embeddings 上扫描 grid，不重算嵌入。
- bootstrap：按身份整组有放回重采样 1,000 次（阈值固定不重调），给 FAR/FRR 95% CI；`test_bootstrap_is_identity_cluster_resampling_not_pair_level` 验口径。
- Stress-240：每个测试身份取中位原图，做 8 种确定性退化；同人对排除源图取其余原图 max（gallery-max）与单模板 1:1 双口径；τ/δ 沿用 run 冻结值。

## 4. 接口与存储（实际）

| 端点 | 作用 |
|---|---|
| `GET /health`、`/api/v1/meta`、`/api/v1/datasets` | 健康、能力、数据源 |
| `GET /api/v1/runs`、`/api/v1/runs/{id}` | run 列表与指标/阈值/复核摘要 |
| `GET /api/v1/runs/{id}/images[/{image_id}]` | 图片清单与原图（`.ppm/.pgm` 转 PNG） |
| `GET /api/v1/runs/{id}/errors?kind=FA\|FR\|REVIEW` | 误判/复核清单（分页上限） |
| `POST /api/v1/verify` | 选两张图比对（用 run 冻结 τ/δ，可关质量门控演示纯分数） |
| `POST /api/v1/identify` | 探针 1:N 候选与判定 |
| `GET/POST /api/v1/reviews` | 复核结论 upsert 与汇总 |

SQLite 仅一张表：`reviews(pair_id PK, run_id, error_type, decision, note, created_at, updated_at)`；评测产物为 `artifacts/runs/<run_id>/{run,metrics,calibration,errors,slices,identification,stress,margin_sweep}.json`、`embeddings.npy`、`pairs.csv`、`report.md`。

## 5. 前端四页

1. 评测总览：指标卡、切片表、1:N 表、run 元信息（阈值/模型/哈希）。
2. 比对与识别：选图 → 分数标尺（τ 游标、τ−δ 虚线）→ 三态徽章 + 质量标志 + 耗时；或 1:N 候选表。
3. 误判画廊：FA/FR/REVIEW 切换，逐对显示原图、分数、margin；按钮“去比对/确认误判/判为正常/存疑”。
4. 复核记录：四项计数 + 明细表。

## 6. 测试与验收对应

| 验收点 | 测试 |
|---|---|
| 身份不重叠 | `test_overlap_assertion_lists_leaking_identities` 等 `test_splits.py` |
| 阈值最小且随目标收紧上移 | `test_threshold_is_smallest_value_meeting_far_budget`、`test_threshold_moves_up_when_target_far_gets_stricter` |
| 阈值不依赖测试集 | `test_frozen_thresholds_do_not_depend_on_test_data`、`test_fit_calibrator_uses_calibration_only_api` |
| 灰区预算 | `test_gray_zone_prefers_candidate_within_review_budget`、`test_gray_zone_constraint_failure_is_flagged` |
| 聚类 bootstrap | `test_bootstrap_is_identity_cluster_resampling_not_pair_level` |
| 1:N margin 与未知 | `test_margin_blocks_identification_when_top1_top2_are_close`、`test_higher_tau_moves_unknown_probes_out_of_false_identify` |
| 压力评测不泄漏 | `test_evaluate_stress_uses_frozen_tau_and_excludes_source_image` |
| API/复核流 | `test_api.py` 6 条 |
| 可复现 | `test_verification_run_is_deterministic`、全新克隆复跑 `evidence/replay-v1.0.0.txt` |

完整 137 条分布：`unit/` 13 个文件（calibration、decision、metrics、splits、slices、identification、pairs_sampling、preprocess、registry、stress、sweep、fetch_script、fetch_digiface_script）+ `integration/` 3 个文件（stub_pipeline、importers、api）。
