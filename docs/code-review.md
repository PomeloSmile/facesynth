# 代码审查、异常测试与结果验证记录

> 对应任务书“质量控制：进行代码审查、异常测试、回归测试和结果验证”。
> 审查对象：PR #11（`feat/margin-sweep-cli`，6 文件 +345/−2）与 KC-1 核心链路（`domain/{splits,calibration,metrics,decision}.py`、`eval/`、`api/`、`ml/`、`scripts/`）。
> 审查方式：单人自查（作者兼审查者）+ 自动化（ruff、pytest 137 条、pytest-cov、CI）+ 数据核验（把指标回到原始产物复算）。  
> 记录日期：2026-12-25，2026-12-26 补充覆盖率、42 条异常用例实跑与 GitHub PR 审查意见。对应提交：`386e3f8`（PR #11 合并）、`62609ab`（Stress-240 / R100 / CI 真模型）、`f514b0d`（margin 扫描）。

## 1. 审查清单（Checklist）

| # | 审查项 | 检查内容 | 结果 | 证据 |
|---|---|---|---|---|
| 1 | 身份隔离 | 同一身份的全部图片只出现在一个 split；`assert_no_identity_overlap` 在标定/测试之间强制报错 | ✅ 通过 | `domain/splits.py`；`test_overlap_assertion_lists_leaking_identities`、`test_duplicate_identity_is_rejected` |
| 2 | 阈值只来自标定集 | `select_threshold_by_far` 只接收标定集异人对分数；测试集不参与 τ/δ 选择 | ✅ 通过 | `domain/calibration.py`、`eval/runner.py`；`test_fit_calibrator_uses_calibration_only_api`、`test_frozen_thresholds_do_not_depend_on_test_data`（把测试集分数整体平移，τ/δ 不变） |
| 3 | 阈值方向 | 取“满足 FAR ≤ 目标的最小阈值”，而不是“最大阈值” | ✅ 已修复并加测 | `test_threshold_is_smallest_value_meeting_far_budget`、`test_threshold_moves_up_when_target_far_gets_stricter` |
| 4 | 灰区与硬失败 | 灰区不自动接受；硬失败（坏图/低质量）优先于分数 | ✅ 通过 | `domain/decision.py`；`test_zero_delta_has_no_gray_zone`、`test_hard_failure_wins_over_everything`、`test_soft_quality_flag_blocks_auto_accept_but_not_auto_reject` |
| 5 | 置信区间 | bootstrap 按身份整组重采样，不按 pair 独立重采样；阈值在重采样中不重调 | ✅ 通过 | `test_bootstrap_is_identity_cluster_resampling_not_pair_level`、`test_bootstrap_point_estimates_match_hand_counts_and_reproduce` |
| 6 | 压力测试防泄漏 | 退化探针不得用源图自身作同人对/底库；使用 `~own_label_mask` 排除；阈值沿用 run 冻结值不重调 | ✅ 已修复并加测 | `eval/stress.py`；`test_evaluate_stress_uses_frozen_tau_and_excludes_source_image` |
| 7 | 1:N 判定 | `top1−top2` margin 不足转复核；单候选 gap 为 +∞；重复候选报错 | ✅ 通过 | `domain/decision.py`；`test_identify_margin_failure_goes_to_review`、`test_identify_single_candidate_gap_is_infinite`、`test_identify_rejects_duplicate_candidates_and_bad_margin` |
| 8 | 模型与数据校验 | 模型 SHA256 不符即中止；清单 SHA256 校验；真实人脸源必须 `--allow-real-faces` | ✅ 通过 | `ml/arcface.py`、`eval/runner.py`、`dataset/registry.py`；`test_manifest_tampering_is_rejected`、`test_rfw_requires_explicit_real_face_opt_in`、`test_casia_hf_requires_real_face_opt_in` |
| 9 | API 输入校验 | 手动解析 JSON 并返回 400/404，避免 Pydantic 嵌套模型 422 不一致；上传路径不拼接外部输入；坏图返回 4xx 而非 500 | ✅ 已修复并加测 | `api/app.py`；`test_error_gallery_and_review_flow`、`test_verify_endpoint_matches_frozen_thresholds`、`test_identify_endpoint_returns_ranked_candidates` |
| 10 | 前端展示 | API 把 `.ppm/.pgm` 转码 PNG，浏览器可直接显示；STUB 标签明确区分非真实结果；空态/错误态有提示 | ✅ 通过 | `apps/api/facesynth/api/app.py`；`test_images_are_listed_and_served`；`apps/web/src/App.vue` |
| 11 | 代码风格 | `ruff check`、`ruff format --check` 通过；CI 强制执行 | ✅ 通过 | `.github/workflows/ci.yml`；CI run 51624010114 / 51617648682 |
| 12 | 测试稳定 | 137 条测试确定性可重复；stub 管线两次运行产物一致 | ✅ 通过 | `test_verification_run_is_deterministic`；本地 `137 passed in 15.32s` |
| 13 | 测试覆盖率 | `pytest-cov` 统计：总覆盖率 **85%**（2,893 语句、440 未命中）；核心域 `domain` 93–98%、`eval` 85–97%、`store` 86%、`ml/quality` 97%；`ml/arcface` 24%（真实 ONNX 权重路径由 model-smoke 覆盖） | ✅ 通过（满足总体设计 NFR“总覆盖 ≥80%、核心域 ≥80%”） | `evidence/coverage-v1.0.0.txt`；`pyproject.toml` dev 依赖、`.github/workflows/ci.yml` |

## 2. 审查中发现并修复的问题

| # | 问题 | 发现方式 | 修复 | 回归测试 | 关联提交 |
|---|---|---|---|---|---|
| 1 | 设计初版写“取满足 FAR 约束的最大阈值”，数学上任何更大阈值同样满足约束，方向反了 | 实现 `select_threshold_by_far` 时手工推演 + 边界用例 | 改为“满足 FAR 约束的最小阈值（预算内尽量多接受）”，同步改设计文档与报告 | `test_threshold_is_smallest_value_meeting_far_budget`、`test_threshold_moves_up_when_target_far_gets_stricter` | 初始 `a104488` 起 |
| 2 | Stress 评测把源图自身算进同人对/底库，同人分数虚高 | 审查 `eval/stress.py` 掩码逻辑 | 用 `~own_label_mask` 排除源图；同时增加“单模板 enrol1”口径与 `top_impostor_ge_tau_rate` 字段名 | `test_evaluate_stress_uses_frozen_tau_and_excludes_source_image` | `62609ab` |
| 3 | FastAPI 嵌套请求模型导致参数校验返回 422 且信息不可读 | 集成测试调用 `/verify` 时状态码不符 | 改为显式 `await request.json()` 校验并统一返回 400/404；`Request` 类型放模块级 | `test_verify_endpoint_matches_frozen_thresholds`、`test_identify_endpoint_returns_ranked_candidates` | `c59f50b` 起 |
| 4 | `.ppm/.pgm` 图片在浏览器不能显示 | 打开页面发现 `<img>` 破图 | 图片接口按扩展名转码为 PNG 输出（`image/png`） | `test_images_are_listed_and_served` 断言 PNG 魔数 | `c59f50b` 后 |
| 5 | `fetch_synthfaces.py` 在 `CERT_NONE` 下 `getpeercert()` 为空，诊断打印不出证书；HTTP 5xx 被误报为 SSL 问题 | 下载失败时查看脚本诊断输出 | 改用 `binary_form` + `_test_decode_cert` 解出 subject/issuer；5xx 单独报“网关拦截”，与 SSL 错误区分 | `test_build_ssl_context_insecure_disables_verification`、`test_fetch_reports_failure_when_no_endpoint_works` | `643a88a`、`9ce4cb2` |
| 6 | 报告/实现数字口径漂移：stub 指标容易被误当真实结果；测试数 125→137 未同步 | 复核报告与 `pytest` 输出 | 文档明确 stub 不进报告；更新报告测试数与证据表；新增 `docs/progress.md` 记录偏差 | CI `pytest` 137 passed；报告重生成 | 本轮交付 |

## 3. 异常测试（负面用例）清单

测试总数 137 条，其中异常/边界类 40+ 条，按类别列举（均在 `apps/api/tests/`）：

| 类别 | 典型异常输入 | 期望行为 | 测试用例 |
|---|---|---|---|
| 划分异常 | 身份重复、身份数不足、比例非法、split 重叠 | 抛错并列出泄漏身份 | `test_splits.py`：`test_duplicate_identity_is_rejected`、`test_too_few_identities_is_rejected`、`test_invalid_ratio_is_rejected`、`test_overlap_assertion_lists_leaking_identities` |
| 标定异常 | `target_far` 非法（<0/>1/NaN）、分数为空或非有限、灰区预算无法满足 | 抛错或给出 warning 标志，不静默通过 | `test_calibration.py`：`test_invalid_target_far_raises`、`test_empty_or_non_finite_scores_raise`、`test_ties_at_top_fall_back_above_max_with_warning`、`test_gray_zone_constraint_failure_is_flagged`、`test_bootstrap_rejects_bad_inputs` |
| 指标异常 | 空输入、非有限分数 | 抛错 | `test_metrics.py::test_non_finite_and_empty_inputs_raise` |
| 判定异常 | 非法阈值/分数、重复候选、负 margin、空候选 | 抛错；硬失败优先 | `test_decision.py`：`test_verify_rejects_invalid_inputs`、`test_identify_rejects_duplicate_candidates_and_bad_margin`、`test_identify_empty_tie_quality_and_hard_fail` |
| 预处理异常 | 非法 detector 名、空/异常图 | 抛错或回退中心裁剪并记录方法 | `test_preprocess.py`：`test_preprocess_rejects_bad_detector`、`test_crop_face_none_keeps_image_and_center_falls_back_without_face` |
| 数据源/导入异常 | 未知 source/preset、被禁用源、缺 `--allow-real-faces`、清单篡改、只有 1 张图的身份 | 明确报错/过滤并计数 | `test_registry.py`、`test_importers.py`（`test_fairface_cannot_be_imported`、`test_unknown_preset_is_rejected`、`test_rfw_requires_explicit_real_face_opt_in`、`test_casia_hf_requires_real_face_opt_in`、`test_synthfaces_reports_missing_data_clearly`、`test_lfw_import_skips_single_image_identities_and_needs_opt_in`）、`test_stub_pipeline.py::test_manifest_tampering_is_rejected` |
| 压力/扫描异常 | 未知退化因子、负 margin、缺少 manifest 覆盖 | 抛错 | `test_stress.py::test_degrade_rejects_unknown_factor`、`test_sweep.py::test_sweep_margins_rejects_empty_or_negative_margins`、`test_cli_sweep_margin_errors`、`test_run_margin_sweep_requires_manifest_override_when_run_json_lacks_it` |
| 下载脚本异常 | 端点 SSL 失败、全部端点失败、归档身份不足 | 回落到下一端点；全失败报错；归档不足报错 | `test_fetch_script.py`、`test_fetch_digiface_script.py::test_extract_subset_rejects_when_archive_has_too_few_identities` |
| API 异常 | 不存在的 run / image（404）、非法 `kind`/`decision`（400）、缺图（404）、越权路径 | 4xx，不 500 | `test_api.py`：`test_runs_and_detail`、`test_images_are_listed_and_served`、`test_error_gallery_and_review_flow`、`test_verify_endpoint_matches_frozen_thresholds`、`test_identify_endpoint_returns_ranked_candidates` |

## 4. 回归测试

- 本地：`pytest` → **137 passed in 15.32s**（2026-12-25 复跑）；`pytest --cov=facesynth --cov-report=term-missing` → **137 passed, 总覆盖率 85%**（2026-12-26，见 `evidence/coverage-v1.0.0.txt`）；`ruff check apps/api scripts`、`ruff format --check apps/api scripts` 均通过。
- 异常用例单独实跑（2026-12-26）：按本文件 §3 类别筛出 **42 条**异常/边界用例，`pytest` 全部通过（7.62 s，rc=0），日志 `evidence/ai-test-review-run.txt`，说明 `docs/ai-test-review.md`。
- CI（`.github/workflows/ci.yml`）：push/PR 触发 `python`（ruff + ruff format + `pytest --cov=facesynth --cov-report=term-missing`）与 `web`（npm ci + npm run build）。已记录绿：run `51624010114`（commit `ad838ee`，137 passed）、PR #11 run `51608496037`、run `51901514668`（commit `7a22467`，success）；最终交付提交的 CI 结果见 GitHub Actions。
- 真模型冒烟（`.github/workflows/model-smoke.yml`）：R50 与 R100 两张程序化纹理图走真实 ONNX 推理，校验 512 维、L2 范数、确定性、有限值、sha256；run `51617648682` success，**只证明接线，不声称精度**。
- 不依赖网络：单测/集成测试均使用临时目录与夹具，不访问外网；真实数据与模型不进 Git。

## 5. 结果验证（数字回到产物复算）

| 验证项 | 做法 | 结果 |
|---|---|---|
| `digiface-1200` 1:1 | 从 `metrics.json` 的 confusion 重算 FAR=`fp/(fp+tn)`、FRR=`fn/(fn+tp)`；与 `errors.json` 的 FA/FR 条数比对；看 `slices.json` 计数 | FAR 1.50%（942/62,640）、FRR 5.96%（118/1,980）一致；灰区复核 5,634 对（8.72%）与报告表 8 一致 |
| `digiface-1200` 1:N | 用 `identification.json` 的 counts 重算已知识别率/未知误识率；随机抽 FA/FR 对打开画廊核对分数与图像 | Rank-1 94.24%、未知误识 16.67% 与表 8/9 一致 |
| `casia-hf-500` | `metrics.json` / `slices.json` / `identification.json` 对账 | FAR 0.94%（946 对）、FRR 0、AUC 1.0、未知误识 22.40%（112/500）与表 10 一致 |
| `digiface-1200-r100` | 同协议重跑，核对 τ、FAR/FRR、AUC、Rank-1 | τ=0.315504、FAR 1.44%、FRR 5.00%、AUC 0.9947、Rank-1 95.76%，方向与 R50 一致，幅度差 0.1–0.7 pp |
| 冻结阈值不依赖测试集 | 单测把测试集分数整体平移后断言 τ/δ 不变；真实 run 的 `calibration.json` 只记录标定集计数 | 通过；`test_frozen_thresholds_do_not_depend_on_test_data` |
| 现场改参数可复测 | 把 `--target-far` 从 0.01 改 0.001 重跑 `casia-hf-mini`（8.6 s）；把 `--margin` 改 0.15 对照 `orl-40` / `orl-40-margin` | τ 0.277389→0.428324（标定达成 FAR 0.06%，测试 FAR/FRR 0）；ORL 未知误识 17.50%→1.67%，已知识别率保持 100%；详见 `docs/defense-prep.md` §3 |
| 全新克隆可复现 | 从 `v1.0.0` 标签克隆到新目录，按 README 安装并跑 `casia-hf-mini`，与入库 run 对账 | 见 `evidence/replay-v1.0.0.txt` |

## 6. 仍存在的审查局限（如实记录）

- 单人项目，PR #11 的审查为作者自查 + CI，没有第二人独立 Code Review；作者按 12 项清单写的审查意见已于 2026-12-26 提交到 GitHub PR #11（`pullrequestreview-6512540785`）。
- `ml/arcface.py` 单测覆盖率仅 24%：真实 ONNX 权重路径不在单测里跑，改由 `model-smoke.yml` 用真实权重验证接线、512 维输出、L2 范数与确定性，不声称精度；覆盖率门槛为总覆盖 ≥80%、核心 `domain`/`eval` ≥80%，由 CI 步骤输出（未强制 `--cov-fail-under`）。
- 未做自动化安全扫描（bandit/Safety）与前端 E2E（Playwright）；上传接口只做类型/大小/解码校验，未做鉴权（本地演示定位）。
- 跨家族模型（InceptionResnetV1 / Dlib）未适配，当前对比仅为同族 R50→R100。
