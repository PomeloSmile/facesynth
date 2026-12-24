# 从骨架到可交付：实现与操作手册

> 适用对象：当前的 FaceSynth 仓库（已做完骨架 + KC-1，stub 管线可跑）
> 更新：2026-12-23
> 目标：照着做，能把真实数据、真实模型、评测结果、最小界面、证据和报告依次落地。

---

## 0. 你现在站在哪

已经具备：

- 身份级划分、重叠断言、按目标 FAR 标定阈值、灰区、1:N 判定、聚类 bootstrap、指标函数（56 条测试通过）。
- 一条 `stub-mini → 标定 → 冻结测试 → 产物` 的完整链路。它只验证工程，不是人脸模型。
- CLI、FastAPI 壳、Vue 占位页、CI 工作流、本地 Git 两次提交。

还缺四块：**真实数据 → 真实模型 → 可用接口/页面 → 报告证据**。顺序不要倒过来。界面放到最后，先把分数和协议跑对。

建议总工期（按每天 6–8 小时算）：数据与 mini 集 0.5–1 天；真实模型 1 天；全量评测 1 天；压力集/1:N/对比模型 0.5–1 天；接口与最小界面 1 天；报告与证据 1 天。任务书写的计划日期是 10.12–10.23；如果实际执行在别的日期，按真实日期记录，并在报告"进度偏差"里说明原因，不要改系统时间或伪造提交。

### 0.1 这台电脑上用什么软件（2026-12-23 检查结果）

不用装一整套"数据科学全家桶"。现有环境已经够用，只补 2–3 个 VS Code 扩展即可。

| 用途 | 软件 | 本机状态 | 怎么用 |
|---|---|---|---|
| 写代码、跑终端、提交 Git | VS Code（`code` 命令可用，1.137） | 已装；已有 Python、Pylance、中文语言包、ESLint、Prettier、Markdown Preview、Jupyter | 打开 `facesynth` 文件夹，选 `.venv\Scripts\python.exe` 作为解释器 |
| 代码检查与高亮 | Ruff、Vue - Official | 未装 | 见下方安装命令；`apps/web` 里建议禁用旧 Vetur（与 Vue 3 冲突） |
| 版本管理与 GitHub | Git 2.55 + GitHub 网页 | 已装 | VS Code 源代码管理面板提交/推送；Issue、PR、CI、Release 在网页操作；不喜欢命令行可装 GitHub Desktop（可选） |
| Python 运行环境 | 项目 `.venv`（Python 3.13.14）+ pip | 已建好，56 条测试在此通过 | 所有命令用 `.\.venv\Scripts\python.exe`；若将来某个 ML 包没有 3.13 轮子，再装 Python 3.11 重建 `.venv` |
| 前端构建 | Node 22 + npm 10（仅 `apps/web` 需要） | 已装 | `cd apps\web; npm ci; npm run build`；不做前端时不用管 |
| 下载数据、看 GitHub、点 Swagger | Edge / Chrome 浏览器 | 已装 | 下 DigiFace-1M zip；看 Actions；调接口用 `http://127.0.0.1:8000/docs` |
| 报告与图 | Word / Excel / PowerPoint（Office） | 已装 | 报告正文用 Word；指标表可直接 Excel 打开 `pairs.csv`/`slices.csv`；画架构图可用 draw.io 或 PPT |
| 截图存证 | Windows 截图工具（`Win+Shift+S`） | 系统自带 | 全屏/窗口截图存 `evidence/screenshots/`，不要用手机拍屏 |
| 两种 AI 协作 | WorkBuddy + 一个编码智能体或网页对话 | WorkBuddy 已装 | 方案 A：VS Code 里装一个仓库级编码扩展（Copilot / Cline / Codex 等，能登录哪个用哪个），限制权限、逐次批准；方案 B：网页对话窗口（DeepSeek/Kimi/通义/豆包等），人工复制落地；两边都要留截图与决策记录 |
| 可选：看 SQLite | DB Browser for SQLite 或 VS Code SQLite 扩展 | 未装 | 等 M3 真正加了 SQLite 再用；现在只有 JSON/CSV，不需要 |
| 可选：实时演示 | Halcon HDevelop / 实验室工业相机 | 本机未检测到 Halcon | 没有也能完成全部离线验收；只有实验室有授权时才用来做采集对照 |

**不用装**：Anaconda（venv 够用）、Docker（本机没有，项目不需要）、PostgreSQL/MySQL、Postman（FastAPI 自带 `/docs` 就能调接口）、CUDA/GPU 驱动（主流程 CPU）。DCFace/Arc2Face 等生成模型也先别碰。

**在 VS Code 里补装扩展（可选，但推荐前两个）**：

```powershell
code --install-extension charliermarsh.ruff
code --install-extension Vue.volar
code --install-extension eamodio.gitlens
code --install-extension GitHub.vscode-pull-request-github
```

装完以后在扩展面板搜索 Vetur，选择"禁用（工作区）"，避免和 Vue - Official 打架。如果扩展市场打不开，先跳过，ruff 和 pytest 在终端里照样能跑。

**打开项目并选 Python 的正确姿势**：

```powershell
cd C:\Users\ZhangChuanYu\WorkBuddy\2026-12-22-18-20-23\facesynth
code .
```

1. `Ctrl+Shift+P` → `Python: Select Interpreter` → 选 `.\.venv\Scripts\python.exe`。
2. 打开集成终端（`Ctrl+\``）；如果 PowerShell 中文乱码先执行 `chcp 65001`。
3. 首次运行若提示脚本被禁止，可用 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 后 `.\.venv\Scripts\Activate.ps1`；不想激活就一直写 `.\.venv\Scripts\python.exe -m ...`。
4. 左侧源代码管理（`Ctrl+Shift+G`）可以查看改动、写提交信息、点同步；PR 与 CI 结果建议在浏览器里看和截图。

---

## 1. 第一步：把仓库推上 GitHub（10 分钟）

1. 在 GitHub 网页新建空仓库 `facesynth`（不勾选 README、不勾选 .gitignore，避免和本地冲突）。建议公开；如果选私有，把教师账号加为 Read 权限的 Collaborator，或最后打 `git bundle`。
2. 替换占位符（至少 README 与 evidence）：
   ```powershell
   # 在 facesynth 目录下，把 <你的GitHub用户名> 换成真实用户名（编辑器全局替换更稳）
   Select-String -Path README.md,evidence\README.md -Pattern "你的GitHub用户名"
   ```
3. 关联远程并推送：
   ```powershell
   git remote add origin https://github.com/<你的GitHub用户名>/facesynth.git
   git push -u origin main
   ```
   第一次推送如果报认证失败，用 GitHub 的 Personal Access Token 作为密码，或改用 SSH。推送后刷新仓库，确认 `.venv`、`data`、`node_modules` 没被上传。
4. 在 GitHub 建 4 个 Milestone（M1 立项、M2 设计、M3 实现、M4 发布）和至少 8 条 Issue。可直接用这些标题：
   - M1：仓库与数据源许可确认；DigiFace-1M P1 下载与检查
   - M2：需求与协议评审（关联设计 PR）；mini-12 样例走通
   - M3：真实数据读取器；ArcFace 真实推理；全量评测与误判清单；最小 API；比对/评测/误判页面；KC-1 PR 与 CI
   - M4：发布 v1.0.0；全新克隆复跑；报告与证据
5. 把上一步的仓库首页、首次提交截图存为 S01（对应 E1），之后再补 Issue 截图 S02。

> 你的本地提交已存在（`a104488`、`58ccae0`，作者是你本机 Git 配置）。之后的提交继续保持小步、说明写清楚。

---

## 2. 第二步：数据集怎么找、怎么下

### 2.1 先明确你需要什么样的数据

对着题目列硬条件：**合成或可公开使用**、**有身份标签**、**同一身份至少 5–10 张不同图**（否则配对太少）、**许可允许非商业研究**、**本地可下载**、**不需要自己训练生成模型**。用这几个条件筛，符合的其实很少，DigiFace-1M 是最合适的一个。

### 2.2 正确的"找数据"路径

1. 先从方法名字入手：题目要合成人脸，就搜 `synthetic face recognition dataset`、`DigiFace-1M`、`DCFace`、`SynFace`；不要先在 Kaggle 乱翻"face dataset"。
2. 找到论文后进官方 GitHub 仓库，看三个地方：README 的 **Download / Dataset** 段落、根目录 **LICENSE**、论文里的数据描述（多少个身份、每身份几张、有哪些变化）。这三样决定能不能用、够不够用。
3. 再看许可是否允许"非商业研究/教学"。写着 research only、R-UDA、CC BY-NC 的一般可以用在课程，但**不能公开再分发原图，也不能商用**。
4. 最后才看体积和下载方式。先下最小的那个分卷做通路，不要一上来下全量。

### 2.3 本项目用的数据：DigiFace-1M

- 仓库：https://github.com/microsoft/DigiFace1M
- 论文：Bae et al., *DigiFace-1M: 1 Million Digital Face Images for Face Recognition*, WACV 2023
- 构成（README 原文要点）：72 万张、1 万个身份、每身份 72 张（4 套配饰设定 × 18 张渲染）；另有 50 万张、10 万个身份、每身份 5 张。图片为裁剪后的彩色图，按身份分目录。
- 许可：仓库内 `LICENSE` 为 Research Use of Data Agreement v1.0，**仅限非商业研究**。课程实训可以用，报告与仓库要引用，不能把原图传进 Git。
- 你只需要 **P1 分卷**：`subjects_0-1999_72_imgs.zip`（2,000 个身份，每个 72 张）。抽 120 个身份足够，不必下 P2。

72 图/身份分卷的官方链接（浏览器打不开时直接右键另存或用下载工具）：

| 分卷 | 文件 | 身份范围 |
|---|---|---|
| P1 | `subjects_0-1999_72_imgs.zip` | 0–1999 |
| P2 | `subjects_2000-3999_72_imgs.zip` | 2000–3999 |
| P3 | `subjects_4000-5999_72_imgs.zip` | 4000–5999 |
| P4 | `subjects_6000-7999_72_imgs.zip` | 6000–7999 |
| P5 | `subjects_8000-9999_72_imgs.zip` | 8000–9999 |

统一前缀：`https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/`

例如 P1 完整地址：
`https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_0-1999_72_imgs.zip`

**国内网络首选（OpenXLab 镜像，匿名 + Range，2026-12-24 实测 12 分钟）**：

```powershell
# 只流式读取 24.7 GB tar.gz 前缀 ~2.7 GiB，解出 subjects_0-1999_72_imgs.zip（CRC 校验）并抽 120 身份 × 12 张
.\.venv\Scripts\python.exe scripts\fetch_digiface_openxlab.py --verify
.\.venv\Scripts\python.exe -m facesynth import --source digiface --root data\raw\digiface --preset digiface-1200
```

**官方直链（若你的网络能直连 Azure；脚本会校验 zip 并解压）**：

```powershell
# 在 facesynth 目录下
.\.venv\Scripts\python.exe scripts\download_digiface.py --part 1 --dest data\raw\digiface --keep-zip
```

- 先加 `--dry-run` 看链接与目标路径，确认再下。
- 如果校园网下不动：用浏览器/手机热点把 zip 下到 `facesynth\data\raw\digiface\subjects_0-1999_72_imgs.zip`，再运行同一条命令——脚本发现 zip 已存在会跳过下载，直接校验并解压。
- 解压后 2,000 × 72 = **144,000 张图**，请预留至少 10 GB 空余磁盘，压缩包大小与耗时以实际为准。
- 不要用每身份 5 张的那 3 个分卷来套当前协议（每身份只有 5 张，抽不出 12 张；如果只能用它们，需要把协议改成每身份 5 张并在报告里说明）。

**下载后先检查，不要急着写读取器**：

```powershell
.\.venv\Scripts\python.exe scripts\inspect_digiface.py --root data\raw\digiface --min-per-id 12
```

看输出：有多少个"直接包含图片的文件夹"、每文件夹图片数 min/median/max、文件后缀、目录深度、前几个目录路径。正常情况下应看到约 2,000 个身份文件夹、每个 72 张。如果多套了一层目录，记下实际路径规则（后面读取器按实际结构写）。也顺手用资源管理器打开一张图看分辨率——DigiFace-1M 是裁剪图，若确认是 112×112 且已对齐，后面的真实模型可以直接走"只提特征"的轻量路线，省掉检测器。

把结果记进 `THIRD_PARTY.md`：来源、许可、下载日期、zip 文件名与大小、解压后路径、身份数、每身份图数、图片来源页码/论文。**不要提交图片、zip、解压目录。**

### 2.4 备选与不要碰的

| 数据 | 能否用 | 说明 |
|---|---|---|
| DigiFace-1M | 首选 | 条件全满足；只需 P1；非商业研究 |
| Arc2Face 自己生成 | 可选补充 | 代码 MIT，但需要 GPU、SD1.5 与 ArcFace 权重；生成"同一身份不同提示"或"嵌入插值"的相似身份，只做难负例实验，不替代主数据集 |
| DCFace / SynFace / face-occlusion-generation | 只读参考 | 生成脚本重、许可未明确标注；不直接下载来用 |
| LFW / CelebA / FFHQ / VGGFace2 | 不用 | 真实人脸或抓取数据，隐私与许可不适合课程；VGGFace2 本身还限制用途 |
| thispersondoesnotexist 等单图生成站 | 不用 | 没有身份标签、无法保证同一身份多张，做不了配对协议 |
| 同学/老师照片 | 绝对不用 | 题目与任务书都要求合成或脱敏数据 |

---

## 3. 第三步：从 2,000 个身份里抽出一个 mini 集（半天）

目的：先用 12 个身份把真实模型和整条评测跑通，再扩到 120 个身份。

要做的事（对应 `dataset/digiface.py`，尚未实现）：

1. 写读取器：扫描解压目录，识别"身份文件夹 → 图片列表"；只接受能被图像库打开、尺寸合理的图；为每张图算 SHA256 并做完全重复检查。
2. 以 `seed=20261012` 排序后洗牌，取 12 个已知身份，每个抽 12 张，得到 144 张图；按身份 8/4 划分（标定 8、测试 4），优先复用 `split_by_identity` 和 `build_manifest`，不要另写一套划分逻辑。
3. 写 `data/processed/mini-12/manifest.json`，图片可以只存原路径引用（manifest 里 `rel_path` 相对 digiface 根目录，并把 `data/raw/digiface` 作为 data root 传给 runner），也可以复制成小目录；不要放进 Git。
4. 验收数字：
   - 标定（8 身份 × 12 图）：同人对 8 × C(12,2) = 528；异人对 C(8,2) × 144 = 4,032。
   - 测试（4 身份 × 12 图）：同人对 4 × 66 = 264；异人对 C(4,2) × 144 = 864。
5. 真模型跑通后再把 CLI 补上 `--preset facesynth-1200`；不要先写全量再调试。

- **6.1 数据集预览**：当前环境代理无法直连 DigiFace 下载域名；先从网络检索的官方样例看数据长什么样：打开 `data\dataset_previews\index.html`（5 张官方论文/仓库样例图，非本项目生成）。来源、许可与 P1 下载链接见 `docs/dataset-sources.md`。拿到 P1 后再做 mini-12。

> 卡住时的办法：先手动复制 12 个身份（每个 12 张）到 `data/raw/digiface-mini/`，用 `inspect_digiface.py` 验证结构，再写最小读取逻辑，别一开始做成通用框架。

---

## 4. 第四步：接真实模型（1 天）

### 4.1 先选路线，别在安装上耗一天

**路线 A（推荐先做）：只做"特征提取"——ArcFace R50 ONNX**

适用于 DigiFace 这类已经裁剪/对齐的合成图。只需要四个依赖：`numpy`、`onnxruntime`、`opencv-python-headless`、`pillow`。**不需要安装 `insightface` 包**（它在 Windows 上可能要编译 Cython 扩展，容易卡住）。

1. 安装最小依赖：
   ```powershell
   .\.venv\Scripts\python.exe -m pip install numpy onnxruntime opencv-python-headless pillow
   ```
2. 取模型：从 InsightFace 的 `buffalo_l` 模型包拿 `w600k_r50.onnx`。自动方式：装 `insightface` 后首次运行会下载；手动方式：下载 `https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip`，解压后把 `w600k_r50.onnx`（以及其余 onnx 备用）放到 `models\buffalo_l\`。**不要把模型提交进 Git。**
3. 预处理必须和官方一致，否则分数会离谱：
   - 用 OpenCV 读图 → 转 RGB → resize 到 112×112；
   - 像素归一化 `(x − 127.5) / 127.5`；
   - 转成 NCHW、float32、加 batch 维；输入名不要手写死，用 `session.get_inputs()[0].name` 读取；
   - 输出 512 维向量，做 L2 归一化；写入文件里的模型哈希（SHA256）与维度。
4. 把逻辑封装成和 `StubEmbedder` 一样的接口：`embed_file(path) -> tuple[float, ...]`、`model_id`、`dim`、`meta()`。这样 `eval/runner.py` 的标定与判定完全不用改，只换对象。
5. 先验证再跑评测：抽同一个人两张、不同人两张，打印余弦分数。应该看到同人分数明显高于异人；如果全部接近 1 或全部接近 0，先查 RGB/BGR、归一化、输入名、是否把未对齐的图直接 resize。

**路线 B（路线 A 装不上或需要检测/对齐时）：`insightface` 包或 `facenet-pytorch`**

- `insightface` 包：`pip install insightface onnxruntime opencv-python-headless pillow numpy`；若编译失败，装 Microsoft C++ Build Tools 或改用路线 A；它自带 SCRFD 检测 + 5 点对齐，适合任意生活照/摄像头帧。
- `facenet-pytorch`：`pip install torch torchvision facenet-pytorch`（CPU 轮子较大但通常无需编译）；MTCNN 检测 + InceptionResnetV1（`vggface2`），输入 160×160，归一化 `(x−127.5)/128`，512 维。首次运行要下权重，网络不好时看仓库 README 手动放置。它可以当"主模型装不上时的兜底"，也可以作为第二个对比模型。
- 模型许可：InsightFace / facenet 的代码与权重许可分开，课程非商业使用，在 `THIRD_PARTY.md` 与报告里写清来源，不提交权重。

### 4.2 性能：接真实模型时顺手改掉两处

- 骨架的 `eval/runner.py::_score_pairs` 是纯 Python 逐对算余弦。42 万对 × 512 维会慢到几分钟。改成**一次算完整相似度矩阵**：所有图片嵌入堆成 `(N, 512)` 数组 → `S = E @ E.T`（NumPy）→ 按 pair 索引取分数。1,440 张图瞬间完成。改完用现有 stub 测试保证结果不变。
- 512 维向量不一定要进 SQLite；骨架先写 CSV/JSON 产物即可，数据库留到接口阶段再上。

### 4.3 验收

- 144 张 mini 图全部能提特征（无脸/坏图单独记失败列表，不中断整批）。
- 同一身份不同图的平均分 > 不同人平均分；AUC 明显高于 0.5。
- 调 `run_verification` 跑一次 mini 评测，检查 `calibration.json` 的 τ 由标定集算出、测试集分数没有参与；`metrics.json` 里的 FAR/FRR 能从 `pairs.csv` 复算。
- 记录 CPU 单张耗时（检测/对齐/特征/判定分开记），后面写报告要用。

---

## 5. 第五步：全量 FaceSynth-1200 与评测（1 天）

1. 读取器加 `--preset facesynth-1200`：从 P1 的 2,000 个身份里抽 120 个（100 已知：70 标定 / 30 测试；20 未知做 1:N）；每个 12 张。
2. 用 `inspect` 或校验脚本确认：身份 120、已知图 1,200、未知图 240、标定/测试身份交集为空、注册图每测试身份 1 张。
3. 跑 1:1 验证评测（目标 FAR=0.01）。产物目录 `artifacts/runs/<run_id>/`，把 `run_id` 记进报告草稿。
4. 跑完先做四个体检，比看指标本身更重要：
   - 阈值是否只出现在 `calibration.json`，测试阶段有没有重新扫阈值？
   - `pairs.csv` 行数是否等于 1,980 + 62,640 = 64,620（测试集）？`metrics.json` 的计数能否对上？
   - 同人/异人分数分布是否合理重叠？AUC、EER、TAR@FAR 是否在一个可信范围？
   - 误接受/误拒绝各挑 3 个看原图与分数，是否像"真的难例"而不是标签错位？
5. 把 `report.md` 里的数字填到报告第 6 章表格；不要手改 `metrics.json`。

预期日志（真模型才会出现）：

| 项 | 标定集 | 测试集 |
|---|---:|---:|
| 身份 | 70 | 30 |
| 同人对 | 4,620 | 1,980 |
| 异人对 | 352,800 | 62,640 |

如果 42 万对分数算得慢，回到 4.2 的相似度矩阵改法。聚类 bootstrap 1,000 次在身份对聚合后很快，不用降次数。

---

## 6. 第六步：压力集、1:N、对比模型（按剩余时间取舍）

- **Stress-240（优先）**：30 个测试身份各取注册图，做 8 种退化（模糊、JPEG、暗、亮、遮挡、低分辨率、旋转、噪声）；每张与 30 个注册身份比，得到每种因子的 FRR/复检率。没有 Pillow 也能做：读图用 Pillow，退化用 NumPy/OpenCV。报告里这是"误判原因"的主证据。
- **1:N（次优先）**：30 个注册身份、330 个真实探针、240 个未知探针；输出 Rank-1/5、未知误配清单；直接用 `decide_identify`，不用新写规则。
- **对比模型（看时间）**：facenet-pytorch 或 Dlib，至少跑一个；用同一测试身份与成对清单，在报告里写清"端到端比较，不是只换主干"。
- **Arc2Face（加分，不保底）**：有 GPU 再做嵌入插值的相似身份难负例；没有就跳过并在局限里写。

---

## 7. 第七步：接口与最小界面（1 天）

不要做 8 个页面。按证据需要，优先顺序：

1. `POST /api/v1/verify`：接收两张图（上传或数据集图片 ID），返回分数、τ、判定、质量标志、耗时。用 FastAPI 自带的 `/docs` 就能先点通；**Swagger 页面也可以作为 E6 的早期截图**。
2. 评测查询：`GET /api/v1/evaluations/{run_id}/metrics`、`/pairs?error_type=FA`，直接把 `artifacts/runs/<run_id>/` 的 JSON/CSV 读出来即可，不急着上数据库。
3. 三个页面：比对页（分数刻度条 + 判定 + 质量标志）、误判画廊（FA/FR 并排、筛选、复核按钮）、评测摘要（指标 + 图）。
4. 人工复核：`POST /api/v1/reviews` 写一条 JSON/CSV 也行，界面能记录结论和理由就够了；数据库是加分不是必需。
5. 截图：比对页（含一个 FA、一个 FR）、评测摘要、误判画廊——对应 S13/S14。

如果时间极紧：FastAPI `/verify` + Swagger + 一个静态 HTML 画廊（直接读 JSON/CSV）也比没有界面强，至少答辩能演示。

---

## 8. 第八步：测试、CI、PR 与发布（半天）

每个功能一个小分支：`feat/digiface-reader` → `feat/arcface-embedder` → `feat/eval-ui`；每个 PR 填 `.github/pull_request_template.md`，CI 全绿再合并。

```powershell
# 每次提交前
.\.venv\Scripts\python.exe -m ruff check apps/api scripts
.\.venv\Scripts\python.exe -m ruff format --check apps/api scripts
.\.venv\Scripts\python.exe -m pytest
# 前端（如改了）
cd apps\web; npm ci; npm run build; cd ..\..
```

- 关键改动 KC-1 的 PR 可以现在就用现有提交补一个说明（或新建分支做一次小改进再开 PR，比如把阈值并列处理、bootstrap 测试补上），PR 描述里写清"为什么身份级划分、为什么阈值只来自标定集、代价是什么"。
- 发布：`git tag v1.0.0`（或先 `v0.2.0` 里程碑）→ push tag → GitHub Release 写运行命令、数据版本、模型哈希。全新目录 `git clone` 后按 README 复跑一次，截图 S16。
- 每次评测在 `run.json` 里带上 `git_commit`、`seed`、数据集哈希、模型哈希；没有这些字段的结果不写进报告。

---

## 9. 第九步：报告与证据（1 天，不要拖到最后）

- E1：仓库首页 + 首次提交 + 立项 Issue（S01/S02）。
- E2：设计文档渲染页 + 设计评审 PR（S03–S05）。设计评审 PR 现在就能补：新建一个只改 docs 的分支，开 PR，写两条自审意见再合并。
- E3：Milestones/看板 + 进度更新（S06/S07）。每完成一步更新一条"计划/实际/阻碍/下一步"。
- E4：两次 AI 对话截图 + 决策记录（S08–S10）。**从今天开始用两种工具各做一次真实对话并保存**，别事后补。
- E5：KC-1 / ArcFace 接入的 PR、diff、CI 绿勾（S11/S12）。
- E6：运行截图（含 FA/FR）、评测指标页、测试与覆盖率、Release + 全新复跑（S13–S16）。
- 报告数字只来自 `artifacts/runs/<run_id>/metrics.json` 与 `calibration.json`；第 6 章写清测试身份 30 个、置信区间、合成数据域差、未做活体等局限。
- 第 8 章 1,500 字以上，写你真实遇到的坑：比如某次安装失败、某次 AUC 不对最后查出是 BGR、某次发现测试集参与了调参、哪条 AI 建议被否定。这些比空话有价值。
- 截图规范与索引模板见 `evidence/README.md`；注意示例图里的 Hero 里程碑树不能当本项目证据。

---

## 10. 故障排查表

| 现象 | 先查什么 | 解决 |
|---|---|---|
| DigiFace 下载失败/很慢 | 是否校园网拦截、链接是否复制完整 | 浏览器/手机热点下到指定目录后重跑脚本；先只下 P1；还不行问老师是否有现成拷贝 |
| `insightface` 安装编译失败 | 是否在装 Cython/C++ 扩展 | 改走路线 A（只装 numpy/onnxruntime/opencv/pillow，直接用 `w600k_r50.onnx`）；或 facenet-pytorch |
| 模型权重自动下载失败 | GitHub release 是否可达 | 浏览器下 `buffalo_l.zip` 解压到 `models\buffalo_l\`；记录 SHA256 |
| 图像读出来是 4 通道/透明底 | PNG 带 alpha | 转 RGB 前先铺白底或丢 alpha |
| 所有分数都接近 1 或一样 | 标签错位、嵌入全零、没归一化 | 打印向量范数、随机抽 3 对人工核对身份；检查 RGB/BGR 与 `(x−127.5)/127.5` |
| AUC 只有 0.5 左右 | 特征与标签没对上、划分泄漏或 manifest 图片顺序错 | 用 12 身份 mini 集逐步打印分数；检查 `pairs.csv` 里的 `identity_a/b` 与实际文件 |
| 评测跑得很慢 | `_score_pairs` 逐对 Python 循环 | 改成 NumPy 嵌入矩阵乘 `E @ E.T` 再按 pair 索引 |
| 阈值/指标与预期不一致 | 是否用了测试集调参；`τ` 是否来自标定集 | 只看 `calibration.json` 的冻结值；重跑后对比两个 run |
| 页面/接口返回乱码 | Windows 终端编码 | 终端 `chcp 65001`；文件统一 UTF-8；请求/响应都按 UTF-8 |
| 进度落后 | 是否在 UI 或安装上耗时过多 | 保底优先：真实模型 + 1:1 + 指标 + 误判画廊 + 证据；砍 1:N、对比模型、复杂页面 |

---

## 11. 如果你用 Halcon 或实验室相机（可选，不进评测主链路）

- 目的只做**实时演示**或**采集对照**，不要为它改评测框架；没有 Halcon 授权就用 OpenCV，不影响验收。
- 采集：`open_framegrabber` / `grab_image_async` 取图；相机优先选全局快门的 500 万像素工业机，镜头按 `f = WD × 传感器宽 / 视场宽` 选，光源用 5000–6000 K 漫射环形光避免顶光阴影和镜片反光。
- 预处理对照：`rgb1_to_gray`、`scale_image`、`emphasize`、`median_image`、`intensity`、`gray_histo` 可以算清晰度/亮度指标，与 Python 路径对比展示；真正的人脸特征仍用 ArcFace ONNX/PyTorch。
- 不要让实时帧落盘成为评测数据；演示只展示"当前帧 → 分数 → 判定"，不宣称活体或生产可用。

---

## 12. 每天结束前的 4 行记录

```text
日期：
今天完成（附提交哈希）：
卡在哪里 / 明天第一步：
今天用 AI 做了什么、我核验了什么（截图编号）：
```

坚持记，写报告第 7 章和答辩时不用回忆。

---

## 13. v0.2.1 最短路径：真实公开人脸数据集优先（替代上一节的旧计划）

代码已写好，**不需要再写代码**，只需要在有网环境按下面顺序执行。默认使用真实公开人脸数据，**不自行生成任何数据**（`stub` 只做 CI 冒烟）。

1. **装依赖**（在 `facesynth` 目录）：
   `.venv\Scripts\python.exe -m pip install -e ".[dev,ml,api]" huggingface_hub`
2. **确认数据源与预设**：`.venv\Scripts\python.exe -m facesynth datasets`（能看到 `casia_facev5_hf`、`lfw`、`rfw` 等）。
3. **下载真实亚洲主数据（约 138 MB，只需这一个包）**：
   `hf download JustinLeee/Cleaned_Augmented_CASIA_FaceV5 --repo-type dataset --local-dir data\raw\casia_hf`
   解压后目录可能是 `data\raw\casia_hf\000\...` 或 `data\raw\casia_hf\Cleaned_CASIA_FaceV5\000\...`，导入器两种都认。
4. **导入 mini 清单（16 已知 + 8 未知 × 5 张 = 120 张；只用 5 张基础图，增强副本自动排除）**：
   `.venv\Scripts\python.exe -m facesynth import --source casia_facev5_hf --root data\raw\casia_hf --preset casia-hf-mini --allow-real-faces`
   看输出里的 `augmented_images_excluded` 与身份数；`--allow-real-faces` 表示你确认课程研究使用。
5. **取 ArcFace R50 权重**：`.venv\Scripts\python.exe scripts\fetch_models.py`（生成 `models\buffalo_l\w600k_r50.onnx` 与 `models.lock.json`，把 sha256 填进报告环境表）。
6. **stub 冒烟**（确认装完没坏，指标不写报告）：`synth` → `validate` → `eval` 三条命令见 `docs/implementation-status.md` §3。
7. **真实 mini 评测**：
   `.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\casia_hf\manifest.json --model arcface_r50 --model-path models\buffalo_l\w600k_r50.onnx --run-id casia-hf-mini`
   看 `asian slice`（`casia` 全部是 asian）与 `identification` 行，打开 `artifacts\runs\casia-hf-mini\report.md` 核对。
8. **正式 400 身份**：`import ... --preset casia-hf-500 --allow-real-faces` 后 `eval ... --run-id casia-hf-500`；这组数字写进报告第 6 章。
9. **真实通用基准 LFW**：浏览器下 `https://vis-www.cs.umass.edu/lfw/lfw-funneled.tgz` 解压到 `data\raw\lfw`，`import --source lfw --root data\raw\lfw --preset lfw-mini --allow-real-faces` → `eval --run-id lfw-mini`；正式版用 `lfw-verify-200`。
10. **真实亚洲+跨族 RFW（可选，需申请）**：解压得到 `test\data\<Group>\<id>\*.jpg`，`import --source rfw --root data\raw\rfw --preset rfw-asian --allow-real-faces` → `eval --max-impostor-pairs 100000 --run-id rfw-asian`。写报告时注明“RFW 原为测试集，本项目自行切 70/30 复用标定流程”。
11. **看页面并截图**：`.venv\Scripts\python.exe -m facesynth serve --port 8000` → `http://127.0.0.1:8000/app/`，截“评测总览/比对与识别/误判画廊/复核记录”四张（E6）；在误判画廊点一次“确认误判”证明写入 SQLite。
12. **回填报告**：每个数字标 run_id；切片表按 `docs/report-chapters.md` 末尾的“表 6-8 / 表 6-9”模板写；写明真实数据许可与“未再分发”。

排障：

- `import` 报 `cannot locate <000..499>/ identity folders` → 检查 `data\raw\casia_hf` 下是否有 `000`、`001` 这类数字文件夹（可手动解压 zip）。
- `import` 报 `only N eligible identities` → 目录层级不对或基础图命名不是 `000_0.jpg`；用 `--preset` 换更小或检查文件。
- `import` 报 `REAL faces ... allow_real_faces` → 真实数据需要 `--allow-real-faces`。
- `eval` 报 `ArcFace model not found` → 先跑 `scripts/fetch_models.py` 或检查 `--model-path`。
- LFW 目录下多了一层 `lfw` 文件夹 → `--root` 指到包含人名文件夹的那一层（`...\lfw\lfw`）。
- 页面空白 → 先在 `apps/web` 里 `npm run build`；`/app/` 读取 `apps/web/dist`。

---

## 14. 接下来最值得让我帮你做的
