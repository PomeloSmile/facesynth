# GitHub 同类项目调研（36 个仓库，按 Star 降序）

> **检索日期**：2026-12-22
> **检索方式**：GitHub REST Search API（`/search/repositories`，`sort=stars&order=desc`），关键词包括 `face recognition`、`deep learning face recognition`、`insightface`、`arcface face`、`face verification`、`face anti spoofing`、`face attendance system`、`Arc2Face`、`DCFace OR DigiFace OR SynFace`、`AdaFace OR MagFace`；对高相关仓库补查 `/repos/{owner}/{repo}` 核对许可与元数据。
> **排序规则**：下表中 36 个仓库按 Star 数从高到低排列，共 36 个，超过"不少于 20 个"的要求。Star 数为检索当日 API 返回值，之后会变化；报告定稿时如重新截图，以截图日为准并在表下注明。
> **许可提示**：表里的许可来自 API 的 `license.spdx_id`，`未标注` 表示仓库未声明许可（默认保留所有权利，不能直接复用代码），`NOASSERTION` 表示有自定义/研究类条款，需读原文。代码许可和模型权重许可是两回事，使用前分别核对。

---

## 0. 结论先行

对"基于深度学习的人脸识别系统，用合成样本演示匹配及误判"这个题目，没有现成仓库能一次性满足全部要求。最接近的组合是：

| 角色 | 首选 | 备选 | 理由 |
|---|---|---|---|
| 合成数据 | `microsoft/DigiFace1M` | `foivospar/Arc2Face`（可选生成相似身份）、`kennyvoo/face-occlusion-generation`（遮挡参考） | DigiFace-1M 一个身份有 72 张图，自带配饰与渲染变化，身份标签清晰，许可明确限非商业研究，最省事也最可控 |
| 检测与特征 | `deepinsight/insightface`（SCRFD + ArcFace R50） | `timesler/facenet-pytorch`（对比模型）、`serengil/retinaface`（检测备选） | ArcFace 是当前最常用的公开强基线，ONNX Runtime 可在 CPU 上跑；facenet-pytorch 作为第二模型接口干净 |
| 极简基线 | `ageitgey/face_recognition`（dlib 128 维） | `serengil/deepface`（多模型统一封装） | 便于做第三个对比模型，也能说明"简单可用"和"精度/许可"的取舍 |
| 系统架构参考 | `exadel-inc/CompreFace` | `pcb9382/FaceAlgorithm`、`kuaikuaikim/dface` | CompreFace 的"人脸集合—主体—人脸"模型、REST 接口和前后端分层值得借鉴，但整体太重，不直接嵌进课程项目 |
| 评测与训练参考 | `JDAI-CV/FaceX-Zoo`、`mk-minchul/AdaFace`、`IrvingMeng/MagFace` | `wujiyang/Face_Pytorch`、`TreB1eN/InsightFace_Pytorch` | 指标协议、低质量人脸与间隔损失的设计，用来解释"为什么会有误判"，v1.0 不训练 |
| 界面与演示参考 | `justadudewhohacks/face-api.js`、`vladmandic/human` | `coneypo/Dlib_face_recognition_from_camera` | 浏览器端可做人脸检测/识别的轻量演示；具体交互仍按本项目需求来做 |

不建议作为主线的：`cmusatyalab/openface`（Torch7，停更太久）、`davidsandberg/facenet`（TF1）、`wy1iu/sphereface`（Caffe）、`seeta...` 类老项目，以及没有许可却想直接抄代码的仓库。

---

## 1. 全量清单（36 个，按 Star 降序）

契合度是相对本题目的主观评级：**高** = 可直接作为核心依赖/数据源；**中高** = 重要备选或关键参考；**中** = 相关但需改造或只作参考；**低** = 历史/边缘相关。

| # | 仓库 | Star | 语言 | 许可 | 最近推送 | 契合度 | 一句话定位 |
|---:|---|---:|---|---|---|---|---|
| 1 | [ageitgey/face_recognition](https://github.com/ageitgey/face_recognition) | 56,945 | Python | MIT | 2026-06 | 中高 | 最简单的 Python 人脸识别 API，dlib ResNet 128 维，适合做基线 |
| 2 | [deepinsight/insightface](https://github.com/deepinsight/insightface) | 30,460 | Python | 未标注 | 2026-12 | 高 | ArcFace、SCRFD、RetinaFace 等模型与 ONNX 推理，主模型首选 |
| 3 | [serengil/deepface](https://github.com/serengil/deepface) | 23,820 | Python | MIT | 2026-12 | 中高 | 统一封装 VGG-Face/FaceNet/ArcFace 等模型，便于横向摸底 |
| 4 | [justadudewhohacks/face-api.js](https://github.com/justadudewhohacks/face-api.js) | 17,992 | TypeScript | MIT | 2024-01 | 中 | 浏览器里的 TensorFlow.js 人脸检测/识别，可做无后端演示 |
| 5 | [cmusatyalab/openface](https://github.com/cmusatyalab/openface) | 15,461 | Lua | Apache-2.0 | 2026-10 | 低 | 经典 Torch7 人脸识别，历史价值大于实用价值 |
| 6 | [davidsandberg/facenet](https://github.com/davidsandberg/facenet) | 14,367 | Python | MIT | 2023-07 | 中 | FaceNet 原始 TensorFlow 实现，三元组损失与对齐参考 |
| 7 | [exadel-inc/CompreFace](https://github.com/exadel-inc/CompreFace) | 8,464 | Java | Apache-2.0 | 2024-10 | 中高 | 开箱即用的自托管人脸识别系统，REST、界面、角色管理完整 |
| 8 | [TadasBaltrusaitis/OpenFace](https://github.com/TadasBaltrusaitis/OpenFace) | 7,842 | MATLAB | NOASSERTION | 2024-06 | 中 | 面部关键点、头部姿态、动作单元分析，可用于姿态/质量参考 |
| 9 | [timesler/facenet-pytorch](https://github.com/timesler/facenet-pytorch) | 5,178 | Python | MIT | 2025-09 | 高 | MTCNN + InceptionResnetV1 的干净 PyTorch 实现，对比模型首选 |
| 10 | [ChanChiChoi/awesome-Face_Recognition](https://github.com/ChanChiChoi/awesome-Face_Recognition) | 4,763 | — | 未标注 | 2023-02 | 中 | 人脸检测/对齐/识别/生成/活体论文索引，文献入口 |
| 11 | [ZhaoJ9014/face.evoLVe](https://github.com/ZhaoJ9014/face.evoLVe) | 3,596 | Python | MIT | 2025-03 | 中 | 高性能人脸识别库（PyTorch/PaddlePaddle），训练与评测参考 |
| 12 | [vladmandic/human](https://github.com/vladmandic/human) | 3,430 | HTML/TS | MIT | 2025-12 | 中 | 浏览器/Node 的人脸检测、识别、表情与姿态分析 |
| 13 | [Faceplugin-ltd/Open-Source-Face-Recognition-SDK](https://github.com/Faceplugin-ltd/Open-Source-Face-Recognition-SDK) | 3,257 | Python | 未标注 | 2026-11 | 中 | 厂商开源 SDK，检测/关键点/比对/识别接口齐全；无许可，不宜抄代码 |
| 14 | [biometrics/openbr](https://github.com/biometrics/openbr) | 2,899 | C++ | NOASSERTION | 2026-01 | 低 | 生物特征识别框架，体系老、构建重 |
| 15 | [coneypo/Dlib_face_recognition_from_camera](https://github.com/coneypo/Dlib_face_recognition_from_camera) | 2,486 | Python | MIT | 2024-12 | 中 | 摄像头实时人脸识别/考勤，入门流程与交互参考 |
| 16 | [deepcam-cn/yolov5-face](https://github.com/deepcam-cn/yolov5-face) | 2,415 | Python | GPL-3.0 | 2024-07 | 中 | 带 5 点关键点的 YOLOv5 人脸检测；GPL 传染性需注意 |
| 17 | [serengil/retinaface](https://github.com/serengil/retinaface) | 2,081 | Python | MIT | 2026-10 | 中高 | RetinaFace 的 Python 封装，检测器备选与对照 |
| 18 | [JDAI-CV/FaceX-Zoo](https://github.com/JDAI-CV/FaceX-Zoo) | 1,998 | Python | NOASSERTION | 2024-02 | 中高 | PyTorch 人脸识别工具箱，集合多种损失、训练与评测协议 |
| 19 | [TreB1eN/InsightFace_Pytorch](https://github.com/TreB1eN/InsightFace_Pytorch) | 1,893 | Jupyter | MIT | 2022-11 | 中 | 清晰的 ArcFace/CosFace/Triplet 实现，适合读懂损失 |
| 20 | [minivision-ai/Silent-Face-Anti-Spoofing](https://github.com/minivision-ai/Silent-Face-Anti-Spoofing) | 1,871 | Python | Apache-2.0 | 2023-10 | 中 | 静默活体检测（MiniVision），后续扩展参考；v1.0 不做活体 |
| 21 | [wy1iu/sphereface](https://github.com/wy1iu/sphereface) | 1,606 | Caffe | MIT | 2022-07 | 低 | SphereFace 原实现，角度间隔损失的源头之一 |
| 22 | [seathiefwang/FaceRecognition-tensorflow](https://github.com/seathiefwang/FaceRecognition-tensorflow) | 1,406 | Python | 未标注 | 2018-12 | 低 | 早期 TensorFlow 人脸识别教程项目 |
| 23 | [takuya-takeuchi/FaceRecognitionDotNet](https://github.com/takuya-takeuchi/FaceRecognitionDotNet) | 1,375 | C# | MIT | 2023-05 | 中 | face_recognition 的 .NET 移植，若做 C# 桌面端可参考 |
| 24 | [kuaikuaikim/dface](https://github.com/kuaikuaikim/dface) | 1,337 | Python | Apache-2.0 | 2024-02 | 中 | PyTorch 人脸检测 + 识别完整流程，模块划分可借鉴 |
| 25 | [mk-minchul/AdaFace](https://github.com/mk-minchul/AdaFace) | 1,004 | Jupyter | NOASSERTION | 2026-12 | 中高 | 面向低质量人脸的亲和力自适应间隔损失，解释误判与质量关系 |
| 26 | [derronqi/yolov8-face](https://github.com/derronqi/yolov8-face) | 842 | Python | GPL-3.0 | 2024-10 | 中 | YOLOv8 人脸检测 + 关键点，检测备选；GPL |
| 27 | [Patelrahul4884/Attendance-Management-system-using-face-recognition](https://github.com/Patelrahul4884/Attendance-Management-system-using-face-recognition) | 834 | TypeScript | 未标注 | 2025-10 | 中 | 基于 face_recognition 的考勤管理系统，业务演示参考；无许可 |
| 28 | [wujiyang/Face_Pytorch](https://github.com/wujiyang/Face_Pytorch) | 833 | Python | Apache-2.0 | 2021-12 | 中 | ArcFace/CosFace/SphereFace 训练代码，结构清楚 |
| 29 | [foivospar/Arc2Face](https://github.com/foivospar/Arc2Face) | 810 | Python | MIT | 2025-10 | 高 | 以 ArcFace 嵌入为条件的身份一致人脸生成（ECCV 2024 Oral） |
| 30 | [IrvingMeng/MagFace](https://github.com/IrvingMeng/MagFace) | 707 | Jupyter | Apache-2.0 | 2023-12 | 中高 | 把特征模长与图像质量关联的通用表征（CVPR 2021 Oral） |
| 31 | [pcb9382/FaceAlgorithm](https://github.com/pcb9382/FaceAlgorithm) | 405 | C++ | MIT | 2024-03 | 中 | C++ 全流程：检测、跟踪、对齐、ArcFace、口罩、年龄性别、活体 |
| 32 | [1996scarlet/ArcFace-Multiplex-Recognition](https://github.com/1996scarlet/ArcFace-Multiplex-Recognition) | 336 | Python | 未标注 | 2026-04 | 中 | 复杂场景人脸识别系统，工程整合参考；无许可 |
| 33 | [microsoft/DigiFace1M](https://github.com/microsoft/DigiFace1M) | 330 | — | R-UDA | 2024-11 | 高 | 百万级合成人脸数据集（WACV 2023），本项目主数据源 |
| 34 | [kennyvoo/face-occlusion-generation](https://github.com/kennyvoo/face-occlusion-generation) | 173 | Python | 未标注 | 2023-07 | 中 | CVPRW 2022 合成人脸遮挡数据集，遮挡压力设计参考 |
| 35 | [mk-minchul/dcface](https://github.com/mk-minchul/dcface) | 156 | Python | 未标注 | 2023-05 | 中 | 双条件扩散生成合成人脸数据集（DCFace），可作为替代数据源 |
| 36 | [haibo-qiu/SynFace](https://github.com/haibo-qiu/SynFace) | 63 | Python | 未标注 | 2024-11 | 中 | ICCV 2021 用合成数据训练人脸识别的代表性工作 |

> 说明：`License` 列中 `R-UDA` 指 DigiFace-1M 仓库内的 "Research Use of Data Agreement v1.0"（仅限非商业研究）；GitHub API 返回的是 `NOASSERTION`，两者并不矛盾。

---

## 2. 高相关仓库逐个分析（Top 10）

### 2.1 ageitgey/face_recognition — 56,945 Star

- **是什么**：基于 dlib 的 Python 封装，检测用 HOG/CNN，识别用 ResNet 输出 128 维描述子；`compare_faces` 用欧氏距离，默认容差 0.6。
- **可借鉴**：API 设计极简，适合做第一个能跑的基线；它的"距离越小越像"和 ArcFace 的余弦方向相反，本项目已在详细设计里统一转成"分数越大越像"，正好用来讲清度量差异。
- **局限**：dlib 模型较老，精度和鲁棒性不如 ArcFace；没有训练流程；对遮挡/姿态的切片分析支持弱。
- **许可**：代码 MIT；dlib 预训练模型来源与商用限制需要单独核对，课程非商业使用也要在报告里注明。
- **本项目用法**：对比模型 M3；或作为环境装不上 InsightFace 时的兜底真实模型（仍属深度学习）。

### 2.2 deepinsight/insightface — 30,460 Star

- **是什么**：人脸分析工具集合，包含 ArcFace、CosFace 等损失，SCRFD/RetinaFace 检测器，RetinaFace 对齐，以及 `buffalo_l`/`antelopev2` 等模型包；Python 包支持 ONNX Runtime 推理。
- **可借鉴**：`FaceAnalysis` 一条龙给出检测、5 点、对齐、512 维嵌入；模型包和检测阈值成熟；社区大，坑容易查。
- **局限**：仓库未在 API 中声明标准许可，代码与模型使用条款需读仓库说明；模型包体积不小，CPU 首次加载慢；版本更新可能改变默认行为，需要锁定版本与权重哈希。
- **许可**：按非商业研究用途使用；不把权重提交到仓库；报告引用 ArcFace 论文（Deng 等，CVPR 2019）和仓库地址。
- **本项目用法**：主模型（SCRFD + ArcFace R50，512 维）。只用推理，不复制其源码。

### 2.3 serengil/deepface — 23,820 Star

- **是什么**：统一封装 VGG-Face、Facenet、Facenet512、ArcFace、Dlib、SFace 等模型，提供 `verify`、`find`、`represent` 等接口，还有年龄/性别/情绪属性分析。
- **可借鉴**：同一 API 下横向切换模型，适合用来快速判断"不同模型在本数据上差异大不大"；阈值与距离度量的文档比较全。
- **局限**：依赖 TensorFlow，安装体积大；内部封装会隐藏预处理细节，作为论文/报告级对比不够透明；属性分析部分与本项目无关，不使用。
- **许可**：代码 MIT；各模型权重许可不同，不能只看仓库的 MIT。
- **本项目用法**：探索阶段可选；不进入主链路，避免依赖过重。若时间允许，用它做一次 ArcFace 与 ArcFace 自实现的交叉校验。

### 2.4 justadudewhohacks/face-api.js — 17,992 Star

- **是什么**：基于 TensorFlow.js 的浏览器/Node 人脸检测、关键点、表情、年龄性别、128 维识别库。
- **可借鉴**：如果需要一个"打开网页就能试"的纯前端演示，它最省事；模型文件可本地托管。
- **局限**：浏览器端算力有限，模型精度低于服务端 ArcFace；最近推送 2024 年，维护趋缓；与本项目的 Python 评测链路重复，不适合作为主系统。
- **许可**：MIT（模型权重文件另有说明）。
- **本项目用法**：不采用；作为"若不做后端可以怎样"的备选方案在报告中一句带过。

### 2.5 cmusatyalab/openface — 15,461 Star

- **是什么**：2015 年前后的经典人脸识别项目，Torch7/Lua，提供检测、对齐、128 维嵌入。
- **局限**：Torch7 生态已停止维护，安装困难；文档过时。
- **许可**：Apache-2.0。
- **本项目用法**：只读，作为综述里的历史节点，不安装。

### 2.6 davidsandberg/facenet — 14,367 Star

- **是什么**：FaceNet 的 TensorFlow 实现，含 MTCNN 对齐、三元组损失训练、LFW 评测。
- **可借鉴**：理解"嵌入 + 距离阈值"的经典范式；本项目用余弦相似度而非欧氏距离，可以在报告里说明选择理由。
- **局限**：TensorFlow 1.x，Python 版本老；直接跑通成本高；精度不如 ArcFace。
- **许可**：MIT（权重和数据集另有条款）。
- **本项目用法**：不采用代码；引用 FaceNet 论文作为方法背景。

### 2.7 exadel-inc/CompreFace — 8,464 Star

- **是什么**：可自托管的人脸识别系统，Java/Spring 后端，PostgreSQL，前端界面，支持人脸集合、主体、识别服务插件、API Key、角色与统计。
- **可借鉴**：系统建模最值得学：把人脸库、主体、人脸样本、识别服务分开；REST 接口和 UI 的职责边界清楚；插件式识别后端便于替换模型。
- **局限**：整套部署对一个两周课程项目过重；没有合成样本误判演示和阈值标定/灰区复检；默认模型以 FaceNet/ArcFace 为主但训练与评估细节不在仓库里。
- **许可**：Apache-2.0。
- **本项目用法**：架构参考；不嵌入。我们保留它的"集合—主体—样本"思路，但数据模型更小，评测与复核是自己做的。

### 2.8 TadasBaltrusaitis/OpenFace — 7,842 Star

- **是什么**：面部关键点、头部姿态、面部动作单元、视线估计工具，C++ 核心 + MATLAB 接口。
- **可借鉴**：姿态估计与关键点质量可用于"大姿态"分流；但它是研究许可，集成成本高。
- **局限**：不是识别模型；MATLAB 依赖；构建复杂。
- **许可**：NOASSERTION（研究用途）。
- **本项目用法**：不集成；姿态估计用 5 点几何近似，并在局限里说明精度有限。

### 2.9 timesler/facenet-pytorch — 5,178 Star

- **是什么**：PyTorch 实现的 MTCNN 检测 + InceptionResnetV1 识别，提供 `vggface2`、`casia-webface` 预训练权重。
- **可借鉴**：安装简单，推理接口干净；与 InsightFace 形成不同框架、不同主干的对照；自带 MTCNN 对齐。
- **局限**：MTCNN 对大姿态/小脸不如 SCRFD；权重训练数据（VGGFace2 等）的许可需要核对；默认是 160×160 输入。
- **许可**：代码 MIT。
- **本项目用法**：对比模型 M2；默认走它自己的 MTCNN 流程（端到端），报告写明"多变量对比"。

### 2.10 ChanChiChoi/awesome-Face_Recognition — 4,763 Star

- **是什么**：人脸检测、对齐、识别、生成、活体、重建等论文与资源列表。
- **可借鉴**：写文献综述和选模型时省时间；能找到 ArcFace、AdaFace、MagFace 等原始论文。
- **局限**：不是代码；列表有停更，部分链接失效；未声明许可。
- **本项目用法**：文献入口，不复制内容。

---

## 3. 合成数据与误判分析专项

### 3.1 microsoft/DigiFace1M — 330 Star，主数据源

README 写明：数据集超过 100 万张合成人脸；其中 72 万张来自 1 万个身份（每身份 72 张，按 4 套配饰设定，每套 18 张渲染），另有 50 万张来自 10 万个身份（每身份 5 张）。图片为裁剪后的彩色图，按身份分目录；分 8 个压缩包发布。许可为仓库内 `LICENSE` 的 Research Use of Data Agreement v1.0，仅限非商业研究；引用为 Bae 等，WACV 2023。

- **为什么适合本题**：单个身份有 72 张带变化（姿态、光照、配饰等渲染差异）的图，天然适合做"同人变体"和"不同人相似"的误判分析；全部合成，不涉及真实个人；有论文与许可，报告引用方便。
- **风险**：官方说明"部分渲染人脸可能与真人相似，属无意"，因此仍不能用于真实身份识别；下载体积较大，需分卷；无逐图因子标签（本项目用质量指标估算 + 压力集自造标签）。
- **用法**：抽 100 已知 + 20 未知身份，每身份 12 张；不提交原图；仓库放下载脚本与清单。课程属非商业研究/教学用途，符合许可；如学院要求公开仓库，不公开原图。

### 3.2 foivospar/Arc2Face — 810 Star，可选生成

ECCV 2024 Oral，代码 MIT。用 ArcFace 身份嵌入作为条件，在 Stable Diffusion 1.5 上生成身份一致的人脸；支持文本提示、ControlNet 姿态控制和 2025 年的表情适配器。生成需要 GPU；依赖 SD1.5 与 ArcFace 权重，模型卡与基础模型各有许可。

- **可借鉴**：同一嵌入 + 不同提示 → 同一身份不同表情/姿态；两个身份嵌入插值 → "像 A 但不是 A"的难负例身份，精确制造误接受场景。这是 DigiFace 之外唯一值得在本题尝试的生成方式。
- **限制**：生成图带有生成模型的分布特点，用它评估 ArcFace 会高估同人一致性（因为 Arc2Face 本身以 ArcFace 嵌入为条件）；因此只能做定性难负例，不作为主测试集。
- **用法**：可选实验 `lookalike-40`；无 GPU 则用 DigiFace 难负例替代，不影响 v1.0 验收。

### 3.3 其他合成数据项目

| 仓库 | Star | 要点 | 本项目判断 |
|---|---:|---|---|
| mk-minchul/dcface | 156 | DCFace：身份/风格双条件扩散生成合成人脸数据集，CVPR 2023 | 思路可参考；未标注许可、训练成本高，不采用 |
| haibo-qiu/SynFace | 63 | ICCV 2021，用 DiscoFaceGAN 做身份 mixup 生成合成数据并研究合成到真实的差距 | 适合写"为什么合成数据有域差"；依赖老（PyTorch 1.8），不跑 |
| kennyvoo/face-occlusion-generation | 173 | CVPRW 2022，合成人脸遮挡数据集生成 | 遮挡压力集的参考；未标注许可，只借鉴因子设计，不复制数据 |

---

## 4. 模型、损失与工程质量类专项

| 仓库 | Star | 价值 | 不采用/注意事项 |
|---|---:|---|---|
| JDAI-CV/FaceX-Zoo | 1,998 | 训练与评测工具齐全，含 ArcFace、CosFace、MagFace、masked FR 等；指标协议可参考 | 许可 NOASSERTION；训练重，v1.0 不用 |
| mk-minchul/AdaFace | 1,004 | 根据图像质量调整间隔，低质量人脸更稳；与"模糊/低光误判"直接相关 | 许可 NOASSERTION；需训练；只作为讨论与展望 |
| IrvingMeng/MagFace | 707 | 特征模长反映质量，可用于质量感知的识别与分析 | Apache-2.0；需训练；不进入 v1.0 |
| ZhaoJ9014/face.evoLVe | 3,596 | 高性能 PyTorch/Paddle 实现，数据增强与评测成熟 | MIT；体积大；不集成 |
| wujiyang/Face_Pytorch | 833 | ArcFace/CosFace/SphereFace 的清晰训练实现 | Apache-2.0；旧但可读 |
| TreB1eN/InsightFace_Pytorch | 1,893 | 适合理解 ArcFace 损失与训练循环 | MIT；不集成 |
| minivision-ai/Silent-Face-Anti-Spoofing | 1,871 | 静默活体检测，Apache-2.0，后续扩展可用 | 需要活体数据与单独评估；v1.0 不启用 |
| pcb9382/FaceAlgorithm | 405 | C++ 全流程参考（检测/跟踪/对齐/ArcFace/口罩/活体） | MIT；C++ 构建重，只读架构 |
| kuaikuaikim/dface | 1,337 | PyTorch 检测 + 识别流水线，模块划分清楚 | Apache-2.0；可读 |
| 1996scarlet/ArcFace-Multiplex-Recognition | 336 | 复杂场景识别系统的工程整合 | 无许可，不复制代码 |
| serengil/retinaface | 2,081 | RetinaFace 检测封装，检测对照方便 | MIT；代码许可与权重分开看 |
| deepcam-cn/yolov5-face、derronqi/yolov8-face | 2,415 / 842 | 带关键点的人脸检测备选 | GPL-3.0，传染性；不进入主项目代码 |
| coneypo/Dlib_face_recognition_from_camera、Patelrahul4884/Attendance-... | 2,486 / 834 | 摄像头识别/考勤系统演示，业务流程参考 | 后者无许可；不复制代码 |
| TadasBaltrusaitis/OpenFace、biometrics/openbr、cmusatyalab/openface、wy1iu/sphereface、davidsandberg/facenet、seathiefwang/FaceRecognition-tensorflow、takuya-takeuchi/FaceRecognitionDotNet、vladmandic/human、Faceplugin-ltd/Open-Source-Face-Recognition-SDK、justadudewhohacks/face-api.js | — | 历史、跨语言、浏览器或厂商 SDK 参考 | 见总表"契合度/备注"，均不作为核心依赖 |

---

## 5. 最终选型与复用清单

| 仓库 | 用法 | 许可/引用要求 | 风险与对策 |
|---|---|---|---|
| microsoft/DigiFace1M | 主数据源，抽 120 身份 | 非商业研究；引用 Bae 等 WACV 2023；不公开分发原图 | 下载慢 → 先 1 个分卷做 mini；域差 → 写入局限 |
| deepinsight/insightface | 主模型（SCRFD + ArcFace R50），pip 依赖，推理 | 未标注标准许可；按非商业研究使用；引用 ArcFace 论文与仓库；不提交权重 | 版本变化/模型下载失败 → 锁版本、`models.lock.json` 记哈希、离线缓存 |
| timesler/facenet-pytorch | 对比模型（InceptionResnetV1） | 代码 MIT；权重与训练数据许可另核 | 与主模型预处理不同 → 报告中说明是端到端对比 |
| ageitgey/face_recognition | 对比模型（dlib 128 维） | 代码 MIT；dlib 模型许可另核 | 环境安装失败 → 降为可选，不影响主结论 |
| exadel-inc/CompreFace | 架构参考，不引入代码 | Apache-2.0；引用项目 | 不照搬其体系（过重） |
| foivospar/Arc2Face | 可选难负例生成 | 代码 MIT；SD/权重单独许可 | 无 GPU → 跳过，用 DigiFace 难负例 |
| serengil/deepface | 可选交叉验证 | MIT；模型许可另核 | 依赖重 → 不进主流程 |
| 其余仓库 | 文献/设计参考 | 未标注许可的一律不复制代码；GPL 的不进代码库 | 复用片段必须注明来源、提交与改动（任务书要求） |

**引用与出处写法（报告/仓库 THIRD_PARTY 模板）**

```
组件：InsightFace（ArcFace / SCRFD）
来源：https://github.com/deepinsight/insightface
用法：pip 依赖，预训练模型推理；未修改源码
许可：见仓库说明；本项目仅非商业研究/教学使用
引用：Deng et al., ArcFace: Additive Angular Margin Loss for Deep Face Recognition, CVPR 2019.
模型文件：buffalo_l，SHA256 见 models.lock.json（不入库）
```

---

## 6. 许可与复用的注意事项

1. **代码许可 ≠ 权重许可**。InsightFace、face_recognition、facenet-pytorch 的仓库许可较宽松或未声明，但预训练权重可能受训练数据/发布方条款限制；报告里分别写清。
2. **未标注许可不等于可以随便用**。默认保留所有权利；可以读代码学习，但不要把代码复制进仓库。真要复用，联系作者或换成许可明确的实现。
3. **GPL 代码不要进主仓库**。`yolov5-face`、`yolov8-face` 是 GPL-3.0，若要使用应作为独立进程/独立仓库并通过命令行调用，并咨询教师；本项目不采用。
4. **数据不公开再分发**。DigiFace-1M 是非商业研究许可，公开仓库只放下载脚本与清单；预览图是否能放要读 LICENSE 原文后决定，拿不准就不放图片、只放清单。
5. **引用要写到具体论文**。不要把"GitHub 上看到的"当文献引用；ArcFace（CVPR 2019）、Arc2Face（ECCV 2024）、DigiFace-1M（WACV 2023）、AdaFace（CVPR 2022）、MagFace（CVPR 2021）、FaceNet（CVPR 2015）、SphereFace（CVPR 2017）等按论文格式列出。

---

## 7. 检索过程说明（便于复核）

1. 用 GitHub Search API 按 `sort=stars&order=desc` 拉取多个关键词的前 10–30 条；`face recognition` 前 30 条里混入了语音识别、TikTok 相机、NVR、照片管理等无关项目，已剔除（如 `Fun-ASR`、`FacebookBot`、`AndroidCamera`、`viseron`、`photonix`）。
2. 对核心仓库补查 `/repos/{owner}/{repo}` 核对 Star、许可、最近推送；对 DigiFace1M、Arc2Face、SynFace 读取 README 核实数据规模、许可与依赖。
3. 按"与题目的直接可用程度"给契合度评级，再按 Star 降序排列；Star 只代表关注度，不等于质量或适配度，所以同时给契合度列，避免"唯 Star 论"。
4. 最终候选 36 个；若老师要求更多，可继续从 `awesome-Face_Recognition` 的论文列表和 `face.evoLVe` 的引用网络扩展，但不建议把 Star 很低、只出现一次的仓库堆进表格凑数。
5. 所有 Star 为 2026-12-22 API 返回值；如报告提交前需更新，重新运行同样查询并把新结果截图/存档。
