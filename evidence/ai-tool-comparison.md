# 两种 AI 工具同任务实跑记录（2026-12-26）

> 对应任务书“AI 工具选择（能力、成本、便利性、适用场景）”：两种工具各真实跑一次。
> 方案 A：WorkBuddy 桌面版（本项目主力，负责设计/实现/测试/报告与证据核对，过程见 `evidence/ai-collaboration.md` 与 `docs/` 提交历史）。
> 方案 B：**Claude Code CLI 2.1.346**（本机终端内编码智能体，以只读工具 Read/Grep/Glob 运行）。
> 说明：原计划的方案 B 是 VS Code + CodeBuddy 插件，但检查本机 VS Code 43 个扩展与命令行均无 CodeBuddy，无法声称“已使用”；改用同机已安装、可真实调用的 Claude Code CLI 完成第二种工具的实跑，并如实记录这一替换。

## 1. 第二工具实跑（Claude Code CLI）

- 目录：`E://ShiXun//deeplearn//facesynth`；只读，不改文件。
- 命令：`claude -p "<prompt>" --output-format text --allowedTools "Read,Grep,Glob"`
- 提示词（原文见 `evidence/ai-tool-comparison/prompt.txt`）：只读核查仓库三点——`docs/code-review.md` 第3节异常测试分类与示例节点、`evidence/ai-test-review-run.txt` 的结果行与 `evidence/coverage-v1.0.0.txt` 的总覆盖率、`docs` 下报告 docx 文件名，并列出读过的文件。
- 耗时：**58.49 s**（rc=0；单次调用，含 CLI 启动）。
- 回答要点（原文见 `evidence/ai-tool-comparison/claude_code_cli_output.txt`）：
  - 列出 9 类异常测试并各举一个节点（划分/标定/指标/判定/预处理/数据源导入/压力扫描/下载脚本/API）；
  - 结果行 `42 passed in 7.62s`；覆盖率 TOTAL `2893 440 85%`、`137 passed, 18 warnings in 21.44s`；
  - 报出两份报告 docx 文件名并指出当前提交把 `_改版.docx` 同步为最终版（与主文件同为 5,539,998 字节）；
  - 注（2026-12-26 23:37）：当时两份 docx 字节一致，随后按要求删除重复的 `_改版.docx`，只保留主文件 `docs/实训报告_基于深度学习的人脸识别系统.docx`（5,897,306 字节，25 图 21 表）。
  - 列出读过的文件：`docs/code-review.md`、`evidence/ai-test-review-run.txt`、`evidence/coverage-v1.0.0.txt`、`docs/*.docx`、`CHANGELOG.md`、`README.md`。
- 核验：三点与仓库文件逐项一致；运行前后 `git status --short` 仅显示本次新增的证据截图（未改动任何已有文件），无写入副作用。
- 局限：stderr 有 `unrecognized_model` 与证书提示（本机代理配置导致），不影响输出；所用模型与方案 A 同为 `deepseek-v4.1-flash`，所以这是**工具**对比，不是模型对比。

## 2. 两工具对照

| 维度 | 方案 A：WorkBuddy 桌面版（主力） | 方案 B：Claude Code CLI 2.1.346（本次实跑） |
|---|---|---|
| 能力/便利性 | 桌面对话，读写仓库、执行命令、生成文档/代码/测试；写操作需确认 | 终端内只读检索与核对，适合脚本化核验；本次开 Read/Grep/Glob |
| 成本/耗时 | 现有桌面端额度，无额外按量 API 费用；全流程按任务书 10 个工作日推进 | 已登录 CLI 额度；本次只读核查 58.49 s |
| 适用场景 | 设计调研、跨文件排错、报告与证据维护 | 快速仓库核对、批量说明与终端流水线 |
| 效果/风险 | 覆盖全流程，需人审核；会顺着语气给建议 | 本次答案准确、无写操作；终端输出较长，需人确认无副作用 |
| 结论 | 主力工具 | 作为第二工具实跑，补齐“两种工具各跑一次”；原计划 VS Code + CodeBuddy 因未安装未使用，如实说明 |

原始提示词/输出/耗时见 `evidence/ai-tool-comparison/`；界面模型名证据见 `evidence/screenshots/E4_workbuddy_model_name.png`。
