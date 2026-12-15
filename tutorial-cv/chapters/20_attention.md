# 第 20 章 注意力机制：Attention

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：16. Attention ｜ 预计 3 小时 ｜ 本章代码：`code/ch20_attention.py` ｜ 依赖：`torch`、`matplotlib`

## 本章目标

- 建立 Query-Key-Value 的直觉：**注意力 = 带着问题去找答案**。
- 手写 scaled dot-product attention（它只有 5 行核心代码）。
- 在图像块上训练一个"聚光灯"，并可视化注意力权重。
- 理解它为什么是 Transformer（下一章）的心脏。

看一张合影找自己的朋友，你不会平均用力扫描每个人——目光"唰"地锁定目标，其他人瞬间虚化。**Attention 就是这种可学习的聚光灯**：根据"我在找什么"，动态决定"重点看哪里"。

本章三步：建立 Query-Key-Value 的直觉（20.1）→ 手写 scaled dot-product attention 并训练一盏"找亮块"的聚光灯（20.2）→ 理解它为什么能统一视觉与语言（20.3）。这个机制先是拯救了机器翻译，然后支撑起了整个大模型时代。

---

## 20.1 Query、Key、Value：一场图书馆检索

> 🎨 **配图 20-1《Q、K、V 三兄弟》** → 保存为 `figures/ch20_qkv.png`（16:9）  建议后期加标注
>
> **画面**：图书馆场景：一个小机器人手里举着一张写着问号图标的检索卡片（Query），书架上每本书书脊都有一枚标签徽章（Key），机器人发出的检索光束扫过书脊标签，其中一本书的标签被橙色高亮相配，这本书被抽出来放大、里面飞出发光的内容纸页（Value），汇聚成一个新的发光文档。
> **Prompt**：`图书馆场景：一个小机器人举着带问号图标的检索卡片，书架上每本书书脊有一枚标签徽章，一道检索光束扫过书脊标签，其中一本书的标签被橙色高亮，该书被抽出放大飞出发光纸页汇成一份新文档` +【统一风格】+【小视】  建议后期加标注（Query 检索卡 / Key 标签 / Value 内容）

注意力把每条信息拆成三个角色：

- **Query（查询）**：我在找什么？（可学习）
- **Key（键）**：每条信息的"标签"（用来和 Query 匹配）
- **Value（值）**：每条信息的"内容"（真正被取用的东西）

匹配方式：Query 与所有 Key 做点积（越相似分越高）→ softmax 变成权重 → **按权重加权求和所有 Value**。注意妙处：结果是"重点取 A、少量参考 B"的混合物——聚光灯有亮度梯度，不是非黑即白。

```python
"""ch20_attention.py —— 五行核心"""
import torch
import torch.nn.functional as F

def attention(Q, K, V):
    """scaled dot-product attention：注意力的全部核心"""
    d = Q.shape[-1]
    scores = Q @ K.transpose(-2, -1) / d ** 0.5   # ① 匹配打分（除以√d 防止 softmax 饱和）
    w = torch.softmax(scores, dim=-1)             # ② 打分 -> 权重（每行之和为 1）
    return w @ V, w                               # ③ 按权重加权汇聚 Value

# 玩一下：3 条"信息"，每条 4 维
K = V = torch.randn(1, 3, 4)
Q = torch.randn(1, 1, 4)
out, w = attention(Q, K, V)
print(w)        # 三个权重，如 [[0.7, 0.2, 0.1]] —— 聚光灯的亮度分配
print(out.shape)  # (1, 1, 4)：一条融合了三条信息的"摘要"
```

除以 `√d` 这步小得容易忽视，作用却不小：维度越高点积越大，softmax 会饱和成"只看一家"的独裁——除一下让聚光灯保持柔和。

> 📐 **手算一遍**：取 $Q=(1,0)$，$K_1=(1,1)$，$K_2=(-1,1)$，$V_1=(1,2)$，$V_2=(3,4)$，$d=2$：
> $$\text{scores}=\frac{QK^{\top}}{\sqrt d}=\Big(\tfrac{1}{\sqrt2},\ -\tfrac{1}{\sqrt2}\Big)\approx(0.71,\ -0.71)$$
> $$w=\mathrm{softmax}=(0.91,\ 0.09),\qquad \mathrm{out}=0.91V_1+0.09V_2\approx(1.18,\ 2.18)$$
> 聚光灯 91% 打在

逐行看一遍：聚光灯训练逐行：`E @ q` 一次算出全部 patch 与问题的匹配分；`w * 10` 把权重放大再过交叉熵——梯度更陡；训练只更新 `q` 一个向量——“问题本身”是唯一可学习的东西。 $V_1$ 上。**为什么除以 $\sqrt d$**：若 $q,k$ 各分量独立同分布、方差为 1，则 $q\cdot k$ 方差为 $d$——不除的话，$\sqrt d$ 倍的放大把 softmax 推进饱和区，梯度归零。
> 📐 **推导：注意力为什么贵？** $N$ 个 token、每个 $d$ 维：$QK^{\top}$ 是 $(N\times d)\times(d\times N)$ 的乘法，需要 $N^2 d$ 次乘加，且权重图 $w$ 本身就有 $N^2$ 个元素——**注意力对序列长度的开销是平方级**。这正是长文本/高分辨率图像需要"滑窗注意力""线性注意力"等近似的根本原因。


## 20.2 动手：训练一盏"找亮块"的聚光灯

实验：一张图分成 4 块，其中一块特别亮（位置随机）。给一个可学习的 Query，让它学会"提亮最亮的那块"。**注意力权重直接可视化**——你会亲眼看到"抓重点"如何发生。

```python
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)
device = "cpu"
d = 16

proj = torch.randn(8 * 8, d)                  # 固定的"编码眼镜"：把 8x8 图块压成 16 维
q = torch.randn(d, requires_grad=True, device=device)   # 可学习的 Query
opt = torch.optim.Adam([q], lr=0.05)

def make_sample():
    img = rng.random((16, 16)) * 0.3
    pos = rng.integers(4)                     # 亮块在 4 个象限中的哪个
    img[pos // 2 * 8:(pos // 2 * 8 + 8), pos % 2 * 8:(pos % 2 * 8 + 8)] = 1.0
    return img, pos

imgs, labels = zip(*(make_sample() for _ in range(200)))
imgs = torch.tensor(np.array(imgs), dtype=torch.float32)
labels = torch.tensor(labels)

# 每张图切成 4 块、编码成 Key/Value
patches = imgs.reshape(200, 2, 8, 2, 8).permute(0, 1, 3, 2, 4).reshape(200, 4, 64)
E = patches @ proj                            # (200, 4, 16) 每块的 Key=Value

for step in range(300):
    scores = E @ q / d ** 0.5                 # 每块与 Query 的匹配分
    w = torch.softmax(scores, dim=-1)         # 聚光灯权重 (200, 4)
    loss = F.cross_entropy(w * 10, labels)    # 期待聚光灯对准亮块
    opt.zero_grad(); loss.backward(); opt.step()

# 毕业考试：换新图，看聚光灯往哪照
img, pos = make_sample()
p = torch.tensor(img.reshape(2, 8, 2, 8).transpose(0, 2, 1, 3).reshape(4, 64), dtype=torch.float32) @ proj
w = torch.softmax(p @ q / d ** 0.5, dim=-1).detach()
print("真实亮块:", pos, " 注意力权重:", w.round(decimals=2).numpy())   # 对应位置应接近 1

plt.imshow(img, cmap="gray")
w2 = w.reshape(2, 2)
plt.imshow(np.kron(w2, np.ones((8, 8))), cmap="jet", alpha=0.4)       # 权重铺回原图
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.title("attention spotlight"); plt.savefig("runs/ch20_spotlight.png", dpi=120)
plt.show()
```

**运行后你会看到**：打印的权重在真实亮块象限上接近 1.0，叠加图里亮区被半透明热力覆盖——**Query 学会了"提问"，注意力学会了"回答在哪"**。

> 🎨 **配图 20-2《聚光灯扫过图像块》** → 保存为 `figures/ch20_spotlight_idea.png`（16:9）
>
> **画面**：一张被切成 2×2 四块的图片平铺，一盏悬在上方的小聚光灯把光束打在右上那一块上，该块被暖橙色照亮，其余三块处于半暗的蓝灰色调中；每块上方浮着一个小百分比气泡（亮块 0.9，其余 0.04 左右），一只机械眼图标从侧面注视。
> **Prompt**：`一张被切成四块的图片平铺，上方一盏小聚光灯把暖橙色光束打在右上那一块上，其余三块呈半暗的蓝灰色，每块上方浮着一个小百分比气泡，亮块的气泡明显更大` +【统一风格】  建议后期加标注（注意力权重 0.9 / 0.04）

## 20.3 它为什么改变了 NLP，又将统一视觉

> 🎨 **配图 20-3《翻译中的对齐》** → 保存为 `figures/ch20_alignment.png`（16:9）  建议后期加标注
>
> **画面**：上下两行词卡：上行是英文句子"the cat sat on the mat"的词卡，下行是对应中文"猫 坐 在 垫子 上"的词卡；词卡之间有多条细弧线连接表示翻译对齐，其中"sat"与"坐"之间的弧线最粗且橙色高亮，其余弧线细淡。
> **Prompt**：`上下两行词卡，上行五张英文词卡，下行五张中文词卡，词卡之间多条细弧线连接表示对齐，其中一对词卡之间的弧线最粗且橙色高亮` +【统一风格】  建议后期加标注（源语言 / 目标语言 / 注意力对齐）

Attention 最初为机器翻译而生：翻译每个词时，模型用 Attention 回头"盯住"源句子里最相关的词（下图弧线的粗细就是注意力权重），长句不再顾此失彼。更重要的是三大优点：

1. **并行**：不像 RNN 一格一格传，所有位置同时计算；
2. **直达**：任意两个位置一步连通，第 5 章的"记忆蒸发"问题不复存在；
3. **通用**：它不关心输入是词还是图像块——把图切块当"词"，就有了 Vision Transformer（下一章的主角）。

> **到这一步，我们知道了**：聚光灯已经造好，下一章把它嵌进完整的建筑——Transformer，当今几乎所有大模型共同的心脏。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 在课程中的位置 | 一切现代架构（Transformer/ViT/大模型）的核心零件 |
| 经典方法 | Scaled Dot-Product Attention |
| 关键技术 | Query-Key-Value、softmax 加权汇聚、注意力权重可视化 |

## Roadmap 打卡

- [ ] 20.1 理解 Query-Key-Value 直觉
- [ ] 20.2 手写 scaled dot-product attention
- [ ] 20.3 可视化注意力热图，让小视学会"抓重点"

## 练习

1. 删掉 `/ d ** 0.5` 再训练，聚光灯会变迟钝还是武断？（观察权重是否接近 one-hot）
2. 把 4 块改成 16 块（4×4），权重可视化与准确率如何变化？
3. （思考）在"找亮块"实验里，如果把亮块换成"最暗块"，需要改哪里？（答案：什么都不用改——Query 自己会学会反着提问，这正是"可学习"的含义）

## 下章预告

聚光灯已经造好，下一章把它嵌进一个完整建筑：**Transformer**——当今几乎所有大模型（GPT、CLIP、ViT）共同的心脏。
