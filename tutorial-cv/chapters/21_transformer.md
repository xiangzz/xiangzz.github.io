# 第 21 章 Transformer 与 ViT

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：17. Transformer ｜ 预计 5 小时 ｜ 本章代码：`code/ch21_transformer.py` ｜ 依赖：`torch`、`matplotlib`

## 本章目标

- 看懂 Transformer Block 的完整解剖：注意力 + 前馈 + 残差 + 层归一化。
- **从零手写多头注意力与 Block**（不用 `nn.MultiheadAttention`）。
- 理解 **ViT**：图像切块变 token，视觉与语言在架构上正式统一。
- 认识 GPT/BERT 谱系与 CLIP：图与文在同一个空间里相遇。

2017 年一篇《Attention Is All You Need》只用注意力就搭出了史上最成功的网络架构。今天的大模型、现代视觉系统的骨干网络、乃至第 19 章预训练权重的同族模型，都是 Transformer。

本章四步：解剖 Transformer Block 并从零手写（21.1–21.2）→ 理解 ViT 如何把图像变成 token（21.3）→ 认识 GPT/BERT 谱系与 CLIP 多模态（21.4）。**它没有秘密——每个零件你在前 19 章都见过。**

---

## 21.1 解剖 Transformer Block

> 🎨 **配图 21-1《Transformer Block 解剖图》** → 保存为 `figures/ch21_block.png`（16:9）  建议后期加标注
>
> **画面**：一个纵向剖开的多层机械舱剖面图，从下到上四个舱室：底部一个多聚光灯阵列舱（自注意力），其上一个消化反应釜舱（前馈网络），两个舱室侧面各有一条橙色旁通滑轨从入口直通出口（残差连接），每层舱室门口有一个圆形调节阀（层归一化），数据流从底部入口升到顶部出口。
> **Prompt**：`一个纵向剖开的多层机械舱剖面图，从下到上两个主要舱室：一个多聚光灯阵列舱和一个反应釜舱，每个舱室侧面有一条橙色旁通滑轨从入口直通出口，每层门口有一个圆形调节阀，数据流从底部升到顶部` +【统一风格】  建议后期加标注（LayerNorm / 多头自注意力 / 残差 / FFN）

Block 的配方（现代实现习惯**先归一化再计算**）：

```
x = x + Attention(LN(x))    ← "交流"：token 之间互换信息（第 20 章）
x = x + FFN(LN(x))          ← "消化"：每个 token 独立深加工
```

两个 `+` 就是第 9 章的**残差连接**（电梯），`LN` 是**层归一化**（稳定每层数值）。一共就这两种子结构，堆 N 层就是 Transformer。

> 📐 **数学视角**：把伪代码写成公式：
> $$\begin{aligned} x&=x+\mathrm{MHA}\big(\mathrm{LN}(x)\big),&\ \mathrm{MHA}(x)&=\mathrm{Concat}(head_1,\dots,head_h)W^O\\ x&=x+\mathrm{FFN}\big(\mathrm{LN}(x)\big),&\ \mathrm{Attention}(Q,K,V)&=\mathrm{softmax}\Big(\tfrac{QK^{\top}}{\sqrt{d_h}}\Big)V,\quad \mathrm{FFN}(x)=W_2\,\mathrm{GELU}(W_1x) \end{aligned}$$
> 位置编码的经典正弦版：$PE_{(pos,2i)}=\sin\big(pos/10000^{2i/d}\big)$，$PE_{(pos,2i+1)}=\cos\big(pos/10000^{2i/d}\big)$——ViT 里改成可学习向量，思想同源。


### 手写多头注意力与 Block

多头（multi-head）= 同时开 h 盏独立的聚光灯：有的盯语法、有的盯语义、有的盯位置——最后把 h 份观察拼接。**没有任何新数学，只是把第 20 章的 attention 并行跑 h 份**：

```python
"""ch21_transformer.py —— 从零手写 Transformer"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt

class MultiHeadAttention(nn.Module):
    def __init__(self, d, h=4):
        super().__init__()
        self.h, self.dh = h, d // h
        self.qkv = nn.Linear(d, 3 * d)          # 一次算出所有人的 Q、K、V
        self.out = nn.Linear(d, d)

    def forward(self, x):                        # x: (B, N, d) N 个 token
        B, N, _ = x.shape
        qkv = self.qkv(x).reshape(B, N, 3, self.h, self.dh).permute(2, 0, 3, 1, 4)
        q, k, v = qkv[0], qkv[1], qkv[2]         # 各 (B, h, N, dh)
        scores = q @ k.transpose(-2, -1) / self.dh ** 0.5
        self.w = scores.softmax(-1)              # 存下来，待会可视化
        o = (self.w @ v).transpose(1, 2).reshape(B, N, -1)   # 拼回多头
        return self.out(o)

class Block(nn.Module):
    def __init__(self, d=32, h=4):
        super().__init__()
        self.mha = MultiHeadAttention(d, h)
        self.ffn = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))
        self.n1, self.n2 = nn.LayerNorm(d), nn.LayerNorm(d)
    def forward(self, x):
        x = x + self.mha(self.n1(x))             # 交流（残差 1）
        return x + self.ffn(self.n2(x))          # 消化（残差 2）
```

## 21.2 ViT：把图像切块当"词"来读

> 🎨 **配图 21-2《ViT：图像变成句子》** → 保存为 `figures/ch21_vit.png`（16:9）  建议后期加标注
>
> **画面**：左侧一张猫照片被虚线切成 3×3 九个小块；中间每一块各自变成一张"词卡"（小方块带图标），每张词卡左上角被盖上一个位置编号徽章（橙色），一排词卡流入一个小型 Transformer 舱体；右侧输出一排分类格子，"猫"格子高亮。
> **Prompt**：`左侧一张猫照片被虚线切成九个小块，中间每块变成一张小词卡且左上角盖有橙色位置编号徽章，一排词卡流入一个小型舱体建筑，右侧输出一排分类小格子其中一个高亮` +【统一风格】  建议后期加标注（切块 / 线性嵌入 / 位置编码 / Transformer / 分类头）

ViT（Vision Transformer）的洞察朴素而震撼：**把图切成小块，每块当成一个"词"**，剩下的与处理句子毫无区别——

1. **切块嵌入**：每个 8×8 图块拉平后线性投影成 token；
2. **位置编码**：注意力是"无序的"，必须把"我在第几块"的信息加进 token（一串可学习的位置向量）；
3. 过若干层 Block 后，**所有 token 互相看过彼此**——第 20 章"找亮块"实验的终极形态。

> 📐 **数学视角**：token 数 $N=(H/P)\times(W/P)$（$P$ 为块大小）。本章 $16/8=2\Rightarrow N=4$；标准 ViT 把 $224\times224$ 切成 $16\times16$ 的块得 $N=196$——"图像是一句话、块就是词"的数学出处。
> 📐 **推导：Transformer 的参数量**。每层 Block：注意力有 $W^Q,W^K,W^V,W^O$ 四个 $d\times d$ 矩阵 $=4d^2$；FFN 是 $d\times4d$ 加 $4d\times d$ 共 $8d^2$——合计 **$12d^2$ 参数/层**。**手算 GPT-2 small**：$d=768$、12 层 → $12\times768^2\times12\approx85\mathrm{M}$，再加词表嵌入约 117M——与官方数字吻合

逐行看一遍：手写注意力逐行：`self.qkv = nn.Linear(d, 3 * d)` 一次投影出 Q、K、V 三份；`reshape(B, N, 3, h, dh).permute(...)` 把它们切成 h 个头——每个头独立做一次第 20 章的注意力；最后 `reshape` 拼回并过 `W^O` 融合。其余三行就是标准 Block 公式。。以后看到任何模型的尺寸，你都能自己估。


```python
class TinyViT(nn.Module):
    """4 个图块的小 ViT：前 19 章聚光灯实验的全注意力升级版"""
    def __init__(self, d=32, depth=2, n_class=4):
        super().__init__()
        self.embed = nn.Linear(64, d)                       # 图块 -> token
        self.pos = nn.Parameter(torch.randn(1, 4, d) * 0.02)  # 位置编码
        self.blocks = nn.ModuleList([Block(d) for _ in range(depth)])
        self.head = nn.Linear(d, n_class)
    def forward(self, x):                                   # x: (B, 4, 8, 8)
        t = self.embed(x.reshape(x.shape[0], 4, 64)) + self.pos
        for b in self.blocks:
            t = b(t)                                        # token 间充分交流
        return self.head(t.mean(1))                         # 汇总 -> 分类

# ---- 训练：还是"找亮块"任务（复用第 20 章的数据生成） ----
rng = np.random.default_rng(0)
def make_sample():
    img = rng.random((16, 16)) * 0.3
    pos = rng.integers(4)
    img[pos // 2 * 8:(pos // 2 * 8 + 8), pos % 2 * 8:(pos % 2 * 8 + 8)] = 1.0
    return img, pos

imgs, labels = zip(*(make_sample() for _ in range(400)))
X = torch.tensor(np.array(imgs), dtype=torch.float32)
X = X.reshape(-1, 2, 8, 2, 8).permute(0, 1, 3, 2, 4).reshape(-1, 4, 8, 8)  # 切成 4 个象限块
y = torch.tensor(labels)

model = TinyViT()
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
for step in range(1500):
    idx = torch.randint(0, 400, (64,))
    opt.zero_grad()
    loss = F.cross_entropy(model(X[idx]), y[idx])
    loss.backward(); opt.step()
print("准确率:", (model(X).argmax(1) == y).float().mean().item())   # ≈ 1.0

# 可视化第 1 层注意力：小视盯着哪一块？
w = model.blocks[0].mha.w[0].mean(0).mean(0).detach()    # 对所有 token 的平均注意力
plt.imshow(w.reshape(2, 2).numpy(), cmap="viridis")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.colorbar(); plt.title("ViT 第一层注意力"); plt.savefig("runs/ch21_vit_attn.png", dpi=120)
plt.show()
```

**运行后你会看到**：两层的迷你 ViT 在"找亮块"上近乎满分，注意力图显示 token 之间互相对齐——第 20 章的一盏灯，现在变成了每层 4 盏、层层叠加的探照灯阵。

## 21.3 谱系与多模态：图与文在同一个空间相遇

- **BERT（2018）**：只堆 Transformer 编码器，完形填空式预训练——"理解型"选手。
- **GPT 系列（2018→今）**：解码器叠加因果掩码（只准看左边），"预测下一个词"——"生成型"选手，今天的 ChatGPT 就是大号 GPT。
- **ViT（2020）**：本章所讲——视觉侧归队。从此**图像、文本、语音共享同一套架构**，多模态大模型成为可能。

> 🎨 **配图 21-3《CLIP：图与文的握手》** → 保存为 `figures/ch21_clip.png`（16:9）  建议后期加标注
>
> **画面**：左侧一个图像编码器塔（顶部输出一个发光圆点），右侧一个文本编码器塔（顶部输出一个发光圆点），两塔顶部的高维空间中四个图片圆点与四个文本圆点两两靠近配对、之间有短连线，其中"猫的照片"与文字"一只猫"的两个圆点靠得最近且用橙色高亮，背景是淡淡的点云空间。
> **Prompt**：`左右两座编码器高塔，塔顶各输出一个发光圆点汇入中间的点云空间，空间中四个图片圆点与四个文本圆点两两靠近配对并有短线相连，其中一对圆点靠得最近且用橙色高亮` +【统一风格】  建议后期加标注（图像编码器 / 文本编码器 / 对齐空间）

**CLIP（2021）** 用 4 亿对"图片+描述"训练两个编码器，把匹配的图文拉到同一空间：从此"零样本分类"成为现实——不训练，直接问"这张图更像'一张猫的照片'还是'一张狗的照片'"，比距离就行。**小视未来能听懂人话的种子，就是这一颗。**

> **到这一步，我们知道了**：从 CNN 到 ViT，视觉的"积木"已经与语言统一。

### 延伸：ViT 之后——Swin、DINOv2 与多模态大模型

**Swin Transformer**（2021）解决了 ViT 的高分辨率瓶颈：注意力只在局部 7×7 窗口内做，跨窗口用"移位窗口"交互——$O(N)$ 而非 $O(N^2)$，使 ViT 能处理密集预测（分割、检测）。

**DINOv2**（2023，Meta）用自监督（DINO 损失：师生互预测）在 1.42 亿张无标注图上训练 ViT，产出的特征**不需要微调**就能直接用于分类、分割、深度估计——**视觉基础模型**的代表。它的出现意味着"预训练一个通用视觉骨干，下游全靠线性探针或轻量头"已成为 2025 年的标准做法。

**ConvNeXt**（2022，Meta）则用现代训练技巧（大 kernel、LayerNorm、GELU）改造纯 CNN，性能追平 Swin——**卷积没有过时，只是训练方法过时了**。

**多模态大模型**（2023→2025）：LLaVA 等模型用"三段式"架构连接视觉和语言：

```
图像 → ViT 编码器 → 投影层 → LLM（统一理解和生成）
                ↑
         CLIP 对齐（第 21 章）
```

GPT-4V、Gemini、Qwen-VL 都是这个范式。**你只需要知道往哪看（CLIP 的对齐能力）和怎么问（LLM 的推理能力），两者的结合就是多模态 AI**。

> **到这一步，我们知道了**：从 CNN 到 ViT，视觉的"积木"已经与语言统一。下一章解决一个现实问题：这么大的模型，怎么塞进你的笔记本？

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 统一架构：语言、视觉、多模态 |
| 经典模型 | Transformer、ViT、BERT/GPT 谱系、CLIP |
| 关键技术 | 自注意力、多头机制、位置编码、patch embedding |

## Roadmap 打卡

- [ ] 21.1 理解自注意力、多头与位置编码
- [ ] 21.2 手写 Transformer Block
- [ ] 21.3 理解 ViT：把图像变成 token
- [ ] 21.4 了解 GPT/BERT 谱系与 CLIP 多模态思想

## 练习

1. 把 `self.pos` 删掉再训练，准确率还高吗？（没有位置编码，"亮块在哪"成了猜谜）
2. 把 `depth` 加到 4、`d` 加到 64，观察训练速度与最终精度。
3. （挑战）把 ViT 输入换成 CIFAR-10（32×32 → 16 个 8×8 块），训练若干 epoch，与第 11 章的 CNN 比一比——体会"数据不多时 CNN 依然能打，数据巨大时 ViT 后劲十足"。

## 下章预告

模型越来越强，也越来越大——笔记本上快跑不动了。下一章：模型优化、加速与压缩，让模型轻装上阵。
