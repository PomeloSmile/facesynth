# 数据集来源与下载（网络检索结果）

> 更新：2026-12-23（v0.2 增加亚洲人脸数据集）  
> 原则：**不自行生成数据集**。所有图片来自公开数据集；合成人脸用于主评测，真实人脸只在获得授权后做外部验证。  
> 本文件只记录来源、许可、下载方式与样例出处；不包含原始数据。  
> 亚洲数据源的选型理由、预设规模与切片口径见 [亚洲人脸数据方案](asian-dataset-design.md)。

## 0. 亚洲人脸数据集一览（v0.2 新增）

| 数据源 | 类型 | 规模 | 身份 / 民族标签 | 许可与获取 | 角色 |
|---|---|---|---|---|---|
| **SynthFaces** | 合成 | 15,054 身份 × 10 张 = 150,540 张，512×512 PNG（WebDataset tar 分卷） | 有身份；每身份带 [age, race, gender]，race 为 FairFace 7 类（East Asian / Southeast Asian / Indian / White / Black / Latino_Hispanic / Middle Eastern） | 数据集卡 MIT；Hugging Face `shredder67/synthfaces-faces-balanced`；代码 `github.com/ControlGenAI/SynthFaces`；论文 arXiv:2610.40119（BMVC 2026）；生成链 Arc2Face/SD1.5 权重另有条款 | **亚洲切片主数据源（默认）** |
| RFW | 真实 | 25K 身份 / 625K 张；每个测试子集约 3,000 身份、6,000 对 | 有身份；四个测试子集 Asian / Caucasian / African / Indian | 非商业研究；需向作者申请 `http://www.whdeng.cn/RFW/testing.html` | 真实域外部验证（Asian / 四族对比） |
| CASIA-FaceV5 | 真实 | 500 身份 × 5 张 = 2,500 张，640×480 BMP（另有 Crop 版） | 有身份；亚洲（中国人） | 需在 CBSR 网站申请授权 `http://www.cbsr.ia.ac.cn/english/Face%20Databases.asp` | 小规模真实外部验证（需人脸裁剪） |
| CASIA-WebFace | 真实 | 10,575 身份 / 494,414 张 | 有身份；以亚洲人为主（无官方民族标注） | 仅研究用途，作者/镜像获取 | 大库抽样子集（可选） |
| Asian-Celeb | 真实 | 94K 身份 / 2.8M 张 | 有身份；亚洲名人 | 源自 MS-Celeb-1M（已被微软下线） | 仅登记备查，不建议主用 |
| DigiFace-1M | 合成 | 1.22M 张 / 110K 身份 | 有身份；**无民族标注** | R-UDA 非商业研究 | 原合成基线；不能充当亚洲切片 |
| FairFace | 真实 | 108,501 张，7 个族裔组 | 无身份标签，仅图像级种族/性别/年龄 | CC BY 4.0，`github.com/joojs/fairface` | 图像级属性参考，不进入身份配对评测 |
| SynthPar-Zero | 合成 | 80,000 张，4 族 × 2 性别均衡 | 无身份标签，仅图像级 | MIT，`github.com/pravsels/SynthPar-Zero` | 图像级分布参考 |

只下你要用的：默认路径只需要 SynthFaces（合成、免申请）。

```powershell
# 需要先装 huggingface_hub；下载到 data\raw\synthfaces（labels.jsonl + data\*.tar）
.\.venv\Scripts\python.exe -m pip install huggingface_hub
huggingface-cli download shredder67/synthfaces-faces-balanced --repo-type dataset --local-dir data\raw\synthfaces
# 导入成 FaceSynth 清单（只解出选中身份的图片）
.\.venv\Scripts\python.exe -m facesynth import --source synthfaces --root data\raw\synthfaces --out data\synthfaces-asian-mini --preset synthfaces-asian-mini
```

RFW 申请通过后：解压得到 `test/data/<Group>/<identity>/<image>`，然后 `import --source rfw --root data\raw\rfw --preset rfw-asian --allow-real-faces`。CASIA-FaceV5 解压得到 `000..499/<id>_<k>.bmp`，然后 `import --source casia_facev5 --root data\raw\casia_facev5 --preset casia-v5-500 --allow-real-faces`。真实人脸必须授权后使用，原图不进 Git、不进报告附录。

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

### 下载与检查步骤（在你的电脑上执行）

1. 用浏览器打开 P1 链接，把 zip 存到：
   `facesynth\data\raw\digiface\subjects_0-1999_72_imgs.zip`
   （当前会话代理无法直连该域名，脚本未能在这里代下；浏览器/手机热点可以。）
2. 在 `facesynth` 目录执行（发现 zip 已存在会跳过下载，直接校验 zip 并解压）：
   `.\\.venv\\Scripts\\python.exe scripts\\download_digiface.py --part 1 --dest data\\raw\\digiface --keep-zip`
3. 检查目录结构与每个身份的图片数（不假设固定层级）：
   `.\\.venv\\Scripts\\python.exe scripts\\inspect_digiface.py --root data\\raw\\digiface --min-per-id 12`
4. 预计解压后为 2,000 个身份文件夹 × 72 张 = 144,000 张图；记下实际目录层级与文件夹名，下一步按实际结构写 `dataset/digiface.py` 读取器（抽 120 个身份，每身份 12 张，按身份 70/30 划分）。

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
