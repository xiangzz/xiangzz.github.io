# 第 19 章 迁移学习：站在巨人的肩膀上

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：15. 迁移学习 ｜ 预计 3 小时 ｜ 本章代码：`code/ch19_transfer.py` ｜ 依赖：`torch`、`torchvision`

## 本章目标

- 理解迁移学习：**预训练 + 微调**为什么是深度学习的"默认姿势"。
- 掌握两种姿势：**冻结特征提取器**（只换头）与**全网络微调**。
- 理解**自监督学习**：不用人工标签也能大规模预训练。
- 完成一次"小数据大能力"实验：用 10% 的数据达到接近全量的精度。
-  眼睛升级 v2。

人类从不从零学起：你认得猫，是因为你见过千万张画面，"猫"只是新标签。神经网络同理——**在 ImageNet（128 万张图、1000 类）上学到的"边缘、纹理、部件"知识，几乎对所有视觉任务都有用**。把这份见识搬过来，只训练最上层，就是迁移学习。

本章三步：理解"预训练 + 微调"思想（19.1）→ 动手冻结换头、小数据大能力（19.2）→ 认识不需要标签的自监督预训练（19.3）→ 给眼睛升级 v2（19.4）。

---

## 19.1 预训练 + 微调：深度学习的默认姿势

> 🎨 **配图 19-1《巨人的肩膀》** → 保存为 `figures/ch19_giant.png`（16:9）  建议后期加标注
>
> **画面**：左侧一座由密集层状方块堆成的巨大"知识之塔"巨人剪影，塔身分层发光；右侧小视站在一座梯子顶端、恰好扒着巨人的肩膀，正把一块写着新任务的小方块按进塔顶。梯子用橙色强调。
> **Prompt**：`左侧一座由密集层状发光方块堆成的巨大塔状巨人剪影，右侧一个小机器人站在梯子顶端扒着巨人的肩膀把一块小方块按进塔顶，梯子用橙色强调` +【统一风格】+【小视】  建议后期加标注（ImageNet 预训练权重 / 我的新任务）

两步走：

1. **预训练**（别人已完成）：在海量通用数据上训练一个大网络。它深层的特征（纹理→部件→物体轮廓）是通用知识。
2. **微调**（你来做）：把最后一层换成你的类别数，用你的小数据集训练——要么只训新头，要么解冻部分网络一起微调。

## 19.2 动手：冻结、换头、小数据大能力

> 🎨 **配图 19-2《冻结的躯干与崭新的头》** → 保存为 `figures/ch19_freeze.png`（16:9）  建议后期加标注
>
> **画面**：一个从左到右的网络长条，主体大部分方块被半透明冰霜覆盖（呈结冰的浅蓝色，标着冻结），最右端一小截方块冒着热气、用橙色描边（正在训练的新头），数据从左侧流入冰区、只在热区发生学习火花。
> **Prompt**：`一条从左到右的网络长条方块，主体大部分方块被半透明冰霜覆盖呈结冰的浅蓝色，最右端一小截方块冒着热气用橙色描边，数据从左侧流入冰区只在热区出现学习火花` +【统一风格】  建议后期加标注（冻结层 / 新分类头 / 可训练参数 10 万）

```python
"""ch19_transfer.py —— 站上巨人的肩膀"""
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import models, datasets, transforms

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")

# ImageNet 的统计量（预训练模型"习惯"的口味）
tf_train = transforms.Compose([
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
tf_test = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

full_train = datasets.CIFAR10("data", True, tf_train, download=True)
test_set   = datasets.CIFAR10("data", False, tf_test, download=True)
subset     = Subset(full_train, range(0, 50000, 10))     # 只用 10%：5000 张！
train_loader = DataLoader(subset, batch_size=128, shuffle=True, num_workers=2)
test_loader  = DataLoader(test_set, batch_size=256, num_workers=2)

# ---- 1) 请下巨人：载入 ImageNet 预训练的 ResNet-18 ----
model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)

# ---- 2) 全身冻结：知识不许动 ----
for p in model.parameters():
    p.requires_grad = False

# ---- 3) 换头：1000 类 -> 10 类 ----
model.fc = nn.Linear(model.fc.in_features, 10)
model = model.to(device)

n_frozen = sum(p.numel() for p in model.parameters() if not p.requires_grad)
n_train  = sum(p.numel() for p in model.parameters() if p.requires_grad)
print(f"冻结 {n_frozen/1e6:.1f}M 参数，只训练 {n_train/1e3:.0f}K（约 3.5%）")

# ---- 4) 只训练新头 ----
opt = torch.optim.Adam(model.fc.parameters(), lr=1e-3)
loss_fn = nn.CrossEntropyLoss()
for epoch in range(5):
    model.train()
    for x, y in train_loader:
        x, y = x.to(device), y.to(device)
        opt.zero_grad(); loss_fn(model(x), y).backward(); opt.step()
    model.eval(); correct = total = 0
    with torch.no_grad():
        for x, y in test_loader:
            x, y = x.to(device), y.to(device)
            correct += (model(x).argmax(1) == y).sum().item(); total += len(y)
    print(f"epoch {epoch}: 全测试集 {correct/total:.2%}")
```

逐行看一遍：冻结/换头逐行：`p.requires_grad = False` 关掉旧参数的梯度；`model.fc = nn.Linear(512, 10)` 换上你的新头；`optimizer` 只收新头的参数——**98 个旋钮里只有 3 个在转**。 {correct/total:.2%}")

**运行后你会看到**：只用 5000 张图（全量的 10%）

**LoRA（Low-Rank Adaptation, 2021）** 是参数高效微调的代表作：冻结原权重 $W$，只训练一个低秩增量 $\Delta W = BA$（$B\in\mathbb{R}^{d\times r}, A\in\mathbb{R}^{r\times k}$，$r\ll d$）。可训练参数从 $d\times k$ 降到 $r(d+k)$——**不到原模型的 1%**，但效果接近全量微调。2025 年微调 SD/LLM 的标准做法就是 LoRA 或其变体（QLoRA = LoRA + 4-bit 量化）。

**LoRA（Low-Rank Adaptation, 2021）** 是参数高效微调的代表作：冻结原权重 $W$，只训练一个低秩增量 $\Delta W = BA$（$B\in\mathbb{R}^{d\times r}, A\in\mathbb{R}^{r\times k}$，$r\ll d$）。可训练参数从 $d\times k$ 降到 $r(d+k)$——**不到原模型的 1%**，但效果接近全量微调。2025 年微调 SD/LLM 的标准做法就是 LoRA 或其变体（QLoRA = LoRA + 4-bit 量化）。、只训练 3.5% 的参数，几个 epoch 后全测试集就能到 70% 上下——**对照第 11 章：全量 5 万张从零训练 15 个 epoch 才到 80% 出头**。这就是"见识"的杠杆。

想再进一步？**解冻深层继续微调**（学习率要小，别把旧知识冲掉）：

```python
# 解冻最后一个卷积层组 layer4，用小学习率一起微调
for p in model.layer4.parameters():
    p.requires_grad = True
opt = torch.optim.Adam([
    {"params": model.layer4.parameters(), "lr": 1e-5},   # 老知识小步微调
    {"params": model.fc.parameters(),     "lr": 1e-3},   # 新头大步学
])
# ……用同款训练循环再跑几个 epoch，精度通常再涨一截
```

> **何时冻、何时调**：数据很少且与 ImageNet 相似 → 只训头；数据稍多或领域特殊（医学影像、工业缺陷）→ 解冻深层微调；数据海量的极端情况 → 从零训练也可能更好。第 12 章的"表面缺陷检测"正是"领域特殊"的典型——迁移学习是工业界的救命稻草。

## 19.3 眼睛升级 v2

> 🎨 **配图 19-3《小视的眼睛 v2》** → 保存为 `figures/ch19_xiaoshi_eyes_v2.png`（1:1）
>
> **画面**：小视的新眼睛换成了一只更精致的镜头模组，镜头上叠加了一圈由小图标组成的金环（猫、车、船、飞机等 1000 类物体的微缩图标循环排列），一只发光的手正把一枚"10 类"的新徽章扣进镜头上的空槽，其他区域被淡淡冰霜纹路覆盖表示"冻结的知识"。
> **Prompt**：`小机器人的一只精致镜头眼睛，镜头外圈由许多微缩小图标组成金环，一只发光的手把一枚新徽章扣进镜头上的空槽，镜头边缘有淡淡冰霜纹路` +【统一风格】+【小视】

把本章微调好的 ResNet 换进 `VisionKit` 的 `look()`（替换 `self.model` 即可，CIFAR 10 类标签不变）——推理接口就地升级：更准、更稳、更抗过拟合。**巨人已经上车，后面章节的模型都会默认先问一句：有预训练版本吗？**

## 19.3 自监督学习：不靠人工标签的预训练

> 🎨 **配图 19-4《自己出题自己学》** → 保存为 `figures/ch19_ssl.png`（16:9）  建议后期加标注
>
> **画面**：一个小机器人独自坐在书桌前，面前摊着四张同一图案不同旋转角度的小卡片（0°/90°/180°/270°，每张角上标着旋转符号），它手举铅笔在答题；旁边一小摞"无标签图片"堆成山，山脚只放着一张小小的"带标签图片"作对比。
> **Prompt**：`小机器人独自坐在书桌前，面前四张同一图案不同旋转角度的小卡片每张角上有旋转符号标记，它手举铅笔作答题状，身旁一小山无标签图片与一张孤零零的带标签图片形成对比` +【统一风格】+【小视】  建议后期加标注（旋转预测式预训练 / 无标签数据 / 极少标签）

ImageNet 预训练有个隐藏前提：需要 128 万张**人工标签**。但互联网上最不缺的是图片、最缺的是标签——**自监督学习（Self-Supervised Learning）**就是"不用人工标签的预训练"：给数据自动造"题目"，模型做题的过程就在学习通用特征。两大流派：

- **代理任务（pretext task）**：把旋转 90° 的图当新样本让模型猜旋转角、拼图还原、上色……为了解题，模型不得不学会边缘、纹理、物体部件。
- **对比学习（SimCLR/MoCo）**：同一张图的两种增强（裁剪+变色）互为"正样本"，不同图片互为"负样本"，训练网络拉近正样本、推远负样本。
- **掩码重建（MAE）**：遮住图像的一大块让模型补全——思想与 BERT 完形填空同源，是 ViT 时代的主流预训练。

> 📐 **数学视角**：对比学习（SimCLR）的 NT-Xent 损失——同一图的两个增强 $i,j$ 互为正样本：
> $$\ell_{i,j}=-\log\frac{\exp\big(\cos(z_i,z_j)/\tau\big)}{\sum_{k\neq i}\exp\big(\cos(z_i,z_k)/\tau\big)}$$
> 分母把其余 $2N-1$ 个全当负样本：拉近正对、推远负对。旋转预测则是"标签出自数据自身"：$L=\mathrm{CE}\big(f(\mathrm{rot}_k(x)),\,k\big)$——下面代码做的事。


用最小代理任务体验一次"自己出题自己学"：

```python
"""ch19_ssl.py —— 旋转预测预训练 + 少样本线性探针"""
import numpy as np
import torch
import torch.nn as nn

rng = np.random.default_rng(0)
def make_shape(kind):                  # 十字/方块原图（无任何人工标签参与预训练）
    img = rng.random((8, 8)) * 0.3
    if kind == 0:
        img[4, :] = 1; img[:, 4] = 1
    else:
        img[2:6, 2:6] = 1
    return img

def rotate(img, k):                    # 旋转 0/90/180/270 度
    return np.rot90(img, k).copy()

# ---- 预训练：猜旋转角（标签来自数据增强本身，零人工成本） ----
Xr = torch.tensor(np.array([[rotate(make_shape(rng.integers(2)), k)
                             for k in range(4)] for _ in range(300)]),
                  dtype=torch.float32).reshape(-1, 1, 8, 8)
yr = torch.tensor([k % 4 for _ in range(300) for k in range(4)])

net = nn.Sequential(nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.Flatten(),
                    nn.Linear(8 * 64, 32), nn.ReLU())
head = nn.Linear(32, 4)
opt = torch.optim.Adam(list(net.parameters()) + list(head.parameters()), lr=1e-3)
for step in range(800):
    idx = torch.randint(0, len(Xr), (64,))
    loss = nn.functional.cross_entropy(head(net(Xr[idx])), yr[idx])
    opt.zero_grad(); loss.backward(); opt.step()

# ---- 下游：只标 20 张，判断十字/方块（线性探针） ----
def feats(Xs):
    with torch.no_grad():
        return net(Xs)

Xt = torch.tensor(np.array([make_shape(k) for _ in range(80) for k in (0, 1)]),
                  dtype=torch.float32).unsqueeze(1)
yt = torch.tensor([k for _ in range(80) for k in (0, 1)])
probe = nn.Linear(32, 2)
opt2 = torch.optim.Adam(probe.parameters(), lr=1e-2)
for step in range(200):
    idx = torch.randint(0, 20, (16,))          # 只用前 20 个带标签样本！
    loss = nn.functional.cross_entropy(probe(feats(Xt[idx])), yt[idx])
    opt2.zero_grad(); loss.backward(); opt2.step()

with torch.no_grad():
    acc = (probe(feats(Xt)).argmax(1) == yt).float().mean()
print(f"仅用 20 个标签的下游准确率: {acc:.0%}")   # 明显高于瞎猜的 50%
```

**运行后你会看到**：预训练全程没碰"十字/方块"标签，下游只用 20 个标签做线性探针就能远超随机——预训练任务"逼"出来的特征（边缘、拐角、纹理）对新任务是可复用的。这正是 DINO、MAE 这类基础模型（foundation model）的开发范式，也是第 21 章 CLIP 能"图文对齐"的原因之一。

## 19.4 眼睛升级 v2

> 🎨 **配图 19-3《小视的眼睛 v2》** → 保存为 `figures/ch19_xiaoshi_eyes_v2.png`（1:1）
>
> **画面**：小视的新眼睛换成了一只更精致的镜头模组，镜头上叠加了一圈由小图标组成的金环（猫、车、船、飞机等 1000 类物体的微缩图标循环排列），一只发光的手正把一枚"10 类"的新徽章扣进镜头上的空槽，其他区域被淡淡冰霜纹路覆盖表示"冻结的知识"。
> **Prompt**：`小机器人的一只精致镜头眼睛，镜头外圈由许多微缩小图标组成金环，一只发光的手把一枚新徽章扣进镜头上的空槽，镜头边缘有淡淡冰霜纹路` +【统一风格】+【小视】

把本章微调好的 ResNet 换进 `VisionKit` 的 `look()`（替换 `self.model` 即可，CIFAR 10 类标签不变）——推理接口就地升级：更准、更稳、更抗过拟合。**巨人已经上车，后面章节的模型都会默认先问一句：有预训练版本吗？**

> **到这一步，我们知道了**：微调是术，预训练是道——而预训练的下一个形态（自监督）已经不再需要人工标签。下一章：让模型学会"该往哪里看"。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 小数据条件下的分类/检测等一切下游任务 |
| 经典方法 | 有监督预训练+微调；自监督预训练（代理任务、对比学习 SimCLR/MoCo、掩码重建 MAE） |
| 关键技术 | 冻结与解冻、替换分类头、差异化学习率、线性探针 |

## Roadmap 打卡

- [ ] 19.1 理解预训练 + 微调思想
- [ ] 19.2 实践冻结与解冻、替换分类头
- [ ] 19.3 理解自监督预训练（旋转预测/对比学习/MAE）
- [ ] 19.4 完成"小数据大能力"对比实验

## 练习

1. 把子集从 10% 改成 1%（500 张），只训头还能到多少？（迁移学习的极限压力测试）
2. 解冻 `layer4` 微调 3 个 epoch，与只训头对比测试精度。
3. （思考）为什么微调时深层的学习率要设得比新头小？（提示：旧知识是给新任务用的底座，推倒重来就前功尽弃）

## 下章预告

巨人固然强壮，但"平均用力"地看图是低效的。下一章：**Attention**——像侦探一样一眼锁定关键线索的机制，也是现代架构的心脏。
