# 实现状态与本轮骨架说明（v0.1.0）

> 更新：2026-12-23
> 对应里程碑：M1 骨架；KC-1 核心逻辑已先行落地（原计划 M2–M3）
> 原则：stub 管线只验证工程链路，**不得**把它的指标写进报告第 6 章。

## 1. 已实现

| 模块 | 文件 | 内容 | 测试 |
|---|---|---|---|
| 身份级划分 | `domain/splits.py` | `split_by_identity` 确定性划分；`assert_no_identity_overlap` 泄漏断言；重复/过少/比例非法报错 | `tests/unit/test_splits.py` |
| 指标 | `domain/metrics.py` | 混淆计数、FAR/FRR、Accuracy、TAR@FAR、ROC AUC（秩和+并列平均秩）、近似 EER、Rank-k | `tests/unit/test_metrics.py` |
| 标定与灰区 | `domain/calibration.py` | 按目标 FAR 取**最小可行阈值**；并列/分辨率不足时回退到 `nextafter(max,+inf)` 并给 warning；δ 在复检预算内按 auto-FRR 选；约束不满足标记；聚类 bootstrap | `tests/unit/test_calibration.py` |
| 判定 | `domain/decision.py` | 1:1 三态（接受/拒绝/灰区/硬失败）；软质量标志阻断自动接受；1:N top1 阈值 + top1−top2 间隔；未知/灰区 | `tests/unit/test_decision.py` |
| 清单与哈希 | `dataset/manifest.py` | manifest 生成、校验（身份一致、路径安全、计数、SHA256）、读写 | `tests/integration/test_stub_pipeline.py` |
| stub 数据/嵌入 | `dataset/stub.py`、`ml/stub_backend.py` | 24×24 PPM 彩色椭圆脸；48 维 4×4 网格均值；确定性、无第三方依赖 | 集成测试 |
| 评测管线 | `eval/pairs.py`、`eval/runner.py`、`eval/artifacts.py` | 成对生成、余弦、标定→冻结→测试、误判/复核清单、bootstrap、产物落盘 | 集成 + CLI 冒烟 |
| CLI | `cli.py` | `synth` / `validate` / `eval` / `version`（仅 stub-mini） | CLI 冒烟 |
| API 壳 | `api/app.py` | FastAPI `/health`、`/api/v1/meta`，其余端点待 M3 | `tests/integration/test_api_skeleton.py` |
| 前端脚手架 | `apps/web/` | Vue 3 + TS + Vite 占位页，`npm run build` 通过；未接 API | 本地构建 |
| 工程 | `pyproject.toml`、`Makefile`、`.github/workflows/ci.yml`、PR 模板 | 安装、lint、测试、CI、PR 自审清单 | 本地复跑 |
| 数据脚本 | `scripts/download_digiface.py` | 8 个分卷的下载/解压/完整性检查（未执行） | 手动 |

## 2. 未实现（下一步）

- 真实模型：SCRFD/ArcFace（InsightFace）、InceptionResnetV1、Dlib 适配器；模型哈希锁定；CPU 计时。
- 真实合成数据：DigiFace-1M 读取器、120 身份选择、70/30 划分、Stress-240 退化。
- 服务层与完整 API：`/verify`、`/identify`、`/evaluations`、`/reviews`、`/settings`、审计、任务。
- 数据库表（11 张）与 SQLAlchemy 仓储；当前只有文件产物。
- 前端真实页面与 ECharts 图表；当前只有占位。
- 模型对比、1:N 评测、压力切片、真模型集成 CI 工作流。

## 3. 当前可运行命令

```bash
# 在 facesynth/ 下；Windows 下把 python 换成本地 .venv/Scripts/python.exe
python -m pip install -e ".[dev]"
python -m facesynth synth --preset stub-mini --out data/stub-mini --seed 7
python -m facesynth validate --manifest data/stub-mini/manifest.json
python -m facesynth eval --manifest data/stub-mini/manifest.json --out artifacts/runs/demo \
  --target-far 0.2 --bootstrap 500 --run-id stub-demo
python -m pytest
ruff check apps/api scripts && ruff format --check apps/api scripts
```

`artifacts/runs/demo/` 已生成一份 stub 运行样例（`run.json`、`calibration.json`、`metrics.json`、`pairs.csv`、`errors.json`、`report.md`）。它用于证明管线、字段和产物结构可用，不能用于报告第 6 章。

## 4. KC-1 代码导览（答辩时按这个顺序打开）

1. `domain/splits.py::split_by_identity`、`assert_no_identity_overlap`：划分与泄漏断言。
2. `domain/calibration.py::select_threshold_by_far`：FAR 预算内取最小阈值；处理并列与目标过严。
3. `domain/calibration.py::select_gray_zone`：在复检比例约束下选 δ；区分 auto 与 conservative 口径。
4. `domain/calibration.py::fit_calibrator`：只接收标定分数，返回冻结对象；不接收测试分数。
5. `eval/runner.py::run_verification`：先标定、再冻结、再评估测试；测试阶段不再调阈值。
6. `domain/calibration.py::cluster_bootstrap`：按身份重采样，阈值固定；按身份对聚合加速。
7. `tests/unit/test_calibration.py::test_bootstrap_is_identity_cluster_resampling_not_pair_level`、`tests/integration/test_stub_pipeline.py::test_frozen_thresholds_do_not_depend_on_test_data`：两个最能说明问题的测试。

## 5. 本轮自测记录

- `ruff check`：通过；`ruff format --check`：通过。
- `pytest`：56 passed（1 条第三方 TestClient 弃用 warning）。
- CLI：`synth` / `validate` / `eval` 均返回 0；demo 产物齐全。
- 前端：`npm install && npm run build` 通过（Vite 6.4.6，产物约 68 KB JS）。
- 尚未执行：真实模型推理、DigiFace-1M 下载（需在实验室网络下做，下载脚本只做了 dry-run 设计，未运行）。
