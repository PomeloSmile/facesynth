# GitHub 仓库状态快照（API 实时抓取，非手写）

> 抓取时间：2026-12-24 23:03 +08:00；仓库：https://github.com/PomeloSmile/facesynth（public，默认分支 main）
> 用途：截图之外的机器可读证据；数据来自 GitHub REST API，每项都可在网页/API 复核。

## 1. 仓库

- full_name: `PomeloSmile/facesynth` | private: False | default_branch: `main` | created: 2026-12-24T14:41:03Z | pushed: 2026-12-24T14:52:56Z
- html_url: https://github.com/PomeloSmile/facesynth | stars: 0 | forks: 0 | size: 0 KB
- description: FaceSynth: deep-learning face recognition demo with synthetic & real-face subsets, FAR-calibrated thresholds, gray-zone review, REST API and web UI (course project, non-commercial research use)

## 2. Milestones

| # | 标题 | 状态 | open/closed issues |
|---|---|---|---|
| 1 | M1 立项与建仓 | open | 0 open / 2 closed |
| 2 | M2 设计与样例 | open | 0 open / 1 closed |
| 3 | M3 实现与测试 | open | 1 open / 5 closed |
| 4 | M4 发布与交付 | open | 1 open / 0 closed |

## 3. Issues

| # | 标题 | 状态 | 标签 | Milestone |
|---|---|---|---|---|
| #1 | 数据源调研与选型：检索 GitHub 同类项目 36 个，确定合成+真实双数据路线 | closed | data, docs | M1 立项与建仓 |
| #2 | 总体设计与详细设计：KC-1 身份隔离划分、FAR 标定、灰区复检、1:N margin | closed | core, docs | M1 立项与建仓 |
| #3 | KC-1 核心实现与测试：身份划分 / 阈值标定 / 灰区 / 聚类 bootstrap | closed | core | M2 设计与样例 |
| #4 | ArcFace R50 ONNX 推理、预处理/检测与质量标志 | closed | ml | M3 实现与测试 |
| #5 | 评测扩展：民族切片、1:N 开集识别、margin 扫描 | closed | eval | M3 实现与测试 |
| #6 | FastAPI 服务 + SQLite 复核库 + Vue 3 工作台（总览/比对与识别/误判画廊/复核记录） | closed | api-ui | M3 实现与测试 |
| #7 | 真实亚洲人脸实测：CASIA-FaceV5（casia-hf-mini / casia-hf-500） | closed | data, eval | M3 实现与测试 |
| #8 | 合成样本实测：DigiFace-1M（OpenXLab 流式下载，digiface-1200） | closed | data, eval | M3 实现与测试 |
| #9 | 证据包 E1–E6 / S01–S16、AI 协作记录与实训报告 Word | open | docs, evidence | M4 发布与交付 |
| #10 | 增强项：第二对比模型（InceptionResnetV1/Dlib）、Stress-240 因子切片、CI 真实模型任务 | open | enhancement | M3 实现与测试 |
| #11 | feat(eval): sweep-margin CLI subcommand (1:N margin grid from stored embeddings) | closed |  | - |

## 4. Pull Requests

- #11 **feat(eval): sweep-margin CLI subcommand (1:N margin grid from stored embeddings)** — state=closed merged=True merged_at=2026-12-24T14:51:20Z merge_commit=`386e3f8491` head=`feat/margin-sweep-cli` base=`main` commits=1 +345/-2 files=6 — https://github.com/PomeloSmile/facesynth/pull/11

## 5. GitHub Actions 运行记录

| run_id | workflow | event | branch | status | conclusion | created | url |
|---|---|---|---|---|---|---|---|
| 51608603791 | ci | push | main | completed | success | 2026-12-24T14:51:23Z | https://github.com/PomeloSmile/facesynth/actions/runs/51608603791 |
| 51608496037 | ci | pull_request | feat/margin-sweep-cli | completed | success | 2026-12-24T14:50:43Z | https://github.com/PomeloSmile/facesynth/actions/runs/51608496037 |
| 51607551650 | ci | push | main | completed | success | 2026-12-24T14:45:05Z | https://github.com/PomeloSmile/facesynth/actions/runs/51607551650 |

## 6. Releases

- v0.3.0 — FaceSynth v0.3.0 — 基于深度学习的人脸识别系统（实训交付版） — published 2026-12-24T14:52:57Z — https://github.com/PomeloSmile/facesynth/releases/tag/v0.3.0

## 7. 最近提交

| sha | 日期 | 信息 |
|---|---|---|
| `386e3f8` | 2026-12-24T14:51:20Z | Merge pull request #11 from PomeloSmile/feat/margin-sweep-cli |
| `f514b0d` | 2026-12-24T14:50:27Z | feat(eval): add sweep-margin CLI subcommand for 1:N margin grid from stored embeddings |
| `d312708` | 2026-12-24T14:40:39Z | docs: plug real GitHub repository URL (PomeloSmile/facesynth) |
| `1e7e9e4` | 2026-12-24T14:29:17Z | feat: synthetic-sample demo via DigiFace-1M from OpenXLab mirror (digiface-1200), results and UI previews |
| `a9a9014` | 2026-12-23T17:19:18Z | docs: add CASIA-FaceV5 run section to implementation status and changelog |
| `a853ff8` | 2026-12-23T17:18:27Z | docs: record real Asian-face CASIA-FaceV5 runs (casia-hf-500 / mini) with report tables and UI previews |
| `9ce4cb2` | 2026-12-23T16:14:51Z | fix: explain HTTP 5xx (bad gateway) in fetch_synthfaces instead of treating it as an SSL issue |
| `9945aa7` | 2026-12-23T16:09:30Z | docs: dedupe ModelScope CASIA note |
| `643a88a` | 2026-12-23T16:09:08Z | fix: decode peer certificate in fetch_synthfaces diagnostics; document ModelScope route for CASIA |
| `84a8e64` | 2026-12-23T16:08:53Z | fix: decode peer certificate in fetch_synthfaces diagnostics; document ModelScope route for CASIA |

## 8. 本地交付提交与同步待办（2026-12-25）

> 自 2026-12-24 23:03 抓取后，本地又产生 3 个提交（尚未推送，因 github.com 持续返回 HTTP 502/超时）：

| 提交 | 内容 |
|---|---|
| `9658ac1` | 交付补全：`docs/progress.md`、`docs/code-review.md`、`docs/board.md`、`docs/defense-prep.md`、`docs/design-vs-implementation.md`、两份精简设计、`evidence/ai-collaboration.md` §0-A/B/C、报告重建、版本升 1.0.0、同步脚本；**标签 `v1.0.0` 打在提交上** |
| `bb0551f` | 全新克隆复跑日志 `evidence/replay-v1.0.0.txt`（从 v1.0.0 克隆 → 新建 venv 安装 `.[ml]` → 复跑 casia-hf-mini，`ALL_EQUAL=True`） |
| `9f58ad2` | 实现状态 v1.0.0 说明与报告措辞对齐同步状态 |

**网络恢复后执行（约 1 分钟）**：

```bash
git push origin main
git push origin v1.0.0
python scripts/sync_github_finalize.py
```

脚本会：给 #10 加完成说明并关闭、给 #9 加进度评论、给 PR #11 追加作者审查意见、把 M1–M3 关闭并补 due date、创建 Projects 看板并加入 #1–#10、创建 Release v1.0.0。若 token 缺少 `project` 权限，看板以 `docs/board.md` 为准（脚本会提示）。推送后请重拍 `E2_github_milestones.png`（应为 M1–M3 100% 已关闭）与 `E6_github_release_v100.png`，旧图保留不 P 图。

## 9. 2026-12-26 同步后状态（实时 API 抓取）

> 抓取时间：2026-12-26 14:06 (+08:00)；仓库 pushed_at=2026-12-26T05:55:17Z；默认分支 main；release 数 2。

| 项 | 实际状态 |
|---|---|
| 仓库 | https://github.com/PomeloSmile/facesynth；公开；stars 0 / forks 0 |
| 标签 | `refs/tags/v1.0.0` → 标签对象 d61f6e2，指向 commit `76afcab`（交付文档与报告提交）；`v0.3.0` 保留 |
| 里程碑 | M1 立项与建仓 **closed**（2/2，due 2026-12-23）；M2 设计与样例 **closed**（1/1，due 2026-12-23）；M3 实现与测试 **closed**（6/6，due 2026-12-24）；M4 发布与交付 **closed**（1/1，due 2026-12-26） |
| Issue | 共 10 条，open 0 条；#10 closed（2026-12-26T05:14:17Z）；#9 closed（2026-12-26T05:52:33Z，收尾说明 comment-8085956596） |
| PR | #11 merged（386e3f8）；作者审查意见 `pullrequestreview-6512540785`；CI 检查 2 个通过 |
| Release | [v1.0.0](https://github.com/PomeloSmile/facesynth/releases/tag/v1.0.0)（FaceSynth v1.0.0）; [v0.3.0](https://github.com/PomeloSmile/facesynth/releases/tag/v0.3.0)（FaceSynth v0.3.0 — 基于深度学习的人脸识别系统（实训交付版）） |
| 最近 CI | run 51905792248 `1c33090` ci **success**; run 51905478081 `e3f58c7` ci **success**; run 51903265681 `76afcab` ci **success**（已截图 E6_github_ci_main.png）; run 51901514668 `7a22467` ci **success** |
| 看板 | GitHub Projects 未创建：令牌只有 repo/user/workflow，`createProjectV2` 返回 `INSUFFICIENT_SCOPES`；以 `docs/board.md` 镜像与 Milestones/Issues 状态为准 |
| 本地与远端 | `main` 同步至 `1c33090`（截图提交）；`v1.0.0` 标签指向 `76afcab`（交付文档与报告提交）；此后仅有 docs/evidence 追加提交（复跑日志、截图与本节快照） |
