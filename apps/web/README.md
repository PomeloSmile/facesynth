# FaceSynth Web（评测工作台）

Vue 3 + TypeScript + Vite 单页应用，由 FastAPI 在 `/app/` 下托管构建产物（`dist/`）。

界面采用 **CS2（Counter-Strike 2）风格**：深色战术面板、橙 / 蓝点缀、斜切角按钮与左上角括号标记、等宽数字与
大写小标题。四个视图共用一条顶部导航与一个 RUN 选择器：

| 视图 | 内容 |
|---|---|
| 评测总览 | τ/τ−δ、FAR/FRR、AUC/EER、灰区复核率、民族切片表、1:N 开集识别、运行信息 |
| 比对与识别 | 1:1 比对（选两张图 → 分数 + 三态徽章 + 分数标尺）、1:N 识别（探针 → 候选 Top-K） |
| 误判画廊 | 误接受 FA / 误拒绝 FR / 灰区复核 三组卡片，逐对看人脸、分数与 margin，可提交人工复核 |
| 复核记录 | 复核计数与明细（写入 `artifacts/facesynth.sqlite`） |

- 开发：`npm run dev`（Vite 5173，`/api` 代理到 127.0.0.1:8000）
- 构建：`npm run build`（`vue-tsc --noEmit && vite build`），产物 `dist/`
- URL 参数：`?run=<run_id>` 指定运行，`?tab=overview|compare|gallery|reviews` 指定视图
- 调色板与组件样式在 `src/App.vue` 的 `<style>` 顶部 CSS 变量（`--orange`、`--blue`、`--panel` 等）

评分重点仍在评测协议、KC-1 与证据链；前端只负责把产物呈现出来。
