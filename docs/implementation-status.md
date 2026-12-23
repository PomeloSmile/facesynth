# 实现状态（v0.2.1：真实人脸数据集优先 + 完整初版）

> 更新：2026-12-23  
> 对应版本：v0.2.1（任务书里程碑 M2–M3 的初始完整版；KC-1 已在 v0.1.0 落地）  
> 原则：stub 管线只验证工程链路，**不得**把它的指标写进报告第 6 章。真实数据/模型的运行数字以 `artifacts/runs/<run_id>/metrics.json` 为准。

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
- `pytest`：**112 passed**（v0.2.1 新增 4 条真实数据集导入测试）（`-W ignore` 下无警告；默认有一条 TestClient 第三方弃用警告）。
- CLI：`synth` / `validate` / `eval` / `datasets` 返回 0；`import` 由 3 个导入器集成测试（合成 tar、RFW、CASIA-FaceV5 夹具）覆盖；`serve` 启动后 `/health`、`/api/v1/runs`、`/app/` 已实测。
- 前端：`npm run build` 通过（Vite 6，`vue-tsc` 无错）。
- 可选依赖实装：`onnxruntime 1.32.0`、`opencv-python-headless 4.14.0`（4.x 才有 Haar 级联）、`numpy 2.5.5`、`uvicorn`（本机另装）。
- **未执行**：SynthFaces / RFW / CASIA 下载、ArcFace 权重下载与真实推理（网络受限）；因此 report 中所有真实指标仍是占位。
