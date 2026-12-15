# 第 11 章 图像识别实战：分类任务的完整工程

> **第三阶段 · 项目实战** ｜ 对应路线图：10. 图像识别 ｜ 预计 5 小时 ｜ 本章代码：`code/recognition/` ｜ 依赖：`torch`、`torchvision`、`Pillow`、`matplotlib`

## 本章目标

- 把"训练代码"升级为**正式工程**：训练、评估、推理三件套分离。
- 在 CIFAR-10 上完整训练一个识别模型。
- 用**混淆矩阵**看清模型"在哪些类上犯糊涂"。
-  **封装你的第一个可复用推理接口**——从本章起逐步攒出一个自己的视觉工具箱 `VisionKit`。

前九章是修炼。本章开始，每个任务都按正式工程的标准来做，并沉淀为可复用的代码资产，最终在第 25 章的综合项目中联调。从分类任务开始。

本章三步：把训练代码拆成**工程三件套**（11.1）→ 用混淆矩阵看清错误分布（11.2）→ 封装出可复用的 `VisionKit` 推理接口（11.3）。

---

## 11.1 从"脚本"到"工程"：三件套

第 9 章的训练代码从头跑到尾一气呵成，适合实验，不适合项目。正式工程把三件事拆开：

```
recognition/
├── model.py      # 模型定义（只定义，不训练）
├── train.py      # 训练：读数据 → 训练 → 存最好的权重
├── eval.py       # 评估：载入权重 → 报告准确率与混淆矩阵
└── predict.py    # 推理：载入权重 → 单张图出结果
```

> 🎨 **配图 11-1《识别工程三件套》** → 保存为 `figures/ch11_pipeline.png`（16:9）  建议后期加标注
>
> **画面**：三条并排的流水线，共享中间一个大的齿轮方块（模型权重存档柜，画成一个发光的保险箱）：第一条流水线从左边一摞训练图片流入保险箱（标注训练），第二条从保险箱流出汇入一张成绩单（标注评估），第三条从一张单张照片流入保险箱再流出一个带标签的对话气泡（标注推理）。推理流水线用橙色强调。
> **Prompt**：`三条并排的流水线共享中间一个发光的保险箱方块，第一条流水线从左侧一摞图片流向保险箱，第二条从保险箱流向一张成绩单，第三条从一张照片流入保险箱再流出一个对话气泡且用橙色强调` +【统一风格】  建议后期加标注（train / eval / predict）

**为什么必须分离？** 训练跑一次几小时，推理每天要用一万次；训练要数据要显卡，部署推理可能只是别人手机上的一个 App。混在一起，谁都用不了。

```python
# ---- recognition/model.py ----
import torch.nn as nn

class CifarNet(nn.Module):
    """给 32x32 彩色小图设计的 CNN"""
    def __init__(self, num_classes=10):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1),  nn.BatchNorm2d(32),  nn.ReLU(),
            nn.Conv2d(32, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),   # ->16x16
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64),  nn.ReLU(),
            nn.Conv2d(64, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),   # ->8x8
            nn.Conv2d(64, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(),
            nn.AdaptiveAvgPool2d(1))                                        # ->1x1
        self.classifier = nn.Sequential(
            nn.Flatten(), nn.Dropout(0.5), nn.Linear(128, num_classes))
    def forward(self, x):
        return self.classifier(self.features(x))
```

:::tip 新积木速览
**BatchNorm**：让每层输出保持"稳定均值和方差"，训练更快更稳（残差块里也用过）；**Dropout**：训练时随机"闭眼"一半神经元，逼网络别依赖个别特征——两者都是第 7 章"过拟合药方"的落地。
:::

```python
# ---- recognition/train.py ----
import torch, torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from model import CifarNet

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")

tf_train = transforms.Compose([
    transforms.RandomCrop(32, padding=4),
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
    transforms.Normalize((0.4914, 0.4822, 0.4465), (0.2470, 0.2435, 0.2616)),  # 标准化
])
tf_test = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize((0.4914, 0.4822, 0.4465), (0.2470, 0.2435, 0.2616)),
])
train_loader = DataLoader(datasets.CIFAR10("data", True,  tf_train, download=True),
                          batch_size=128, shuffle=True, num_workers=2)
test_loader  = DataLoader(datasets.CIFAR10("data", False, tf_test,  download=True),
                          batch_size=256, num_workers=2)

model = CifarNet().to(device)
opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)  # weight_decay=正则化
loss_fn = nn.CrossEntropyLoss()

best_acc = 0
for epoch in range(15):
    model.train()
    for x, y in train_loader:
        x, y = x.to(device), y.to(device)
        opt.zero_grad()
        loss_fn(model(x), y).backward()
        opt.step()

    model.eval(); correct = total = 0
    with torch.no_grad():
        for x, y in test_loader:
            x, y = x.to(device), y.to(device)
            correct += (model(x).argmax(1) == y).sum().item(); total += len(y)
    acc = correct / total
    print(f"epoch {epoch:2d}: {acc:.2%}")
    if acc > best_acc:                                    # 只保存历史最佳
        best_acc = acc
        torch.save(model.state_dict(), "checkpoints/cifarnet_best.pt")
print("最佳:", best_acc)   # 15 个 epoch 后约 80~85%，CPU 训练约 1 小时
```

**运行一下**（15 个 epoch，CPU 约 1 小时、MPS/GPU 十几分钟；数值每次略有出入）：

```
epoch  0: 41.20%
epoch  7: 74.60%
epoch 14: 82.30%
最佳: 0.823
```

逐行看一遍：`AdamW` 的 `weight_decay=1e-4` 就是第 7 章说的 L2 正则；`if acc > best_acc` 只保存历史最佳权重——**宁缺毋滥**；训练集带增强、测试集不带（第 10 章的红线）。

> **到这一步，我们知道了**：训练与评估已经工程化。但"82%"这个数字还藏着一个问题——它在哪些类上错得最多？下一节的混淆矩阵揭晓。

## 11.2 混淆矩阵：看清它"在哪犯糊涂"

> 🎨 **配图 11-2《混淆矩阵：谁和谁最容易被搞混》** → 保存为 `figures/ch11_confusion.png`（16:9）  建议后期加标注
>
> **画面**：一个 6×6 的彩色方格矩阵，对角线的格子是深蓝色（答对），非对角线大多接近白色（答错很少），但其中两三个格子带橙色高亮（明显错误集中地），比如"猫→狗"和"鹿→马"的格子颜色偏深。矩阵左上角有一只小小的猫图标和狗图标被一条虚线连着。
> **Prompt**：`一个6x6的彩色方格矩阵，对角线格子是深蓝色，其余格子接近白色，其中两个非对角格子带橙色高亮，矩阵上方有一只小猫图标和一只小狗图标被虚线相连` +【统一风格】  建议后期加标注（真实类别 / 预测类别）

只看总准确率会掩盖问题。混淆矩阵的每一行是"真实类别"，每一列是"模型猜成什么"：对角线越亮越好；非对角线的亮点暴露了哪些类别爱被搞混——猫狗互认、鹿马不分是经典节目。看清错误，才知道该补什么数据。

> 📐 **数学视角**：训练目标是最小化交叉熵 $L=-\frac{1}{N}\sum_i\log p_{i,y_i}$，AdamW 再叠加 $L2$ 衰减 $\frac{\lambda}{2}\|w\|^2$。**BatchNorm**：$\hat x=\frac{x-\mu_B}{\sqrt{\sigma_B^2+\epsilon}}\cdot\gamma+\beta$；**Dropout**：训练时以 $p=0.5$ 置零并放大 $\frac{1}{1-p}$，期望不变——正则化双件套的数学面目。
> 📐 **再加一把尺**：混淆矩阵之上还有三个常用指标——
> $$\text{精确率}P=\frac{TP}{TP+FP},\qquad \text{召回率}R=\frac{TP}{TP+FN},\qquad F_1=\frac{2PR}{P+R}$$
> **手算一遍**：10 张图里 8 张是猫，模型报出 6 张猫且全对 → 精确率 $=6/6=1$，召回率 $=6/8=0.75$，$F_1=2\times1\times0.75/1.75\approx0.857$。"宁可错杀"的系统精确率低，"宁可漏报"的系统召回率低——看业务选侧重点。


```python
# ---- recognition/eval.py（核心片段）----
import numpy as np
import matplotlib.pyplot as plt
labels_cn = ["飞机", "汽车", "鸟", "猫", "鹿", "狗", "蛙", "马", "船", "卡车"]
conf = np.zeros((10, 10), dtype=int)                       # 混淆矩阵
model.eval()
with torch.no_grad():
    for x, y in test_loader:
        pred = model(x.to(device)).argmax(1).cpu()
        for t, p in zip(y, pred):
            conf[t, p] += 1

plt.imshow(conf, cmap="Blues")
plt.colorbar()
plt.xticks(range(10), labels_cn, rotation=45, fontsize=8)
plt.yticks(range(10), labels_cn, fontsize=8)
plt.xlabel("预测"); plt.ylabel("真实")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/confusion.png", dpi=150, bbox_inches="tight")
print("对角线之外的错误总数:", conf.sum() - np.trace(conf))
```

## 11.3  里程碑：封装推理接口 `look()`

> 🎨 **配图 11-3《第一次输出识别结果》** → 保存为 `figures/ch11_xiaoshi_look.png`（1:1）
>
> **画面**：小视看着一张漂浮的猫照片，头顶冒出一个发光的对话气泡，气泡里是一只简笔小猫和一个百分号样式的徽章，胸前的六边形插槽里"分类模块"第一次点亮为橙色，背景有淡淡的彩带。
> **Prompt**：`小机器人看着一张漂浮的猫照片，头顶冒出一个发光的圆形对话气泡，气泡里有一只简笔小猫和一个百分比徽章，胸前的六边形插槽里一个模块第一次点亮成橙色，背景有淡淡彩带` +【统一风格】+【小视】

现在把推理封装成一个**可复用的类**。以后每章都会往这个工具箱里添加新方法——请把这个文件当作你的"作业成果"好好保存：

```python
# ---- recognition/vision_kit.py —— 视觉工具箱 v1 ----
from PIL import Image
import torch
from torchvision import transforms
from model import CifarNet

class VisionKit:
    """你的视觉工具箱 v1：目前只有一个功能——分类识别"""

    LABELS_CN = ["飞机", "汽车", "鸟", "猫", "鹿", "狗", "蛙", "马", "船", "卡车"]

    def __init__(self, weight_path, device="cpu"):
        self.device = device
        self.model = CifarNet()
        self.model.load_state_dict(torch.load(weight_path, map_location=device))
        self.model.to(device).eval()
        self.tf = transforms.Compose([
            transforms.Resize((32, 32)),                 # 任意尺寸照片先压到 32x32
            transforms.ToTensor(),
            transforms.Normalize((0.4914, 0.4822, 0.4465), (0.2470, 0.2435, 0.2616)),
        ])

    def look(self, image_path, topk=3):
        """给一张图片，返回小视看到了什么"""
        img = Image.open(image_path).convert("RGB")
        x = self.tf(img).unsqueeze(0).to(self.device)
        with torch.no_grad():
            prob = self.model(x).softmax(dim=1)[0]
        top = prob.topk(topk)
        report = "；".join(f"{self.LABELS_CN[i]} {p:.0%}" for p, i in zip(top.values, top.indices))
        return f"👁 我看到了：{report}"
```

```python
>>> vk = VisionKit("checkpoints/cifarnet_best.pt")
>>> print(vk.look("data/cat.jpg"))   # data/cat.jpg：随便一张 jpg 都行，手机拍的也可以
👁 我看到了：猫 72%；狗 18%；鹿 4%
```

:::tip 关于手写数字与人脸
- **手写数字识别**：第 9 章的 LeNet 加上同款 `look()` 封装即可（把 LABELS 换成 0–9）——作为练习完成。
- **人脸识别 / 表情识别**：原理与本章完全一致（CNN + 分类头），区别只在数据和任务形态：人脸检测先框出人脸（第 12 章技术），再对每个脸"验证是不是同一个人"（度量学习，进阶话题）或分类表情（7 类）。本章不展开实战，理解了 11.1 的工程流程，换数据集就是换个 Dataset 的事。
:::

> **到这一步，我们知道了**：分类任务的完整闭环——数据、工程、评估、封装——全部跑通。这个 `VisionKit` 会跟着你走到第 25 章的联调现场。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 图像分类（完整工程闭环） |
| 关键技术 | 工程三件套（train/eval/predict）、BatchNorm、Dropout、AdamW、混淆矩阵 |
| 产出资产 | `VisionKit` 工具箱 v1：`look()` 识别接口，CIFAR-10 约 80%+ |

## Roadmap 打卡

- [ ] 11.1 写出工程化的训练脚本（train.py）
- [ ] 11.2 完成 CIFAR-10 完整项目
- [ ] 11.3 实现单图推理（eval.py / predict.py）
- [ ] 11.4 封装推理接口：VisionKit 工具箱 v1
- [ ] 11.5 延伸：人脸识别与表情识别

## 练习

1. 训练时把 `weight_decay` 设为 0，对比混淆矩阵——过拟合加重了吗？（提示：看训练集与测试集准确率的差距）
2. 用 `vk.look()` 测试 5 张自己的照片，什么时候它错得离谱？（思考：训练数据是 32×32 的小图，这决定了它的"见识"）
3. （挑战）给 `look()` 加参数 `return_prob=True`，让它返回完整概率向量——第 16 章的可视化会用到。

## 下章预告

`look()` 只能回答"整张图是什么"，说不出物体**在画面的哪里**。下一章：目标检测——从滑窗思想到 YOLO，让模型学会用一个一个框把物体指出来。
