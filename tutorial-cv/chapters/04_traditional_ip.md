# 第 4 章 传统图像处理与特征工程：深度学习之前的经典功夫

> **第二阶段 · 基础理论** ｜ 补充模块：传统图像处理（深度学习诞生前 CV 的主力武器，也是今天工业检测、医学影像前处理的常用工具）｜ 预计 3 小时 ｜ 本章代码：`code/ch04_traditional.py` ｜ 依赖：`numpy`、`matplotlib`

## 本章目标

- 掌握**图像滤波**三件套：均值、高斯、中值——并知道各治什么病。
- 实现**形态学操作**：腐蚀、膨胀、开、闭。
- 理解**直方图**与直方图均衡：一行代码"拯救"低对比度图像。
- 实现 **Harris 角点**检测，理解 SIFT 特征点的思想。
- 实战：**特征匹配 + RANSAC**，亲手拼出一张全景图。

2012 年之前的计算机视觉，主力不是神经网络，而是本章这套精心设计的"手工特征"方法。它们今天仍然无处不在：工业缺陷检测的前处理、医学影像的预处理、手机的全景拍照，核心都是这几招。**学懂它们，你才能理解深度网络"自动化"掉的到底是什么**——这也是理解 CNN（上一章）从哪来的最好方式。

本章是一条完整的传统流水线，五个台阶环环相扣：**滤波**（把噪声治了）→ **形态学**（把形状修了）→ **直方图**（把对比度拉开）→ **特征点**（把地标找出来）→ **匹配 + RANSAC**（把图拼起来）——每一步的输出都是下一步的输入，最后拼出一张全景图作为本章的毕业作品。

---

## 4.1 图像滤波：在卷积之前，先有卷积

> 🎨 **配图 4-1《三种滤波器同台比武》** → 保存为 `figures/ch04_filters.png`（16:9）  建议后期加标注
>
> **画面**：五格并排：第一格是布满黑白噪点的灰度图像（椒盐噪声），后面四格分别是同样图像经均值滤波（模糊但噪点变灰点）、高斯滤波（更平滑）、中值滤波（噪点完全消失、边缘清晰）处理后的效果，中值滤波那一格用橙色描边强调"最佳"。
> **Prompt**：`五格并排的灰度图像对比：第一格布满黑白噪点，第二格模糊且噪点变成灰斑，第三格更平滑，第四格噪点完全消失边缘清晰且用橙色描边，四格上方各有一个不同的小方块滤波核图标` +【统一风格】  建议后期加标注（原图/均值/高斯/中值）

上一章你已经手写了卷积。其实**滤波就是卷积**——只是换了个"核"：

- **均值滤波**：核全是 1/9 → 邻域平均。噪声被抹平，边缘也糊了。
- **高斯滤波**：核中间大、四周小（加权平均）→ 更自然的平滑，是几乎所有流水线的第一步。
- **中值滤波**：取邻域**中位数**而非平均 → 对"椒盐噪声"（黑白点）有奇效，因为极端值根本进不了中位数。

> 📐 **数学视角**：均值滤波 $\hat I(i,j)=\frac{1}{9}\sum_{u=-1}^{1}\sum_{v=-1}^{1} I(i+u,j+v)$；高斯滤波的核来自二维高斯 $G(x,y)=\frac{1}{2\pi\sigma^2}e^{-(x^2+y^2)/2\sigma^2}$，$\sigma=1$ 时离散化正是代码里的 $\frac{1}{16}\begin{bmatrix}1&2&1\\2&4&2\\1&2&1\end{bmatrix}$；中值滤波 $\hat I=\mathrm{median}\{I(i+u,j+v)\}$——顺序统计量天然免疫离群点。
> 📐 **推导：大核滤波的提速诀窍**。二维高斯核是**可分离**的：$G=\mathbf{u}\mathbf{u}^{\top}$，其中 $\mathbf{u}=\frac{1}{4}(1,2,1)^{\top}$。于是二维卷积可以拆成"先横后竖"两次一维卷积，乘法次数从 $O(k^2)$ 降到 $O(2k)$——$k=15$ 时快约 8 倍。OpenCV 的 `GaussianBlur` 内部正是这样实现的。

**手算一个中位数**：取一维邻域 `[9, 9, 0, 9, 9]`——均值 $(9+9+0+9+9)/5=7.2$（被一个 0 拖下来），中位数 $=9$（0 根本排不进中间）。二维的椒盐噪声同理：黑白极端点能拖垮均值，影响不了中位数。

### 工具一：带补边的卷积

```python
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)

def conv2d_same(image, kernel):
    """带边界补齐的二维卷积（输出与输入同尺寸，第 3 章的升级版）"""
    kh, kw = kernel.shape
    ph, pw = kh // 2, kw // 2
    padded = np.pad(image, ((ph, ph), (pw, pw)), mode="edge")
    H, W = image.shape
    out = np.zeros((H, W))
    for i in range(H):
        for j in range(W):
            out[i, j] = np.sum(padded[i:i+kh, j:j+kw] * kernel)
    return out
```

> 逐行看一遍：和第 3 章 `conv2d` 唯一的区别是开头多了 `np.pad(..., mode="edge")`——把图像向外**复制一圈边缘像素**，窗口滑到边上也不出界，输出就能和输入同尺寸（`same` 的含义）。

### 工具二：三种滤波核

```python
mean_kernel  = np.ones((3, 3)) / 9                          # 全 1/9：邻域平均
gauss_kernel = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]]) / 16   # 中间大四周小

def median_filter(image, k=3):
    """中值滤波：邻域取中位数"""
    p = k // 2
    padded = np.pad(image, p, mode="edge")
    H, W = image.shape
    stack = np.stack([padded[i:i+H, j:j+W] for i in range(k) for j in range(k)])
    return np.median(stack, axis=0)
```

`median_filter` 的技巧值得看一眼：先把 9 个"窗口视角"叠成一个三维立方体，再沿第一个轴取 `np.median`——一次算完整张图。

### 实验：椒盐噪声大战三种滤波

```python
img = np.zeros((48, 48)); img[12:36, 12:36] = 1.0
noise = rng.random(img.shape)
noisy = img.copy()
noisy[noise < 0.05] = 0.0          # 椒（黑点）
noisy[noise > 0.95] = 1.0          # 盐（白点）

results = [noisy,
           conv2d_same(noisy, mean_kernel),
           conv2d_same(noisy, gauss_kernel),
           median_filter(noisy)]
titles = ["noisy", "mean", "gaussian", "median"]   # 标题用英文：matplotlib 默认字体不含中文
fig, axes = plt.subplots(1, 4, figsize=(12, 3))
for ax, im, t in zip(axes, results, titles):
    ax.imshow(im, cmap="gray"); ax.set_title(t); ax.axis("off")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch04_filters.png", dpi=120)
plt.show()
```

**运行后你会看到**：均值和高斯把黑白噪点"抹"成了一片灰斑（噪声还在，只是变淡），而**中值滤波把噪点彻底清除**、方块边缘依旧锐利——因为 5% 的极端值根本影响不了中位数。记住这个结论：**椒盐噪声找中值，高斯噪声找高斯。**

> **到这一步，我们知道了**：三种滤波各治一种病。但它们都作用在"连续灰度"上。接下来把图像推到极端——只剩 0 和 1 的**二值图**，工具也要跟着换一套。

## 4.2 形态学操作：对形状做"外科手术"

> 🎨 **配图 4-2《腐蚀与膨胀：一对反向的印章》** → 保存为 `figures/ch04_morphology.png`（16:9）  建议后期加标注
>
> **画面**：中间一个 3×3 的小方章图标，左右两路效果：左路把一个蓝色色块边缘向内啃掉一圈并磨掉小凸起（腐蚀），右路把色块边缘向外涨一圈并填平小凹坑（膨胀）；再往两侧分别是"开运算"（去掉小噪点后的干净色块）与"闭运算"（补上小孔洞后的实心色块），五格横排。
> **Prompt**：`横排五格二值形状演示：中间一个方形印章图标，左侧蓝色色块被啃掉边缘一圈，右侧色块向外膨胀一圈，最左侧是去掉小噪点的干净色块，最右侧是补满孔洞的实心色块` +【统一风格】  建议后期加标注（腐蚀/膨胀/开运算/闭运算）

二值图像（只有 0/1）时代的主力工具。规则只有两条，像盖章：

- **腐蚀**：结构元盖住的范围内只要有一个 0，中心就变 0 → 白色区域**缩一圈**。
- **膨胀**：只要有一个 1，中心就变 1 → 白色区域**涨一圈**。

单独用会"伤及无辜"，成对使用才是精髓：**开运算**（先腐后胀）清除小噪点；**闭运算**（先胀后腐）填补小孔洞。

> 📐 **数学视角**：把图像看成集合 $A$、结构元为 $B$：
> $$A\ominus B=\{z\mid B_z\subseteq A\},\qquad A\oplus B=\{z\mid \hat B_z\cap A\neq\varnothing\}$$
> $$\text{开运算 } A\circ B=(A\ominus B)\oplus B,\qquad \text{闭运算 } A\bullet B=(A\oplus B)\ominus B$$


```python
def erode(mask, k=3):
    p = k // 2
    padded = np.pad(mask, p, mode="edge")
    H, W = mask.shape
    stack = np.stack([padded[i:i+H, j:j+W] for i in range(k) for j in range(k)])
    return stack.min(axis=0)          # 全 1 才留 1

def dilate(mask, k=3):
    p = k // 2
    padded = np.pad(mask, p, mode="edge")
    H, W = mask.shape
    stack = np.stack([padded[i:i+H, j:j+W] for i in range(k) for j in range(k)])
    return stack.max(axis=0)          # 有 1 就变 1

mask = np.zeros((48, 48)); mask[10:38, 10:38] = 1
mask[4:7, 4:7] = 1                  # 一个小噪点
mask[20:23, 20:23] = 0              # 一个小孔洞

opening = dilate(erode(mask))       # 开运算：去噪点
closing = erode(dilate(mask))       # 闭运算：补孔洞

fig, axes = plt.subplots(1, 3, figsize=(10, 3.4))
for ax, im, t in zip(axes, [mask, opening, closing],
                     ["before", "opening", "closing"]):
    ax.imshow(im, cmap="gray"); ax.set_title(t); ax.axis("off")
plt.savefig("runs/ch04_morphology.png", dpi=120)
plt.show()
```

逐行看一遍：`erode` 和 `dilate` 只差一个字——`stack.min(axis=0)`（全 1 才留 1）与 `stack.max(axis=0)`（有 1 就变 1），和卷积共享同一个"叠窗口"套路。

**运行后你会看到**：开运算把 3×3 的小噪点抹得无影无踪（它撑不过一轮腐蚀），闭运算把小孔洞填成实心——形状的主体毫发无损。工业表面缺陷检测里"先把背景纹理抹平、只留缺陷"，用的就是这套组合拳。

> **到这一步，我们知道了**：腐蚀膨胀是"章"，开闭运算是"组合拳"。接下来换一个问题：如果图像的问题不是噪声，而是**灰蒙蒙看不清**呢？

## 4.3 直方图与直方图均衡：拉开对比度

> 🎨 **配图 4-3《把挤成一团的灰度拉开》** → 保存为 `figures/ch04_histogram.png`（16:9）  建议后期加标注
>
> **画面**：左侧一张灰蒙蒙的低对比度图像及其下方挤在中间窄区的直方图；中间一道映射箭头（借 S 形曲线示意重新分布）；右侧同一图像变得对比鲜明，下方直方图铺满整个横轴；右侧用橙色描边。
> **Prompt**：`左右对比：左侧一张灰蒙蒙的低对比度图像配一张挤在中间的直方图，中间一道弯曲的映射曲线箭头，右侧同一图像对比鲜明配一张铺满横轴的直方图且整格用橙色描边` +【统一风格】  建议后期加标注（均衡前 / 灰度映射 / 均衡后）

一张"灰蒙蒙"的图像，本质是像素值挤在很窄的区间里。**直方图**数出每个灰度值有多少像素；**直方图均衡**则用累积分布函数（CDF）做一次"重新分配"，把挤在一起的灰度均匀摊开到 0~255：

> 📐 **数学视角**：均衡的映射公式：$s_k=\big\lfloor (L-1)\sum_{j=0}^{k} p(r_j)\big\rfloor$，其中 $p(r_j)=n_j/N$ 是灰度 $r_j$ 的频率——代码里的 `cdf` 查表就是在这个累加分布上取值。
> **推导：为什么用 CDF 就能均匀化？** 记变换 $s=\mathrm{CDF}(r)$，则输出 $s$ 处的概率密度 $p(s)=p(r)\left|\frac{dr}{ds}\right|$。由 $s=\int_0^r p\,dt$ 求导得 $\frac{ds}{dr}=p(r)$，代入：$p(s)=p(r)\cdot\frac{1}{p(r)}=1$——**任何分布经自己的 CDF 映射后都严格变成均匀分布**。概率论的经典结论，在这里成了拉对比度的工具。


```python
# ---------- 造一张低对比度图像 ----------
img = rng.normal(0.5, 0.05, (64, 64)).clip(0, 1)   # 全部挤在 0.45~0.55
img[20:44, 20:44] = 0.62                            # 一个几乎看不清的方块

# ---------- 直方图均衡：用 CDF 做灰度映射 ----------
hist, _ = np.histogram(img, bins=256, range=(0, 1))
cdf = hist.cumsum() / hist.sum()                    # 累积分布
eq = cdf[(img * 255).astype(np.int32)]              # 查表映射

fig, axes = plt.subplots(2, 2, figsize=(8, 6))
axes[0, 0].imshow(img, cmap="gray", vmin=0, vmax=1); axes[0, 0].set_title("before")
axes[0, 1].imshow(eq,  cmap="gray");                  axes[0, 1].set_title("after: equalized")
axes[1, 0].hist(img.ravel(), bins=50, range=(0, 1)); axes[1, 0].set_title("hist: squeezed")
axes[1, 1].hist(eq.ravel(),  bins=50);                axes[1, 1].set_title("hist: spread")
plt.savefig("runs/ch04_histogram.png", dpi=120)
plt.show()
```

**运行后你会看到**：原本几乎不可见的方块清晰浮现。这一招是医学影像、监控视频、遥感图像分析前的标准动作——**先均衡，再交给后面的算法**。

> **到这一步，我们知道了**：滤波治噪声、形态学修形状、均衡拉对比度。流水线还差最后一级：怎么在**两张不同的照片**里，认出"这是同一个东西"？这就需要给图像插上"路标"。

## 4.4 角点与特征点：给图像插上"路标"

> 🎨 **配图 4-4《角点：图像的路标》** → 保存为 `figures/ch04_corners.png`（16:9）  建议后期加标注
>
> **画面**：左边一张简笔画房子图案，屋檐、门窗处出现多个角点位置，每个角点被橙色圆圈套住并在旁边标一个小旗子图标；右边放大小窗口内的三种局部区域对比：平坦区（颜色一致）、边缘（一个方向变化）、角点（两个方向都突变，用高亮强调）。
> **Prompt**：`左侧一张简笔画房子图案，屋檐门窗位置有多个被橙色圆圈套住的角点并插着小旗子，右侧三个放大的小窗口对比：平坦色块、单方向渐变的条纹、双方向突变的棋盘格角点且用高亮强调` +【统一风格】  建议后期加标注（平坦 / 边缘 / 角点）

边缘是一维变化，**角点是两个方向同时突变**——它在哪张照片里都长一个样，是图像间"对暗号"的最佳地标。**Harris 角点检测**的判据非常优雅：在像素邻域内统计梯度分布（结构张量 $M$），构造响应 $R=\det(M)-\kappa\,\mathrm{trace}(M)^2$（$\kappa\approx0.05$）。两个方向都变化大 → $\det$ 大 → $R$ 大 → 角点。而著名的 **SIFT** 则更进一步：在不同尺度上找极值点、给每个点算一个 128 维的"指纹描述子"，从而**旋转不变、缩放不变**。我们手写 Harris，SIFT 记住思想即可（现成实现在 OpenCV 里一行可得）。

> 📐 **数学视角**：Harris 的源头是"窗口移动能量"：
> $$E(u,v)=\sum_{(x,y)} w(x,y)\big[I(x+u,y+v)-I(x,y)\big]^2\approx \begin{bmatrix}u&v\end{bmatrix}M\begin{bmatrix}u\\v\end{bmatrix},\quad M=\sum w\begin{bmatrix}I_x^2&I_xI_y\\I_xI_y&I_y^2\end{bmatrix}$$
> $$R=\det(M)-\kappa\,\mathrm{trace}(M)^2$$
> **手算体会**：平坦区 $I_x\approx I_y\approx0\Rightarrow\det\approx0$；边缘只有一个方向梯度大$\Rightarrow\det=0$；角点两个方向都大$\Rightarrow\det$ 大、$\mathrm{trace}$ 适中$\Rightarrow R$ 峰值。


```python
def harris_response(img, k=0.05, win=5):
    gx, gy = np.gradient(img)                       # 每个像素的两个方向梯度
    Ix2, Iy2, Ixy = gx**2, gy**2, gx*gy
    p = win // 2
    def box(a):                                     # 窗口求和
        ap = np.pad(a, p, mode="edge")
        out = np.zeros_like(a)
        for i in range(win):
            for j in range(win):
                out += ap[i:i+a.shape[0], j:j+a.shape[1]]
        return out
    Sxx, Syy, Sxy = box(Ix2), box(Iy2), box(Ixy)
    det = Sxx * Syy - Sxy ** 2
    return det - k * (Sxx + Syy) ** 2

def find_corners(R, topk=8):
    """非极大值抑制：只留局部最尖的响应"""
    H, W = R.shape
    p = 3
    padded = np.pad(R, p)
    local_max = np.zeros_like(R)
    for i in range(7):
        for j in range(7):
            local_max = np.maximum(local_max, padded[i:i+H, j:j+W])
    ys, xs = np.where((R == local_max) & (R > 0.01 * R.max()))
    order = np.argsort(R[ys, xs])[::-1][:topk]
    return xs[order], ys[order]

img = np.zeros((64, 64)); img[16:48, 16:48] = 1.0    # 一个方块：恰有 4 个真角点
R = harris_response(img)
xs, ys = find_corners(R)

plt.imshow(img, cmap="gray")
plt.plot(xs, ys, "o", ms=10, mfc="none", mec="orange", mew=2)
plt.title(f"Harris 角点：找到 {len(xs)} 个")
plt.savefig("runs/ch04_corners.png", dpi=120)
plt.show()
```

逐行看一遍：`np.gradient` 一次算出每个像素横竖两个方向的梯度 $I_x, I_y$；三个 `box(...)` 把"窗口内梯度平方和"累成结构张量 $M$ 的四个分量；`find_corners` 里 `R == local_max` 是一招**非极大值抑制**——只有比自己 7×7 邻域都大的点才能活下来，防止一个角点上挤出一串重复响应。

**运行后你会看到**：橙圈恰好套住方块的 4 个角——一个手工设计的检测器，不训练、零样本，却稳定可靠。**这就是传统方法的美感：可解释、可预期。**

## 4.5 实战：特征匹配 + RANSAC，拼一张全景图

> 🎨 **配图 4-5《从对暗号到拼全景》** → 保存为 `figures/ch04_panorama.png`（16:9）  建议后期加标注
>
> **画面**：三段式：左侧两张部分重叠的照片，照片上的角点之间连着多条细线（匹配线，其中几条是错线）；中间一个筛子图标（RANSAC），错线被筛除、正确方向的粗橙线保留；右侧拼合完成的一张更宽的全景图。
> **Prompt**：`三段式：左侧两张部分重叠的照片角点之间连着多条细线其中几条明显错位，中间一个筛子图标筛掉错线保留一条粗橙色正确连线，右侧拼合成一张更宽的全景照片` +【统一风格】  建议后期加标注（特征匹配 / RANSAC 筛选 / 全景拼接）

手机的全景模式、无人机地图拼接，核心流程只有三步，我们全部亲手实现：

1. **找角点**（4.4 的 Harris）——在两张图里各插一圈"路标"；
2. **匹配**——给每个路标在另一张图里找长得最像的对应点（会有错配）；
3. **RANSAC**——随机抽一对匹配点，假设"整张图就是平移"，数有多少匹配支持这个假设；反复几百次，支持者最多的假设胜出。错匹配的支持者永远寥寥，自然被淘汰。

其中 RANSAC 最值得咀嚼：**它不追求每个匹配都对，只追求"大多数对"的那个模型能幸存。** 这种"用投票对抗噪声"的思想，后面很多地方都会再见。

```python
# ---------- 两张"平移拍摄"的图 ----------
base = np.zeros((64, 64)); base[16:40, 16:40] = 1.0
base += (rng.random((64, 64)) < 0.10) * 0.4          # 加些纹理点，帮助匹配
dx, dy = 14, 6                                        # 相机平移量（待估计的真值）
img1 = base
img2 = np.roll(np.roll(base, dy, axis=0), dx, axis=1) # img2 是向右下平移后的取景

# ---------- 第 1 步：各自找角点 ----------
xs1, ys1 = find_corners(harris_response(img1), topk=10)
xs2, ys2 = find_corners(harris_response(img2), topk=10)

# ---------- 第 2 步：patch 匹配（最近邻搜索） ----------
def patch(img, x, y, p=4):
    return img[y-p:y+p+1, x-p:x+p+1]

matches = []
for x1, y1 in zip(xs1, ys1):
    if not (5 <= x1 < 59 and 5 <= y1 < 59): continue
    tpl = patch(img1, x1, y1)
    best = None
    for yy in range(max(5, y1-20), min(59, y1+21)):
        for xx in range(max(5, x1-20), min(59, x1+21)):
            d = ((tpl - patch(img2, xx, yy)) ** 2).sum()
            if best is None or d < best[0]:
                best = (d, xx, yy)
    matches.append(((x1, y1), (best[1], best[2])))

# ---------- 第 3 步：RANSAC 估计平移 ----------
best_inliers = []
for _ in range(300):
    (x1, y1), (x2, y2) = matches[rng.integers(len(matches))]
    inl = [i for i, ((a, b), (c, d)) in enumerate(matches)
           if abs(c - a - (x2 - x1)) < 1.5 and abs(d - b - (y2 - y1)) < 1.5]
    if len(inl) > len(best_inliers):
        best_inliers = inl
(x1, y1), (x2, y2) = matches[best_inliers[0]]
est_dx, est_dy = x2 - x1, y2 - y1
print(f"真实平移 dx={dx}, dy={dy} | RANSAC 估计 dx={est_dx}, dy={est_dy} "
      f"| 内点 {len(best_inliers)}/{len(matches)}")

# ---------- 拼接全景 ----------
canvas = np.zeros((64 + abs(est_dy), 64 + abs(est_dx)))
canvas[:64, :64] = img1
canvas[est_dy:est_dy+64, est_dx:est_dx+64] += img2   # 重叠区自然叠加
canvas = canvas.clip(0, 1)

fig, axes = plt.subplots(1, 3, figsize=(12, 4))
axes[0].imshow(img1, cmap="gray"); axes[0].set_title("图 1")
axes[1].imshow(img2, cmap="gray"); axes[1].set_title("图 2（平移后）")
axes[2].imshow(canvas, cmap="gray"); axes[2].set_title("拼接全景")
for a in axes: a.axis("off")
plt.savefig("runs/ch04_panorama.png", dpi=120)
plt.show()
```

**运行后你会看到**：RANSAC 估计的平移量与真值一致（哪怕匹配里有少量错配也被剔除），两张图严丝合缝地拼成一张宽图。真实全景照只需把"平移"换成更一般的**单应矩阵**（OpenCV 的 `cv2.findHomography` 一行可得），骨架完全相同。

:::tip 传统方法与深度学习的关系
本章每一样东西都在深度网络里有"影子"：滤波≈卷积层，直方图均衡≈归一化，角点/特征匹配≈网络自动学出的特征与注意力对齐。**区别在于：以前是人设计算子，现在是数据学出算子。** 学过本章，你就懂了 CNN 到底"自动化"了什么——这也是第 5、6 章开始训练模型时，你判断"网络学到了什么"的底气。
:::

## 4.6 真图实战：把 kun.png 交给流水线

合成图形验证了正确性，但传统算法真正的试金石是**真实照片**。我们拿一张真实图片 `code/imgs/kun.png`（一张"准备起舞"的人物照），把本章学过的每一招依次打上去——**每一格都是"处理后"，左上角是"处理前"**：

![kun.png 传统流水线前后对比](../figures/ch04_kun_pipeline.png)

```python
import cv2                                   # pip install opencv-python

bgr = cv2.imread("code/imgs/kun.png")
h, w = bgr.shape[:2]
bgr = cv2.resize(bgr, (int(w * 480 / max(h, w)),
                       int(h * 480 / max(h, w))))   # 缩到 480 方便演示
gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)         # 灰度化

gauss  = cv2.GaussianBlur(gray, (9, 9), 0)           # 高斯滤波
median = cv2.medianBlur(gray, 9)                     # 中值滤波
eq     = cv2.equalizeHist(gray)                      # 直方图均衡
sobel  = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)  # Sobel 边缘
_, otsu = cv2.threshold(gray, 0, 255,
                        cv2.THRESH_BINARY + cv2.THRESH_OTSU)   # Otsu 自动二值化
opening = cv2.morphologyEx(otsu, cv2.MORPH_OPEN,
                           cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
```

逐格解读（对照 8 宫格图）：

- **灰度化**：三通道压成单通道，一切后续处理的地基；
- **高斯 / 中值**：真实照片噪声不多，两种滤波差异不大——滤波的战场在噪声重的工业图；
- **直方图均衡**：原图背景已经很亮，均衡后主要拉开了人物衣物的层次；
- **Sobel 边缘**：人物轮廓与背景分界被清晰描出；
- **形态学开运算**：作用在 Otsu 自动二值化的结果上，把零星误判像素清掉——**这正是工业缺陷检测"背景抹平、只留缺陷"的完整小样**。

:::tip 一个 OpenCV 就够了
本章手写所有算法是为了理解；工程上它们都在 `cv2` 里有一行版本（`cv2.GaussianBlur`、`cv2.equalizeHist`、`cv2.Canny`……）。手写过一遍之后，调用它们时你看到的就不再是黑盒。
:::

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 图像增强/前处理、经典特征工程、图像拼接 |
| 经典算法 | 均值/高斯/中值滤波、腐蚀膨胀开闭、直方图均衡、Harris 角点、SIFT 思想、patch 匹配 + RANSAC |
| 今日去向 | 手机全景、工业前处理、医学影像预处理；OpenCV 一行调用 |

## Roadmap 打卡

- [ ] 4.1 实现均值/高斯/中值滤波，制服椒盐噪声
- [ ] 4.2 实现腐蚀/膨胀与开、闭运算
- [ ] 4.3 计算直方图并完成直方图均衡
- [ ] 4.4 实现 Harris 角点检测，理解 SIFT 思想
- [ ] 4.5 动手：特征匹配 + RANSAC，拼接一张全景图

## 练习

1. 给高斯噪声（`img + 0.2*rng.normal(size=img.shape)`）图像分别用中值和高斯滤波，谁更好？（和椒盐噪声的结论正好相反）
2. 把形态学里的结构元从 3×3 换成十字形（只保留上下左右中 5 格），开运算效果有何不同？
3. （挑战）把全景拼接里的 `img2` 换成"平移 + 90 度旋转"的版本，平移假设还成立吗？思考：需要在 RANSAC 里估计什么模型才能处理旋转？

## 下章预告

手工特征的时代落幕前，还差最后一块拼图：**序列数据**。下一章学习循环神经网络——语音、文本、视频这些"流水一样"的数据该怎么建模。
