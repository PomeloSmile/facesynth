# FaceSynth Web（脚手架）

Vue 3 + TypeScript + Vite 的最小占位页，用于确认构建链可用。**尚未接入 API，也没有实现评测界面。**

- 开发：`npm install && npm run dev`（Vite 5173，`/api` 代理到 127.0.0.1:8000）
- 构建：`npm run build`
- 页面计划与字段约定见 `docs/detailed-design.md` §10。M3 先做三个核心页面：比对、评测中心、误判样本。

先不要在这里花太多时间。项目的评分重点在评测协议、KC-1 与证据链，前端只是把产物呈现出来。
