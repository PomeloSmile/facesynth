# 第三方依赖与数据来源（占位，随实现补齐）

> 课程非商业实训使用。提交前把每一项的来源、版本/哈希、许可与用法核对后写进报告附录。
> 当前骨架**没有引入任何第三方运行时依赖**：KC-1 领域层与 stub 管线只用 Python 标准库；
> 开发依赖（pytest、ruff、fastapi、httpx）仅用于测试与接口壳。

| 组件 | 来源 | 版本/哈希 | 许可 | 本项目用法 | 状态 |
|---|---|---|---|---|---|
| Python | python.org | 3.11+ | PSF | 运行时 | 已用 |
| pytest / ruff | PyPI | 见安装环境 | MIT | 测试与静态检查 | 仅开发 |
| FastAPI / httpx | PyPI | 见安装环境 | MIT / BSD | API 壳与接口测试 | 仅开发 |
| InsightFace（ArcFace R50 / SCRFD） | github.com/deepinsight/insightface | 【待锁定】 | 【待核对仓库与模型条款；仅非商业研究】 | 主模型推理（M3 接入） | 未接入 |
| facenet-pytorch | github.com/timesler/facenet-pytorch | 【待锁定】 | MIT（代码）；权重另核 | 对比模型（M3） | 未接入 |
| face_recognition / dlib | github.com/ageitgey/face_recognition | 【待锁定】 | MIT（代码）；模型另核 | 基线模型（可选） | 未接入 |
| DigiFace-1M | github.com/microsoft/DigiFace1M | 【待下载后记 SHA256】 | Research Use of Data Agreement v1.0（非商业研究） | 合成评测集（M3） | 未下载 |
| Arc2Face | github.com/foivospar/Arc2Face | 【待定】 | MIT（代码）；权重另核 | 可选难负例生成 | 未接入 |

**规则**：不提交模型权重与原始数据集；复用代码片段必须在 PR 与提交信息中注明仓库、文件、提交与改动。
