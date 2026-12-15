# 第 10 章 著名数据集与基准

> **第三阶段 · 项目实战** ｜ 对应路线图：8. 著名数据集及基准 ｜ 预计 2.5 小时 ｜ 本章代码：`code/ch10_datasets.py` ｜ 依赖：`torch`、`torchvision`、`matplotlib`

## 本章目标

- 认识四个著名数据集：MNIST、CIFAR-10、ImageNet、COCO——知道谁是谁、考什么。
- 掌握 `Dataset` / `DataLoader`：把"喂数据"这件脏活标准化。
- 学会**数据增强**：不下载任何新数据，凭空多出十倍教材。
- 理解"**基准**"：为什么全世界的模型要在同一张考卷上比分数。

深度学习 = 数据 + 模型 + 算力。上一章你的模型已经 99% 了，但那是 MNIST——机器学习的"九九乘法表"。要干真活，先认识真正的教材。

本章三步：先认识四位"教材作者"（10.1）→ 修好标准化的喂饭管道（10.2）→ 建立"分数意识"（10.3）。

---

## 10.1 数据集巡礼：四个必须知道的名字

> 🎨 **配图 10-1《数据集星系图》** → 保存为 `figures/ch10_datasets.png`（16:9）  建议后期加标注
>
> **画面**：一片星空中四颗大小悬殊的行星，从左到右越来越大：小行星上是一个手写数字图案（MNIST），第二颗行星上是几张彩色小物贴图（CIFAR-10），第三颗是巨大的星球表面铺满密密麻麻的万物小图标（ImageNet），第四颗是带许多小方框标记的星球（COCO）。每颗行星有个轨道环，第四颗行星用橙色光环强调。
> **Prompt**：`一片浅色星空中四颗从左到右越来越大的行星，第一颗行星表面是一个手写数字，第二颗表面是几张彩色小物件贴图，第三颗巨大的行星表面铺满密密麻麻的小图标，第四颗表面有许多小方框标记并带橙色光环` +【统一风格】  建议后期加标注（MNIST / CIFAR-10 / ImageNet / COCO）

| 数据集 | 规模 | 任务 | 在本教程中的戏份 |
|--------|------|------|-----------------|
| **MNIST** | 7 万张 28×28 手写数字 | 分类（10 类） | 第 9 章：99% 达成 |
| **CIFAR-10** | 6 万张 32×32 彩色图：飞机/汽车/鸟/猫/鹿/狗/蛙/马/船/卡车 | 分类（10 类） | 第 11 章：识别模块的粮仓 |
| **ImageNet** | 1400 万张，1000 类 | 分类 | 深度学习革命的引爆点；预训练模型的来源（第 19 章） |
| **COCO** | 33 万张日常场景，150 万个物体标注 | 检测 + 分割 | 第 12、13 章任务的原型 |

**为什么 ImageNet 值得单独记住？** 2012 年前，各实验室用各自的私藏数据，分数没法比、进步很慢。ImageNet 提供了统一考卷，错误率逐年公开竞技，AlexNet 就是在这张考卷上一战成名的。**统一的数据 + 公开的排名**，是深度学习十年狂飙的制度基础——这个机制就叫**基准（benchmark）**，今天大模型的"刷榜"延续的正是它。

## 10.2 Dataset 与 DataLoader：标准化的喂饭管道

> 🎨 **配图 10-2《DataLoader 流水线》** → 保存为 `figures/ch10_pipeline.png`（16:9）  建议后期加标注
>
> **画面**：一条从左到右的工厂传送带：起点是一堆散乱的图片箱（数据集），传送带上图片被装进整齐的小托盘（batch），中途经过一个旋转的搅拌装置打乱顺序（shuffle），末端一个小机器人在流水线尽头接过托盘，身后连着齿轮网络面板。
> **Prompt**：`一条从左到右的工厂传送带，起点堆着几箱散乱图片，传送带中段图片被装进整齐的小托盘并经过一个旋转搅拌装置，末端一只小机器人接过托盘，身后连接一个齿轮面板` +【统一风格】+【小视】  建议后期加标注（Dataset / shuffle / batch / 模型）

PyTorch 把喂数据拆成两个角色，各司其职：

- **`Dataset`**：回答"一共有多少条？第 i 条长什么样？"——你负责定义这两个方法。
- **`DataLoader`**：负责脏活——打乱、分批、多进程预取、自动上 GPU。

**好处**：不管你的数据是 6 万张 CIFAR 图片、自己合成的形状、还是未来医院的 CT 影像——下游训练循环**一行都不用改**。写一次，处处复用。

### Step 1：把第 6 章的合成数据包装成标准 Dataset

```python
"""ch10_datasets.py —— 数据管道工程"""
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import datasets, transforms
import matplotlib.pyplot as plt

# ---- 自定义 Dataset：任何数据都套这个模板 ----
class ShapeDataset(Dataset):
    def __init__(self, n=1000, seed=0):
        rng = np.random.default_rng(seed)
        self.samples, self.labels = [], []
        for i in range(n):
            kind = i % 2
            img = rng.random((8, 8)) * 0.25
            if kind == 0:
                img[4, :] = 1; img[:, 4] = 1            # 十字
            else:
                img[2:6, 2:6] = 1                        # 方块
            self.samples.append(img)
            self.labels.append(kind)

    def __len__(self):
        return len(self.samples)                         # 有多少条？

    def __getitem__(self, i):                            # 第 i 条长什么样？
        x = torch.tensor(self.samples[i], dtype=torch.float32).unsqueeze(0)
        return x, self.labels[i]

loader = DataLoader(ShapeDataset(200), batch_size=32, shuffle=True)
x, y = next(iter(loader))
print(x.shape, y)     # torch.Size([32, 1, 8, 8])  —— 一个整装待发的 batch
```

**运行一下**：

```
torch.Size([32, 1, 8, 8]) tensor([0, 1, 0, 1, ...])
```

逐行看一遍：`__len__` 和 `__getitem__` 是 Dataset 的两个"法定问题"——DataLoader 全靠它们的答案干活；`unsqueeze(0)` 给灰度图补出通道维，凑成 (1, 8, 8)；`shuffle=True` 让每个 epoch 的分组都不同。

> **到这一步，我们知道了**：只要回答"有多少条"和"第 i 条长什么样"，你的数据就能接进 PyTorch 的一切训练循环——第 6 章的合成数据、第 11 章的 CIFAR、未来的医学影像，一律如此。
### Step 2：CIFAR-10 与数据增强

> 🎨 **配图 10-3《数据增强：一只猫的十种打开方式》** → 保存为 `figures/ch10_augment.png`（16:9）  建议后期加标注
>
> **画面**：一个 2×5 的九宫格画廊（中心格稍大），每一格都是同一只简笔猫的不同变化：原图、水平翻转、裁掉边角、轻微旋转、变亮、变暗、加点噪点、偏色、轻微放大。猫的表情保持一致，画廊边框用蓝色，其中"原图"格子用橙色角标标记。
> **Prompt**：`一个网格画廊共十格，每格都是同一只简笔小猫的不同变化：原图、左右翻转、裁掉边角、轻微旋转、变亮、变暗、带噪点、偏色、轻微放大，原图那一格有橙色角标` +【统一风格】  建议后期加标注（原图/翻转/裁剪/旋转/亮度/噪声）

数据不够怎么办？**增强（augmentation）**：每张图在喂给模型前随机翻转、裁剪、变色——模型每次看到的"同一张图"都略有不同，等效于数据翻了十倍，过拟合被狠狠压制。这一切只是改几行 `transforms`：

> 📐 **数学视角**：标准化 $x'=\frac{x-\mu}{\sigma}$ 把每个通道拉回均值 0、方差 1（第 11 章 `Normalize` 里的 $0.4914$ 等就是 CIFAR-10 全训练集的通道均值）。增强的威力可写成对扰动分布求期望的损失 $\mathbb{E}_{\tau\sim\mathcal{T}}\big[L(f(\tau(x)),y)\big]$——等价于在"扰动流形"上做正则化。


```python
# 训练集：带随机增强；测试集：绝不增强（考试不改题！）
tf_train = transforms.Compose([
    transforms.RandomCrop(32, padding=4),      # 随机裁剪
    transforms.RandomHorizontalFlip(),         # 随机水平翻转
    transforms.ToTensor(),
])
tf_test = transforms.ToTensor()

train_ds = datasets.CIFAR10("data", train=True,  download=True, transform=tf_train)
train_loader = DataLoader(train_ds, batch_size=64, shuffle=True, num_workers=2)

# 亲眼看看增强效果：同一个 batch 里的猫各不相同
imgs, labels = next(iter(train_loader))
grid = imgs[:8]                                 # 取 8 张
fig, axes = plt.subplots(1, 8, figsize=(12, 2))
for ax, im, lb in zip(axes, grid, labels):
    ax.imshow(im.permute(1, 2, 0)); ax.set_title(train_ds.classes[lb], fontsize=8)
    ax.axis("off")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch10_cifar_batch.png", dpi=120)
plt.show()
```

:::warning 增强的红线
只能做"不改变语义"的增强。识别数字 6 时垂直翻转会变成 9；判断"车头朝向"时水平翻转就是错误标签。增强是免费的午餐，但菜单要看清楚。
:::

> **到这一步，我们知道了**：数据管道、数据增强、基准意识——三件套集齐。下一章把它们全部投入一场真实战役。

## 10.3 基准思维：把自己的模型放到同一张考卷上

从本章起，你训练的每个模型都要建立"分数意识"：

1. **固定测试集**：CIFAR-10 测试集的 1 万张，谁也不许拿来训练。
2. **报告可复现的数字**："我的 CNN 在 CIFAR-10 上 3 epoch 达到 75%"——别人能验证。
3. **知道业界水平**：CIFAR-10 人类错误率约 6%，最好的模型已接近 99%。你的第一个模型 75% 完全正常——巨人是从 75% 这一步走过来。

:::tip 迁移学习预告
从零在 CIFAR-10 上训到 95%+ 需要好一阵子。第 19 章你会用"站在 ImageNet 巨人肩膀上"的方式，几十张图就能微调出高精度模型。
:::

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 数据工程与评测体系（一切任务的地基） |
| 经典数据集 | MNIST、CIFAR-10、ImageNet、COCO |
| 关键技术 | Dataset / DataLoader、数据增强、基准（benchmark）思维 |

## Roadmap 打卡

- [ ] 10.1 巡礼著名数据集（MNIST/CIFAR/ImageNet/COCO）
- [ ] 10.2 掌握 Dataset 与 DataLoader
- [ ] 10.3 用数据增强"免费"扩充数据
- [ ] 10.4 理解基准（benchmark）与排行榜

## 练习

1. 给 CIFAR-10 的训练变换再加 `transforms.ColorJitter(brightness=0.3)`，观察 batch 图的变化。
2. 把 `num_workers=2` 改成 0，对比每个 epoch 的耗时（数据搬运也是成本）。
3. （思考）为什么"测试集绝不增强"？如果增强测试集，99% 的分数还可信吗？

## 下章预告

粮草齐备，是时候打一场完整战役了。下一章：图像识别实战——把训练、评估、推理组织成正式工程，跑通分类任务的完整闭环。
