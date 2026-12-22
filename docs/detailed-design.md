# FaceSynth — 详细设计文档

> **文档版本**：v1.0（2026-12-22）
> **配套文档**：《总体设计文档》（`docs/overall-design.md`）、《GitHub 同类项目调研》（`docs/github-project-research.md`）、《实训报告结构化章节》（`docs/report-chapters.md`）、《项目真实性证据清单》（`evidence/README.md`）
> **范围**：数据合成与清单、预处理与对齐、模型适配、质量门控、比对/识别/复核、评测、数据库、API、前端、CI、关键改动、实施顺序
> **约定**：文中参数为初始建议值，均需在标定集上复核后回填；没有实测依据的数字不写进"结果"章节。本文不贴源代码清单，只给流程、数据结构、规则和验收条件。

---

## 0. 技术基线与目录

| 项 | 基线 | 说明 |
|---|---|---|
| Python | 3.11 | 虚拟环境 `python -m venv .venv` 或 uv |
| Web 框架 | FastAPI + Uvicorn + Pydantic v2 | 自动生成 OpenAPI |
| ORM / DB | SQLAlchemy 2 + SQLite | 单文件库 `data/facesynth.db` |
| 数值与数据 | NumPy、Pandas、PyArrow、DuckDB | 成对结果用 parquet，切片用 DuckDB |
| 图像 | OpenCV（headless）、Pillow | 解码、对齐、退化、质量指标 |
| 推理 | onnxruntime + insightface；可选 torch + facenet-pytorch、dlib | 主模型 CPU 可跑 |
| 前端 | Node 20 LTS、Vue 3、TypeScript、Vite、Pinia、Element Plus、ECharts、Axios | 构建产物由后端静态托管 |
| 测试 | pytest、pytest-cov、httpx、ruff、mypy（核心包）、Playwright（可选） | CI 见 §11 |
| 版本锁定 | `requirements.lock`、`package-lock.json`、`models.lock.json` | 不在文档里写死小版本；安装后更新 lock |

**启动环境变量（建议）**

| 变量 | 默认 | 说明 |
|---|---|---|
| `FACESYNTH_HOME` | 仓库根 | 数据、模型、产物根目录 |
| `FACESYNTH_DB` | `data/facesynth.db` | SQLite 路径 |
| `FACESYNTH_DEVICE` | `cpu` | `cpu` 或 `cuda` |
| `FACESYNTH_MODEL_DIR` | `models` | 权重缓存 |
| `FACESYNTH_AUTH` | `off` | `off` 本地演示；`on` 启用本地账号 |
| `FACESYNTH_MAX_UPLOAD_MB` | `10` | 上传上限 |

---

## 1. 仓库结构与模块依赖

```
facesynth/
├── README.md
├── docs/{overall-design,detailed-design,github-project-research,report-chapters}.md
├── evidence/{README.md,screenshots/}
├── pyproject.toml
├── requirements.txt / requirements.lock
├── package.json
├── Makefile
├── apps/
│   ├── api/
│   │   ├── facesynth/
│   │   │   ├── __init__.py
│   │   │   ├── cli.py                # synth / eval / serve / validate / export
│   │   │   ├── config.py             # 环境变量、路径、默认值
│   │   │   ├── domain/
│   │   │   │   ├── scoring.py        # 余弦、距离转分数
│   │   │   │   ├── calibration.py    # 阈值选择、灰区、bootstrap（KC-1）
│   │   │   │   ├── metrics.py        # FAR/FRR/EER/AUC/Rank-k/DIR
│   │   │   │   ├── decision.py       # 1:1 / 1:N 状态机
│   │   │   │   └── quality.py        # 质量标志规则
│   │   │   ├── dataset/
│   │   │   │   ├── digiface.py       # 本地分卷读取与选择
│   │   │   │   ├── stress.py         # 8 种退化
│   │   │   │   ├── stub.py           # CI 最小数据
│   │   │   │   ├── manifest.py       # 清单读写、校验、哈希
│   │   │   │   └── split.py          # 身份级划分（KC-1）
│   │   │   ├── ml/
│   │   │   │   ├── base.py           # Detector/Aligner/Embedder/Quality 协议
│   │   │   │   ├── insightface_backend.py
│   │   │   │   ├── facenet_backend.py
│   │   │   │   ├── dlib_backend.py
│   │   │   │   └── stub_backend.py
│   │   │   ├── services/
│   │   │   │   ├── verify_service.py
│   │   │   │   ├── identify_service.py
│   │   │   │   ├── eval_service.py
│   │   │   │   ├── review_service.py
│   │   │   │   ├── dataset_service.py
│   │   │   │   └── audit_service.py
│   │   │   ├── storage/              # SQLAlchemy models / repositories
│   │   │   ├── api/                  # routes、schemas、deps、errors
│   │   │   └── workers/              # 后台任务执行器（线程/子进程）
│   │   └── tests/
│   │       ├── unit/  integration/  fixtures/
│   └── web/
│       ├── src/{views,components,stores,api,styles,router}
│       └── ...
├── scripts/{download_digiface.py,make_stress.py,seed_demo.py}
├── data/        # gitignored
├── models/      # gitignored（models.lock.json 入库）
├── artifacts/   # gitignored（可保留 runs/demo 摘要）
└── evidence/screenshots/
```

依赖方向：`api → services → domain / dataset / ml / storage`；`domain` 只依赖 NumPy 标准库；`ml` 不依赖 FastAPI；`dataset` 不依赖 `ml`；`workers` 只调用 services。违反方向的 import 在评审中打回。

---

## 2. 数据合成与数据集

### 2.1 数据源适配

**DigiFace-1M 读取器（`digiface.py`）**

- 输入：本地下载目录，目录结构为 `subjects_<range>_72_imgs/subj_id_<n>/0.png ... 71.png`（以官方压缩包实际结构为准，首次下载后核对）。
- 校验：每个身份目录内图片数 ≥ 12；文件名可解析出索引；图片可解码；宽高一致或统一缩放策略。
- 选择：以 `seed=20261012` 为根的独立随机流；在可用身份中抽 120 个（100 已知 + 20 未知），每个身份从 72 张中抽 12 张。抽样子程序使用 `numpy.random.Generator(PCG64(seed))`，禁止依赖 Python 内置 `hash()` 或集合遍历顺序，保证跨平台一致。
- 许可记录：数据集元数据写入 `source="DigiFace-1M"`、`license="R-UDA (non-commercial research)"`、引用信息；清单文件头部保存该说明。

**压力生成器（`stress.py`）**

输入：测试身份各 1 张注册图（默认取该身份抽取序列的第 0 张）。输出：8 因子 × 30 身份 = 240 张，文件命名 `stress/<identity>/<factor>.png`，清单记录因子、参数、父图 ID。退化函数使用 NumPy/OpenCV 固定参数，禁止随机噪声未设种子；噪声因子使用由 `seed + image_id + factor` 派生的独立流。

| 因子 | 实现（初始） | 参数范围（可标定） | 预期影响 |
|---|---|---|---|
| `blur` | 高斯核，σ=2.0，核 9×9 | σ ∈ {1, 2, 3} | 高频纹理丢失，类内距离变大 |
| `jpeg` | 以质量 10 编码后再解码 | Q ∈ {5, 10, 20} | 块效应，特征不稳定 |
| `dark` | 线性亮度 ×0.35 | 系数 ∈ {0.25, 0.35} | 暗部噪声占比上升 |
| `bright` | 亮度 ×1.8，截断 255 | 系数 ∈ {1.6, 1.8} | 过曝，局部细节消失 |
| `occlusion` | 下半脸叠加卷积纹理矩形，覆盖约 30% 脸宽 | 覆盖率 20%–40% | 鼻口区域信息缺失 |
| `lowres` | 缩到 32×32 再双线性放大 | 短边 24/32/48 | 像素不足，关键点抖动 |
| `rotate` | 绕中心旋转 25°，边缘反射填充 | 角度 20°/25°/30° | 姿态外类内差异 |
| `noise` | 加性高斯噪声 σ=20 | σ ∈ {10, 20, 30} | 信噪比下降 |

### 2.2 FaceSynth-1200 生成步骤

1. 解析参数 `--preset facesynth-1200 --seed 20261012 --source <dir>`。
2. 抽取 120 个身份，前 100 个为已知，按 seed 打乱后前 70 进 `calib`、后 30 进 `test`；另外 20 个为 `unknown`。保存 `split.json`。
3. 每个已知身份抽 12 张，未知身份抽 12 张（仅 1:N 使用）；记录每张图原目录、文件名、索引。
4. 计算每张图 SHA256；做完全重复检测；记录宽高。
5. 生成 `manifest.json`（含版本、seed、选择参数、身份、图片、split、许可证说明），计算 `manifest_sha256`。
6. 写入数据库：`dataset`、`identity`、`image`。图片不复制，只存相对路径；如果原始目录移动，需要重新定位（记录根目录）。
7. 校验阶段（可单独执行）：
   - 标定身份 ∩ 测试身份 = ∅；未知身份 ∉ 已知身份；
   - 每个 split 身份数与图片数符合预期；
   - 同身份的所有图片 split 相同；
   - 注册图（enrollment）全部来自 test/known 且每身份恰好 1 张（默认索引 0）；
   - manifest 哈希与记录一致。

预期计数（自动化断言写死，改动需显式更新测试）：已知身份 100（calib 70 + test 30）、未知身份 20；主清单图片 1,440 张 = 已知 1,200 张 + 未知 240 张；`calib` 840 张、`test` 360 张、`unknown` 240 张；压力集 240 张单独成清单，不混入主清单。

### 2.3 成对生成规则

| 对类型 | 生成方式 | 标定集 | 测试集 |
|---|---|---:|---:|
| 同人对 | 同一身份内 12 张两两组合，不含自身 | 70 × 66 = 4,620 | 30 × 66 = 1,980 |
| 异人对 | 不同身份间全部图片两两组合（有序性不需要，固定 i<j 的图片 ID 序） | C(70,2) × 144 = 352,800 | C(30,2) × 144 = 62,640 |
| 压力同人对 | 压力图 vs 该身份注册图 | — | 240 |
| 压力异人对 | 压力图 vs 其余 29 个注册图 | — | 240 × 29 = 6,960 |

- 成对清单不单独落一份巨大的 CSV；评估时按上述规则惰性生成，写入 parquet 时带 `pair_id = f"{img_a}:{img_b}"`。
- 异人对全量计算，不抽样。42 万对在 512 维向量下的余弦可由矩阵乘法一次算完，耗时在秒级。
- 标准评估不使用 `unknown` 身份做 1:1（它们是 1:N 开放集的未知探针）；避免混淆口径。

### 2.4 清单（manifest）字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 如 `1.0` |
| `dataset_id` | string | 是 | 如 `facesynth-1200-v1`，唯一且不可复用 |
| `seed` | int | 是 | 选择与划分种子 |
| `source` | object | 是 | 名称、许可、引用、原始目录提示 |
| `selection` | object | 是 | 身份数、每身份图数、索引规则、压力因子等 |
| `identities` | array | 是 | `{label, split, source_dir, images:[{index, rel_path, sha256, width, height}]}` |
| `split` | object | 是 | `calib:[...]`、`test:[...]`、`unknown:[...]`、`enrolled:[{identity,image}]` |
| `counts` | object | 是 | 各 split 身份数、图片数、预期对数 |
| `created_at` | string | 是 | ISO 时间 |
| `manifest_sha256` | string | 否（文件外层计算） | 清单文件哈希，入库时保存 |

清单不包含真实姓名、路径中的系统用户名等；原始目录只记相对位置和外部根参数。

### 2.5 外部可选源：Arc2Face

- 触发条件：`--source arc2face` 且 GPU 可用、模型已下载校验。
- 用途只做补充集，不替代主集：同一身份不同提示（表情/姿态/光照描述）生成 `k` 张；两个身份嵌入球面插值 `normalize((1-λ)e_A + λe_B)`，λ=0.25 生成“相似身份”，作为难负例集 `lookalike-40`（20 对 × 2 张）。
- 元数据记录生成模型、提示词、λ、随机种子；不把生成图混入主测试指标，单独作为"难负例实验"报告。
- 运行条件不满足时跳过，并在报告"局限"中说明未启用，不伪造难负例来源。

### 2.6 CI stub 数据

- 4 个身份 × 3 张 = 12 张 112×112 的合成色块脸，每个身份有固定颜色和几何排列；确定性生成。
- `StubEmbedder` 输出 16 维向量：对齐图缩放为 4×4 灰度块均值后拼接并归一化。它对同身份的不同亮度有一定相似性，对身份间可区分，足以测试流程，但不代表任何真实算法。
- stub 产出的指标只允许出现在测试断言里，不得进入报告第 6 章。

---

## 3. 预处理、检测与对齐

### 3.1 预处理

| 步骤 | 规则 | 失败码 |
|---|---|---|
| 大小限制 | 文件 ≤ `FACESYNTH_MAX_UPLOAD_MB`；解码后像素 ≤ 4,000 万 | `FILE_TOO_LARGE` / `INVALID_IMAGE` |
| 类型校验 | 按文件头魔数判断 JPG/PNG/WebP，不只信扩展名；拒绝 SVG/GIF/BMP/TIFF | `INVALID_IMAGE` |
| EXIF | 读取方向并摆正；保存时剥离全部元数据 | — |
| 色彩 | 转 RGB 8 位；灰度图复制三通道 | — |
| 缩放 | 仅当最长边 > 1,280 时等比缩小用于检测；原图副本保留供复核 | — |
| 透明通道 | 透明像素铺白底 | — |

不做自动美颜、锐化或强对比度拉伸。预处理只做规范化，避免"评测结果取决于滤镜"。

### 3.2 检测

| 项 | 初始 | 说明 |
|---|---|---|
| 检测器 | SCRFD 10GF（InsightFace 模型包内） | 主路径；输入尺寸 640×640 |
| 置信度阈值 | 0.50 | 标定后回填 |
| NMS 阈值 | 0.40 | |
| 最多保留人脸 | 5 | 超过 5 张截断并记录 |
| 主脸选择 | 面积最大；面积相近（差 < 10%）且多脸时打 `MULTI_FACE` | 门禁策略直接拒绝，演示模式继续 |
| 关键点 | 5 点（双眼中心、鼻尖、两嘴角） | 缺失或越界 → `ALIGN_FAIL` |

### 3.3 对齐

1. 目标模板取 112×112 的 ArcFace 五点标准坐标（五点在模板中的坐标固定，来源于 InsightFace `arcface_dst` 约定；实施时以库内置常量为准，不手抄）。
2. 用 5 点估计相似变换（`cv2.estimateAffinePartial2D` 或 Umeyama 闭式解），禁止仿射/透视自由度过大导致脸部拉伸。
3. 变换后统计关键点残差；残差 > 8 px 或变换矩阵条件数异常 → `ALIGN_FAIL`。
4. 保存 112×112 对齐图供 ArcFace；为 InceptionResnetV1 另存 160×160（同变换链；或按该模型推荐流程用 MTCNN，二者取其一并在报告中说明）。Dlib 用 150×150。
5. 生成逆变换参数，前端在原图上画对齐框。

### 3.4 质量指标

| 指标 | 计算 | 初始阈值 | 输出标志 |
|---|---|---|---|
| 清晰度 | 对齐灰度图的拉普拉斯响应方差 | < 50 → 偏低 | `BLUR` |
| 亮度均值 | 人脸框内灰度均值（排除边框 10%） | < 50 或 > 210 | `ILLUMINATION` |
| 亮度对比 | 灰度标准差 | < 20 → 低对比 | `ILLUMINATION` |
| 人脸尺寸 | 原图 bbox 短边像素；两眼距离 | 短边 < 64 px 或眼距 < 24 px | `LOW_RES` |
| 姿态 | 5 点与标准模板偏移的几何估计（简化 yaw/pitch/roll） | yaw > 30°、pitch > 20°、roll > 30° | `POSE`（任一项） |
| 检测置信度 | 置信度 | < 0.60 | `OCCLUSION_SUSPECT` |
| 多脸 | 检测数量 | ≥ 2 | `MULTI_FACE` |
| 活体 | 固定未支持 | — | `LIVENESS_NOT_SUPPORTED` |

姿态估计公式写入实现注释：用两眼连线角度作为 roll；用鼻尖相对两眼中点、两嘴角中点的水平/垂直偏移与眼距比值映射到角度区间（分段线性或 `atan2`），仅用于粗筛，不声称是 3D 姿态解算。报告里写"关键点几何估计，角度为近似值"。

质量分（可选展示，不参与判定）：`q = w1*清晰度归一 + w2*亮度适中 + w3*尺寸归一 + w4*(1-姿态惩罚)`；权重固定写在配置里，初值等权，展示为 0–100 的提示值。明确标注"质量分仅用于排序/提示，不用于阈值"。

---

## 4. 模型适配与特征

### 4.1 统一接口

| 接口 | 输入 | 输出 | 说明 |
|---|---|---|---|
| `Detector.detect(image)` | RGB 图 | `[{bbox, score, landmarks5}]` | 主脸选择在上层做 |
| `Aligner.align(image, face)` | 图 + 检测 | `aligned`, `matrix`, `inverse`, `size` | 每个模型可指定目标尺寸 |
| `Embedder.embed(aligned)` | 对齐图 | `float32[dim]` 已 L2 归一 | 批量接口可选 |
| `Embedder.meta()` | — | 名称、维度、输入尺寸、权重哈希、许可备注 | 写入 `model_version` |

模型适配器不负责业务判定；判定只在 `domain/decision.py` 做，避免不同模型各判各的。

### 4.2 模型清单

| 模型 ID | 实现 | 输入 | 维度 | 相似度 | 许可备注（以仓库 LICENSE 为准） | 用途 |
|---|---|---|---|---|---|---|
| `arcface_r50` | insightface `buffalo_l`（SCRFD + ResNet50 ArcFace） | 112×112 | 512 | 余弦 | InsightFace 代码/模型多用于非商业研究，需核对模型包 README | 主模型 |
| `inception_v1` | facenet-pytorch InceptionResnetV1（vggface2） | 160×160 | 512 | 余弦（归一后） | 代码 MIT；预训练权重来源与许可需另核对 | 对比模型 |
| `dlib_resnet` | face_recognition / dlib ResNet | 150×150 | 128 | 负欧氏距离 | 代码 MIT；dlib 模型许可需核对 | 基线 |
| `stub` | 本地确定性 | 112×112 | 16 | 余弦 | 本项目代码 | 仅测试 |

- 权重不提交仓库。`models.lock.json` 记录：模型 ID、来源 URL、下载时间、文件相对路径、SHA256、文件大小、许可备注。首次下载后计算哈希并写回；运行前校验，不匹配直接报错。
- InsightFace 使用 `onnxruntime` CPUExecutionProvider（有 CUDA 时可加 CUDA，结果差异在报告说明）。默认 `det_size=(640,640)`。
- 批量推理：按模型分批（ArcFace batch 16，facenet 32），图中人脸逐张；批大小可配置，默认值以内存峰值 < 1 GB 为限。
- 嵌入缓存：键为 `(image_id, model_id, preprocess_version)`；存 SQLite BLOB + `data/cache/embeddings/<model>/<image_id>.npy`。图片或模型哈希变化则缓存失效。

### 4.3 端到端 vs 控制变量

- 主报告采用端到端对比：每个模型用自己的检测/对齐流程。这样更贴近真实部署，也符合"系统比较"。
- 可选补充实验：统一用 SCRFD 对齐图输入三个嵌入器（调整尺寸），作为控制变量，讨论差异来自主干还是预处理。该实验不进入主结论，避免过度解读。

---

## 5. 判定：1:1、1:N 与灰区

### 5.1 相似度与分数方向

- 主路径：`score = cosine(normalize(a), normalize(b))`，范围 [-1,1]。
- Dlib：`score = -||a-b||₂`，越大越相似；阈值在该模型的分数分布上重新标定。界面与 API 返回 `score_metric` 字段说明当前是哪种分数，避免把 -0.6 的欧氏距离当余弦解释。
- 展示不换算成百分比，直接把原始分数和阈值放在同一刻度上，防止"98% 相似"这类误导性表达。

### 5.2 1:1 三态状态机

```
输入: score s, τ, δ (δ ≥ 0)
τ_hi = τ
τ_lo = τ - δ
if 硬失败(无脸/过小/对齐失败):  -> REJECT_HARD（附错误码）
else if s >= τ_hi:              -> ACCEPT
else if s < τ_lo:               -> REJECT
else:                           -> REVIEW（灰区，不自动结论）
```

- 质量软标志不改变状态机的数学判定，只影响附加输出与是否推荐复核；但如果配置 `quality_blocks=true`，带硬/指定软标志的样本即使 `s ≥ τ_hi` 也降级为 `REVIEW`（不自动接受）。该开关默认：`BLUR`/`ILLUMINATION`/`POSE`/`OCCLUSION_SUSPECT` 不阻断自动拒绝，但阻断自动接受。这是安全侧保守策略，需在报告里写明并报告其对复检比例的影响。
- 硬失败与灰区都不算入"自动判定"的 FAR/FRR 主指标；它们单独计入复检/拒绝原因统计。报告同时给"自动判定子集"和"全量按拒绝处理"两套口径，避免口径含糊。

### 5.3 1:N 识别

1. 注册库：30 个测试身份各 1 张注册图，向量矩阵 `G (30×512)`，均已归一化。
2. 探针向量 `q`，`scores = G·q`，取降序 Top-K（K=5）。
3. 判定：
   - `top1 ≥ τ_hi` 且 `top1 - top2 ≥ margin` → `IDENTIFIED`；
   - 否则若 `top1 ≥ τ_lo` → `REVIEW`（候选可疑，不自动确认）；
   - 否则 → `UNKNOWN`（未见过的身份）。
4. 开放集评估：`unknown` 探测若在任何候选上出现 `top1 ≥ τ_hi`，记为误配（false positive identification）；`DIR@FPIR` 按注册库规模与分数统一计算。具体定义写在 `metrics.py` 的 docstring 里，报告引用同一定义。
5. 说明：30 个注册身份的 1:N 识别难度远低于实际万级底库，结果只证明流程与相对差异，不外推。

### 5.4 标定算法（KC-1 核心）

输入：标定集同人分数数组 `S_gen`、异人分数数组 `S_imp`、目标 FAR `α`、灰区宽度候选集合 `Δ`、复检比例上限 `r_max`。

1. 对 `α`：在满足 `mean(S_imp ≥ τ) ≤ α` 的前提下取**最小**阈值 `τ`，也就是在 FAR 约束内尽量多接受；实现上取最小的观测分数 `v` 使 `count(S_imp ≥ v) ≤ floor(α·N)`（并列分数一起计入，所以取的是并列组之后仍满足条件的值）。若没有观测值满足（例如 `α·N < 1` 或最大值并列过多），取严格大于 `max(S_imp)` 的最小浮点数（`nextafter`），并在 `warnings` 中标注"标定集不足以精确支持该目标，按零误接受处理"。
2. 对每个候选 `δ ∈ Δ`：
   - 灰区为 `[τ-δ, τ)`；自动接受 `s ≥ τ`；自动拒绝 `s < τ-δ`；
   - 复检样本：同人中落在 `[τ-δ, τ)` 的 + 异人中落在 `[τ-δ, τ)` 的 + 软标志触发降级的样本（若启用）；
   - 计算复检比例 `r(δ)`（在所有标定判定上的占比）、自动判定子集的 FRR 与 FAR；
   - 选满足 `r ≤ r_max` 且使自动判定 FRR 最小的最小 δ（并列取更小 δ，减少不必要的复检）。无解时取满足 r 约束下最大 δ 并记录"约束未满足"。
3. 1:N 的 `margin`：在标定身份上模拟注册库（每身份 1 张注册，其余 11 张作探针），扫描 margin 网格，选择使"错误确认率 ≤ 目标"且正确识别率最高的 margin；若标定身份数不足以模拟 30 个注册身份，则在较小库（如 20 个）上标定并记录外推风险。
4. 输出标定对象：`{target_far, tau, delta, margin, tau_lo, calibrated_on:{dataset_version, identity_count, pair_counts}, achieved:{calib_far, calib_frr, review_rate}, warnings:[]}`，写入 run 快照。
5. 测试集阶段：直接使用冻结值，不再扫描；只计算指标与区间。任何"在测试集上调阈值更好看"的操作都视为违规，需在报告中披露并重跑。

边界处理：`δ=0` 时无灰区；`τ-δ` 可低于最小分数，此时全部拒绝；分数并列、NaN、空数组都要显式报错或按约定处理，不能静默跳过。

### 5.5 置信区间

- 按身份聚类 bootstrap：每次有放回抽 `n_identities` 个身份（同身份的所有图片、所有相关对一起进出），重建成对集合并计算指标；重复 1,000 次；取 2.5%/97.5% 分位。
- 固定 bootstrap 种子（如 20261012）并记录在 metrics 中。
- 对 1:N 的 Rank-k 同样按身份重采样。未知身份的误配率单独按未知身份重采样。
- 报告里区分"点估计"和"95% CI"，小样本下 CI 很宽是正常现象，不隐藏。

---

## 6. 复核与审计

### 6.1 复核目标与状态

| 目标类型 | 触发 | 目标引用 | 可做结论 |
|---|---|---|---|
| 灰区判定 | 1:1/1:N 落入灰区、软标志阻断自动接受 | `decision_log.id` | 模型出错（FA/FR）、边界可接受、标注问题、需补数据 |
| 评测误判 | 评测 run 中的 FA/FR 对 | `run_id + pair_id` | 同上，另可标"可接受误判" |
| 质量误伤 | 质量标志阻断但人眼判断可接受 | 同上 | 调整门限建议（不改当前 run） |

复核不覆盖原始判定。`review` 表永久追加，修改结论用新记录并保留旧记录；审计日志记录每次写入。

### 6.2 流程

1. 复核人打开队列 → 看原图/对齐图/候选/分数/阈值/质量标志/因子。
2. 填写结论 + 一句理由（必填，≤200 字）。
3. 写入 `review`；若结论是"模型出错"，样本在误判画廊中标记"已复核"。
4. 复核结论汇总指标：复核数、推翻率（复核认为模型错的占比）、各结论分布；不自动换算进测试集 FAR/FRR，而是作为"灰区/误判子集"的人审结果单列。
5. 阈值调整只能通过"新建标定 + 新 run"完成；设置页修改阈值会写审计日志并标记为"手动覆盖"，报告中的主结果不使用手动覆盖值（除非明确说明）。

---

## 7. 评测引擎

### 7.1 指标公式（定义在 `metrics.py`）

| 指标 | 公式 / 定义 |
|---|---|
| FAR | `FP / (FP + TN)`，FP = 异人对判接受，TN = 异人对判拒绝（不含灰区；灰区单独计） |
| FRR | `FN / (FN + TP)`，FN = 同人对判拒绝，TP = 同人对判接受（不含灰区） |
| TAR@FAR=α | 在阈值扫描曲线上，FAR ≤ α 时的最大 TAR（或插值，规则固定并写入模块说明） |
| ROC AUC | 用全量分数（同人 1、异人 0）的秩和公式计算，不依赖库实现 |
| EER | 扫描阈值，取 `|FAR-FRR|` 最小处的均值；报告写"约 EER" |
| Accuracy@τ | `(TP+TN) / 全部非灰区对`；另给"灰区按拒绝处理"的保守准确率 |
| Rank-k | 封闭集：正确身份在 Top-k 中的探针占比 |
| DIR@FPIR=α | 开放集：在冒认知率 ≤ α 时，正确探针被 `IDENTIFIED` 的比例；FPIR 含未知探针误配 + 错误身份确认（定义一次写清） |
| 复检比例 | 灰区数 + 质量阻断数（去重）/ 总判定数 |
| 延迟 | 每阶段 `perf_counter` 差值；p50/p95 用最近 200 次或整批评测样本 |

所有指标返回 `{value, numerator, denominator}` 便于复核；文件里同时存比例与原始计数。

### 7.2 评估流程（CLI 与 API 共用 `eval_service`）

1. 解析配置：数据集版本、模型、协议（`verification` / `identification` / `stress`）、目标 FAR、δ 候选、margin 网格、是否启用质量阻断。写入 run 记录，状态 `running`。
2. 确保嵌入存在：按 `(image, model)` 逐张取缓存；缺失则检测/对齐/质量/嵌入并写回；失败图记录错误但不中断，最终报告缺失数量；若缺失率 > 5% 则该 run 标 `degraded`。
3. 生成成对分数：按 §2.3 规则生成索引，向量矩阵化计算余弦（分批，避免一次性生成 42 万对的 Python 对象）；Dlib 用距离。写入临时数组。
4. 标定（仅标定集）：调用 §5.4 算法，得到 τ、δ、margin，写入 run 配置快照。
5. 测试（冻结）：用冻结阈值计算 1:1 指标、1:N 指标、复检统计、按因子切片、误判清单（每类的样本对、分数、真值、错误类型、因子、质量标志）。
6. 置信区间：聚类 bootstrap（1,000 次，固定种子）。
7. 落盘：`run.json`、`metrics.json`、`pairs.parquet`、`slices.csv`、`roc.png`、`score_dist.png`、`errors/`（可选缩略图）、`report.md`；更新 DB run 摘要。
8. 校验：从 parquet 重算核心指标，与 `metrics.json` 对比，误差 > 1e-9 则 run 标 `failed`（说明写入逻辑有 bug）。

性能注意：42 万对 parquet 写入用列式数组（`img_a`, `img_b` 用 int32，`score` float32，`label` int8，`error_type` 类别型，`factors` 用短的字符串或标签数组），不要把因子字典每行重复存 JSON。

### 7.3 切片与导出

- 切片维度：因子（8 种）、质量标志组合、分数区间（如 [τ-0.1, τ-0.05)、[τ-0.05, τ)、[τ, τ+0.05)、≥τ+0.05）、身份（匿名化为 `id_xxxx`）。
- 每个切片给出：样本数、FRR 或误配率、平均/中位分数、是否显著偏离总体（仅作描述，不做因果推断）。
- 导出 zip：`metrics.json`、`run.json`、`slices.csv`、`report.md`、三张图；不含原始大图，避免体积；误判缩略图可选。
- 图表规格：ROC 横轴 FAR（对数刻度 0.0001–1）、纵轴 TAR；对角虚线；标出工作点（FAR=1%、0.1%）。分数分布图用半透明直方图叠同人/异人，竖直虚线标 τ。图片尺寸 1600×1000、150 dpi、字体用系统可用中文字体，避免方块。

---

## 8. 数据库设计

### 8.1 ER 关系

```
dataset 1 ────< identity 1 ────< image 1 ────< embedding >──── 1 model_version
   │                              │
   │                              └── (manifest 源文件)
   └────< eval_run >──── model_version
              │
              ├────< review（target_type=pair, target_ref=run_id:pair_id）
              └──── 摘要

decision_log 1 ────< review（target_type=decision）
job、audit_log、setting、app_user 为独立表
```

没有物理外键（SQLite 默认关闭外键约束，且项目需要便于单文件迁移）；关系在服务层与校验脚本中维护。所有时间存 UTC ISO 字符串，界面按本地时区展示。

### 8.2 表结构

**dataset**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| dataset_id | TEXT | PK | 如 `facesynth-1200-v1` |
| name | TEXT | NOT NULL | 展示名 |
| preset | TEXT | NOT NULL | `facesynth-1200` / `stress-240` / `stub-mini` / `lookalike-40` |
| seed | INTEGER | NOT NULL | 生成种子 |
| source | TEXT | NOT NULL | 来源标识 |
| license_note | TEXT | | 许可说明 |
| manifest_path | TEXT | NOT NULL | 清单相对路径 |
| manifest_sha256 | TEXT | NOT NULL | 清单哈希 |
| image_count / identity_count | INTEGER | NOT NULL | 冗余计数，写入后校验 |
| calib_ids / test_ids / unknown_ids | INTEGER | NOT NULL | 身份数计数 |
| status | TEXT | NOT NULL | `created` / `validated` / `failed` |
| created_at | TEXT | NOT NULL | |

**identity**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| identity_pk | INTEGER | PK AUTOINCREMENT | 代理键 |
| dataset_id | TEXT | NOT NULL, INDEX | |
| label | TEXT | NOT NULL | 如 `id_0007`；唯一于数据集内（UNIQUE(dataset_id,label)） |
| split | TEXT | NOT NULL | `calib` / `test` / `unknown` |
| source_dir | TEXT | | 原始身份目录名（不含个人信息） |
| created_at | TEXT | NOT NULL | |

**image**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| image_pk | INTEGER | PK AUTOINCREMENT | 内部 ID |
| dataset_id / identity_pk | TEXT / INTEGER | NOT NULL, INDEX | |
| rel_path | TEXT | NOT NULL | 相对数据根目录 |
| split | TEXT | NOT NULL | 冗余，便于查询 |
| width / height | INTEGER | NOT NULL | 原图尺寸 |
| sha256 | TEXT | NOT NULL, INDEX | 去重与完整性 |
| factors_json | TEXT | | 压力因子 `{name,param}`；主集为空 |
| is_enrolled | INTEGER | NOT NULL DEFAULT 0 | 是否注册图 |
| created_at | TEXT | NOT NULL | |

**model_version**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| model_id | TEXT | PK | `arcface_r50` 等 |
| name / provider / backbone | TEXT | NOT NULL | 展示与文档 |
| input_size | INTEGER | NOT NULL | 112/160/150 |
| dim | INTEGER | NOT NULL | 512/128/16 |
| weights_sha256 | TEXT | | stub 可为空；其他必填 |
| license_note | TEXT | | 许可备注 |
| available | INTEGER | NOT NULL DEFAULT 0 | 当前环境是否可加载 |
| created_at | TEXT | NOT NULL | |

**embedding**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| image_pk / model_id | INTEGER / TEXT | 联合 PK | |
| dim | INTEGER | NOT NULL | |
| vector | BLOB | NOT NULL | float32 小端拼接，已归一化（Dlib 不归一化，记录 `normalized=0`） |
| normalized | INTEGER | NOT NULL DEFAULT 1 | |
| preprocess_version | TEXT | NOT NULL | 预处理变更时缓存失效 |
| created_at | TEXT | NOT NULL | |

**eval_run**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| run_id | TEXT | PK | `run_YYYYMMDD_HHMMSS_<rand4>` |
| dataset_id / model_id | TEXT | NOT NULL | |
| protocol | TEXT | NOT NULL | `verification` / `identification` / `stress` |
| target_far | REAL | NOT NULL | |
| config_json | TEXT | NOT NULL | 完整配置快照（含 δ、margin、门限、开关） |
| calibration_json | TEXT | | 标定结果（τ、δ、margin、calib 指标、warnings） |
| metrics_json | TEXT | | 摘要（大表在 parquet/metrics.json） |
| git_commit | TEXT | NOT NULL | 取不到则写 `unknown` 并警告 |
| seed | INTEGER | NOT NULL | bootstrap 种子 |
| status | TEXT | NOT NULL | `queued/running/succeeded/failed/degraded` |
| artifacts_dir | TEXT | NOT NULL | 相对路径 |
| error | TEXT | | 失败摘要 |
| started_at / finished_at | TEXT | | |

**decision_log**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| log_id | INTEGER | PK AUTOINCREMENT | |
| request_id | TEXT | NOT NULL, UNIQUE | 与响应 request_id 一致 |
| mode | TEXT | NOT NULL | `verify` / `identify` |
| model_id | TEXT | NOT NULL | |
| inputs_json | TEXT | NOT NULL | 图像引用（upload/image id）与 top_k 等，不含图片内容 |
| threshold / delta | REAL | | 当时使用值 |
| score | REAL | | 1:1 分数（1:N 可空，候选在 result_json） |
| decision | TEXT | NOT NULL | `ACCEPT/REJECT/REVIEW/IDENTIFIED/UNKNOWN/REJECT_HARD` |
| quality_json | TEXT | | 质量标志列表 |
| result_json | TEXT | | 完整结果快照 |
| latency_ms | INTEGER | | |
| created_at | TEXT | NOT NULL | |

**review**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| review_id | INTEGER | PK AUTOINCREMENT | |
| target_type | TEXT | NOT NULL | `decision` / `pair` |
| target_ref | TEXT | NOT NULL, INDEX | `log_id` 或 `run_id:pair_id` |
| run_id | TEXT | INDEX | 可空 |
| reviewer | TEXT | NOT NULL | 本地账号或 `local` |
| conclusion | TEXT | NOT NULL | `model_fa` / `model_fr` / `boundary_ok` / `label_issue` / `need_data` |
| note | TEXT | NOT NULL | 理由 |
| created_at | TEXT | NOT NULL | |

**audit_log**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| audit_id | INTEGER | PK AUTOINCREMENT | |
| actor | TEXT | NOT NULL | |
| action | TEXT | NOT NULL | `verify` / `identify` / `eval.create` / `settings.update` / `review.create` / `dataset.create` |
| entity | TEXT | | |
| entity_id | TEXT | | |
| before_json / after_json | TEXT | | 设置变更前后值 |
| created_at | TEXT | NOT NULL | INDEX |

**setting**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| key | TEXT | PK | 见 §8.4 |
| value_json | TEXT | NOT NULL | |
| updated_by | TEXT | NOT NULL | |
| updated_at | TEXT | NOT NULL | |

**job**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| job_id | TEXT | PK | |
| type | TEXT | NOT NULL | `dataset.create` / `eval.create` / `dataset.validate` |
| status | TEXT | NOT NULL | `queued/running/succeeded/failed` |
| progress | REAL | NOT NULL DEFAULT 0 | 0–1 |
| params_json | TEXT | | |
| result_json | TEXT | | 如 run_id、dataset_id |
| error | TEXT | | |
| created_at / started_at / finished_at | TEXT | | |

**app_user（可选，`FACESYNTH_AUTH=on` 时启用）**

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| user_id | INTEGER | PK | |
| username | TEXT | UNIQUE | |
| password_hash | TEXT | NOT NULL | 加盐哈希（PBKDF2/bcrypt），不存明文 |
| role | TEXT | NOT NULL | `admin` / `viewer` |
| is_active | INTEGER | NOT NULL DEFAULT 1 | |
| created_at | TEXT | | |

### 8.3 索引汇总

| 表 | 索引 | 用途 |
|---|---|---|
| identity | UNIQUE(dataset_id, label)；INDEX(dataset_id, split) | 身份查询、划分校验 |
| image | UNIQUE(dataset_id, rel_path)；INDEX(dataset_id, split)；INDEX(sha256) | 去重、按 split 取图 |
| embedding | PK(image_pk, model_id) | 缓存命中 |
| eval_run | INDEX(dataset_id, model_id, started_at) | 历史列表 |
| decision_log | UNIQUE(request_id)；INDEX(created_at) | 追溯与时间线 |
| review | INDEX(target_ref)；INDEX(run_id) | 队列与筛选 |
| audit_log | INDEX(created_at)；INDEX(action) | 审计检索 |
| job | INDEX(status, created_at) | 任务轮询 |

### 8.4 设置项（`setting` 键）

| 键 | 默认（初始） | 范围 | 是否影响判定 |
|---|---|---|---|
| `default_model` | `arcface_r50` | 已注册模型 | 是 |
| `target_far` | `0.01` | 0.0001–0.1 | 是（下次标定/评测） |
| `gray_delta` | `0.02` | 0–0.1 | 是 |
| `id_margin` | `0.05` | 0–0.3 | 是（1:N） |
| `quality_blocks_auto_accept` | `true` | 布尔 | 是 |
| `det_score` / `det_nms` | 0.50 / 0.40 | 0.1–0.95 | 是 |
| `blur_var_min` | 50 | ≥0 | 是（质量） |
| `illum_min` / `illum_max` | 50 / 210 | 0–255 | 是（质量） |
| `min_face_px` | 64 | 32–256 | 是 |
| `yaw_max` / `pitch_max` / `roll_max` | 30 / 20 / 30 | 10–60 | 是（质量） |
| `max_upload_mb` | 10 | 1–50 | 否（需重启生效或读库） |

手动修改与标定得到的值分开记录：主评测结果中的 τ 来自 `eval_run.calibration_json`，不读取 `setting` 里的手动值；页面在线比对默认用最近一次成功 run 的冻结阈值，若没有则用设置里的初始值并明显提示"未标定"。

---

## 9. API 设计

### 9.1 通用约定

- 前缀 `/api/v1`；JSON UTF-8；时间为 ISO 8601（UTC）。
- 响应：`{ "code": 0, "message": "ok", "data": {...}, "request_id": "..." }`；业务错误 `code` 非 0，HTTP 状态尽量语义化（400/404/409/413/422/500）。
- 分页：`?page=1&size=20` → `{items, total, page, size}`；`size` 上限 100。
- 上传：`multipart/form-data`，字段 `file`；返回 `{upload_id, width, height, sha256}`；临时文件 24 小时后清理（任务启动时顺手清理）。
- 图像引用：`{"upload_id": "..."}` 或 `{"image_id": 123}`；两者只能其一。

### 9.2 端点清单

| 方法 | 路径 | 用途 | 请求要点 | 响应要点 |
|---|---|---|---|---|
| GET | `/health` | 存活与依赖 | — | `{status, db, models_available}` |
| GET | `/api/v1/meta` | 版本、默认配置、最近 run | — | git commit、模型列表、阈值来源 |
| GET | `/api/v1/models` | 模型清单与可用性 | — | model_version 数组 |
| GET | `/api/v1/datasets` | 数据集列表 | `preset?` | dataset 数组 |
| POST | `/api/v1/datasets` | 创建数据集/校验任务 | `{preset, seed, source_dir?, validate_only?}` | `job_id` 或 `dataset` |
| GET | `/api/v1/datasets/{id}` | 数据集详情 | — | 元数据、计数、split 摘要、许可 |
| GET | `/api/v1/datasets/{id}/images` | 图片列表 | `split, identity, factor, page, size` | 图片项含缩略图 URL |
| GET | `/api/v1/datasets/{id}/stats` | 按身份/因子统计 | — | 分组计数 |
| POST | `/api/v1/datasets/{id}/validate` | 重新校验清单与划分 | — | `{ok, errors[], warnings[]}` |
| GET | `/api/v1/datasets/{id}/manifest` | 下载清单 | — | JSON 附件 |
| POST | `/api/v1/uploads` | 上传图片 | multipart `file` | `{upload_id,...}` |
| POST | `/api/v1/verify` | 1:1 比对 | `{image_a, image_b, model_id?, use_threshold?}` | 分数、τ、δ、判定、质量、耗时、模型、阈值来源 |
| POST | `/api/v1/identify` | 1:N 识别 | `{probe, gallery?{image_ids[]}|dataset_id, top_k?}` | Top-K 候选、间隔、判定、质量 |
| POST | `/api/v1/evaluations` | 创建评测 | `{dataset_id, model_id, protocol, target_far?, delta_candidates?, margin?}` | `job_id` |
| GET | `/api/v1/evaluations` | 评测历史 | `dataset_id, model_id, page` | run 摘要列表 |
| GET | `/api/v1/evaluations/{run_id}` | run 详情 | — | run.json 内容 + 状态 |
| GET | `/api/v1/evaluations/{run_id}/metrics` | 完整指标 | — | metrics.json |
| GET | `/api/v1/evaluations/{run_id}/pairs` | 成对结果/误判筛选 | `error_type, factor, min_score, max_score, sort, page, size` | 分页对，含缩略图 URL |
| GET | `/api/v1/evaluations/{run_id}/slices` | 切片统计 | `by=factor|quality|score_bin` | 切片表 |
| GET | `/api/v1/evaluations/{run_id}/artifacts/{name}` | 下载产物 | `name` 白名单 | 文件流 |
| POST | `/api/v1/evaluations/{run_id}/export` | 导出报告 zip | — | `{download_url}` |
| GET | `/api/v1/reviews` | 复核队列/历史 | `run_id, conclusion, page` | review 列表 |
| POST | `/api/v1/reviews` | 提交复核 | `{target_type, target_ref, conclusion, note}` | review 记录 |
| GET | `/api/v1/settings` | 当前设置 | — | key/value + 来源 |
| PUT | `/api/v1/settings` | 修改设置 | `{changes:{key:value}}` | 更新后值与审计 ID；需 `confirm=true` |
| GET | `/api/v1/audit` | 审计日志 | `action, from, to, page` | 日志列表 |
| GET | `/api/v1/jobs/{job_id}` | 任务状态 | — | 状态、进度、结果/错误 |

### 9.3 `/verify` 响应字段

| 字段 | 说明 |
|---|---|
| `request_id` | 审计关联 |
| `model` | `{model_id, input_size, dim, weights_sha256}` |
| `score` / `score_metric` | 分数与度量名（`cosine` 或 `neg_euclidean`） |
| `threshold` / `delta` / `tau_lo` | 判定使用的阈值；`threshold_source` 为 `run` / `setting_uncalibrated` |
| `decision` | `ACCEPT` / `REJECT` / `REVIEW` / `REJECT_HARD` |
| `quality` | `{a:[flags], b:[flags], hard_fail:bool}` |
| `faces` | 每张图的主脸框、关键点、检测置信度（归一化坐标） |
| `reason_codes` | 机器可读的原因码列表 |
| `latency_ms` | `{total, preprocess, detect, align, quality, embed, decide}` |
| `images` | A/B 的缩略图与对齐图 URL |

### 9.4 错误码

| 错误码 | HTTP | 触发 |
|---|---|---|
| `VALIDATION_ERROR` | 422 | 字段缺失/类型错误 |
| `INVALID_IMAGE` | 400 | 解码失败、类型不允许、损坏 |
| `FILE_TOO_LARGE` | 413 | 超过上传限制 |
| `NO_FACE` | 200（业务原因码） | 未检测到人脸；结果里 `decision=REJECT_HARD` |
| `MULTI_FACE` | 200 | 打标；门禁策略拒识 |
| `LOW_RES` / `ALIGN_FAIL` | 200 | 硬失败 |
| `THRESHOLD_UNCALIBRATED` | 200 | 提示用初始值（不是错误） |
| `MODEL_UNAVAILABLE` | 503 | 权重缺失/哈希不匹配 |
| `DATASET_NOT_FOUND` / `RUN_NOT_FOUND` | 404 | |
| `DATASET_CONFLICT` | 409 | 同 ID 已存在或划分重叠 |
| `JOB_FAILED` | 200（任务状态） | 长任务失败，带摘要 |
| `CONFIRM_REQUIRED` | 400 | 修改设置未带确认 |

---

## 10. 前端设计

### 10.1 路由

| 路径 | 页面 | 关键内容 | 数据来源 |
|---|---|---|---|
| `/` | 工作台 | 数据集卡、最近评测、阈值与来源、复检待办 | `/meta`、`/evaluations`、`/reviews` |
| `/verify` | 比对验证 | 左右图选择（上传/数据集）、分数刻度条、三态结果、质量标志、耗时拆解 | `/uploads`、`/datasets/{id}/images`、`/verify` |
| `/identify` | 识别 | 探针图、注册库选择、Top-K 表与分数条、间隔、未知/灰区提示 | `/identify` |
| `/evaluations` | 评测中心 | 运行表单、run 列表、选中 run 的指标卡/ROC/分布/切片/导出 | `/evaluations*`、`/jobs` |
| `/errors` | 误判样本 | FA/FR 切换、因子筛选、卡片或表格、复核弹窗 | `/evaluations/{id}/pairs`、`/reviews` |
| `/datasets` | 数据集 | 版本列表、创建/校验、身份与图片网格、统计、下载清单 | `/datasets*` |
| `/settings` | 设置 | 阈值、灰区、质量门限、模型；修改需确认并显示审计 | `/settings` |
| `/audit` | 记录 | 时间线/表格筛选 | `/audit` |

### 10.2 比对页关键交互

- 左右两个图像选择器，支持拖拽上传、从数据集选图；选图后显示原图与检测框。
- 点击"比对"后禁用按钮，显示各阶段进度（检测→对齐→质量→特征→判定），失败时显示错误码与中文解释（如"未检测到人脸，请换一张或查看质量说明"）。
- 结果区：分数在横向刻度条上标出位置，τ_lo、τ_hi 用两条竖线，灰区底色；判定徽章（接受/拒绝/灰区/硬拒绝）；质量标志用中性标签，不用夸张颜色；"为什么"折叠面板列出参与判定的规则。
- 阈值来源若为未标定设置，顶部黄色提示条"当前使用初始阈值，未完成标定"，避免把演示值当结论。
- 周围保留同一对样本在参考 run 中的分数（若有），用于现场改阈值对比；不自动跳转。

### 10.3 评测中心

- 运行表单：数据集、模型、协议（验证/识别/压力）、目标 FAR；高级选项折叠（δ 候选、margin）。
- 运行中显示任务进度（已完成图片数/总数），可离开页面后回来继续轮询。
- 结果：指标卡（TAR@1%、TAR@0.1%、EER、AUC、Accuracy、复检比例、p50/p95）；ROC 图（ECharts）；分数分布图；混淆矩阵 2×2；切片表（按因子/质量/分数段）；"导出"按钮。
- 阈值滑块只在"离线分析"模式演示：拖动后显示对应 FAR/FRR 的曲线读数，明确标注"分析视图，不修改 run 的冻结阈值"。这是为了满足现场演示"改变条件看结果"，同时不破坏可复现性。

### 10.4 误判样本与复核

- 顶部统计：FA 数、FR 数、带质量标志的比例、已复核数。
- 筛选：类型（FA/FR）、因子、分数区间、是否复核、身份标签。
- 列表卡片：A/B 缩略图（点击放大）、对齐图切换、分数与阈值差、真值、错误类型、质量标志、因子；"去复核"打开弹窗。
- 复核弹窗：结论单选、理由必填、保存后卡片状态更新；提供"上一张/下一张"。
- 空态：说明"当前 run 在该筛选下没有样本"，不显示假数据。

### 10.5 状态与组件

| 模块 | 内容 |
|---|---|
| `stores/meta` | 模型、默认设置、最近 run、服务状态 |
| `stores/verify` | 当前 A/B 引用、上传状态、结果、阶段日志 |
| `stores/eval` | run 列表、当前 run、轮询中的 job |
| `stores/settings` | 设置草稿与已保存值，修改确认 |
| 组件 | `ImagePicker`、`ScoreScale`、`QualityTags`、`DecisionBadge`、`RocChart`、`ScoreHist`、`PairCard`、`ReviewDialog`、`JobProgress`、`EmptyState`、`WarningBanner` |
| API 客户端 | axios 实例，统一解包 `data`、把错误码映射为中文提示；上传带进度；请求超时 30 s（评测/数据集任务异步，不受此限） |

### 10.6 视觉与可访问性

- 浅色为主，中性灰白底，正文深灰蓝；主色用于按钮与链接，不用大面积渐变。
- 状态色固定：接受/成功用低饱和绿，拒绝/错误用红，灰区/复检用琥珀，硬失败用深红；同时配文字与图标形状，不只靠颜色区分（色弱可用）。
- 字体用系统无衬线（`Segoe UI` / `PingFang SC` / `Microsoft YaHei`），正文 14–15 px，数据表数字用等宽字体选项。
- 响应式：≥1,200 px 内容居中最宽 1,360 px；<1,000 px 比对区上下排列；<720 px 表格横向滚动，复核弹窗全屏。
- 键盘可达：上传按钮、筛选、弹窗可 Tab 操作；图片有 alt 文本（样本 ID + 真值，不写"图片"）。

---

## 11. CI 与测试

### 11.1 工作流

| 工作流 | 触发 | 步骤 | 时长目标 |
|---|---|---|---|
| `ci.yml` | push、PR | ① checkout ② Python 3.11 + pip 缓存 ③ `ruff check` + 格式 ④ `mypy apps/api/facesynth/domain` ⑤ `pytest -q --cov`（stub，不下载模型） ⑥ Node 20 `npm ci` + `npm run build` | < 5 分钟 |
| `integration-model.yml` | 手动 `workflow_dispatch`、每周定时 | 缓存模型目录；下载 12 张样本；跑 arcface_r50 最小推理与 CLI 评测；断言模型哈希与输出结构 | < 15 分钟 |
| `e2e.yml`（后期） | PR（路径过滤到 `apps/web`） | 启动 stub 后端 + 构建前端；Playwright 跑三条路径 | < 8 分钟 |

分支保护：`main` 合并前要求 `ci.yml` 全绿、至少 1 条 review 记录（个人项目由本人按检查清单自审，记录在 PR 评论）。禁止直接 push `main`（除初始化提交外）。CI 失败时先本地修复再重推，不通过跳过检查来"变绿"。

### 11.2 测试清单

| 编号 | 类型 | 内容 | 断言要点 |
|---|---|---|---|
| T-01 | 单元 | 清单 schema 校验 | 缺字段、类型错误、重复身份报错 |
| T-02 | 单元 | 身份划分 | 交集为空；同身份图片 split 一致；计数正确；同 seed 可复现 |
| T-03 | 单元 | 成对计数 | 4,620 / 352,800 / 1,980 / 62,640 与公式一致 |
| T-04 | 单元 | 相似度 | 余弦范围、归一化、零向量报错；Dlib 负距离方向正确 |
| T-05 | 单元 | 指标手算 | 小样本 FAR/FRR/Accuracy/EER/AUC 与手算一致 |
| T-06 | 单元 | 阈值标定 | 标定集 FAR ≤ 目标；τ 随 α 减小不降；测试集改变不影响 τ |
| T-07 | 单元 | 灰区 | δ=0 无灰区；灰区不产生 ACCEPT；`quality_blocks` 生效 |
| T-08 | 单元 | 1:N | top1/top2/margin 边界；未知与灰区分支 |
| T-09 | 单元 | bootstrap | 固定种子结果可复现；变化仅来自身份重采样 |
| T-10 | 单元 | 质量门控 | 人工构造模糊/过暗/过小图触发对应标志；阈值边界 |
| T-11 | 单元 | 退化器 | 8 因子输出尺寸、类型正确；同 seed 像素一致 |
| T-12 | 单元 | 上传校验 | 文本伪装 jpg 拒绝；超大拒绝；EXIF 剥离；随机文件名 |
| T-13 | 集成 | stub CLI | 生成 stub 数据 → 评测 → 产物齐全；指标与 parquet 重算一致 |
| T-14 | 集成 | 指标重算 | `metrics.json` 与 `pairs.parquet` 重算误差 < 1e-9 |
| T-15 | 接口 | `/verify` `/identify` | 成功、无脸、多脸、未标定阈值提示；审计写入 |
| T-16 | 接口 | `/evaluations` | 任务创建→轮询→成功；失败任务带错误 |
| T-17 | 接口 | 设置修改 | 无 `confirm` 拒绝；审计前后值正确；主结果不读手动阈值 |
| T-18 | 接口 | 复核 | 必填理由；目标不存在 404；追加不覆盖 |
| T-19 | 回归 | 确定性 | 固定 seed 两次评测 `metrics.json` 完全一致 |
| T-20 | 真实模型（手动） | 12 张小样本 | 模型哈希一致；分数方向与维度正确；延迟记录 |

测试数据：`tests/fixtures` 放 12 张 stub 图和小号 JSON；真实模型测试用 `@pytest.mark.model` 标记，默认 `-m "not model"` 跳过。

---

## 12. 性能与可靠性

### 12.1 延迟预算（目标，待实测）

| 阶段 | 单图目标 p50（CPU） | 说明 |
|---|---:|---|
| 预处理 | ≤ 20 ms | 解码 640–1280 px 图 |
| 检测 | ≤ 150 ms | SCRFD 640，8 核 CPU |
| 对齐 | ≤ 10 ms | 单应/相似变换 |
| 质量 | ≤ 15 ms | 拉普拉斯、统计、姿态几何 |
| 特征 | ≤ 150 ms | ArcFace R50 112×112，ONNX Runtime |
| 判定 | < 5 ms | 向量点积 |
| 端到端 | ≤ 500 ms（p50），≤ 1,000 ms（p95） | 含接口开销；目标值，实测后回填 |

批量评测 1,200 图：若单图 0.45 s，串行约 9 分钟；加上第二次模型评测和 CPU 波动，15 分钟内可完成。若超出，先降检测输入到 480、批处理、去掉重复的检测（已缓存）。嵌入缓存命中时后续评测只需矩阵乘法，秒级。

### 12.2 任务与失败处理

- 单进程后台线程执行长任务，任务状态写 `job` 表；进程重启后把 `running` 标为 `failed`（错误"进程中断"），不自动续跑（v1.0 简化）；数据集/评测的幂等由"同 dataset_id 冲突""已有嵌入复用"保证。
- 嵌入生成的幂等键：`(image_pk, model_id, preprocess_version)`；重复运行覆盖同值，不产生重复。
- 评测失败保留已完成产物并记错误，不覆盖历史成功 run。
- 上传临时文件 24 h 清理；`uploads/` 与 `artifacts/` 分开，导出 zip 不包含用户上传原件。

### 12.3 资源限制

- 批处理图片数单次不超过 2,000；超过则拒绝并提示拆分数据集。
- 内存峰值目标 < 1.5 GB；成对矩阵用 `float32`，避免把 42 万 × 512 全展开（用分块矩阵乘或逐图对库）。
- 日志滚动：单文件 ≤ 10 MB，保留 5 个；日志不打印向量、图片 base64、原始像素。

---

## 13. 安全、隐私与许可

| 项 | 规则 | 验证 |
|---|---|---|
| 数据 | 只用 DigiFace-1M 子集与本地退化/生成；仓库无真实人脸；`data/`、`models/`、`artifacts/` 在 `.gitignore` | `git ls-files` 检查；仓库扫描 |
| 上传 | 白名单魔数、大小、解码；丢弃 EXIF；随机文件名；不执行任何外部命令处理图片 | T-12、安全审查 |
| 路径 | 所有路径用白名单 ID 映射，不接受 `../`；下载产物文件名白名单 | 代码审查、用例 |
| 日志 | 不记录上传原图、完整 token、本机用户名 | 日志样例检查 |
| 鉴权 | 默认只绑定 127.0.0.1；`FACESYNTH_AUTH=on` 时本地账号，密码加盐哈希；修改设置需确认 | 接口测试 |
| 依赖 | 锁定版本；新增依赖需记录用途与许可；不在 CI 中执行安装脚本之外的网络动作 | 评审 + lock diff |
| 数据许可 | DigiFace-1M 非商业研究；不分发原图；预览图需确认许可后放；引用论文 | 清单与 README |
| 模型许可 | 记录代码许可与权重许可；仅供课程非商业使用；不提交权重 | `models.lock.json` + THIRD_PARTY |
| 复用代码 | 任何复制进来的代码片段注明仓库、文件、提交与改动；优先用依赖而不是复制 | PR 检查表 |
| 伦理 | 页面与 README 声明"合成数据演示，不用于真实身份核验" | 页面文案检查 |

---

## 14. 关键改动设计：KC-1 身份隔离划分与阈值标定

任务书要求"独立完成一项关键改动，提供差异、测试和本人解释"。本项目把 KC-1 定为：**把"划分—标定—灰区—评测"做成一条不可绕过的正确链路**，防止身份泄漏和测试集调参，并把复检作为判定的一部分。它是本项目的技术核心，也最适合在答辩时讲清楚。

### 14.1 要解决的问题

一个看起来能跑的评测，常见的错误有三种：

1. **按图片随机划分**：同一个人同时出现在标定和测试里，模型只要"记住"这个人就能拿高分，指标虚高。
2. **在测试集上选阈值**：看完测试结果再挑一个最好看的 τ，相当于把测试集当验证集用。
3. **只报一个准确率**：把灰区/拒识混进准确率，或者只报 FAR 不报 FRR，掩盖了误判结构。

### 14.2 改动内容（设计层面）

| 文件 | 改动 | 说明 |
|---|---|---|
| `domain/splits.py` | 新增 `split_by_identity(labels, ratio, seed)` 与 `assert_no_identity_overlap(...)` | 以身份为单位分配；返回不可变结构；重叠直接抛 `DatasetSplitError` |
| `domain/calibration.py` | 新增 `select_threshold_by_far`、`select_gray_zone`、`fit_calibrator`、`cluster_bootstrap` | 标定只在标定集执行；返回标定对象与告警；不接收测试集参数 |
| `dataset/manifest.py` | 生成清单时写入 `split` 并校验 | 任何绕过 split 的清单无法入库 |
| `services/eval_service.py` | 评测流程固定为"标定→冻结→测试一次" | 测试阶段函数签名不接受标定参数，从结构上阻止边测边调 |
| `tests/unit/test_calibration.py`、`test_splits.py` | 新增 12+ 用例 | 覆盖身份泄漏、阈值单调、测试集不影响 τ、灰区边界、bootstrap 复现 |

### 14.3 改动前后的行为差异（答辩讲解用）

| 场景 | 错误做法（改动前/常见脚本） | KC-1 后的行为 |
|---|---|---|
| 划分 | 所有图片混在一起随机 8:2 | 身份 70/30，同一人所有图只在一侧；清单校验失败即终止 |
| 阈值 | 在全部数据上扫一个准确率最高的点 | 只用标定身份按目标 FAR 选 τ，记录标定计数与告警 |
| 测试 | 改一次参数看一次测试指标，挑最好的 | 测试集冻结阈值后只评估一次；换目标 FAR 生成新 run 并在报告说明 |
| 灰区 | 二元接受/拒绝 | 三态：接受/拒绝/复检；复检不计入自动准确率，单独统计 |
| 置信区间 | 按对重采样，区间偏窄 | 按身份聚类 bootstrap，承认同图多次出现带来的相关性 |

### 14.4 测试与验收

| 用例 | 输入 | 期望 |
|---|---|---|
| KC-T1 | 构造同身份在两侧的清单 | `DatasetSplitError`，信息列出重叠身份 |
| KC-T2 | 固定标定集，改测试集分数（加常数或打乱） | 标定得到的 τ、δ、margin 完全不变 |
| KC-T3 | 目标 FAR 从 0.05 降到 0.01 | τ 不下降；标定集实测 FAR ≤ 目标 |
| KC-T4 | δ=0 / δ 很大 | 无灰区 / 全部落入灰区且无自动接受 |
| KC-T5 | 手工小样本 | `metrics.json` 与 parquet 重算误差 < 1e-9 |
| KC-T6 | 同 seed 两次运行 | 指标 JSON 字节一致 |
| KC-T7 | 质量标志阻断 | 带标志样本即使分数高于 τ 也不出现在自动接受集合 |
| KC-T8 | bootstrap | 同 seed 复现；身份级别重采样（可验证同一身份整组被抽中） |

### 14.5 本人解释要点（现场答辩）

- 为什么身份级划分比图片级划分重要：同一个人不同照片高度相似，图片级划分会把"见过的脸"放进测试集，指标不能代表对陌生人的识别。
- 为什么阈值只能来自标定集：阈值本身是一个被选出来的参数，用测试集选它就是拿考试题调答案。
- 为什么要有灰区：模型在阈值附近没有可靠置信度，硬判会把不确定性藏起来；灰区把不确定性显式交给复核。
- 代价是什么：复检比例上升、自动处理率下降；测试身份少导致置信区间变宽；这些都在报告里如实写，不假装没有代价。

---

## 15. 实施顺序与工作量

工作量是参考值，不是承诺；按实际进展在看板更新。

| 步骤 | 内容 | 依赖 | 产出 | 参考人日 | 里程碑 |
|---|---|---|---|---:|---|
| P0 | 建仓、目录、依赖、Makefile、CI 空跑、LICENSE/README | — | 初始提交、CI 绿灯 | 0.5 | M1 |
| P1 | 数据下载脚本、DigiFace 读取、mini 清单、stub 数据与 stub 嵌入、数据许可记录 | P0 | mini 数据集、清单、数据 ADR | 1.0 | M1 |
| P2 | 全量清单与划分、压力生成、校验、数据库表与迁移 | P1 | `facesynth-1200-v1`、`stress-240`、SQLite | 1.5 | M2–M3 |
| P3 | 检测/对齐/质量/ArcFace 主模型适配、嵌入缓存、计时 | P1 | 真实推理链路、模型哈希 | 1.5 | M3 |
| P4 | 指标、标定、灰区、1:1/1:N 判定、bootstrap（KC-1） | P2, P3 | 评测引擎与测试 | 1.5 | M3 |
| P5 | 评测产物（parquet/JSON/图）、切片、报告导出 | P4 | 首次完整评测 run | 1.0 | M3 |
| P6 | API 与后台任务、上传校验、审计、设置 | P2–P5 | OpenAPI、接口测试 | 1.0 | M3 |
| P7 | 前端工作台、比对、识别、评测、误判、设置 | P6 | 可演示页面 | 1.5 | M3 |
| P8 | 第二模型对比（InceptionResnetV1 或 Dlib）、模型锁定 | P3 | 对比结果表 | 0.5 | M3 |
| P9 | 回归、修复、PR 审查、v0.3.0；M4 冻结、v1.0.0、全新克隆复跑 | P5–P8 | 发布、复跑记录 | 0.5 | M3–M4 |
| P10 | 报告数字回填、证据截图、答辩排练（含现场变更演练） | P9 | 报告、证据包 | 0.5 | M4 |

顺序上的硬约束：P2 的划分与 P4 的标定必须先于任何"看测试结果"的动作；P7 界面不能先于 P4/P5 的产物结构定稿，否则表格字段会反复改。

---

## 16. 默认假设与待确认项

| 编号 | 假设/待确认 | 当前采用 | 何时确认 |
|---|---|---|---|
| A-01 | 实验室 PC 无 GPU | 主流程 CPU-only；GPU 可选 | M1 |
| A-02 | DigiFace-1M 可下载到 1 个 72 图/身份分卷（2,000 个身份，足够抽 120 个） | 先下 P1 做 mini；不足则调整身份数并写进局限 | M1 |
| A-03 | 模型包可离线缓存 | `models.lock.json` 哈希锁定；下载脚本支持断点 | M1 |
| A-04 | 教师接受合成数据集代替真实人脸 | 任务书允许合成样本；README 明示 | M1 向教师确认 |
| A-05 | 报告格式无额外指定 | 先按任务书与学院常见格式；定稿前套模板 | M4 |
| A-06 | 真实仓库为公开或私有 | 地址占位；私有则开只读或附 bundle | M1 |
| A-07 | 评测机时足够跑 3 个模型 | 主模型必跑；对比模型按时间取舍，至少 1 个 | M3 |
| A-08 | 实际参与人数为 1 人 | 所有"本人"记录按个人独立完成；如组队需重新划分署名与证据 | M1 |
| A-09 | 前端不要求移动端 | 只做响应式布局；不做原生 App | — |
| A-10 | 质量门限的初始值 | 作为起点；报告只引用标定后的实测值 | M3 |
