# 计算机视觉教程：理解任务与经典解决方案

> 一套面向初学者的系统 CV 课程：跟随路线图，从"一个像素"出发，逐一理解计算机视觉中的**典型任务**，以及每个任务背后的**经典算法与模型**——从滤波、SIFT 到 ResNet，从滑窗到 YOLO 与 DETR，从 U-Net 到 Transformer，从 GAN 到扩散模型。全部配代码，亲手实现。

---

## 一、这门课学什么？

一句话：**搞清楚"CV 到底有哪些任务、每个任务的经典解法是什么、它们如何一步步进化到今天"。**

- **任务线**：分类 → 检测 → 分割 → 视频 → 3D → 生成 → 决策 → 视觉-语言 / 图像复原，难度与颗粒度逐级递增。
- **方法线**：传统图像处理（滤波/形态学/SIFT）→ 经典机器学习（kNN / 线性模型）→ 深度学习基石（CNN / RNN）→ 各任务的专属模型（LeNet / YOLO / U-Net / GAN / DQN）→ 现代统一架构（Attention / Transformer / ViT）与落地技术（迁移学习 / 压缩部署）。

课程吉祥物是一只爱学习的机器人**「小视」**——它陪你从零学起，每章和你一起解锁新本领。

### 任务与经典解决方案总览（本课主线）

| CV 任务 | 经典解决方案 | 对应章节 |
|---------|-------------|---------|
| 认识任务全景 | 分类/检测/分割/视频/3D/生成的任务定义 | 第 1 章 |
| （基石）神经网络 | 感知机、MLP、激活函数 | 第 2 章 |
| （基石）卷积与层次特征 | 卷积、池化、权值共享 | 第 3 章 |
| 传统图像处理与特征工程 | 滤波、形态学、直方图均衡、Harris/SIFT、RANSAC 拼接 | 第 4 章 |
| （基石）序列建模 | RNN、LSTM/GRU 门控 | 第 5 章 |
| 图像分类 · 经典浅层方法 | k-近邻 / 线性分类器+Softmax / 逻辑回归 | 第 6 章 |
| （基石）训练一切模型 | 梯度下降、SGD、动量法、Adam；过拟合诊断 | 第 7 章 |
| 图像分类 · 深度模型 | LeNet → AlexNet → VGG → ResNet（残差连接） | 第 3、9、11 章 |
| 数据与评测体系 | MNIST / CIFAR-10 / ImageNet / COCO，DataLoader、数据增强、基准 | 第 10 章 |
| 目标检测 | 滑窗+分类器、IoU、NMS、YOLO、两阶段（Faster R-CNN）、DETR；四大应用 | 第 12 章 |
| 语义分割与抠图 | 编码器-解码器、U-Net、DeepLab、Alpha Matting | 第 13 章 |
| 视频理解 | 帧差法、光流、CNN+LSTM（经典卷积递归网络）、3D 卷积 | 第 14 章 |
| 3D 感知与建模 | 双目立体匹配、点云、NeRF、3D 高斯泼溅、角色建模 | 第 15 章 |
| 模型可解释性 | 特征图可视化、Grad-CAM、对抗样本与 FGSM | 第 16 章 |
| 图像生成 | GAN（对抗博弈）、VAE（隐变量）、扩散模型（DDPM）、谱系 | 第 17 章 |
| 视觉决策 | Q-learning、DQN（Atari 经典范式） | 第 18、23 章 |
| 小数据学习 | 预训练 + 微调、自监督预训练（旋转任务/对比学习/MAE） | 第 19 章 |
| 统一架构 | Attention、Transformer、ViT、CLIP | 第 20、21 章 |
| 模型落地 | 剪枝、量化、知识蒸馏、ONNX 部署 | 第 22 章 |
| 视觉-语言 | CLIP 对比学习、零样本分类、图文检索、BLIP-2/LLaVA、开放词表检测 | 第 23 章 |
| 图像复原 | 退化建模、PSNR/SSIM、SRCNN 超分、残差去噪、Real-ESRGAN/扩散复原 | 第 24 章 |
| 更多经典任务 | 目标跟踪、姿态估计、人脸识别（度量学习）、OCR | 第 26 章（选学） |

---

## 二、课程路线图（Roadmap）

课程分为 **四个阶段 + 结课项目 + 选学附录**，与课程路线图一一对应：

```mermaid
flowchart LR
    A["📘 第一阶段<br/>计算机视觉概述"] --> B["📗 第二阶段<br/>基础理论<br/>(传统方法/神经网络/CNN/RNN/优化)"]
    B --> C["📙 第三阶段<br/>项目实战<br/>(识别/检测/分割/视频/3D)"]
    C --> D["📕 第四阶段<br/>视觉进阶<br/>(GAN/VAE/扩散/RL/Transformer/视觉-语言/复原)"]
    D --> E["🎓 结课<br/>综合项目"]
    E --> F["📎 附录<br/>任务巡礼(选学)"]
```

| 阶段 | 你在做什么 | 学到的经典方案 |
|------|-----------|---------------|
| 第一阶段（第 1 章） | 认识 CV 的任务全景与历史 | 任务地图 |
| 第二阶段（第 2–7 章） | 用纯 Python/NumPy 亲手实现基石模型与传统方法 | 滤波/形态学/SIFT、MLP、卷积、RNN、kNN、线性分类、SGD/Adam |
| 第三阶段（第 8–15 章） | 用 PyTorch 做各类任务的完整实战 | LeNet/ResNet、YOLO/DETR、U-Net、CNN+LSTM、立体匹配 |
| 第四阶段（第 16–24 章） | 学习进阶专题与统一架构 | Grad-CAM、GAN/VAE/扩散、DQN、自监督、Attention、Transformer、压缩、视觉-语言、图像复原 |
| 结课（第 25 章） | 综合项目：从像素到决策 | 复现"CNN+DQN 看像素玩游戏"经典范式 |
| 附录（第 26 章） | 选学：更多经典任务巡礼 | 跟踪、姿态估计、人脸识别、OCR |

### 怎么使用路线图打卡？

- 详细版路线图在 [roadmap.md](roadmap.md)：每完成一章的一个小单元，就把对应的 `[ ]` 勾成 `[x]`。
- 喜欢可视化？打开 [roadmap.html](roadmap.html)（浏览器直接打开即可），点一下节点即可标记"已完成"，进度自动保存在本地。
- **每章结尾都有「Roadmap 打卡」小节**，告诉你本章该勾选哪些格子。

---

## 三、完整目录

> 章节顺序遵循课程路线图；第 4 章与第 26 章为参考主流课程（如 CS231n）补充的模块。

### 第一阶段 · 计算机视觉概述

| 章 | 标题 | 主题 |
|----|------|------|
| [第 1 章](chapters/01_overview.md) | 计算机视觉概述：任务、历史与经典方案地图 | 任务全景 |

### 第二阶段 · 基础理论（只用 Python + NumPy）

| 章 | 标题 | 主题 |
|----|------|------|
| [第 2 章](chapters/02_neural_network.md) | 神经网络：一切视觉模型的基石 | 感知机 / MLP / 激活函数 |
| [第 3 章](chapters/03_cnn.md) | 卷积神经网络：让计算机"看见" | 卷积 / 池化 / 层次特征 |
| [第 4 章](chapters/04_traditional_ip.md) | 传统图像处理与特征工程 | 滤波 / 形态学 / SIFT / RANSAC |
| [第 5 章](chapters/05_rnn.md) | 循环神经网络：序列建模的经典结构 | RNN / LSTM 门控 |
| [第 6 章](chapters/06_image_classification.md) | 图像分类经典算法：k-近邻、线性分类与逻辑回归 | 分类任务的浅层经典方案 |
| [第 7 章](chapters/07_optimization.md) | 模型拟合与优化：从梯度下降到 Adam | 训练算法与诊断 |

### 第三阶段 · 项目实战（PyTorch 上阵）

| 章 | 标题 | 主题 |
|----|------|------|
| [第 8 章](chapters/08_env_setup.md) | 深度学习环境搭建 | PyTorch / GPU |
| [第 9 章](chapters/09_classic_cnn_pytorch.md) | 经典卷积神经网络实现：从 LeNet 到 ResNet | 分类模型谱系 |
| [第 10 章](chapters/10_datasets.md) | 著名数据集与基准 | MNIST / CIFAR / ImageNet / COCO |
| [第 11 章](chapters/11_image_recognition.md) | 图像识别实战：分类任务的完整工程 | 训练/评估/推理工程化 |
| [第 12 章](chapters/12_object_detection.md) | 目标检测实战：从滑窗到 YOLO 与 DETR | 检测任务经典方案 |
| [第 13 章](chapters/13_semantic_segmentation.md) | 语义分割实战：U-Net 与图像抠图 | 分割任务经典方案 |
| [第 14 章](chapters/14_video_understanding.md) | 视频理解：帧差、光流与 CNN+RNN | 视频任务经典方案 |
| [第 15 章](chapters/15_3d_perception.md) | 3D 感知与建模：从立体匹配到 NeRF | 3D 任务经典方案 |

### 第四阶段 · 计算机视觉进阶

| 章 | 标题 | 主题 |
|----|------|------|
| [第 16 章](chapters/16_visualization.md) | 可视化与理解：让模型自己解释 | Grad-CAM / 对抗样本 |
| [第 17 章](chapters/17_gan.md) | 生成模型：从 GAN 到 VAE 与扩散模型 | 生成任务经典方案 |
| [第 18 章](chapters/18_reinforcement_learning.md) | 强化学习：从 Q-learning 到 DQN | 决策任务经典方案 |
| [第 19 章](chapters/19_transfer_learning.md) | 迁移学习：预训练、微调与自监督 | 小数据经典方案 |
| [第 20 章](chapters/20_attention.md) | 注意力机制：Attention | QKV / 注意力可视化 |
| [第 21 章](chapters/21_transformer.md) | Transformer 与 ViT | 统一架构 / 多模态 |
| [第 22 章](chapters/22_model_optimization.md) | 模型优化、加速与压缩 | 剪枝 / 量化 / 蒸馏 / ONNX |
| [第 23 章](chapters/23_vision_language.md) | 视觉-语言：从 CLIP 到多模态大模型 | 对比学习 / 零样本 / 图文检索 / VLM |
| [第 24 章](chapters/24_image_restoration.md) | 图像复原：从去噪到超分与修复 | 退化模型 / PSNR/SSIM / 超分 / 去噪 |

### 结课 ·  附录

| 章 | 标题 | 主题 |
|----|------|------|
| [第 25 章](chapters/25_final_project.md) | 综合项目：从像素到决策（CNN + DQN） | 结课实战 |
| [第 26 章](chapters/26_task_survey.md) | 更多经典任务巡礼（选学） | 跟踪 / 姿态 / 人脸 / OCR |

---

## 四、配图说明（给文生图准备）

本教程的每个重要概念都配有一张插图。所有插图目前以 **「🎨 配图」卡片** 的形式写在章节里，包含：画面描述 + 可直接复制到文生图工具（即梦、通义万相、Midjourney、Stable Diffusion 等）的 **Prompt**。

- 统一画风、吉祥物「小视」的形象设定、生成与后期加字的技巧，见 **[figures/style-guide.md](figures/style-guide.md)**。
- 生成的图片请按卡片上标注的文件名保存到 `figures/` 目录，章节中的占位图就会自动显示。

---

## 五、怎么学？

1. **按顺序学**。课程按"任务与方法的演进史"编排：先懂基石与传统方法，再看各任务方案，最后汇入现代统一架构。
2. **亲手敲代码**。每章的代码都设计成"复制即可运行"，但强烈建议逐行敲一遍、改一个参数看看会发生什么——**理解经典方案为什么有效，最好的方式是亲手实现它**。
3. **每章结束必打卡**。更新 [roadmap.md](roadmap.md) 或 [roadmap.html](roadmap.html)，看着进度条涨上去，是坚持下去最好的燃料。
4. **卡住了怎么办**：先重跑一遍代码 → 再读一遍"本章目标" → 还不行就带着报错信息去搜索/提问。

### 环境要求

- 会基本的 Python（变量、循环、函数、类）。
- 第二阶段只需要 `numpy` 和 `matplotlib`：`pip install numpy matplotlib`
- 第三阶段开始需要 PyTorch：安装方法见[第 8 章](chapters/08_env_setup.md)。**没有显卡也能完成全部章节**（会慢一些），有 Apple 芯片 Mac 或 NVIDIA 显卡更佳。

### 一键环境与全章测试（推荐）

在项目根目录用 [uv](https://docs.astral.sh/uv/) 创建虚拟环境并安装全部依赖，然后跑通每一章的示例代码：

```bash
uv venv --python 3.12            # 在项目根目录创建 .venv
source .venv/bin/activate        # 激活虚拟环境
uv pip install torch torchvision opencv-python gymnasium pygame \
    onnx onnxruntime onnxscript ultralytics matplotlib pillow markdown pygments
python tools/test_examples.py    # 逐章运行全部示例代码（自动压缩训练轮数）
```

`tools/test_examples.py` 会按章节顺序执行每章的全部代码块并报告 PASS/FAIL，当前全部 26 章通过。构建网站同样用这个环境：`.venv/bin/python tools/build_site.py`。

---

> **准备好了吗？** 打开 [第 1 章](chapters/01_overview.md)，和小视一起，从第一个像素开始认识计算机视觉。
