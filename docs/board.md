# 项目看板（GitHub Projects 看板的仓库内镜像）

> 用途：任务书“项目管理：使用 GitHub、Git、Issue、看板、分支及版本管理”中“看板”的可见证据。
> 在线看板：<https://github.com/PomeloSmile/facesynth/projects>（若当前网络无法打开 GitHub 网页，本文件与 `evidence/github-state.md` 提供同一份状态快照）。
> 看板字段：Status（Todo / In progress / Done）、Milestone、Owner（1 人）、Labels（docs / core / ml / eval / data / api-ui / enhancement / evidence）。
> 刷新时间：2026-12-25。

## Todo（待办）

| 卡片 | 内容 | 关联 | 负责 |
|---|---|---|---|
| 人工截图 S08 | 在 WorkBuddy 设计对话中按 `docs/defense-prep.md` 提问并截“提示词 + AI 回复 + 人工判断” | #9 / E4 | 本人 |
| 人工截图 S09 | 在 WorkBuddy 实现/测试对话中跑一轮“审查异常测试 + pytest”并截图 | #9 / E4 | 本人 |
| 核对截图与模型名 | 截 S08/S09 后核对表 15 模型名与界面顶栏一致（姓名/学号/机型已回填） | #9 | 本人 |

## In progress（进行中）

| 卡片 | 内容 | 关联 | 状态 |
|---|---|---|---|
| 证据包收尾（#9） | E1–E6 截图索引、AI 决策记录、报告 Word 与 v1.0.0 交付；已完成进度偏差、代码审查、答辩准备、看板镜像与克隆复跑 | #9 / M4 | 仅剩上表人工项 |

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
| 发布与交付 | 本地标签 `v1.0.0`（GitHub Release v1.0.0 待网络可达时由同步脚本发布）；全新克隆复跑记录 | #9 / M4 | `evidence/replay-v1.0.0.txt` |

## 版本与分支

| 项 | 值 |
|---|---|
| 分支 | `main`（保护）；特性分支 `feat/margin-sweep-cli`（PR #11 已合并） |
| 标签 | `v0.3.0`（M3 里程碑）、`v1.0.0`（M4 交付版） |
| 提交规范 | `feat:` / `fix:` / `docs:` / `test:` / `chore:` / `style:` 前缀 |
| 里程碑状态 | M1 100%、M2 100%、M3 100%（#1–#8、#10 关闭）、M4 进行中（#9 待人工截图） |

> 注：看板中“Done”的 #10 已在本地记录完成；GitHub 网页端状态以 `evidence/github-state.md` 下一次抓取为准。网络恢复后可用 `scripts/sync_github_finalize.py` 一次性关闭 #10、补 due date 与里程碑状态、给 PR #11 追加审查意见并创建 Release `v1.0.0`。
