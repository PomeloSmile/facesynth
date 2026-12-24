# 亚洲人脸数据方案与评测设计（v0.2）

> 更新：2026-12-23（v0.2.1 修订：真实公开人脸数据集优先，合成数据退为备选/对照）  
> 适用版本：FaceSynth v0.2.1  
> 相关文件：`apps/api/facesynth/dataset/registry.py`（数据源注册表）、`dataset/builders.py`（导入器）、`eval/slices.py`（民族切片）、`eval/identification.py`（1:N）

## 0. v0.2.1 修订说明：为什么改为真实人脸数据集优先

课程题目允许合成数据，但真实公开数据集更贴近"真实域"结论，且社区已有现成的对齐版本，下载与复核都更直接。v0.2.1 的调整：

- **默认演示与主评测改为真实亚洲公开数据集**：Clean & Augmented CASIA-FaceV5（Hugging Face 镜像，约 138 MB，500 身份，112×112 对齐 JPG），只用 5 张基础图/身份，忽略 `_blured/_flip/_rotated` 等增强副本（防止近似副本把同人对分数抬高）。
- **新增真实通用基准 LFW**（funneled，5,749 身份 / 13,233 张；1,680 个身份有 ≥2 张），用于真实域通用验证；**RFW** 仍作真实亚洲 + 跨族对比；AgeDB / CelebA / AFAD 已登记（属性或布局待核，暂为 reference-only）。
- **合成数据（SynthFaces / DigiFace-1M）不再是默认**，只作可选对照；**本项目从不程序生成人脸**，`stub` 彩色色块仅是 CI 测试夹具，不进入任何报告指标。
- 真实人脸一律经 `--allow-real-faces` 门控，manifest 记录来源与许可，原图与权重都不进 Git。
- **v0.2.2 补充**：本地已放有 AT&T/ORL 真实人脸（40 身份 × 10 张，92×112 灰度 PGM），新增 `att_orl` 数据源与 `orl-40` / `orl-mini` 预设，可立即跑通真实人脸链路（`--detector none`）。ORL 无民族标注、规模小且为 1992 年受控采集，只作为真实域通用验证，不能当亚洲切片；`asian` 切片仍等 CASIA-HF / RFW 数据。

## 1. 为什么单独加亚洲人脸

任务题目要求"合成样本演示匹配及误判"。原先的 DigiFace-1M 只有身份标签，**没有民族标注**，所以既不能说"这是亚洲人脸切片"，也无法检查一个常见问题：跨族异人对（不同族群之间看起来更像）会不会把误接受率抬高。v0.2 在数据层加入"带民族标注的亚洲人脸来源"，并在评测层加入按民族分组的固定阈值切片，把"亚洲人脸上的表现"和"跨族偏差"变成可计算、可复核的表格。

两个约束不变：

1. **不自行生成数据集。** 所有图片来自公开数据集（GitHub / 论文 / Hugging Face），本项目不画脸、不用同学老师照片。
2. **阈值只在标定集选一次。** 民族切片使用同一个冻结阈值 τ，绝不为某个族群单独调阈值来"美化"结果。

## 2. 候选数据源对比（2026-12-23 核查）

| 数据源 | 类型 | 规模 | 身份标签 | 民族标签 | 许可 / 获取 | 在本项目中的角色 |
|---|---|---|---|---|---|---|
| **Clean & Augmented CASIA-FaceV5**（HF 镜像） | 真实 | 500 身份 × 65 张 = 32,500 张，112×112 JPG，约 138 MB | 有 | 亚洲（中国人） | 卡标 Apache-2.0；上游 CASIA-FaceV5 为仅研究/需授权；`JustinLeee/Cleaned_Augmented_CASIA_FaceV5` | **真实亚洲主数据源（默认）**，仅用 5 张基础图/身份 |
| **LFW**（funneled） | 真实 | 5,749 身份 / 13,233 张，250×250 JPG；1,680 个身份有 ≥2 张 | 有 | 无（多数为名人/新闻图） | 仅研究；`vis-www.cs.umass.edu/lfw`；`lfw-funneled.tgz` | **真实通用验证基准**（非亚洲切片） |
| **RFW** | 真实 | 25K 身份 / 625K 张；每个测试子集约 3,000 身份、6,000 对 | 有 | 有（Asian / Caucasian / African / Indian 四个测试子集） | 非商业研究，需向作者申请（whdeng.cn/RFW） | **真实亚洲 + 跨族对比基准** |
| CASIA-FaceV5（原始） | 真实 | 500 身份 × 5 张 = 2,500 张，640×480 BMP | 有 | 亚洲（中国人） | 需在 CBSR 网站申请授权；另有 Crop 版 | 真实亚洲外部验证（需人脸检测裁剪） |
| CASIA-WebFace | 真实 | 10,575 身份 / 494,414 张 | 有 | 以亚洲人为主（无官方标注） | 仅研究用途 | 大库抽样子集，可选 |
| Asian-Celeb | 真实 | 94K 身份 / 2.8M 张 | 有 | 亚洲名人 | 源自 MS-Celeb-1M（后者已被微软下线） | 仅登记备查，不建议主用 |
| AgeDB | 真实 | 568 身份 / 16,488 张（~29 张/人） | 有 | 无 | 研究用途；iBUG | 已登记，目录布局待核，reference-only |
| CelebA | 真实 | 10,177 身份 / 202,599 张 | 有（CSV 映射） | 无 | 非商业研究协议；MMLab CUHK | 已登记，平铺+CSV 需专用导入器，reference-only |
| AFAD | 真实 | 160,000+ 张亚洲人脸（15–40 岁） | **无** | 全亚洲；仅年龄/性别 | 研究用途 | 图像级属性参考，不能配对 |
| **SynthFaces** | 合成 | 15,054 身份 × 10 张 = 150,540 张，512×512 PNG | 有 | 有（按身份标注，FairFace 7 类，含 East Asian 20,700 张、Southeast Asian 21,260 张、Indian 18,790 张） | 数据集卡 MIT；Hugging Face `shredder67/synthfaces-faces-balanced`；生成链（ID-Flow→Arc2Face→SD1.5）另有条款 | 合成亚洲对照（备选，不再默认） |
| DigiFace-1M | 合成 | 1.22M 张 / 110K 身份 | 有 | **无** | R-UDA，非商业研究 | 原合成基线；不能充当亚洲切片 |
| SynthPar-Zero | 合成 | 80,000 张，4 族 × 2 性别均衡 | 无（每张图独立生成） | 有（图像级） | MIT；`pravsels/SynthPar-Zero`、HF `pravsels/synthpar-zero` | 仅作图像级分布参考，不能做同人配对，未接入导入器 |
| FairFace | 真实 | 108,501 张，7 个族裔组 | 无 | 有（图像级） | CC BY 4.0；`joojs/fairface` | 属性级切片参考，不进入身份配对评测，未接入导入器 |

选型结论（v0.2.1）：

- **真实亚洲主评测用 Clean & Augmented CASIA-FaceV5 的 5 张基础图**：单包 ~138 MB、500 身份、已对齐 112×112、身份一文件夹，导入最省事；默认预设 `casia-hf-500`（300 已知 + 100 未知，每身份 5 张）与 `casia-hf-mini`（16 + 8）。
- **真实通用基准用 LFW funneled**：`lfw-verify-200`（200 个有 ≥2 张图的身份，每身份 2 张，70/30 身份划分）；它没有民族标签，只作为真实域参照，不能当亚洲切片。
- **真实亚洲 + 跨族比较用 RFW**（Asian 子集 / 四子集），需申请；**RFW 是纯测试集**，本项目自行切 70/30 复用标定流程，引用时必须写明这一偏离。
- **增强副本的处理**：CASIA HF 镜像每身份 65 张 = 5 张基础图 + 60 张增强副本（翻转/旋转/模糊/遮挡/调色）。增强副本与原图高度相似，若混入探针会让同人对分数虚高、掩盖真实误拒；导入器只匹配 `^\d+_[0-4]\.(jpg|jpeg|png)$`，并在 `selection.augmented_images_excluded` 记录被排除的数量（本机夹具验证 26 身份排除 104 张）。
- **合成数据退为对照**：SynthFaces（带民族标注）与 DigiFace-1M（无民族标注）仅在无法获取真实数据时使用；`stub` 仅为 CI 夹具。
- **合规关键**：CASIA HF 镜像卡标 Apache-2.0，但上游 CASIA-FaceV5 是 CBSR 的研究/授权数据；课程使用请引用原始 CASIA-FaceV5 与镜像页，写明"仅课程评测、未再分发、不再商用"。LFW/CelebA/AgeDB/RFW 同理为研究许可。

## 3. 预设与规模（真实数据优先）

### 3.1 `casia-hf-500` / `casia-hf-mini`（默认：真实亚洲主评测）

来源：Clean & Augmented CASIA-FaceV5（Hugging Face 镜像），**只用每身份的 5 张基础图** `000_0.jpg…000_4.jpg`，增强副本全部忽略。

| 项 | `casia-hf-500` | `casia-hf-mini` |
|---|---|---|
| 身份（从 500 中按 seed 抽） | 300 已知 + 100 未知 | 16 已知 + 8 未知 |
| 每身份图片 | 5 张基础图 | 5 张基础图 |
| 总图片 | 2,000 | 120 |
| 身份级划分（70/30） | 标定 210 身份（1,050 张）/ 测试 90 身份（450 张） | 标定 12 身份（60 张）/ 测试 4 身份（20 张） |
| 测试同人对 | 90×C(5,2)=900 | 4×10=40 |
| 测试异人对 | C(90,2)×25=100,125 | C(4,2)×25=150 |
| 1:N 注册库 / 已知探针 / 未知探针 | 400 / 90×4=360 / 100×5=500 | 24 / 16 / 40 |
| 民族切片 | 全部 `asian`（`non_asian` 为空） | 同左 |

### 3.2 `lfw-verify-200` / `lfw-mini`（真实通用基准）

LFW funneled，只取有 ≥2 张图的 1,680 个身份；每身份 2 张（1 张注册 + 1 张探针）。

| 预设 | 已知身份 | 总图片 | 标定 / 测试身份 | 测试同人对 / 异人对 | 1:N 已知探针 |
|---|---|---|---|---|---|
| `lfw-verify-200` | 200 | 400 | 140 / 60 | 60 / C(60,2)×4=7,080 | 60 |
| `lfw-mini` | 24 | 48 | 18 / 6 | 6 / 60 | 6 |

LFW 无民族标注，所有身份记为 `unspecified`，切片落在 `unspecified` 组；它的用途是给出一条“真实域通用验证”的参照曲线，不是亚洲切片。

### 3.3 RFW / CASIA 原始版预设（真实外部验证）

| 预设 | 来源 | 规模 | 说明 |
|---|---|---|---|
| `rfw-asian-mini` / `rfw-asian` | RFW Asian 子集 | 40 / 600 身份，每身份 2 张，按身份 70/30 | RFW 本是测试集，本项目自行切 70/30 复用同一标定流程，报告里必须写明这一偏离；建议加 `--max-impostor-pairs 100000` |
| `rfw-four-groups` | RFW 四子集 | 600 身份 | 同阈值比较 asian / non_asian 切片与跨族异人对 |
| `casia-v5-mini` / `casia-v5-500` | 原始 CASIA-FaceV5（需 CBSR 授权） | 24（16 已知 + 8 未知）/ 400（300 已知 + 100 未知），每身份 5 张 | 图片为 640×480 全景，需要 `--detector auto`（OpenCV 4.x Haar，失败回退中心裁剪） |

### 3.4 合成对照预设（可选，不再默认）

- `synthfaces-asian-1200`（100 已知 + 20 未知 × 10 张；测试同人 1,350 / 异人 43,500；含 `non_asian` 对照）、`synthfaces-asian-mini`（12 身份）、`synthfaces-mixed-1200`（不筛民族，用于跨族切片对照）。
- `digiface-1200`（100 + 20 × 12 张；无民族标注，全部 `unspecified`）。**国内下载路线（2026-12-24 实测）**：OpenXLab 镜像匿名 + Range → `python scripts\fetch_digiface_openxlab.py --verify`（只流式取 tar.gz 前缀 ~2.7 GiB → 解出 `subjects_0-1999_72_imgs.zip` 并 CRC → 抽 120 身份 × 12 张，12 分钟）；之后 `import --source digiface --root data\raw\digiface --preset digiface-1200` → `eval --detector none --run-id digiface-1200`。DigiFace 无族裔标签，表 6-8 中落在 `unspecified` 行。
- **单分卷快速预设（只下 1 个 tar）**：SynthFaces 仓库共 61 个分卷（`data/train-00000-of-00061.tar` … `train-00060`，每卷约 1.0 GB、约 250 个身份，其中约 69 个标注为 East/Southeast Asian）；`synthfaces-asian-40`（24 已知 + 16 未知，全 asian，单卷可跑）与 `synthfaces-mixed-80`（50 已知 + 30 未知，全部族裔，单卷可跑，用于跨族切片对照）。只下 `labels.jsonl` + 一个分卷即可：
  ```powershell
  # 首选：自带下载脚本（先试官方，SSL/超时自动换 hf-mirror 镜像，支持断点续传）
  .\.venv\Scripts\python.exe scripts\fetch_synthfaces.py
  # 或 hf CLI：文件名放位置参数（不要写 --include，否则第二个文件会被当成位置参数）；失败时改用镜像
  $env:HF_ENDPOINT = "https://hf-mirror.com"
  hf download shredder67/synthfaces-faces-balanced labels.jsonl data/train-00000-of-00061.tar --repo-type dataset --local-dir data\raw\synthfaces
  .\.venv\Scripts\python.exe -m facesynth import --source synthfaces --root data\raw\synthfaces --out data\synthfaces-asian-40 --preset synthfaces-asian-40
  .\.venv\Scripts\python.exe -m facesynth eval --manifest data\synthfaces-asian-40\manifest.json --model arcface_r50 --model-path models\buffalo_l\w600k_r50.onnx --detector center --run-id sf-asian-40
  ```
  `[SSL: CERTIFICATE_VERIFY_FAILED] ... unable to get local issuer certificate` 属本机/网络 TLS 校验问题：`fetch_synthfaces.py` 会打印服务器实际证书颁发者，并自动重试镜像；仍失败可依次试 `--endpoint https://hf-mirror.com`、`--cafile <根证书.pem>`、最后 `--insecure`。
  `synthfaces-asian-1200` / `mixed-1200` 需要多个分卷（120 个 asian 身份约跨 2 卷）。
- 这些预设只在拿不到真实数据、或需要“合成 vs 真实”对照实验时使用；报告中必须写明数据来源差异。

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

## 6. 命令（从下载到评测，真实数据优先）

```powershell
# 0) 依赖：核心 + 推理 + 检测 + 服务 + Hugging Face 下载工具
.\.venv\Scripts\python.exe -m pip install -e ".[dev,ml,api]" huggingface_hub

# 1) 看数据源、许可与预设
.\.venv\Scripts\python.exe -m facesynth datasets

# 2) 真实亚洲主数据：Clean & Augmented CASIA-FaceV5（约 138 MB）
hf download JustinLeee/Cleaned_Augmented_CASIA_FaceV5 --repo-type dataset --local-dir data\raw\casia_hf
#    mini 先走通（16 已知 + 8 未知 × 5 张 = 120 张）
.\.venv\Scripts\python.exe -m facesynth import --source casia_facev5_hf --root data\raw\casia_hf --preset casia-hf-mini --allow-real-faces
#    正式 400 身份 / 2,000 张：
.\.venv\Scripts\python.exe -m facesynth import --source casia_facev5_hf --root data\raw\casia_hf --preset casia-hf-500 --allow-real-faces

# 3) 真实通用基准：LFW funneled（浏览器/下载工具下 lfw-funneled.tgz 解压到 data\raw\lfw）
.\.venv\Scripts\python.exe -m facesynth import --source lfw --root data\raw\lfw --preset lfw-mini --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth import --source lfw --root data\raw\lfw --preset lfw-verify-200 --allow-real-faces

# 4) 取 ArcFace R50 权重（写 models.lock.json，权重不入 Git）
.\.venv\Scripts\python.exe scripts\fetch_models.py

# 5) 评测（目标 FAR=1% 为协议默认；--model auto 对非 stub 清单自动用 arcface_r50）
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\casia_hf\manifest.json --model arcface_r50 --model-path models\buffalo_l\w600k_r50.onnx --run-id casia-hf-mini
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\lfw\manifest.json --model arcface_r50 --run-id lfw-verify-200

# 6) 真实亚洲+跨族：RFW（申请通过后）
.\.venv\Scripts\python.exe -m facesynth import --source rfw --root data\raw\rfw --preset rfw-asian --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\rfw\manifest.json --model arcface_r50 --max-impostor-pairs 100000 --run-id rfw-asian

# 7) 可选：合成对照（不需要时跳过）
hf download shredder67/synthfaces-faces-balanced --repo-type dataset --local-dir data\raw\synthfaces
.\.venv\Scripts\python.exe -m facesynth import --source synthfaces --root data\raw\synthfaces --out data\synthfaces-asian-mini --preset synthfaces-asian-mini

# 8) 启服务看页面
.\.venv\Scripts\python.exe -m facesynth serve --port 8000   # 页面 http://127.0.0.1:8000/app/ ，接口文档 /docs
```

说明：

- 真实数据集清单写在数据根目录（`--out` 默认等于 `--root`），manifest 里只存相对路径，不复制图片；对 `synthfaces_tar`，选中图片会解到 `--out/images/<label>/`，清单目录自成数据根。
- CASIA HF 镜像若解压成 `data\raw\casia_hf\Cleaned_CASIA_FaceV5\000\...`，导入器会自动向下找一层；`selection.augmented_images_excluded` 记录被忽略的增强副本数。
- `eval` 默认 `--model auto`：`stub-mini` 用 stub，其余用 `arcface_r50`；stub 跑在真实清单上会打印警告，指标不可引用。
- `--target-far` 真实模型默认 0.01；`--max-impostor-pairs` 默认不抽样（全量），身份库超过约 2,000 个时建议设 100000。
- 预处理：读图 →（`--detector auto`：OpenCV 4.x Haar 找最大人脸，失败回退中心方形裁剪）→ RGB → 112×112 → `(x−127.5)/127.5` → NCHW float32；模型输出 512 维做 L2 归一化。CASIA HF 与 LFW-funneled 已经对齐，裁剪回退不会破坏构图。

## 7. 合规与诚实边界

- **真实数据优先，但许可仍是研究用途**：CASIA-FaceV5（及其 HF 镜像）、LFW、RFW、CelebA、AgeDB 都是研究/非商业许可。代码只做 `--allow-real-faces` 门控与清单记录，授权与引用责任在使用者；原图不进 Git、不进报告附录、不再分发。CASIA HF 镜像卡标 Apache-2.0 不改变上游 CBSR 条款，报告里要同时引用原始 CASIA-FaceV5 与镜像页。
- **增强副本不是独立样本**：只用 5 张基础图/身份，避免 `_blured/_flip/_rotated` 等近似副本让同人对分数虚高。
- **合成只作对照**：若引用 SynthFaces 结果，需说明其"种族"是生成条件（FairFace 类别）而非自我认同，不能外推为"对真实亚洲人准确率"。
- **真实集的覆盖偏差**：LFW 以欧美名人/新闻图为主且无民族标注；CASIA-FaceV5 为 500 名中国受试者的受控采集（5 张/人，姿态光照变化有限）；RFW 为名人子集。三者都只能说明"在该数据集与冻结阈值下"的表现。
- **不做属性推断**：本项目不训练也不调用年龄/性别/种族分类器去给未知图片打标签；民族只来自数据集自带标注。
- **切片不是公平性认证**：切片只说明"在这批合成/公开样本、这个冻结阈值下"的差异；样本量、标签噪声和阈值噪声都会影响结论，报告需给身份级 bootstrap 区间并说明局限。
- **仍需补充的实测信息**：CASIA HF 镜像与 LFW-funneled 在国内网络的实际下载速度/解压后目录；ArcFace 权重 sha256 锁定值；`casia-hf-mini`、`casia-hf-500`、`lfw-verify-200`、`rfw-asian` 跑出的全部指标；CASIA HF 的 RetinaFace 对齐质量抽样核查（抽 10 张看是否都裁到人脸）。
