# 项目进度与偏差记录（M1–M4）

> 用途：对应任务书“开发管理：制定里程碑，记录计划进度、实际进度及偏差”，也是证据清单 S07（进度更新记录）的正式来源。
> 数据来源：Git 提交时间（`git log`，本机时区 +08:00）、GitHub Milestones/Issues（`evidence/github-state.md`）、`docs/implementation-status.md`。
> 最后更新：2026-12-25。

## 1. 计划基线

任务书模板与 `docs/overall-design.md` §9.1 给出的计划时段（按任务书日历）：

| 里程碑 | 计划时段 | 计划交付物 | 关联 Issue |
|---|---|---|---|
| M1 立项与建仓 | 10.12–10.13（2 天） | 建仓、初始提交、需求草案、数据源调研 | #1、#2 |
| M2 设计与样例 | 10.14–10.15（2 天） | 总体设计、详细设计、KC-1 骨架、stub 流程与 CI | #3 |
| M3 实现与测试 | 10.16–10.21（6 天） | 真实数据与模型、评测/切片/1:N、API/UI、测试、KC-1 | #4–#8、#10 |
| M4 发布与交付 | 10.22–10.23（2 天） | 报告、证据包、Release v1.0.0、全新克隆复跑、答辩准备 | #9 |

## 2. 实际进度（以 Git 提交与产物为准）

| 里程碑 | 实际时段（2026 年） | 关键提交 / 产物 | 状态 | 偏差 |
|---|---|---|---|---|
| M1 立项与建仓 | 12-22 ～ 12-23 00:34 | 设计/调研文档（12-22）；首个提交 `a104488`（12-23 00:34，脚手架 + KC-1 核心） | ✅ 完成 | 相对任务书日历晚约 10 周（见 §3）；执行本身 1 天，比计划提前 1 天 |
| M2 设计与样例 | 12-22 ～ 12-23 01:23 | `docs/overall-design.md`、`docs/detailed-design.md`、`docs/report-chapters.md`、`docs/github-project-research.md`；`58ccae0`、`162d9e7`；stub 管线与 CI | ✅ 完成 | 与 M1 并行，合计 1 天，比计划提前 1 天 |
| M3 实现与测试 | 12-23 00:34 ～ 12-24 22:51 | 真实数据与 ArcFace（`a279287`、`a853ff8`）；合成样本 DigiFace-1M（`1e7e9e4`）；Stress-240、GlintR100、CI 真模型（`62609ab`）；PR #11 合并（`386e3f8`） | ✅ 完成（Issue #10 的增强项已交付，代码/文档/测试均已入库） | 实际约 2 天 22 小时；其中约 1 天消耗在校园网封锁 HF/Azure 后的换源与下载排障（见 §4） |
| M4 发布与交付 | 12-24 22:51 ～ 12-26 | Word 报告与截图；`v1.0.0` 标签已推送并发布 Release（2026-12-26）；`docs/progress.md`、`docs/code-review.md`、`docs/defense-prep.md`、`docs/board.md`；`evidence/replay-v1.0.0.txt` 与 `evidence/replay-v1.0.0-remote.txt`；2026-12-26 完成 GitHub 同步（#9/#10 关闭、PR #11 审查意见、M1–M4 关闭）、覆盖率 85%、42 条异常用例实跑、同题双模型对比与截图重拍 | ✅ 完成 | 报告正文与证据已入库；姓名/学号/机型已回填；S08/S09 截图已归档并完整嵌入（图7-2–图7-19，18 张）；剩可选人工项（顶栏模型名截图、方案 B 实跑）与 GitHub Projects 看板权限，见 §5 |

关键时间线（节选，均为 +08:00）：

| 时间 | 事件 |
|---|---|
| 12-22 | 读任务书、调研 36 个 GitHub 项目、写总体/详细设计（用户纠正：不自行生成数据；阈值改为“满足 FAR 约束的最小阈值”） |
| 12-23 00:34 | 首个提交 `a104488`：仓库骨架 + KC-1（身份级划分、FAR 标定、灰区） |
| 12-23 22:35 | `c59f50b`：亚洲人脸数据源、API/UI、v0.2 管线完成 |
| 12-23 23:12 | `a279287`：ORL 真实人脸首次实测（run `orl-40`） |
| 12-24 01:18 | `a853ff8`：CASIA-FaceV5 实测（run `casia-hf-500`） |
| 12-24 22:29 | `1e7e9e4`：OpenXLab 镜像取 DigiFace-1M，run `digiface-1200` |
| 12-24 22:51 | PR #11（margin 扫描 CLI）合并 `386e3f8`，CI 全绿 |
| 12-24 23:44 | `62609ab`：Stress-240、第二主干 GlintR100、CI 真模型冒烟 |
| 12-24 23:46 | `67932e9`：CI 结果与截图归档；Release `v0.3.0` |
| 12-25 00:22 | `ad838ee`：印花集 UI、预览重拍、报告重生成 |
| 12-25 | 补进度偏差、代码审查、答辩准备、看板、v1.0.0 与全新克隆复跑 |
| 12-26 | S08/S09 截图归档并完整嵌入报告；报告按论文/模板格式重排与改写；GitHub 推送、Issue/PR 审查/里程碑/Release 同步；覆盖率 85% 接入 CI；42 条异常用例实跑；同题双模型对比 |
| 12-27 00:25 | 封面按 `实训报告模板.doc` 精确对齐：克隆模板封面 XML（`scripts/cover_template.xml`），华文行楷 36 pt 标题、宋体 16 pt 字段值+单下划线、首行缩进 2057 twips、1.5 倍行距与文档网格 312；题名因较长两行悬挂对齐，删 1 个尾部空段保证日期留在第 1 页（37 页，25 图 21 表 0 占位） |
| 12-26 晚 | 补模型名界面截图 `evidence/screenshots/E4_workbuddy_model_name.png` 与放大图，并作为图7-20、图7-21 嵌入报告（原图7-2–图7-19 编号不变）；第二工具 Claude Code CLI 2.1.346 只读实跑 58.49 s（`evidence/ai-tool-comparison.md`）；报告重建为最终版（25 图、21 表）；23:37 删除重复的 `_改版.docx`，仅保留主文件 `实训报告_基于深度学习的人脸识别系统.docx` |

## 3. 偏差分析

1. **日历偏差（约 10 周）**：任务书模板写的是 10.12–10.23，本项目实际执行集中在 2026-12-22 至 2026-12-25。原因：任务书模板日期为统一示例排期，实际下发与验收按本学期集中实训安排在 12 月下旬；报告第一节已如实注明，未把代码/文档时间改写成 10 月。
2. **M3 耗时偏差（+1 天）**：原计划 6 天中最难的是“拿到合成样本”。校园网对 Hugging Face（网关 502）、hf-mirror（超时）、Azure DigiFace 直链（超时）均不可达，先后尝试直链、镜像、断点续传、`--insecure` 诊断均失败；最后改用 ModelScope（CASIA-FaceV5，138 MB）与 OpenXLab（DigiFace-1M，流式读取 tar.gz 前缀约 2.7 GiB）两个国内镜像，实际下载 12 分 09 秒、评测 16 分 05 秒。
3. **范围偏差（=0）**：没有通过砍功能来追进度。第二主干（GlintR100）、Stress-240、CI 真模型冒烟（原列为 Issue #10 增强项）均在 M3 内完成；设计文档中未实现的远期项（SCRFD、跨家族模型、ECharts）已集中登记在 `docs/design-vs-implementation.md`，不冒充已完成。
4. **测试规模增长**：计划 20 条关键用例，实际 137 条（`pytest` 15.3 s 全过）；新增来自异常输入、身份泄漏断言、标定边界、压力因子与 API 校验，属正向偏差；2026-12-26 补 `pytest-cov`，总覆盖率 85%（domain 93–98%、eval 85–97%），并单独实跑 42 条异常/边界用例（7.62 s 全过）。
5. **M4 人工项偏差**：S08/S09 已于 2026-12-26 在 WorkBuddy 界面截取并归档（`E4_ai_design_S08.png` 8012 px 长图、`E4_ai_test_S09.png` 8206 px 长图，分片在 `evidence/screenshots/ai_dialogue/`）；封面姓名（张传宇）、学号（2023102481）、本机配置（AMD Ryzen 7 6800H / 15.2 GB / RTX 3060 Laptop 6 GB）已按实测回填；报告按 `实训报告模板.doc` 的格式说明重排（A4、四边 2cm、章标题 一、…七、、4.1/4.1.1 分级、正文小四宋体 1.5 倍行距），并完整嵌入图7-2–图7-19。

## 4. 阻碍与应对

| 阻碍 | 影响 | 应对 | 结果 |
|---|---|---|---|
| 校园网封锁 Hugging Face / hf-mirror / Azure | 合成数据与 CASIA 无法按原计划下载，M3 阻塞约 1 天 | 改用 ModelScope（CASIA-FaceV5）与 OpenXLab（DigiFace-1M，Range 流式 + CRC 校验 + 抽完即删） | 成功；脚本可复现（`scripts/fetch_digiface_openxlab.py`） |
| github.com 网页与 API 间歇 502/超时 | 截图与 API 快照补拍困难 | 用 `evidence/github-state.md` 机器可读快照 + 可访问窗口批量补拍 | 已补 12 张截图；缺图如实说明 |
| CPU-only 推理慢（CASIA 2,000 张 33m45s；DigiFace 1,440 张 16m05s） | 评测迭代周期长 | 缓存 embeddings：`sweep-margin` 不重算嵌入；小样本 `casia-hf-mini` 8.6 s 用于现场演练 | 现场改参数演练可在 10 秒内完成 |
| 主模型只有同族 R50/R100 | 无法给出跨族对比结论 | 如实写入局限，登记为后续工作；另用本机 Ollama `deepseek-r1:8b` 做了 AI 大模型同题对比 | 不伪造第三方模型结果 |
| GitHub 令牌缺 `project` 权限 | `createProjectV2` 返回 INSUFFICIENT_SCOPES，Projects 看板无法经 API 创建 | 以 `docs/board.md` 三列镜像 + Issues/Milestones 状态呈现；需网页端或带 project 权限令牌再建 | 其余 GitHub 同步（提交、标签、Issue、PR 审查、Milestones、Release）均已完成 |

## 5. 当前剩余事项（截至 2026-12-26）

- [x] S08/S09 对话截图已归档（2026-12-26）：`evidence/screenshots/E4_ai_design_S08.png`、`E4_ai_test_S09.png`，17 张分片与 2 张整理表在 `evidence/screenshots/ai_dialogue/`，报告嵌入图7-2–图7-19（18 张完整截图）。
- [x] 报告封面姓名（张传宇）、学号（2023102481）、正文本机配置（Ryzen 7 6800H / 15.2 GB / RTX 3060 6 GB）已回填；报告已按论文格式重排（无占位）。
- [x] 表 15 模型名已按配置填 DeepSeek-V4.1-Flash；截图回执显示专家“机器视觉算法工程师”，未包含顶栏模型名，如需可在答辩时另附顶栏截图。
- [x] GitHub 收尾（2026-12-26）：本地提交已推送；`v1.0.0` 标签移到最新交付并推送；Issue #10、#9 关闭并留说明；PR #11 作者审查意见已提交；M1–M4 全部关闭并补 due date；Release v1.0.0 发布；新截图见 `evidence/screenshots/`。
- [x] 质量控制补强（2026-12-26）：`pytest-cov` 覆盖率 85% 接入本地与 CI（`evidence/coverage-v1.0.0.txt`）；42 条异常/边界用例单独实跑全过（`evidence/ai-test-review-run.txt`、`docs/ai-test-review.md`）。
- [x] AI 大模型同题对比（2026-12-26）：DeepSeek-V4.1-Flash 12.93 s 对 本机 `deepseek-r1:8b` 91.34 s，提示词、回答与评估见 `evidence/ai-model-comparison.md`。
- [ ] （可选，需权限）GitHub Projects 看板：当前令牌只有 `repo/user/workflow`，`createProjectV2` 返回 `INSUFFICIENT_SCOPES`；在网页端新建或以带 `project` 权限的令牌补建。
- [x] 第二种 AI 工具实跑（2026-12-26）：原计划 VS Code + CodeBuddy 本机未安装，改用同机 Claude Code CLI 2.1.346 以只读模式跑仓库证据核查，58.49 s 完成、答案与文件一致、无写操作（`evidence/ai-tool-comparison.md`）。
- [x] 模型名界面截图（2026-12-26）：截取当前对话窗口 `evidence/screenshots/E4_workbuddy_model_name.png`（界面底部模型选择器显示 `DeepSeek-V4.1-Flash`）及放大图 `E4_workbuddy_model_name_bar.png`；已补 S08/S09 回执不含模型名的证据。
