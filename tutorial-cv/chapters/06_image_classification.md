# 第 6 章 图像分类经典算法：k-近邻、线性分类与逻辑回归

> **第二阶段 · 基础理论** ｜ 对应路线图：3. 图像分类 ｜ 预计 3 小时 ｜ 本章代码：`code/ch06_classify.py` ｜ 依赖：`numpy`、`matplotlib`

## 本章目标

- 亲手造一个**图像数据集**（不依赖任何下载）。
- 用 **k-近邻**做出第一个能"认东西"的分类器。
- 用**线性分类器 + softmax** 体会"打分"式的分类，并画出权重的"模板"本质。
- 用**逻辑回归**收尾，理解它就是"单神经元的分类器"。

前三章造好了零件（神经元、卷积、记忆），本章第一次组装出**完整的功能**：给一张图，回答"这是什么"。为了不卡在下载问题上，我们用代码生成"十字 vs 方块"的 8×8 小图像——麻雀虽小，**分类任务的全部骨架一样不少**。

三种武器按"省事程度"递进：**k-近邻**（零训练，靠记忆）→ **线性分类器 + softmax**（学一套打分模板）→ **逻辑回归**（它的二分类特例）。同一个任务打三遍，你就能看清"死记样本"和"总结规律"的本质区别。

---

## 6.1 先造数据：小视的私塾教材

### 第 1 步：一个"造图机器"

```python
"""ch06_classify.py —— 认物三部曲"""
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)

def make_sample(kind, size=8):
    """kind=0 画十字，kind=1 画方块，加噪声增加变化"""
    img = rng.random((size, size)) * 0.25        # 噪声背景
    if kind == 0:
        c = size // 2
        img[c, :] = 1.0                          # 横杠
        img[:, c] = 1.0                          # 竖杠
    else:
        a, b = 2, 6
        img[a:b, a:b] = 1.0                      # 实心方块
    return img.flatten()                          # 拉平成 64 维向量
```

逐行看一遍：`rng.random(...) * 0.25` 铺一层随机噪声当背景——**这让每张图都略有不同，模型永远无法靠背下某一张图过关**；`flatten()` 把 8×8 拉平成 64 维向量——分类器只吃向量，不吃"图"。

### 第 2 步：造 400 张，切出"上课"和"考试"

```python
X = np.array([make_sample(k) for _ in range(200) for k in (0, 1)])
y = np.array([k for _ in range(200) for k in (0, 1)])
perm = rng.permutation(len(X))
X, y = X[perm], y[perm]
X_train, y_train = X[:320], y[:320]
X_test,  y_test  = X[320:], y[320:]

plt.figure(figsize=(4, 2))
plt.subplot(1, 2, 1); plt.imshow(X_train[0].reshape(8, 8), cmap="gray"); plt.axis("off")
plt.subplot(1, 2, 2); plt.imshow(X_train[1].reshape(8, 8), cmap="gray"); plt.axis("off")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch06_samples.png", dpi=120)
plt.show()
```

训练/测试分开，是为了防止"背题"：**模型必须在没见过的图上答对才算真会**。这个习惯会贯穿整个教程。

> **到这一步，我们知道了**：数据准备 = 造数据 + 切分。接下来请出第一位选手。

## 6.2 k-近邻：看它跟谁长得像

> 🎨 **配图 6-1《k-近邻：物以类聚》** → 保存为 `figures/ch06_knn.png`（1:1）  建议后期加标注
>
> **画面**：一张散点图，左下一簇蓝色圆点，右上簇橙色三角点，中间偏右一颗带问号的星形新样本；以星形为圆心画一个虚线圆，圈内恰好圈住三个点（两蓝一橙），圈住的三个点用描边强调。
> **Prompt**：`一张简洁散点图，左下一簇蓝色圆点右上簇橙色三角点，中间偏右一颗带问号标记的星形新样本，以星形为圆心画一个虚线圆圈住最近的三个点` +【统一风格】  建议后期加标注（新样本/k=3/最近邻）

**k-近邻（kNN）** 的哲学是"不看说明书，看邻居"：来了新图，在训练集里找出**距离最近的 k 张**，它们大多是什么类，新图就是什么类。距离用我们熟悉的老朋友——把图拉平后算欧氏距离。

```python
def knn_predict(x, X_train, y_train, k=5):
    dists = np.sqrt(((X_train - x) ** 2).sum(axis=1))  # 和每张训练图的距离
    idx = np.argsort(dists)[:k]                        # 最近的 k 张
    values, counts = np.unique(y_train[idx], return_counts=True)
    return values[np.argmax(counts)]                   # 邻居投票

preds = np.array([knn_predict(x, X_train, y_train) for x in X_test])
print("kNN 测试准确率:", (preds == y_test).mean())      # 期待 1.0
```

逐行看一遍：

- `(X_train - x)`：形状 (320, 64) 与 (64,) 相减，NumPy 自动对齐——一次算出与全部 320 张图的距离；
- `np.argsort(dists)[:k]`：按距离从小到大排队，取前 k 名；
- `np.unique(..., return_counts=True)` + `argmax(counts)`：k 个邻居投票，票型最多的类获胜。

**运行一下**：`kNN 测试准确率: 1.0`。

> **到这一步，我们知道了**：kNN 的哲学是"死记硬背"——零训练，但预测时要背着整个训练集上考场。下面这种方法开始反过来：先花力气"总结规律"，预测时只做一次算术。

> 📐 **数学视角**：欧氏距离 $d(\mathbf{p},\mathbf{q})=\sqrt{\sum_{i=1}^{n}(p_i-q_i)^2}$。**手算**：$\mathbf{p}=(1,0,1,0)$、$\mathbf{q}=(0,1,1,1)$，$d=\sqrt{1+1+0+1}=\sqrt3\approx1.73$。kNN = 找使 $d$ 最小的 $k$ 个训练样本投票。


## 6.3 线性分类器 + softmax：给每类打分

> 🎨 **配图 6-2《线性分类器是一张模板》** → 保存为 `figures/ch06_template.png`（16:9）  建议后期加标注
>
> **画面**：左边一个 8×8 的"十字"图像，中间一道箭头写着打分动作，右边两个 8×8 的半透明网格模板：一个模板亮斑恰好呈十字形（标着"十字类权重"），另一个亮斑呈方块形（标着"方块类权重"），方块模板用橙色边框强调。表达"每类权重学成了该类的平均长相"。
> **Prompt**：`左边一个8x8网格里的十字图案，中间一道大箭头指向右侧两个8x8半透明网格模板，第一个模板的亮斑呈十字形状，第二个模板的亮斑呈实心方块形状且边框为橙色` +【统一风格】  建议后期加标注（输入图像/类别权重模板）

线性分类器的思路升级了：**给每个类别准备一套 64 个权重（相当于该类的"标准长相模板"），用图像和模板做一次匹配打分**：

```
该图是十字的得分 = 像素 · 十字模板 + b
该图是方块的得分 = 像素 · 方块模板 + b
```

再经 **softmax** 把得分变成总和为 1 的概率，用**交叉熵**衡量"概率分布"和"正确答案"的差距，然后用老朋友——梯度下降拧旋钮。

> 📐 **数学视角**：softmax 与交叉熵：
> $$p_i=\frac{e^{z_i}}{\sum_j e^{z_j}},\qquad L=-\sum_i y_i\log p_i$$
>
> **手算一遍**：得分 $z=(2.0,\ 1.0)\Rightarrow p=(0.731,\ 0.269)$；若真实类是第 1 类，$L=-\log0.731=0.314$。两者合体后有个极漂亮的梯度 $\dfrac{\partial L}{\partial z_i}=p_i-y_i$——正是下面代码 `g[np.arange(N), y] -= 1` 那一行。
> 📐 **推导：$\dfrac{\partial L}{\partial z_i}=p_i-y_i$ 的完整三行**。交叉熵 $L=-\sum_k y_k\log p_k$，softmax 雅可比为 $\frac{\partial p_k}{\partial z_i}=p_k(\mathbf{1}_{k=i}-p_i)$，链式法则：
> $$\frac{\partial L}{\partial z_i}=-\sum_k \frac{y_k}{p_k}\cdot p_k(\mathbf{1}_{k=i}-p_i)=\sum_k y_k\,(p_i-\mathbf{1}_{k=i})=p_i-y_i$$
> 最后一步用了 $\sum_k y_k=1$（标签是 one-hot）。这个"合体梯度"漂亮到不需要单独推导，正是 softmax 和交叉熵**总是绑在一起出现**的原因。

逐行看一遍下面的训练：

- `z.max(...)` 再相减：先减最大值再指数，防止 $e^{大数}$ 溢出成 `inf`（数值稳定小技巧，记住即可）；
- `g[arange, y] -= 1`：就是 $p-y$——交叉熵 + softmax 的合体梯度，漂亮得不需要额外推导。


```python
def softmax(z):
    z = z - z.max(axis=1, keepdims=True)          # 数值稳定技巧
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)

W, b = np.zeros((64, 2)), np.zeros(2)             # 两类各一套模板
lr = 0.5
for epoch in range(1000):
    p = softmax(X_train @ W + b)                  # 每张图两类的概率
    g = p.copy()
    g[np.arange(len(y_train)), y_train] -= 1      # 交叉熵梯度 = p - 正确答案
    W -= lr * X_train.T @ g / len(y_train)        # 旋钮更新
    b -= lr * g.mean(axis=0)

test_p = softmax(X_test @ W + b)
print("线性分类器准确率:", (test_p.argmax(1) == y_test).mean())   # 期待 1.0

# 见证模板：把学到的权重画成图！
plt.figure(figsize=(4, 2))
plt.subplot(1, 2, 1); plt.imshow(W[:, 0].reshape(8, 8), cmap="bwr"); plt.axis("off"); plt.title("w: cross")
plt.subplot(1, 2, 2); plt.imshow(W[:, 1].reshape(8, 8), cmap="bwr"); plt.axis("off"); plt.title("w: square")
plt.savefig("runs/ch06_weights.png", dpi=120)
plt.show()
```

**运行后你会看到**：把 `W` 的两列各自画回 8×8——红色亮斑竟然**自己长成了十字和方块的形状**！分类器学到的不是抽象规则，而是每个类别的"标准长相"。这个"权重可视化"技巧在第 16 章理解网络时还会大放异彩。

> **到这一步，我们知道了**：线性分类器 = 一套可学习的模板 + softmax 概率化 + 交叉熵惩罚。当类别只有两个时它还能再简化——简化的尽头就是最后的逻辑回归。

> 🎨 **配图 6-3《softmax 把得分变成概率》** → 保存为 `figures/ch06_softmax.png`（1:1）  建议后期加标注
>
> **画面**：左侧两根竖直温度计样式的高矮条（一根明显高、标着"原始得分"，用蓝色），经过中间一个漏斗形状的转换器，右侧变成两根并排的圆角概率柱：高的一根 80% 高度带橙色高亮、矮的一根 20% 高度，底部有一条表示"总和=100%"的横线。
> **Prompt**：`左侧两根一高一矮的竖直条表示原始得分，中间一个漏斗形转换器，右侧变成两根并排的圆角柱状图，高柱约80%高度用橙色强调，矮柱约20%高度，底部一条横线表示总和为100%` +【统一风格】  建议后期加标注（得分 / softmax / 概率）

## 6.4 逻辑回归：一个神经元就够了

如果只有两类，其实只需要**一个**输出——"是方块的概率"。这就是**逻辑回归**：单神经元 + sigmoid + 交叉熵。你发现了吗？**它和第 2 章学会 OR 门的神经元是同一个东西**——只是那时我们用均方误差凑合，这里换上了更科学的交叉熵损失。

```python
w, b = rng.normal(size=64) * 0.01, 0.0
yb = (y_train == 1).astype(float)                  # 方块=1，十字=0
for epoch in range(1000):
    p = 1 / (1 + np.exp(-(X_train @ w + b)))       # 单神经元输出："是方块"的概率
    g = (p - yb) / len(yb)                         # 交叉熵的梯度
    w -= 0.5 * X_train.T @ g                       # 拧旋钮
    b -= 0.5 * g.sum()

test_pred = (1 / (1 + np.exp(-(X_test @ w + b)))) > 0.5
print("逻辑回归准确率:", (test_pred.astype(int) == (y_test == 1)).mean())
```

三种方法对比：

| 方法 | 训练成本 | 预测成本 | 能力边界 |
|------|---------|---------|---------|
| k-近邻 | 零 | 慢（要对比全部样本） | 记性好，不会举一反三 |
| 线性分类器 | 要训练 | 极快 | 只会画直线分界 |
| 逻辑回归 | 要训练 | 极快 | 同上（二分类特例） |

> **到这一步，我们知道了**：同一个分类任务，三种武器三种性格——**查记忆**（kNN）、**学模板**（线性分类器）、**画概率**（逻辑回归）。它们不会消失：第 11 章的识别工程、第 16 章的解释、第 19 章的微调，骨子里都是"线性分类器 + 好特征"的变奏。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 图像分类 |
| 经典算法 | k-近邻（kNN）、线性分类器 + Softmax、逻辑回归 |
| 关键技术 | 距离度量、打分函数、softmax、交叉熵、训练/测试划分 |

## Roadmap 打卡

- [ ] 6.1 造一个自己的合成图像数据集
- [ ] 6.2 实现 k-近邻算法
- [ ] 6.3 实现线性分类器 + softmax
- [ ] 6.4 实现逻辑回归（单神经元的分类）

## 练习

1. 把 k 的取值从 1 试到 20，测试准确率如何变化？
2. 在 `make_sample` 里把方块改成会随机平移（行、列各偏移 0~2），哪种方法还保持高准确率？为什么？
3. （挑战）新增第三个类别"对角线"，改造线性分类器代码支持三类（提示：`W` 变成 64×3，softmax 代码不用改）。

## 下章预告

训练时好时坏？学习率大了爆炸、小了磨蹭？下一章正面回答"学习"这件事的科学：损失函数、梯度下降，以及 SGD、动量法与 Adam 全家的同场竞技。
