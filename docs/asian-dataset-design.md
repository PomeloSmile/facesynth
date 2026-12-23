# 亚洲人脸数据方案与评测设计（v0.2）

> 更新：2026-12-23  
> 适用版本：FaceSynth v0.2.0  
> 相关文件：`apps/api/facesynth/dataset/registry.py`（数据源注册表）、`dataset/builders.py`（导入器）、`eval/slices.py`（民族切片）、`eval/identification.py`（1:N）

## 1. 为什么单独加亚洲人脸

任务题目要求"合成样本演示匹配及误判"。原先的 DigiFace-1M 只有身份标签，**没有民族标注**，所以既不能说"这是亚洲人脸切片"，也无法检查一个常见问题：跨族异人对（不同族群之间看起来更像）会不会把误接受率抬高。v0.2 在数据层加入"带民族标注的亚洲人脸来源"，并在评测层加入按民族分组的固定阈值切片，把"亚洲人脸上的表现"和"跨族偏差"变成可计算、可复核的表格。

两个约束不变：

1. **不自行生成数据集。** 所有图片来自公开数据集（GitHub / 论文 / Hugging Face），本项目不画脸、不用同学老师照片。
2. **阈值只在标定集选一次。** 民族切片使用同一个冻结阈值 τ，绝不为某个族群单独调阈值来"美化"结果。

## 2. 候选数据源对比（2026-12-23 核查）

| 数据源 | 类型 | 规模 | 身份标签 | 民族标签 | 许可 / 获取 | 在本项目中的角色 |
|---|---|---|---|---|---|---|
| **SynthFaces** | 合成 | 15,054 身份 × 10 张 = 150,540 张，512×512 PNG | 有 | 有（按身份标注，FairFace 7 类，含 East Asian 20,700 张、Southeast Asian 21,260 张、Indian 18,790 张） | 数据集卡 MIT；Hugging Face `shredder67/synthfaces-faces-balanced`；生成链（ID-Flow→Arc2Face→SD1.5）另有条款，课程研究用并引用 | **亚洲切片主数据源**（合成、无真实个人） |
| DigiFace-1M | 合成 | 1.22M 张 / 110K 身份 | 有 | **无** | R-UDA，非商业研究 | 原有合成基线；不能充当亚洲切片 |
| SynthPar-Zero | 合成 | 80,000 张，4 族 × 2 性别均衡 | 无（每张图独立生成） | 有（图像级） | MIT；`pravsels/SynthPar-Zero`、HF `pravsels/synthpar-zero` | 仅作图像级分布参考，不能做同人配对，未接入导入器 |
| FairFace | 真实 | 108,501 张，7 个族裔组 | 无 | 有（图像级） | CC BY 4.0；`joojs/fairface` | 属性级切片参考，不进入身份配对评测，未接入导入器 |
| **RFW** | 真实 | 25K 身份 / 625K 张；每个测试子集约 3,000 身份、6,000 对 | 有 | 有（Asian / Caucasian / African / Indian 四个测试子集） | 非商业研究，需向作者申请（whdeng.cn/RFW） | **真实域外部验证**（亚洲子集 / 四族对比） |
| **CASIA-FaceV5** | 真实 | 500 身份 × 5 张 = 2,500 张，640×480 BMP | 有 | 亚洲（中国人） | 需在 CBSR 网站申请授权；另有 Crop 版 | 小规模真实外部验证；需人脸检测裁剪 |
| CASIA-WebFace | 真实 | 10,575 身份 / 494,414 张 | 有 | 以亚洲人为主（无官方标注） | 仅研究用途 | 大库抽样子集，可选 |
| Asian-Celeb | 真实 | 94K 身份 / 2.8M 张 | 有 | 亚洲名人 | 源自 MS-Celeb-1M，后者已被微软下线 | 仅登记备查，**不建议作为主数据** |

选型结论：

- **默认演示与主评测用 SynthFaces 的东亚/东南亚合成身份**：同时满足"合成、有身份标签、每身份 10 张、有民族标注、不需要申请"四个条件；约 4,196 个东亚/东南亚合成身份（按每身份 10 张折算），抽 120 个身份绰绰有余。
- **真实数据只做外部验证**：RFW-Asian 与 CASIA-FaceV5 需要各自申请/授权，必须经 `--allow-real-faces` 显式放行，清单里记录许可与来源，图片与权重都不进 Git。
- **不把 FairFace / SynthPar-Zero 当身份配对数据**：它们没有身份标签，构不成同人对/异人对，只能回答"图像级分数分布"这类另一个问题。

## 3. 两个预设与规模

### 3.1 `synthfaces-asian-1200`（默认亚洲主评测）

| 项 | 设定 |
|---|---|
| 来源 | SynthFaces，`race_name` ∈ {East Asian, Southeast Asian} |
| 身份 | 100 已知 + 20 未知 |
| 每身份图片 | 10 张（全部使用） |
| 划分 | 已知身份按 70/30：标定 70 个身份（700 张），测试 30 个身份（300 张）；未知 20 个身份（200 张）仅用于 1:N |
| 1:1 同人对 | 标定 70×C(10,2)=3,150；测试 30×C(10,2)=1,350 |
| 1:1 异人对 | 标定 C(70,2)×100=241,500；测试 C(30,2)×100=43,500 |
| 1:N 注册库 | 100 个已知身份各取 1 张（index 0）= 100 条 |
| 1:N 已知探针 | 测试身份其余 9 张：30×9=270 次 |
| 1:N 未知探针 | 20×10=200 次（均不应命中） |
| 总图片 | 1,200 张；从 tar 中只解出选中身份，不保留全部 150,540 张 |

### 3.2 `synthfaces-mixed-1200`（跨族参考）

同样 100 已知 + 20 未知 × 10 张，但**不筛民族**（全部 7 类按比例进入），用于同一个阈值下比较 `asian` 与 `non_asian` 两个切片、以及 `impostor_cross_asian_non_asian`（跨族异人对）的分数分布。注意"非亚洲"里包含 Indian（本项目把 Indian 归入 Asian，所以 non_asian 只含 White / Black / Latino_Hispanic / Middle Eastern）。

### 3.3 真实外部验证预设

| 预设 | 来源 | 规模 | 说明 |
|---|---|---|---|
| `rfw-asian-mini` / `rfw-asian` | RFW Asian 子集 | 40 / 600 身份，每身份 2 张，按身份 70/30 | RFW 本是测试集，本项目自行切 70/30 复用同一标定流程，报告里必须写明这一偏离；建议加 `--max-impostor-pairs 100000` |
| `rfw-four-groups` | RFW 四子集 | 600 身份 | 同阈值比较 asian / non_asian 切片 |
| `casia-v5-mini` / `casia-v5-500` | CASIA-FaceV5 | 24（16 已知 + 8 未知）/ 400（300 已知 + 100 未知），每身份 5 张 | 图片为 640×480 全景，需要 `--detector auto`（OpenCV 4.x Haar，失败回退中心裁剪），运行记录里保存 `crop_methods` |

## 4. 民族标签与切片定义

- 每个身份在 manifest 里新增可选字段 `ethnicity`，归一化为三值：`asian`、`non_asian`、`unspecified`（映射在 `registry.normalize_ethnicity`）。
- 每个测试对在 `pairs.csv` 里新增 `ethnicity_a`、`ethnicity_b`、`slice` 三列。
- 切片共 7 种：`genuine_asian`、`genuine_non_asian`、`genuine_unspecified`、`impostor_within_asian`、`impostor_within_non_asian`、`impostor_cross_asian_non_asian`、`impostor_with_unspecified`。
- `slices.json` 输出三组汇总（`asian` / `non_asian` / `unspecified`，各含 genuine 与同族 impostor）+ `cross_ethnicity_impostor` + `by_slice` 明细。所有 FAR / FRR 都在**冻结的 τ** 上计算；AUC 与 TAR@FAR=1% 只在同组同时有真/假对时给出。
- 口径提醒：`genuine` 的 `frr_at_tau` 把 REVIEW 计入未接受（保守口径），`auto_frr` 只统计自动接受/拒绝的对；两者同时给出，报告里不要混用。

## 5. 1:N 开集识别协议

- 注册库（gallery）：每个已知身份（calib ∪ test）按 `index` 最小的那张图注册，1 身份 1 条。
- 已知探针：test 身份去掉注册图后的所有图；未知探针：unknown 身份的全部图。
- 判定：`decide_identify`，要求 `top1 ≥ τ` 且 `top1 − top2 ≥ margin`（默认 0.05，`--margin` 可改）；`top1 ≥ τ−δ` 但间隔不足或略低于 τ 的视频进 REVIEW，低于 `τ−δ` 判 UNKNOWN。
- 指标：闭集 Rank-1/Rank-5（只看排序）、已知探针识别率/误识率/复核率/未识别率、未知探针误识率/复核率，以及 `open_set_accuracy`。
- 输出：`identification.json`（含最多 200 条错误探针）与 `metrics.json.identification`（不含逐条错误）。

## 6. 命令（从下载到评测）

```powershell
# 0) 依赖：核心 + 推理 + 检测 + 服务
.\.venv\Scripts\python.exe -m pip install -e ".[dev,ml,api]"

# 1) 看有哪些数据源与预设
.\.venv\Scripts\python.exe -m facesynth datasets

# 2) 下载 SynthFaces（需要能访问 Hugging Face；先装 huggingface_hub）
.\.venv\Scripts\python.exe -m pip install huggingface_hub
huggingface-cli download shredder67/synthfaces-faces-balanced --repo-type dataset --local-dir data\raw\synthfaces

# 3) 建亚洲 mini 清单（12 身份 × 10 张，约 120 张，只解出选中身份）
.\.venv\Scripts\python.exe -m facesynth import --source synthfaces --root data\raw\synthfaces --out data\synthfaces-asian-mini --preset synthfaces-asian-mini
#    正式 120 身份：
.\.venv\Scripts\python.exe -m facesynth import --source synthfaces --root data\raw\synthfaces --out data\synthfaces-asian-1200 --preset synthfaces-asian-1200

# 4) 取 ArcFace R50 权重（写 models.lock.json，不入库）
.\.venv\Scripts\python.exe scripts\fetch_models.py

# 5) 评测（真实模型；目标 FAR=1% 为协议默认）
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\synthfaces-asian-mini\manifest.json --model arcface_r50 --model-path models\buffalo_l\w600k_r50.onnx --out artifacts\runs\sf-asian-mini --run-id sf-asian-mini

# 6) 真实数据外部验证（确认已获授权后）
.\.venv\Scripts\python.exe -m facesynth import --source rfw --root data\raw\rfw --preset rfw-asian --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\rfw\manifest.json --model arcface_r50 --max-impostor-pairs 100000 --run-id rfw-asian
.\.venv\Scripts\python.exe -m facesynth import --source casia_facev5 --root data\raw\casia_facev5 --preset casia-v5-500 --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\casia_facev5\manifest.json --model arcface_r50 --run-id casia-v5-500

# 7) 启服务看页面
.\.venv\Scripts\python.exe -m facesynth serve --port 8000   # 页面 http://127.0.0.1:8000/app/ ，接口文档 /docs
```

说明：

- 对 `synthfaces_tar`，选中的图片会被解出到 `--out/images/<label>/`，所以清单目录自成数据根；对 `identity_folder` / `rfw_dir`，清单只记录相对数据集根的路径，不复制图片，因此 `--out` 默认等于 `--root`。
- `eval` 默认 `--model auto`：`stub-mini` 用 stub，其余用 `arcface_r50`；stub 跑在真实清单上会打印警告，指标同样不可引用。
- 真实模型下 `--target-far` 默认 0.01；`--max-impostor-pairs` 默认不抽样（全量），身份库超过约 2,000 个时建议设 100000。
- 预处理：读图 →（`--detector auto`：OpenCV 4.x Haar 找最大人脸，失败回退中心方形裁剪）→ RGB → 112×112 → `(x−127.5)/127.5` → NCHW float32；模型输出 512 维做 L2 归一化。

## 7. 合规与诚实边界

- **合成不等于无偏**：SynthFaces 的"种族"标签是生成条件（FairFace 类别），不是自我认同；它只说明"按数据集标注归到东亚/东南亚"，不能外推为"对真实亚洲人准确率"。
- **真实数据要授权**：RFW 需申请、CASIA-FaceV5 需授权，代码只做 `--allow-real-faces` 门控与清单记录，授权责任在使用者；原图不进 Git、不进报告附录、不再分发。
- **不做属性推断**：本项目不训练也不调用年龄/性别/种族分类器去给未知图片打标签；民族只来自数据集自带标注。
- **切片不是公平性认证**：切片只说明"在这批合成/公开样本、这个冻结阈值下"的差异；样本量、标签噪声和阈值噪声都会影响结论，报告需给身份级 bootstrap 区间并说明局限。
- **仍需补充的实测信息**：SynthFaces 在国内网络的下载速度与分卷大小；Haar 在 512×512 生成图上的检出率（若过低，`--detector center` 或先接入 SCRFD）；ArcFace 权重 sha256 锁定值；上述预设跑出的全部指标。
