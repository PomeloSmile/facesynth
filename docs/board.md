# 项目看板（GitHub Projects 看板的仓库内镜像）

> 用途：任务书“项目管理：使用 GitHub、Git、Issue、看板、分支及版本管理”中“看板”的可见证据。
> 在线看板：<https://github.com/PomeloSmile/facesynth/projects>（若当前网络无法打开 GitHub 网页，本文件与 `evidence/github-state.md` 提供同一份状态快照）。
> 看板字段：Status（Todo / In progress / Done）、Milestone、Owner（1 人）、Labels（docs / core / ml / eval / data / api-ui / enhancement / evidence）。
> 刷新时间：2026-12-26（GitHub 同步完成后）。

## Todo（待办）

| 卡片 | 内容 | 关联 | 负责 |
|---|---|---|---|
| （无） | 人工项已清零；GitHub 推送/Issue/PR 审查/里程碑/Release 均已同步；覆盖率、异常用例实跑与双模型对比已补 | — | — |

## In progress（进行中）

| 卡片 | 内容 | 关联 | 状态 |
|---|---|---|---|
| （无） | GitHub Projects 看板需带 `project` 权限的令牌或网页端手动创建（当前令牌仅 repo/user/workflow，`createProjectV2` 返回 INSUFFICIENT_SCOPES）；以本文件与 Milestones/Issues 为准 | #9 / M4 | 不阻塞交付 |

## Done（已完成）

| 卡片 | 内容 | 关联 | 证据 |
|---|---|---|---|
| 数据源调研与选型 | 检索 36 个 GitHub 同类项目并按 Star 排序；登记 13 个数据源与许可 | #1 / M1 | `docs/github-project-research.md`、`docs/dataset-sources.md` |
| 总体设计与详细设计 | KC-1 协议、阈值/灰区、1:N margin、bootstrap；精简版与实现差异见 `docs/*-brief.md`、`docs/design-vs-implementation.md` | #2 / M1 | `docs/overall-design.md`、`docs/detailed-design.md` |
| KC-1 核心实现与测试 | 身份级划分、按 FAR 取最小阈值、灰区、按身份聚类 bootstrap | #3 / M2 | `domain/{splits,calibration,decision,metrics}.py` |
| ArcFace R50 推理 | ONNX CPU 推理、预处理/检测、质量标志、sha256 锁定 | #4 / M3 | `ml/`、`models.lock.json` |
| 评测扩展 | 民族切片、1:N 开集识别、margin 扫描 CLI（PR #11） | #5 / M3 | `eval/`、`sweep.py` |
| API 与工作台 | FastAPI + SQLite 复核库 + Vue 3 四页（印花集 UI） | #6 / M3 | `apps/api`、`apps/web` |
| 亚洲真实人脸实测 | CASIA-FaceV5：`casia-hf-mini`、`casia-hf-500` | #7 / M3 | `artifacts/runs/casia-hf-*`、`docs/implementation-status.md` §0-a-2 |
| 合成样本实测 | DigiFace-1M（OpenXLab 流式）：`digiface-1200` | #8 / M3 | `artifacts/runs/digiface-1200`、§0-a-3 |
| 增强项（#10） | Stress-240（8 因子）、第二主干 GlintR100、CI 真模型冒烟（`model-smoke.yml`） | #10 / M3 | `62609ab`、`62609ab` 后 CI run 51617648682 |
| 关键改动 PR | PR #11 `feat/margin-sweep-cli`：6 文件 +345/−2，CI 绿，合并 `386e3f8` | #11 | `evidence/screenshots/E5_github_pr11*.png` |
| 发布与交付 | 标签 `v1.0.0` 已推送并发布 GitHub Release；`v0.3.0` 已发布；从远端标签全新克隆复跑一致 | #9 / M4 | `evidence/replay-v1.0.0.txt`、`evidence/replay-v1.0.0-remote.txt` |
| GitHub 收尾同步（2026-12-26） | 12 个提交推送；#10、#9 已关闭并留说明；M1–M4 全部关闭并补 due date；PR #11 提交作者审查意见；Release v1.0.0 发布 | #9 / #10 | `evidence/github-state.md`、`evidence/screenshots/E2_github_milestones.png`、`E6_github_release_v100.png` |
| 质量与证据补强（2026-12-26） | pytest-cov 覆盖率 85% 接入 CI；42 条异常/边界用例单独实跑全过（7.62 s）；同题双模型对比（Flash 12.93 s vs 本机 R1-8B 91.34 s） | #9 / M4 | `evidence/coverage-v1.0.0.txt`、`evidence/ai-test-review-run.txt`、`evidence/ai-model-comparison.md` |

## 版本与分支

| 项 | 值 |
|---|---|
| 分支 | `main`（保护）；特性分支 `feat/margin-sweep-cli`（PR #11 已合并） |
| 标签 | `v0.3.0`（M3 里程碑）、`v1.0.0`（M4 交付版） |
| 提交规范 | `feat:` / `fix:` / `docs:` / `test:` / `chore:` / `style:` 前缀 |
| 里程碑状态 | M1–M4 均 100% 已关闭（2026-12-26）；Issue #1–#10 已全部关闭；PR #11 已有作者审查意见；Release `v0.3.0`、`v1.0.0` |

> 注：GitHub 网页端已于 2026-12-26 同步（`scripts/sync_github_finalize.py`）；唯一未完成项是 GitHub Projects 看板创建，受令牌 `project` 权限限制，已在 Todo/In progress 说明。
