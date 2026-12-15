# 第 14 章 视频理解：帧差、光流与 CNN+RNN

> **第三阶段 · 项目实战** ｜ 对应路线图：14. 视频理解 ｜ 预计 4 小时 ｜ 本章代码：`code/ch14_video.py` ｜ 依赖：`torch`、`numpy`、`matplotlib`

## 本章目标

- 理解视频的数据形态：**帧序列**，以及最朴素的运动检测——**帧差法**。
- 造一个"运动方块"合成视频数据集。
- 搭出**经典卷积递归神经网络（CNN+LSTM）**：眼睛喂记忆，记忆出判断。
- 了解光流与 3D 卷积，知道工业界怎么看视频。

视频=连续帧。一个 10 秒 30 帧 1080p 的视频是 **18.7 亿个数字**——直接把所有帧塞进网络不现实。视频理解的核心课题是：**怎么既看清单帧、又看懂"变化"**。

本章三步：先用最朴素的**帧差法**探测运动（14.1）→ 造一个合成视频数据集（14.2）→ 把第 5 章的 RNN 接上第 3 章的 CNN，让模型看懂"往哪动"（14.3），最后扫一眼光流与 3D 卷积（14.4）。

---

## 14.1 最朴素的运动检测：帧差法

> 🎨 **配图 14-1《视频是堆起来的帧》** → 保存为 `figures/ch14_frames.png`（16:9）  建议后期加标注
>
> **画面**：左到一个长方体"千层蛋糕"，由一叠薄薄的透明画面层层叠成，每层画面里同一个方块位置略有不同（表达逐帧移动）；旁边一根时间轴箭头沿着堆叠方向指出"时间维度"，画面层用橙色虚线框出其中一层表示"单帧"。
> **Prompt**：`一个由许多透明画面层叠成的长方体千层蛋糕，每层画面里同一个方块的位置略有不同，一根时间轴箭头沿堆叠方向指出时间维度，其中一层被橙色虚线框出` +【统一风格】  建议后期加标注（帧 / 时间维度）

没有标签、没有模型，也能探测运动：**相邻两帧相减**。背景静止→差值为零；物体动过→差值发亮。

> 📐 **数学视角**：帧差能量 $D_t=\sum_{x,y}\big|I_t(x,y)-I_{t-1}(x,y)\big|$——静止场景 $D_t=0$，运动越剧烈 $D_t$ 越大（代码输出"运动 16 / 静止 0"的出处）。
> 📐 **推导：光流约束方程**。光流假设"物体移动时亮度不变"：$I(x+u,\ y+v,\ t+1)=I(x,y,t)$。对左边做一阶泰勒展开 $I(x,y,t)+I_x u+I_y v+I_t\approx I(x,y,t)$，约去两端得：
> $$I_x u + I_y v + I_t = 0$$
> 一个方程、两个未知数（**孔径问题**）——所以还需要"邻域运动一致"等额外假设，这正是 Lucas-Kanade 等经典方法的出发点。


```python
"""ch14_video.py —— 小视看懂运动"""
import numpy as np
import matplotlib.pyplot as plt

def make_clip(direction, T=10, size=32):
    """生成一个 4x4 方块水平运动的视频。direction: 0=向右, 1=向左"""
    frames = np.zeros((T, size, size), dtype=np.float32)
    for t in range(T):
        x = 6 + 2 * t if direction == 0 else 26 - 2 * t
        frames[t, 14:18, x:x+4] = 1.0
    return frames

right, left = make_clip(0), make_clip(1)

# 帧差法：|第t帧 - 第t-1帧|
diff = np.abs(right[1:] - right[:-1])
print("运动视频的帧差能量:", diff.sum(axis=(1, 2)).round(1))  # 一串正数
static = np.repeat(right[:1], 10, axis=0)
print("静止视频的帧差能量:", np.abs(static[1:] - static[:-1]).sum(axis=(1,2)).round(1))  # 全 0

fig, axes = plt.subplots(1, 3, figsize=(10, 3))
axes[0].imshow(right[0], cmap="gray");  axes[0].set_title("第 1 帧")
axes[1].imshow(right[5], cmap="gray");  axes[1].set_title("第 6 帧（方块移动了）")
axes[2].imshow(np.abs(right[5] - right[0]), cmap="inferno"); axes[2].set_title("两帧之差")
for a in axes: a.axis("off")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch14_framediff.png", dpi=120)
plt.show()
```

> 🎨 **配图 14-2《帧差：让运动现形》** → 保存为 `figures/ch14_framediff_idea.png`（16:9）
>
> **画面**：三张并排的灰色画面：第一张里偏左有一个发光小方块，第二张里方块挪到偏右，第三张是前两张的叠加残影，方块的两个位置留下两个明亮的"运动轨迹"光斑，光斑之间有橙色运动箭头。
> **Prompt**：`三张并排的灰色画面，第一张偏左有一个发光小方块，第二张方块挪到偏右，第三张是两帧叠加的残影效果方块留下两个明亮轨迹光斑，光斑之间有一道橙色运动箭头` +【统一风格】

帧差法是监控安防、行车记录仪"停车监控"功能的老技术。它简单可靠，但只知"哪里变了"，不知"往哪动、是什么在动"——要理解运动，需要模型。

## 14.2 CNN + LSTM：经典卷积递归网络登场

> 🎨 **配图 14-3《眼睛喂记忆，记忆出判断》** → 保存为 `figures/ch14_cnn_rnn.png`（16:9）  建议后期加标注
>
> **画面**：一条从左到右的流水线：一排四帧小画面（方块位置逐帧右移），每帧下方各自接入一个标注"CNN"的方块压缩成一个小特征圆点，四个圆点依次流入一个标着"LSTM"的长条记忆舱（舱身上画着第 5 章的三道门小图标），记忆舱尾部伸出箭头指向两个输出格子"向左"和"向右"，其中"向右"格子橙色高亮。
> **Prompt**：`一条从左到右的流水线：一排四帧小画面里方块逐帧右移，每帧下方各接入一个压缩方块变成一个小圆点，四个圆点依次流入一个长条形记忆舱，记忆舱尾部伸出箭头指向两个输出格子其中之一用橙色高亮` +【统一风格】  建议后期加标注（帧 / CNN 特征 / LSTM 记忆 / 分类输出）

还记得第 5 章的记忆模块和第 9 章的眼睛吗？把它们**串联**起来，就是处理视频的经典结构——"经典卷积递归神经网络"：

1. **CNN** 把每一帧压缩成一个特征向量（每帧的"目击证词"）
2. 证词按时间顺序流入 **LSTM**（记忆舱整理时间线）
3. 读完最后，用**最终记忆**做判断（"方块在往右走"）

```python
import torch
import torch.nn as nn

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")

class SeeAndRemember(nn.Module):
    """CNN 逐帧观察 + LSTM 记忆 + 线性分类"""
    def __init__(self):
        super().__init__()
        self.cnn = nn.Sequential(
            nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Flatten())
        self.rnn = nn.LSTM(8 * 16 * 16, 32, batch_first=True)
        self.fc  = nn.Linear(32, 2)

    def forward(self, x):                       # x: (B, T, 1, 32, 32)
        B, T = x.shape[:2]
        feats = self.cnn(x.flatten(0, 1))       # 所有帧一起过 CNN
        feats = feats.reshape(B, T, -1)         # 恢复时间维度
        out, _ = self.rnn(feats)                # 记忆接力
        return self.fc(out[:, -1])              # 用"最后的记忆"分类

# ---- 造 400 段视频 + 标签 ----
rng = np.random.default_rng(1)
clips, labels = [], []
for i in range(400):
    d = i % 2
    clip = make_clip(d).copy()
    if rng.random() < 0.5:                      # 随机上下平移，增加变化
        clip = np.roll(clip, int(rng.integers(-6, 7)), axis=1)
    clips.append(clip); labels.append(d)

X = torch.tensor(clips).unsqueeze(2).to(device)         # (400, 10, 1, 32, 32)
y = torch.tensor(labels).to(device)
X_tr, y_tr, X_te, y_te = X[:320], y[:320], X[320:], y[320:]

model = SeeAndRemember().to(device)
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = nn.CrossEntropyLoss()

for epoch in range(10):
    model.train()
    perm = torch.randperm(320)
    for i in range(0, 320, 32):
        idx = perm[i:i+32]
        opt.zero_grad()
        loss = loss_fn(model(X_tr[idx]), y_tr[idx])
        loss.backward(); opt.step()
    model.eval()
    with torch.no_grad():
        acc = (model(X_te).argmax(1) == y_te).float().mean().item()
    print(f"epoch {epoch}: 测试准确率 {acc:.2%}")       # 很快到 100%
```

逐行看一遍：`x.flatten(0, 1)` 把 (B, T, C, H, W) 压平成 (B×T, C, H, W)——CNN 把每帧当独立图片；`reshape(B, T, -1)` 恢复时间维度交回 LSTM；`out[:, -1]` 只取**读完最后一帧**的记忆做分类——时序信息全在这个顺序里。

**运行后你会看到**：几个 epoch 内准确率冲到 100%。这个结构（CNN 提特征 → RNN 管时序）正是 2015 年前后视频理解、视频描述、唇语识别的主流方案。第 5 章埋的记忆模块，今天正式接上了眼睛。


### 延伸：从 CNN+LSTM 到视频 Transformer

CNN+LSTM 在 2016–2020 年是视频理解的主力，但它有一个结构性瓶颈：**CNN 和 LSTM 是分开的两个阶段**——CNN 逐帧提特征、LSTM 管时序，两阶段之间信息有损。2021 年后，**视频 Transformer**（TimeSformer、VideoMAE）把视频直接切成"时空 patch"，用自注意力在时空维度上**同时**建模——不需要单独的 LSTM。

**VideoMAE**（2022）更进一步：随机遮住 90% 的时空 patch，让模型重建它们——这就是第 19 章 MAE 的视频版，不需要任何标签就能预训练。

| 路线 | 代表 | 核心思想 | 局限 |
|------|------|---------|------|
| 帧差 / 光流 | 传统方法 | 手工设计运动特征 | 无法理解语义 |
| CNN+LSTM | 本章 14.3 | 逐帧 CNN + 时序 RNN | 两阶段分离，信息有损 |
| 3D 卷积 | C3D / I3D / SlowFast | 3×3×3 时空核一次提取 | 计算量大 |
| **视频 Transformer** | TimeSformer / VideoMAE | 时空 patch + 自注意力 | 数据 hungry，但效果最好 |

> **到这一步，我们知道了**：帧差能探测"动了没"，CNN+RNN 能回答"往哪动、什么动作"——视频任务的三层境界本章全部踩过。

## 14.3 更现代的两条路

> 🎨 **配图 14-4《光流：给每个像素画运动箭头》** → 保存为 `figures/ch14_optical_flow.png`（16:9）  建议后期加标注
>
> **画面**：一张简单的场景（下落的方块和地面），整个画面布满短小的蓝色箭头网格，箭头方向统一指向左下方（模拟运动场），方块所在区域的箭头格外粗且用橙色强调，表达"每个像素都有自己的运动方向"。
> **Prompt**：`一张简单场景画上布满短小的蓝色箭头网格，所有箭头方向一致指向左下方，场景中一个下落方块所在区域的箭头格外粗且用橙色强调` +【统一风格】  建议后期加标注（光流场）

- **光流（optical flow）**：给画面中**每个像素**算出运动向量（往哪走、走多快）。像给整幅图盖了一层"运动箭头场"，常用于视频稳像、目标跟踪、动作识别的前置特征。
- **3D 卷积 / 视频Transformer**：卷积核从 3×3 升级为 3×3×3——连"时间"一起卷，网络自己学会运动；近年来视频大模型（如视频版 ViT）则把每帧切块、跨帧做注意力，统一了图像与视频的理解方式。

## 本章知识卡：任务与经典方案

### 延伸：从 CNN+LSTM 到视频 Transformer

CNN+LSTM 在 2016–2020 年是视频理解的主力，但它有一个结构性瓶颈：**CNN 和 LSTM 是分开的两个阶段**——CNN 逐帧提特征、LSTM 管时序，两阶段之间信息有损。2021 年后，**视频 Transformer**（TimeSformer、VideoMAE、InternVideo）把视频直接切成"时空 patch"，用自注意力在时空维度上**同时**建模——不需要单独的 LSTM。

**VideoMAE**（2022）更进一步：随机遮住 90% 的时空 patch，让模型重建它们——这就是第 19 章 MAE 的视频版，不需要任何标签就能预训练。

| 路线 | 代表 | 核心思想 | 局限 |
|------|------|---------|------|
| 帧差 / 光流 | 传统方法 | 手工设计运动特征 | 无法理解语义 |
| CNN+LSTM | 本章 14.3 | 逐帧 CNN + 时序 RNN | 两阶段分离，信息有损 |
| 3D 卷积 | C3D / I3D / SlowFast | 3×3×3 时空核一次提取 | 计算量大 |
| **视频 Transformer** | TimeSformer / VideoMAE | 时空 patch + 自注意力 | 数据 hungry，但效果最好 |

| 项目 | 内容 |
|------|------|
| 任务 | 视频理解（运动检测、时序动作识别） |
| 经典方案 | 帧差法、光流、CNN+LSTM（经典卷积递归网络）、3D 卷积 |
| 关键技术 | 帧堆叠、逐帧特征 + 时序建模 |

## Roadmap 打卡

- [ ] 14.1 理解视频=帧序列，实现帧差法运动检测
- [ ] 14.2 造一个"运动方块"合成视频数据集
- [ ] 14.3 训练 CNN+RNN 模型识别运动方向（经典卷积递归网络）
- [ ] 14.4 了解光流与 3D 卷积

## 练习

1. 给 `make_clip` 加第三个动作"保持不动"，模型改成输出 3 类，还能到 100% 吗？
2. 把 LSTM 换成"取所有帧 CNN 特征的平均 + 分类"，准确率如何？（体会时序建模的价值：不动的证据 vs 运动的证据）
3. （思考）帧差法和光流法分别适合什么场景？监控丢帧时哪个更鲁棒？

## 下章预告

看懂了平面，下一章进入纵深：3D 感知与建模——双目立体匹配、点云，以及"用照片重建三维场景"的 NeRF。
