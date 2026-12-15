# 第 9 章 经典卷积神经网络实现：从 LeNet 到 ResNet

> **第三阶段 · 项目实战** ｜ 对应路线图：7. 经典卷积神经网络 PyTorch 实现 ｜ 预计 4 小时 ｜ 本章代码：`code/ch09_lenet.py` ｜ 依赖：`torch`、`torchvision`、`matplotlib`

## 本章目标

- 掌握 `nn.Module`：PyTorch 世界的"模块积木"。
- 搭出 1998 年的经典网络 **LeNet**，把你第 3 章手写的卷积全部交给框架。
- 写出你人生第一个**万能训练循环**——它将被后续每一章复用。
- 把手写数字识别做到 **99%**，并认识 AlexNet→VGG→ResNet 的进化史。

本章四个台阶：先认识 PyTorch 的两条腿——**张量**与**自动求导**（9.1）→ 用积木搭出 LeNet（9.2）→ 掌握万能训练循环、把 MNIST 打到 99%（9.3）→ 顺着家族谱系认识残差连接（9.4–9.5）。

---

## 9.1 张量与 autograd：PyTorch 的两条腿

写网络之前，先认识 PyTorch 的两个基本概念。

**第一条腿：张量（Tensor）。** 它就是"会算术、会上设备的多维数组"——第 1 章的图像矩阵、第 2 章的权重向量，在 PyTorch 里统统是张量：

```python
import torch

x = torch.zeros((12, 12))            # 第 1 章的"黑纸"，现在是张量
x[3:9, 3:9] = 255
print(x.shape, x.dtype)              # torch.Size([12, 12]) torch.float32
print((x / 255).mean())              # 第 1 章的"变暗"，一行搞定
```

**第二条腿：自动求导（autograd）。** 第 7 章我们手推了每个模型的梯度公式，PyTorch 说：**把推导交给我，你只管搭计算**：

```python
w = torch.tensor(2.0, requires_grad=True)   # 声明：w 需要记账
loss = w ** 3                               # 任何由 w 算出的数都被记账
loss.backward()                             # 一键反向传播
print(w.grad)                    # tensor(12.)—— d(w³)/dw = 3w²，在 w=2 处 = 12
```

> 注意：$\frac{d}{dw}w^3=3w^2$，在 $w=2$ 处等于 12。`backward()` 做的事，就是把第 7 章 `loss.backward()` 里框架替你算的梯度，从"一个变量"扩展到"百万个参数"。

有了这两条腿，网络和训练都好写了。

## 9.2 nn.Module：积木化的神经网络

第 3 章里，一层卷积是你手写的双层 for 循环。在 PyTorch 里，它是一块积木：`nn.Conv2d`。所有积木都继承自 `nn.Module`——搭积木只要三步：**继承它 → 在 `__init__` 里声明积木 → 在 `forward` 里规定数据怎么流**。

> 🎨 **配图 9-1《LeNet：小视眼睛的第一版图纸》** → 保存为 `figures/ch09_lenet.png`（16:9）  建议后期加标注
>
> **画面**：一张从左到右的网络结构图：最左一个手写数字"3"的图片，依次经过——一层 3×3 小窗格阵列（卷积）、一张缩小的图（池化）、又一层更小的窗格阵列、再一张更小的图，然后散开成一列竖排的小圆点（全连接层），最后汇成 10 个输出格子（其中标着"3"的格子用橙色高亮）。数据流上方一条淡蓝色箭头贯穿始终。
> **Prompt**：`从左到右的网络结构图：最左一张手写数字图片，依次经过一层小窗格阵列、一张缩小一半的图、再一层小窗格阵列、再一张更小的图，然后散开成一列竖排小圆点，最后汇成十个并排小方格，其中一个方格用橙色高亮发光，一条淡蓝色箭头贯穿整个数据流` +【统一风格】  建议后期加标注（输入 28×28 / 卷积 / 池化 / 全连接 / 10 类输出）

```python
"""ch09_lenet.py —— LeNet 重装小视的眼睛"""
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")

# ---------- 数据：MNIST 手写数字，6 万张 28x28 灰度图 ----------
transform = transforms.ToTensor()
train_ds = datasets.MNIST("data", train=True,  download=True, transform=transform)
test_ds  = datasets.MNIST("data", train=False, download=True, transform=transform)
train_loader = DataLoader(train_ds, batch_size=128, shuffle=True)
test_loader  = DataLoader(test_ds,  batch_size=256)

# ---------- 模型：LeNet-5 风格 ----------
class LeNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(1, 6, kernel_size=5, padding=2), nn.ReLU(),  # 28x28 -> 28x28
            nn.MaxPool2d(2),                                       # -> 14x14
            nn.Conv2d(6, 16, kernel_size=5),           nn.ReLU(),  # -> 10x10
            nn.MaxPool2d(2),                                       # -> 5x5
            nn.Flatten(),
            nn.Linear(16 * 5 * 5, 120), nn.ReLU(),
            nn.Linear(120, 84),         nn.ReLU(),
            nn.Linear(84, 10))                                     # 10 个数字类别

    def forward(self, x):
        return self.net(x)

model = LeNet().to(device)
print(model)
```

逐行看一遍 LeNet：

- `nn.Conv2d(1, 6, kernel_size=5, padding=2)`：1 张输入图 → 6 张特征图，核 5×5、补边 2 圈（第 3 章的 `conv2d_same`）；
- `nn.MaxPool2d(2)`：四格并一格（第 3 章的 `maxpool2`）；
- `nn.Flatten()` + `nn.Linear(...)`：把 16×5×5 的特征拉平，交给全连接层做最终分类——对照第 2 章的 MLP；
- `model = LeNet().to(device)`：把全部积木搬上加速器。

对照第 3 章检查：**当时手搓的每个零件，这里都能找到对应积木**。而批处理、GPU 并行、自动求导，框架全部接管。

> 📐 **尺寸与参数手算**（LeNet 前向，公式 $\lfloor(H+2P-K)/S\rfloor+1$）：
> $$28\xrightarrow{\text{conv}5\times5,P=2}28\xrightarrow{\text{pool}\,2}14\xrightarrow{\text{conv}5\times5}10\xrightarrow{\text{pool}\,2}5$$
>
> 参数量：conv1 $=1\times6\times5\times5+6=156$；fc1 $=400\times120+120=48{,}120$——全连接层才是参数大头，这解释了现代网络为什么用全局平均池化替掉它。


## 9.3 万能训练循环：深度学习的"五步舞"

> 🎨 **配图 9-2《训练循环五步舞》** → 保存为 `figures/ch09_train_loop.png`（16:9）  建议后期加标注
>
> **画面**：一个顺时针的环形流程图，五个节点依次是：一摞卡片（取数据）→ 管道穿入齿轮（前向传播）→ 一个天平（算损失）→ 一根回旋镖反向飞回（反向传播）→ 一个扳手拧旋钮（更新参数），扳手节点再连回卡片节点形成闭环。第五个节点用橙色强调。
> **Prompt**：`一个顺时针环形流程图有五个节点，依次是一摞卡片、一个穿入管道的齿轮、一个小天平、一支反向飞回的回旋镖、一把拧旋钮的扳手，扳手节点用橙色强调并用箭头连回卡片节点形成闭环` +【统一风格】  建议后期加标注（取数据/前向/算损失/反向传播/更新参数）

从本章起，下面这段循环会出现在**每一章**。请把它刻进肌肉记忆（两个术语先解释：**epoch** = 全部训练数据完整过一遍；**batch** = 每次参数更新所用的一小撮样本）：

```python
loss_fn = nn.CrossEntropyLoss()
opt = torch.optim.Adam(model.parameters(), lr=1e-3)

def train_one_epoch(model, loader):
    model.train()                          # 训练模式
    for step, (x, y) in enumerate(loader):
        x, y = x.to(device), y.to(device)
        # ── 五步舞 ─────────────────────────
        opt.zero_grad()                    # 0. 清掉上一轮的梯度
        pred = model(x)                    # 1. 前向：猜
        loss = loss_fn(pred, y)            # 2. 算损失：错多少
        loss.backward()                    # 3. 反向传播：每个旋钮该往哪拧
        opt.step()                         # 4. 更新：拧！
        # ─────────────────────────────────
        if step % 100 == 0:
            print(f"loss={loss.item():.4f}")

@torch.no_grad()
def evaluate(model, loader):
    model.eval()                           # 评估模式
    correct = total = 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        correct += (model(x).argmax(1) == y).sum().item()
        total += len(y)
    return correct / total

for epoch in range(3):
    train_one_epoch(model, train_loader)
    acc = evaluate(model, test_loader)
    print(f"epoch {epoch}: 测试准确率 = {acc:.2%}")

from pathlib import Path
Path("checkpoints").mkdir(exist_ok=True)          # 存档柜没建就先建好
torch.save(model.state_dict(), "checkpoints/lenet.pt")   # 把学好的旋钮存档
```

:::tip model.train() 与 model.eval()
两层网络的行为在训练和考试时略有不同（第 10、11 章会遇到 Dropout、BatchNorm 这类"双面积木"）。养成习惯：训练前 `model.train()`，评估前 `model.eval()`。
:::

**运行后你会看到**（数值因机器/随机性略有出入）：

```
loss=2.3106
loss=0.3864
loss=0.2032
epoch 0: 测试准确率 = 96.83%
epoch 1: 测试准确率 = 97.85%
epoch 2: 测试准确率 = 98.16%
```

第 1 个 epoch 结束就有约 97%，3 个 epoch 后逼近 **99%**——1998 年让银行用上的技术，今天你在笔记本电脑上几分钟复现。顺手把每个 epoch 的 `acc` 存进列表再 `plt.plot`，会是一条漂亮的爬坡线。
> 📐 **推导：`CrossEntropyLoss` 里面是什么？** PyTorch 的它 = `log_softmax` + `NLLLoss` 两步：
> $$z\xrightarrow{\ \log\_softmax\ }\log p_i=z_i-\log\sum_j e^{z_j}\xrightarrow{\ \text{NLL}\ }L=-\log p_y$$
> 所以训练代码里**不需要**再加 sigmoid/softmax——损失内部已做了稳定化的归一化，且第 6 章推的合体梯度 $p-y$ 也一并打包。这就是为什么 LeNet 的输出层是一个**裸的** `nn.Linear(84, 10)`。

> **到这一步，我们知道了**：万能训练循环五步舞 + LeNet = 手写数字 99%。这套循环从本章起会出现在每一章——第 11 章换数据集、第 14 章换序列、第 25 章换游戏画面，舞步不变。

## 9.4 经典网络进化史：越深越强，直到深不动

> 🎨 **配图 9-3《经典网络进化家族》** → 保存为 `figures/ch09_family.png`（16:9）  建议后期加标注
>
> **画面**：从左到右四个逐级升高、逐级变宽的塔状网络示意图：最矮的小塔（LeNet，2 层），稍高的塔（AlexNet，8 层），更高的双子塔（VGG，19 层），最高的塔且塔身上有多个橙色环形加固圈（ResNet，152 层），每座塔底部标着一个年份感的小基座，最右塔顶有一面小旗。
> **Prompt**：`从左到右四座逐级升高变宽的塔状网络示意图，最左最矮，第二座稍高，第三座更高，最右最高且塔身上有多个橙色环形加固圈且塔顶有一面小旗` +【统一风格】  建议后期加标注（LeNet-5 / AlexNet / VGG / ResNet）

| 网络 | 年份 | 关键贡献 | 一句话理解 |
|------|------|---------|-----------|
| LeNet | 1998 | 卷积+池化+全连接的范式 | 你刚搭的这个 |
| AlexNet | 2012 | GPU 训练 + ReLU + Dropout | 深度学习时代开幕 |
| VGG | 2014 | 全部用 3×3 小核叠深度 | 简单粗暴，深就是正义 |
| ResNet | 2015 | **残差连接**，突破百层 | 给深网络装"电梯" |

网络一深，新问题来了：梯度反向传播到前几层时已经衰减到几乎为零（第 5 章的"梯度消失"换了个场景复发），**加层反而更差**。ResNet 的解法优雅至极：给每两层加一条"直通车道"，让这一小块只需学习"在原基础上修正多少"：

> 🎨 **配图 9-4《残差连接：给深网络装电梯》** → 保存为 `figures/ch09_residual.png`（16:9）  建议后期加标注
>
> **画面**：一个方块流程从左侧进入，分岔成两条路：上路经过两个前后相连的处理方块（卷积层），下路是一条笔直的蓝色高速坡道绕过两个方块，两条路在右侧汇合（汇合点标着加号圆圈），再经过一个激活小方块输出。直通坡道用橙色强调。
> **Prompt**：`一个流程图：左侧一个输入方块分岔成两条路，上路经过两个前后相连的处理方块，下路一条笔直的橙色高速坡道从上方绕过两个方块，两条路在右侧一个加号圆圈处汇合，再经过一个小方块输出` +【统一风格】  建议后期加标注（输入/权重层/恒等捷径/相加/输出）

```python
class ResidualBlock(nn.Module):
    """残差块：F(x) + x，深网络的电梯"""
    def __init__(self, ch):
        super().__init__()
        self.f = nn.Sequential(
            nn.Conv2d(ch, ch, 3, padding=1), nn.BatchNorm2d(ch), nn.ReLU(),
            nn.Conv2d(ch, ch, 3, padding=1), nn.BatchNorm2d(ch))
    def forward(self, x):
        return torch.relu(x + self.f(x))       # 电梯直达 + 修正量
```

在 LeNet 中塞几个残差块、加宽通道，就是一个小号 ResNet——第 19 章我们会直接使用 ImageNet 上的预训练 ResNet-18。

> 📐 **数学视角**：残差学习 $\mathbf{y}=\mathcal{F}(\mathbf{x})+\mathbf{x}$——若最优映射接近恒等，网络只需把 $\mathcal{F}$ 推向 $0$；且梯度 $\partial\mathbf{y}/\partial\mathbf{x}=1+\partial\mathcal{F}/\partial\mathbf{x}$ 里的"1"让信息无损直达浅层，这就是百层网络可训的数学保证。BatchNorm 则把每层输入拉回标准分布：$\hat x=\frac{x-\mu_B}{\sqrt{\sigma_B^2+\epsilon}}$，再学缩放平移 $\gamma\hat x+\beta$。

> **到这一步，我们知道了**：从 LeNet 到 ResNet，"卷积-池化-全连接"的骨架没变，变的是"怎么让它更深还能训得动"——残差连接就是那道关键的保险。


> 🎨 **配图 9-5《小视的眼睛点亮了》** → 保存为 `figures/ch09_xiaoshi_eyes_v1.png`（1:1）
>
> **画面**：小视双眼位置的圆形镜头完全点亮，正在看一张大大的手写数字"7"卡片，卡片上方漂浮着 0~9 十个小数字图标，其中"7"图标被橙色圆圈套住，小视胸前的层状视觉模块发出稳定的蓝光。
> **Prompt**：`小机器人双眼位置的圆形镜头完全点亮，看着一张大大的手写数字七卡片，卡片上方漂浮着从零到九的十个小数字图标，其中七的图标被橙色圆圈套住，胸前层状模块发出稳定蓝光` +【统一风格】+【小视】

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 图像分类（手写数字识别） |
| 经典模型 | LeNet（1998）；谱系：AlexNet → VGG → ResNet |
| 关键技术 | nn.Module、CrossEntropyLoss、万能训练循环、残差连接 |

## Roadmap 打卡

- [ ] 9.1 掌握张量与 autograd
- [ ] 9.2 用 nn.Module 搭出 LeNet
- [ ] 9.3 写出你的第一个"万能训练循环"
- [ ] 9.4 把手写数字识别做到 99%
- [ ] 9.5 认识经典网络与残差连接（ResNet）

## 练习

1. 把 `batch_size` 改成 8 和 1024，训练速度和最终精度分别怎么变？
2. 只训练 1 个 epoch，准确率多少？把 epoch 加到 10 呢？（观察收益递减）
3. （挑战）在 LeNet 的全连接部分加入 `nn.Dropout(0.5)`（放在 ReLU 后），重训后训练集/测试集表现差距变小了吗？

## 下章预告

LeNet 吃的是 MNIST。真实世界的"教材"长什么样？CIFAR-10、ImageNet、COCO……下一章巡礼著名数据集，并把标准化的数据管道（Dataset / DataLoader）一次性修好。
