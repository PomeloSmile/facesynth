# 数据集来源与下载（网络检索结果）

> 更新：2026-12-23
> 原则：**不自行生成数据集**。本项目只使用公开的合成人脸数据集；主数据集为 DigiFace-1M，可选补充为 Arc2Face。
> 本文件只记录来源、许可、下载方式与样例出处；不包含原始数据。

## 1. 主数据集：DigiFace-1M（GitHub / 论文公开）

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
