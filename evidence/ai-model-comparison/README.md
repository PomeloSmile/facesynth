# 同一任务双模型对比（2026-12-26）

- `prompt.txt`：同一提示词原文（250 字以内、三点设计判断）。
- `answer_deepseek_v41_flash.txt`：DeepSeek-V4.1-Flash（经 claude CLI 配置 `deepseek-v4.1-flash-1214[1M]` 调用）的回答，耗时 12.93 s。
- `answer_deepseek_r1_8b.txt`：本机 Ollama 0.5.7 的 `deepseek-r1:8b`（Q4_K_M，4.9 GB，离线）的原始输出（含思考草稿），耗时 91.34 s、eval_count 527。
- 对照与评估见 `../ai-model-comparison.md`；原始答案未做删改。
