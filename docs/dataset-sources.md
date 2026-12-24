# 数据集来源与下载（网络检索结果）

> 更新：2026-12-23（v0.2.1：改为**真实公开人脸数据集优先**）  
> 原则：**不自行生成数据**。所有图片来自公开数据集（Hugging Face / 官方项目页 / 论文仓库）；本项目代码不画脸、不用同学老师照片。`stub` 彩色色块只是 CI 测试夹具，不是数据，也不进评测报告。  
> 本文件只记录来源、许可、下载方式与样例出处；不包含原始数据。  
> 真实数据源的选型理由、预设规模、增强副本处理与切片口径见 [亚洲人脸数据方案](asian-dataset-design.md)。

## 0. 人脸数据集一览（真实数据优先）

**第一梯队：带身份标签、可直接做 1:1 / 1:N 评测的真实公开数据集**

| 数据源 | 类型 | 规模 | 身份 / 民族标签 | 许可与获取 | 角色 |
|---|---|---|---|---|---|
| **Clean & Augmented CASIA-FaceV5**（HF 镜像） | 真实 | 500 身份 × 65 张 = 32,500 张（5 张基础图 + 60 张对齐/增强副本），112×112 JPG，约 138 MB | 有身份；亚洲（中国人） | 数据集卡标 Apache-2.0，但血统是 CASIA-FaceV5（CBSR：仅研究、需授权）；Hugging Face `JustinLeee/Cleaned_Augmented_CASIA_FaceV5` | **真实亚洲主数据源（默认，单包最小）**；本项目只用 5 张基础图 `000_0.jpg…000_4.jpg`，忽略 `_blured/_flip/_rotated` 等增强副本 |
| **AT&T / ORL**（`att_orl`） | 真实 | 40 身份 × 10 张 = 400 张，92×112 灰度 PGM（P5） | 有身份；无民族标注 | 研究用途（AT&T Laboratories Cambridge / ORL；需引用）；本地已放在 `E:\ShiXun\deeplearn\shuju\02ae2-main\train_faces\train_faces` | **本地已有、可直接跑的真实人脸**：`orl-40` / `orl-mini`，评测加 `--detector none` |
| **LFW** | 真实 | 5,749 身份 / 13,233 张，250×250 JPG（1,680 个身份有 ≥2 张） | 有身份；无民族标注（以名人/新闻图为主） | 仅研究用途；`lfw-funneled.tgz` 来自 `vis-www.cs.umass.edu/lfw`；引用 Huang et al. 2007 | **真实通用验证基准**（非亚洲切片），`identity_folder` 直接导入 |
| **RFW** | 真实 | 25K 身份 / 625K 张；每个测试子集约 3,000 身份、6,000 对 | 有身份；四个测试子集 Asian / Caucasian / African / Indian | 非商业研究；需向作者申请 `http://www.whdeng.cn/RFW/testing.html` | 真实亚洲 + 跨族对比基准 |
| CASIA-FaceV5（原始） | 真实 | 500 身份 × 5 张 = 2,500 张，640×480 BMP（另有 Crop 版） | 有身份；亚洲（中国人） | 需在 CBSR 网站申请授权 `http://www.cbsr.ia.ac.cn/english/Face%20Databases.asp` | 真实亚洲外部验证（需人脸裁剪） |
| CASIA-WebFace | 真实 | 10,575 身份 / 494,414 张 | 有身份；以亚洲人为主（无官方民族标注） | 仅研究用途，作者/镜像获取 | 大库抽样子集（可选） |
| Asian-Celeb | 真实 | 94K 身份 / 2.8M 张 | 有身份；亚洲名人 | 源自 MS-Celeb-1M（已被微软下线） | 仅登记备查，不建议主用 |

**第二梯队：真实但无身份标签或布局待核（只做参考/属性切片，不进入身份配对）**

| 数据源 | 类型 | 规模 | 标签 | 许可与获取 | 状态 |
|---|---|---|---|---|---|
| AgeDB | 真实 | 568 身份 / 16,488 张（平均 ~29 张/人，1–101 岁） | 身份 + 年龄 + 性别 | 研究用途，`ibug.doc.ic.ac.uk/resources/agedb` | 已登记，目录结构待核，未写导入器 |
| CelebA | 真实 | 10,177 身份 / 202,599 张（178×218） | 身份（`identity_CelebA.txt`）+ 40 属性 | 非商业研究协议，MMLab CUHK | 已登记，平铺文件 + CSV 需专用导入器，未实现 |
| AFAD | 真实 | 160,000+ 张亚洲人脸（15–40 岁） | 年龄/性别，**无身份标签** | 研究用途（CVPR 2016 AFAD 论文/社区镜像） | 已登记，只能做图像级参考 |
| FairFace | 真实 | 108,501 张，7 个族裔组 | 图像级种族/性别/年龄，无身份 | CC BY 4.0，`github.com/joojs/fairface` | 图像级属性参考 |
| SynthPar-Zero | 合成 | 80,000 张，4 族 × 2 性别均衡 | 图像级，无身份 | MIT，`github.com/pravsels/SynthPar-Zero` | 图像级分布参考 |

**第三梯队：合成数据（备选 / 对照，不再是默认）**

| 数据源 | 类型 | 规模 | 标签 | 许可 | 角色 |
|---|---|---|---|---|---|
| SynthFaces | 合成 | 15,054 身份 × 10 张 = 150,540 张，512×512 PNG（61 个 tar 分卷，每卷约 1.0 GB、约 250 身份） | 身份 + FairFace 7 类 race | 数据集卡 MIT；`shredder67/synthfaces-faces-balanced`；单分卷即可跑 `synthfaces-asian-40` / `synthfaces-mixed-80`（下载：`python scripts/fetch_synthfaces.py`，自动镜像回落 + 断点续传） | 合成亚洲对照（免申请时备用） |
| DigiFace-1M | 合成 | 1.22M 张 / 110K 身份 | 身份，**无民族标注** | R-UDA 非商业研究 | 原合成基线 |

### 下载与导入（真实数据优先，按顺序做）

> 权重下载备注（2026-12-23 实测）：本会话代理封了 GitHub，`scripts/fetch_models.py` 的 GitHub 直链不可达；改从 ModelScope 镜像 `https://modelscope.cn/api/v1/models/libfishopen/insightface/repo?Revision=master&FilePath=w600k_r50.onnx` 下载同一文件（174,383,860 字节），SHA256 `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43` 与 InsightFace 官方 `w600k_r50.onnx` 一致；`models.lock.json` 记录了镜像地址与哈希。下载命令（任选其一，哪个通用哪个）：
>
> ```powershell
> curl.exe -L -o models\buffalo_l\w600k_r50.onnx "https://modelscope.cn/api/v1/models/libfishopen/insightface/repo?Revision=master&FilePath=w600k_r50.onnx"
> .\.venv\Scripts\python.exe scripts\fetch_models.py --sha256 4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43
> ```

> 说明：huggingface_hub 2.x 的命令是 `hf download`（旧版是 `huggingface-cli download`）；**文件名要放位置参数**，不要写 `--include "a" "b"`（第二个会被当成位置参数，只会下到一个文件）。若终端里因为会话代理导致 502/超时，先在当前终端清空代理环境变量（`HTTP_PROXY` / `HTTPS_PROXY` / `ALL_PROXY` 置空）再重试，或设置 `HF_ENDPOINT=https://hf-mirror.com` 走镜像。若报 `[SSL: CERTIFICATE_VERIFY_FAILED] ... unable to get local issuer certificate`，这是本机/网络 TLS 校验失败（常见于校园网或杀毒软件 HTTPS 扫描）：用 `python scripts/fetch_synthfaces.py` 下载 SynthFaces（会打印服务器证书颁发者、自动切镜像、支持续传，并可用 `--cafile` / `--insecure`）；CASIA-HF 仍不行就用浏览器打开数据集页手动下载压缩包，解压到 `data\raw\casia_hf\`（导入器认 `000`、`001` 这类数字文件夹，多一层 `Cleaned_CASIA_FaceV5\` 也可以）。ArcFace 权重同理：浏览器下 `https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip` 存到 `models\buffalo_l.zip`，再跑 `scripts\fetch_models.py`（发现 zip 会跳过下载直接解压）。CASIA-FaceV5 镜像另有国内通路：ModelScope 同名数据集 `JustinLeee/Cleaned_Augmented_CASIA_FaceV5`（实测直链支持 Range，返回 `Cleaned_CASIA_FaceV5.zip`，138,283,202 字节）：`curl.exe -L --retry 8 -C - -o data\raw\casia_hf\Cleaned_CASIA_FaceV5.zip "https://modelscope.cn/api/v1/datasets/JustinLeee/Cleaned_Augmented_CASIA_FaceV5/repo?Revision=master&FilePath=Cleaned_CASIA_FaceV5.zip"`，解压后 `import --source casia_facev5_hf ...`（解压多一层 `Cleaned_CASIA_FaceV5\` 也认）。

```powershell
# 0) 需要 huggingface_hub（仅 Hugging Face 下载用）
.\.venv\Scripts\python.exe -m pip install huggingface_hub

# 1) 真实亚洲主数据：Clean & Augmented CASIA-FaceV5（约 138 MB，只下这一个包）
hf download JustinLeee/Cleaned_Augmented_CASIA_FaceV5 --repo-type dataset --local-dir data\raw\casia_hf
#    解压后可能是 data\raw\casia_hf\Cleaned_CASIA_FaceV5\000\...（导入器两种层级都认）
.\.venv\Scripts\python.exe -m facesynth import --source casia_facev5_hf --root data\raw\casia_hf --preset casia-hf-mini --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\casia_hf\manifest.json --model arcface_r50 --model-path models\buffalo_l\w600k_r50.onnx --run-id casia-hf-mini

# 2) 真实通用验证基准：LFW（funneled 对齐版；用浏览器/迅雷下到 data\raw\lfw\ 后解压）
#    https://vis-www.cs.umass.edu/lfw/lfw-funneled.tgz
.\.venv\Scripts\python.exe -m facesynth import --source lfw --root data\raw\lfw --preset lfw-mini --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\lfw\manifest.json --model arcface_r50 --run-id lfw-mini

# 3) 真实亚洲+跨族：RFW（向作者申请后解压，得到 test\data\<Group>\<id>\*.jpg）
.\.venv\Scripts\python.exe -m facesynth import --source rfw --root data\raw\rfw --preset rfw-asian --allow-real-faces
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\rfw\manifest.json --model arcface_r50 --max-impostor-pairs 100000 --run-id rfw-asian

# 4) 可选：合成对照（不需要时跳过；只下 labels.jsonl + 1 个分卷 = 约 1.0 GB，
#    不要下整个仓库 64 GB；脚本自动镜像回落 + 断点续传）
.\.venv\Scripts\python.exe scripts\fetch_synthfaces.py
.\.venv\Scripts\python.exe -m facesynth import --source synthfaces --root data\raw\synthfaces --out data\synthfaces-asian-40 --preset synthfaces-asian-40
```

合规提醒：

- 真实人脸一律需要 `--allow-real-faces` 显式放行，并在报告里写明"已获授权/公开研究许可、仅用于课程评测、未再分发"；原图不进 Git、不进报告附录。
- CASIA-FaceV5 原始数据需要 CBSR 授权；Hugging Face 镜像卡标 Apache-2.0，但上游条款仍是研究用途，课程使用请引用原始 CASIA-FaceV5 与镜像页，不要把它当成可商用的新数据集。
- 镜像里的增强副本（`_blured` / `_flip` / `_rotated` 等）不能当作独立探针使用，否则同一原图的近似副本会让同人对分数虚高；导入器已强制只用 5 张基础图，并在 manifest 的 `selection.augmented_images_excluded` 里记录排除了多少张。
- 任何情况下都不用 LFW/CASIA/RFW/FairFace 等真实图去做模型训练；本项目只做预训练模型推理与评测。

## 1. 原主数据集：DigiFace-1M（GitHub / 论文公开）

| 项 | 内容 |
|---|---|
| GitHub 仓库 | https://github.com/microsoft/DigiFace1M |
| 论文 | Bae et al., *DigiFace-1M: 1 Million Digital Face Images for Face Recognition*, WACV 2023；arXiv: https://arxiv.org/abs/2210.02579 |
| 项目页 | https://microsoft.github.io/DigiFace1M/ |
| 许可 | Research Use of Data Agreement v1.0（仓库根目录 `LICENSE`），**仅限非商业研究**；课程使用需引用，禁止公开再分发原图 |
| 数据规模 | 720K 张 / 10K 身份（每身份 72 张：4 套配饰设定 × 每套 18 张渲染）；另有 500K 张 / 100K 身份（每身份 5 张）。共约 1.22M 张、110K 身份 |
| 本项目用哪部分 | 72 张/身份的分卷中的 **P1**：`subjects_0-1999_72_imgs.zip`，覆盖 2,000 个身份，足够抽 120 个身份（100 已知 + 20 未知），无需下 P2–P5 |
| 官方样例图 | 仓库 `docs/img/` 下有 `variety_id1.jpg`、`variety_id2.jpg`、`accessories_id1.jpg`、`accessories_id2.jpg`、`hair1.jpg`、`sx-data.jpg` 等；论文 Figure 1–7 |
| 仓库权威下载页 | README 的 "Downloading the Dataset" 列出了 8 个分卷链接（5 个 72 图分卷 + 3 个 5 图分卷） |

P1 直链（72 图/身份分卷）：

```
https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_0-1999_72_imgs.zip
```

其余 72 图/身份分卷（需要更多身份时再用）：

```
https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_2000-3999_72_imgs.zip
https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_4000-5999_72_imgs.zip
https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_6000-7999_72_imgs.zip
https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_8000-9999_72_imgs.zip
```

### 下载与检查步骤（国内网络：OpenXLab 镜像，实测可用）

官方 Azure 直链在校园网超时；OpenXLab（上海 AI Lab）有同数据集镜像，**匿名 + 支持 Range**（2026-12-24 实测）：

- 数据集页：`https://openxlab.org.cn/datasets/OpenDataLab/DigiFace1M`；解析地址（302 到 CDN）：`https://openxlab.org.cn/datasets/resolve/5523/main/raw/DigiFace1M.tar.gz`
- 整包 24,669,205,185 B；tar 首个成员 `DigiFace1M/subjects_0-1999_72_imgs.zip`（2,938,553,163 B；2,000 个身份 × 72 张 112×112 RGBA PNG = 144,000 张）。
- 脚本 `scripts/fetch_digiface_openxlab.py` 只流式读 tar.gz 前缀（约 2.7 GiB 压缩流），解出该 zip → CRC 校验（`--verify`）→ 每身份均匀抽 12 张，产出 `data/raw/digiface/<id>/<00..11>.png`：

```powershell
.\.venv\Scripts\python.exe scripts\fetch_digiface_openxlab.py --verify
.\.venv\Scripts\python.exe -m facesynth import --source digiface --root data\raw\digiface --preset digiface-1200
.\.venv\Scripts\python.exe -m facesynth eval --manifest data\raw\digiface\manifest.json --model arcface_r50 --model-path models\buffalo_l\w600k_r50.onnx --detector none --target-far 0.01 --run-id digiface-1200
```

- 实测耗时 12m09s（4.0→7.6 MiB/s 下载，CRC + 抽取约 1 分钟）；中断后重跑会用 `_DigiFace1M.tar.gz.part` 续传；默认抽完即删 2.9 GB 中间 zip（`--keep-archive` 可留）。E 盘当时空闲 53 GB。
- 抽出的图 112×112 已对齐（alpha 全 255）→ `--detector none`；无民族标注 → 切片全部 `unspecified`。
- 官方原链（若你的网络能直连）：`scripts\download_digiface.py --part 1 --dest data\raw\digiface --keep-zip`，或用浏览器下载 zip 后 `scripts\inspect_digiface.py --root data\raw\digiface --min-per-id 12` 检查结构。

## 2. 可选补充：Arc2Face（身份一致生成，需要 GPU）

| 项 | 内容 |
|---|---|
| GitHub 仓库 | https://github.com/foivospar/Arc2Face |
| 论文 | Paraperas Papantoniou et al., *Arc2Face: A Foundation Model for ID-Consistent Human Faces*, ECCV 2024；arXiv: https://arxiv.org/abs/2403.11641 |
| 许可 | 代码 MIT；Stable Diffusion 1.5 基础模型与权重另有条款，使用前核对 |
| 用途 | 不是主数据集。以 ArcFace 嵌入为条件生成身份一致人脸；可用于“同一嵌入不同提示”的变体，以及两身份嵌入球面插值得到“像 A 但不是 A”的相似身份，做难负例 |
| 限制 | 需要 GPU、SD1.5 与 ArcFace 权重；没 GPU 就跳过，用 DigiFace 测试集异人对里分数最高的样本替代难负例，不影响 v1.0 验收 |

## 3. 不使用的来源

| 来源 | 不用的原因 |
|---|---|
| LFW、CelebA、FFHQ、VGGFace2 等 | 真实人脸或网络抓取数据，隐私与许可不适合课程题目；任务书要求合成或获准脱敏数据 |
| thispersondoesnotexist 等单图生成站 | 没有身份标签，无法保证同一身份多张图，做不了配对协议 |
| DCFace、SynFace、face-occlusion-generation | 只作论文与方法参考；未标注明确许可、生成/训练成本高，不直接使用 |
| 同学/老师照片 | 绝对不使用 |
| 本项目程序绘制的人脸 | 已按你的要求撤销；示意样本不能冒充公开数据集，也不用于任何指标 |

## 4. 已下载的官方样例预览（不是数据集本体）

受当前环境网络限制，没有拉到 P1 整包；已从网络检索并整理 5 张**公开的真实样例图**，放在 `data/dataset_previews/`（已被 `.gitignore` 忽略，不进 Git）：

| 本地文件 | 内容 | 出处 |
|---|---|---|
| `digiface_accessories.png` | 同一身份在 4 套配饰设定下的渲染（两行不同身份） | DigiFace-1M 论文 Figure 2；arXiv:2210.02579 / 官方仓库 |
| `digiface_variety.png` | 同一身份的 neutral view 与多视角渲染 | DigiFace-1M 论文示例；arXiv:2210.02579 |
| `digiface_augmentation.jpg` | 数据增强不同阶段（Raw → Flip & Crop → Appearance → Warping） | DigiFace-1M 论文 Figure 6 |
| `arc2face_readme.jpg` | 输入图片 → ArcFace 向量 → 生成同一身份多种人脸 | Arc2Face 官方 README 示意 |
| `arc2face_paper.jpg` | Arc2Face 与其他身份保持方法的对比 | Arc2Face 论文（arXiv:2403.11641） |

预览页：`data/dataset_previews/index.html`（自包含 HTML，含图片来源、许可与下载步骤）。这些图只用于确认“数据集长什么样”，版权归原论文/仓库作者，按各自许可用于课程预览，不再分发。

## 5. 需向老师确认/记录

- 课程实训按非商业研究用途使用 DigiFace-1M，是否符合课程要求（任务书允许合成数据）。
- 报告与仓库中只放数据来源、许可、引用、清单与哈希；不提交原图、不提交模型权重。
- 如 P1 无法下载：先让老师确认是否有实验室现成拷贝；不要用真实人脸替代，也不要用程序生成的人脸冒充数据集。
