# 第 24 章 图像复原：从去噪到超分与修复

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：24. 图像复原 ｜ 预计 5 小时 ｜ 本章代码：`code/ch24_image_restoration.py` ｜ 依赖：`torch`、`numpy`、`matplotlib`、`pillow`

## 本章目标

- 理解**复原、生成与增强**的区别，建立图像退化模型。
- 亲手实现 **PSNR / SSIM**，理解"指标高 ≠ 看起来好"。
- 训练一个 **SRCNN** 完成 4× 超分，并与双三次插值对比。
- 理解**残差去噪**与 Real-ESRGAN、扩散复原的方案谱系。

第 17 章的生成模型回答"没有图，怎么造一张"；这一章回答另一个问题：**图还在，但坏了，怎么修好**。模糊、噪点、压缩块、分辨率不足、划痕、缺了一块——手机相册的"老照片修复"、监控的"车牌增强"、医学影像的"去噪"，背后都是同一类任务。

---

## 24.1 复原任务与退化模型

> 🎨 **配图 24-1《一张图是怎么变坏的》** → 保存为 `figures/ch24_degradation.png`（16:9）  建议后期加标注
>
> **画面**：从左到右一条流水线：最左边一张清晰的彩色几何图形照片；经过一个标着"模糊"的镜头方块后边缘变软；再经过一个标着"下采样"的缩小方块后画面变成马赛克；最后经过一个标着"噪声"的雪花方块后布满彩色噪点。每个方块上方有一个小图标（模糊用同心圆、下采样用网格、噪声用雪花），箭头用蓝色，最终的坏图用橙色边框强调。
> **Prompt**：`从左到右的流水线：一张清晰的彩色几何图形照片，经过标着模糊的镜头方块后边缘变软，再经过标着下采样的缩小方块后变成马赛克，最后经过标着噪声的雪花方块后布满彩色噪点，箭头用蓝色，最终坏图用橙色边框强调` +【统一风格】  建议后期加标注（清晰图 / 模糊 / 下采样 / 噪声 / 观测图）

几乎所有复原任务都可以写成同一个退化方程：

$$y=(x\otimes k)\downarrow_s+n$$

- $x$：我们想恢复的清晰图；
- $k$：模糊核（失焦、运动模糊）；
- $\downarrow_s$：下采样（分辨率变低）；
- $n$：噪声（传感器噪点、压缩伪影）；
- $y$：我们实际拿到的观测图。

**复原（restoration）**就是已知 $y$，估计 $x$。不同任务只是把公式里的某一项"打开"：

| 任务 | 退化长什么样 | 经典方案 |
|------|-------------|---------|
| 去噪 | 只有 $n$ | 均值/中值滤波 → DnCNN |
| 超分 | $\downarrow_s$ 很狠 | 双三次 → SRCNN → SRGAN → Real-ESRGAN |
| 去模糊 | $k$ 很大 | 维纳滤波 → 盲去模糊网络 |
| 去雨/去雾 | 特殊退化 | 物理模型 + CNN |
| 图像修复 | 像素缺失（mask） | PatchMatch → LaMa → 扩散修复 |
| 老照片修复 | 划痕 + 褪色 + 噪点 | 多任务复原网络 |

它和第 17 章的生成模型是邻居，但目标不同：**复原通常有"参考答案"**（清晰原图），所以能用 PSNR 这类逐像素指标监督；生成没有唯一答案，只能用分布和感知质量评价。图像"增强"（调亮度、去雾美化）则更主观，往往没有唯一正确输出。

## 24.2 PSNR 与 SSIM：怎么衡量"修得好不好"

> 🎨 **配图 24-2《两把尺子》** → 保存为 `figures/ch24_metrics.png`（16:9）  建议后期加标注
>
> **画面**：左边一张清晰图片和一张略微模糊的复原图并排，中间一把标着"PSNR"的直尺在两者之间量距离；右边同一张清晰图和一张更锐利但有细小伪影的复原图，旁边一把标着"SSIM"的结构尺。画面下方有两个小仪表盘：左边指针很高但旁边画一个"眼睛摇头"的小图标，右边指针稍低但眼睛点头，橙色强调"人眼觉得更好"的那一侧。
> **Prompt**：`左边一张清晰图和一张略微模糊的复原图并排中间一把标着 PSNR 的直尺，右边同一张清晰图和一张更锐利但有细小伪影的复原图旁边一把标着 SSIM 的结构尺，下方两个小仪表盘，左边指针很高但旁边眼睛摇头，右边指针稍低但眼睛点头，橙色强调右侧` +【统一风格】  建议后期加标注（PSNR / SSIM / 指标高不等于观感好）

最常用的两个指标：

> 📐 **数学视角**：均方误差 $\mathrm{MSE}=\frac{1}{N}\sum_i(\hat x_i-x_i)^2$，峰值信噪比
> $$\mathrm{PSNR}=10\log_{10}\frac{\mathrm{MAX}^2}{\mathrm{MSE}}$$
> 图像归一到 $[0,1]$ 时 $\mathrm{MAX}=1$。MSE 减半，PSNR 只涨约 3 dB——它对"肉眼可见的改善"并不敏感。
>
> SSIM 则比较亮度、对比度和结构：
> $$\mathrm{SSIM}=\frac{(2\mu_x\mu_y+C_1)(2\sigma_{xy}+C_2)}{(\mu_x^2+\mu_y^2+C_1)(\sigma_x^2+\sigma_y^2+C_2)}$$
> 真实实现会在局部窗口上算再平均；这里用整图版本，先理解思想。

先写指标，再造一批"坏图"：

```python
"""ch24_image_restoration.py —— 小视修复模糊照片"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw
from pathlib import Path

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")
torch.manual_seed(0)


def psnr(a, b):
    mse = F.mse_loss(a, b)
    return (10 * torch.log10(1.0 / mse)).item()


def ssim(a, b):
    mu_a, mu_b = a.mean(), b.mean()
    var_a, var_b = a.var(unbiased=False), b.var(unbiased=False)
    cov = ((a - mu_a) * (b - mu_b)).mean()
    C1, C2 = 0.01 ** 2, 0.03 ** 2
    return (((2 * mu_a * mu_b + C1) * (2 * cov + C2)) /
            ((mu_a ** 2 + mu_b ** 2 + C1) * (var_a + var_b + C2))).item()


COLORS = [(220, 50, 50), (50, 180, 90), (60, 100, 220), (230, 200, 50)]


def make_image(seed, size=64):
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (size, size), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(int(rng.integers(2, 5))):
        shape = ["circle", "square", "triangle"][int(rng.integers(3))]
        color = COLORS[int(rng.integers(len(COLORS)))]
        r = int(rng.integers(6, 12))
        cx, cy = int(rng.integers(r, size - r)), int(rng.integers(r, size - r))
        box = [cx - r, cy - r, cx + r, cy + r]
        if shape == "circle":
            d.ellipse(box, fill=color)
        elif shape == "square":
            d.rectangle(box, fill=color)
        else:
            d.polygon([(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)], fill=color)
    return np.asarray(im, dtype=np.float32) / 255.0


def gaussian_blur(x, sigma=1.2, k=7):
    coords = torch.arange(k, dtype=torch.float32) - (k - 1) / 2
    g = torch.exp(-(coords ** 2) / (2 * sigma ** 2)); g = g / g.sum()
    kernel = (g[:, None] @ g[None, :])[None, None].repeat(3, 1, 1, 1)
    return F.conv2d(x, kernel, padding=k // 2, groups=3)


def make_dataset(n, seed):
    """清晰图 -> 高斯模糊 -> 4x 下采样 -> 加噪声，得到观测图"""
    hr = torch.tensor(np.stack([make_image(seed + i) for i in range(n)])).permute(0, 3, 1, 2)
    blurred = gaussian_blur(hr, sigma=1.2)
    lr = F.interpolate(blurred, scale_factor=0.25, mode="bicubic", align_corners=False)
    lr = (lr + 0.02 * torch.randn_like(lr)).clamp(0, 1)
    return hr, lr


HR_tr, LR_tr = make_dataset(400, 0)
HR_te, LR_te = make_dataset(100, 10000)
print("HR", tuple(HR_tr.shape), "LR", tuple(LR_tr.shape))   # (400,3,64,64) (400,3,16,16)

base_te = F.interpolate(LR_te.to(device), scale_factor=4, mode="bicubic",
                        align_corners=False).clamp(0, 1)
print(f"双三次插值基线：PSNR {psnr(base_te, HR_te.to(device)):.2f} dB，"
      f"SSIM {ssim(base_te, HR_te.to(device)):.3f}")
```

**运行后你会看到**：双三次插值大约 **22.86 dB / SSIM 0.932**。它把图放大了，但边缘还是糊的——放大不等于复原。

## 24.3 训练 SRCNN：让网络补回细节

> 🎨 **配图 24-3《超分：马赛克变清晰》** → 保存为 `figures/ch24_superres.png`（16:9）  建议后期加标注
>
> **画面**：三张同一内容的图片并排：最左边是低分辨率放大后的马赛克图（边缘呈阶梯状）；中间是双三次插值结果（边缘平滑但发糊）；最右边是神经网络复原结果（边缘锐利、接近原图）。三张图上方分别标着"低分辨率""双三次""SRCNN"，最右边用橙色边框强调。底部有一行小字提示"4× 放大"。
> **Prompt**：`三张同一内容的图片并排：左边是低分辨率放大后的马赛克图边缘呈阶梯状，中间是双三次插值结果边缘平滑但发糊，右边是神经网络复原结果边缘锐利，最右边用橙色边框强调，底部提示 4 倍放大` +【统一风格】  建议后期加标注（低分辨率 / 双三次 / SRCNN / 4×）

SRCNN（2014）的思路朴素得可爱：

1. 先用双三次插值把低分辨率图放大到目标尺寸；
2. 接三层卷积（9×9 → 5×5 → 5×5），学一个"补细节"的函数；
3. 输出与清晰原图算 L1/MSE 损失。

我们让网络**只学残差**——输出 = 双三次结果 + 网络学到的细节。这样网络不用从零重建整张图，训练更稳，也更容易理解"它在补什么"。

```python
class SRCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, 32, 9, padding=4), nn.ReLU(),
            nn.Conv2d(32, 16, 5, padding=2), nn.ReLU(),
            nn.Conv2d(16, 3, 5, padding=2))

    def forward(self, lr):
        up = F.interpolate(lr, scale_factor=4, mode="bicubic", align_corners=False)
        return (up + self.net(up)).clamp(0, 1)      # 残差学习：只学"缺的细节"


model = SRCNN().to(device)
opt = torch.optim.Adam(model.parameters(), lr=2e-3)
for epoch in range(10):
    perm = torch.randperm(len(LR_tr))
    for i in range(0, len(LR_tr), 32):
        idx = perm[i:i + 32]
        lr, hr = LR_tr[idx].to(device), HR_tr[idx].to(device)
        loss = F.l1_loss(model(lr), hr)
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        sr = model(LR_te.to(device))
        print(f"epoch {epoch}: bicubic {psnr(base_te, HR_te.to(device)):.2f} dB"
              f" → SRCNN {psnr(sr, HR_te.to(device)):.2f} dB")

with torch.no_grad():
    sr_te = model(LR_te.to(device))
print(f"最终：PSNR {psnr(sr_te, HR_te.to(device)):.2f} dB，"
      f"SSIM {ssim(sr_te, HR_te.to(device)):.3f}")

Path("runs").mkdir(exist_ok=True)
fig, axes = plt.subplots(2, 4, figsize=(11, 5.5))
titles = ["LR input", "Bicubic", "SRCNN", "HR target"]
for row in range(2):
    lr_up = F.interpolate(LR_te[row:row+1].to(device), scale_factor=4,
                          mode="bicubic", align_corners=False).clamp(0, 1)[0]
    for col, img in enumerate([lr_up, base_te[row], sr_te[row], HR_te[row].to(device)]):
        axes[row, col].imshow(img.permute(1, 2, 0).cpu().numpy())
        axes[row, col].set_title(titles[col], fontsize=9)
        axes[row, col].axis("off")
plt.tight_layout(); plt.savefig("runs/ch24_sr.png", dpi=120); plt.show()
```

**运行后你会看到**：PSNR 从 **22.86 → 25.15 dB**，SSIM 从 **0.932 → 0.964**。放大看，双三次结果边缘发糊，SRCNN 把三角形和正方形的边界重新"立"了起来——虽然还比不上原图。

**为什么只用 3 层卷积也能有效**：这个数据集的退化是"已知且简单"的（固定模糊核 + 固定倍率 + 弱噪声），网络只需要学一个近似确定性的逆映射。真实世界的退化复杂得多，所以后来才有 SRGAN、Real-ESRGAN 这些更重的方案。

## 24.4 残差去噪与复原谱系

> 🎨 **配图 24-4《复原方案的四代同堂》** → 保存为 `figures/ch24_lineage.png`（16:9）  建议后期加标注
>
> **画面**：一条从左到右的时间轴，四个代表方案的图标依次排开：第一代"三层卷积"（几个小方块堆叠）；第二代"对抗生成"（画家与鉴宝师两个小机器人）；第三代"真实退化"（一张带噪点的手机照片加一个齿轮）；第四代"扩散模型"（一团从噪声逐渐变成清晰图的雾状过程）。时间轴下方有一行小箭头标注"PSNR 优先 → 感知质量优先"，第四代用橙色高亮。
> **Prompt**：`一条从左到右的时间轴，四个图标依次排开：三层卷积小方块堆叠、画家与鉴宝师两个小机器人、一张带噪点的手机照片加齿轮、一团从噪声逐渐变成清晰图的雾状过程，时间轴下方一行小箭头标注 PSNR 优先到感知质量优先，第四代用橙色高亮` +【统一风格】  建议后期加标注（SRCNN / SRGAN / Real-ESRGAN / 扩散复原）

去噪是复原里最经典的任务。DnCNN（2017）提出一个漂亮的技巧：**不让网络直接输出干净图，而是让它预测噪声**，再把噪声从输入里减掉。

$$ \hat x = y - \mathcal{N}(y) $$

这和 24.3 的残差超分是同一个思想：**让网络学"差量"，而不是学"全图"**。我们用一个三层小 CNN 体验一下：

```python
class Denoiser(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1), nn.ReLU(),
            nn.Conv2d(32, 32, 3, padding=1), nn.ReLU(),
            nn.Conv2d(32, 3, 3, padding=1))

    def forward(self, x):
        return (x - self.net(x)).clamp(0, 1)       # 只学噪声，再减掉


noisy_tr = (HR_tr + 0.1 * torch.randn_like(HR_tr)).clamp(0, 1)
noisy_te = (HR_te + 0.1 * torch.randn_like(HR_te)).clamp(0, 1)
den = Denoiser().to(device)
opt = torch.optim.Adam(den.parameters(), lr=1e-3)

for epoch in range(3):
    perm = torch.randperm(len(noisy_tr))
    for i in range(0, len(noisy_tr), 32):
        idx = perm[i:i + 32]
        x, y = noisy_tr[idx].to(device), HR_tr[idx].to(device)
        loss = F.l1_loss(den(x), y)
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        out = den(noisy_te.to(device))
        print(f"denoise epoch {epoch}: 噪声图 {psnr(noisy_te.to(device), HR_te.to(device)):.2f} dB"
              f" → 去噪 {psnr(out, HR_te.to(device)):.2f} dB")
```

**运行后你会看到**：噪声图约 **22.45 dB**，去噪后升到 **28.28 dB**。更妙的是，训练时噪声强度固定，但网络对相近强度的未知噪声也有一定泛化——这就是"盲去噪"的雏形。

复原方案的演进，本质上是在回答两个问题：**退化假设有多真实？评价标准是像素还是观感？**

| 代际 | 代表 | 核心思想 | 代价 |
|------|------|---------|------|
| 稀疏/浅层 | SRCNN、DnCNN | 已知退化 + 小网络学逆映射 | 退化一变就失效 |
| 感知驱动 | SRGAN、ESRGAN | 对抗损失 + 感知损失，追求"看起来真" | PSNR 可能下降，可能生成伪细节 |
| 真实退化 | Real-ESRGAN、BSRGAN | 用更复杂的退化管线模拟真实照片 | 训练重、需要大数据 |
| 统一架构 | SwinIR、Restormer | Transformer 建模长程依赖 | 计算量大 |
| 生成式复原 | StableSR、DiffIR、LaMa | 用扩散/生成先验补全缺失内容 | 慢，可能"编造"内容 |

:::warning 一个重要的取舍
PSNR 高不代表好看。GAN/扩散复原常常**主动生成**一些原图没有的纹理，PSNR 反而更低，但人眼觉得更真实。做复原任务时，先问清楚：**你要的是"最接近原图"，还是"看起来最舒服"？** 这两个目标经常冲突。
:::

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 图像复原：去噪、超分、去模糊、去雨去雾、修复、老照片修复 |
| 经典方案 | 双三次 → SRCNN → SRGAN/ESRGAN → Real-ESRGAN → SwinIR/Restormer → StableSR/DiffIR；LaMa |
| 关键技术 | 退化建模、残差学习、PSNR/SSIM、L1/MSE、感知损失、盲复原 |
| 用到的主课知识 | 卷积（第 3 章）、CNN 训练（第 9 章）、生成模型（第 17 章）、Transformer（第 21 章） |

## Roadmap 打卡

- [ ] 24.1 理解复原任务与退化模型（去噪/超分/去模糊/修复）
- [ ] 24.2 手写 PSNR / SSIM，理解指标与观感
- [ ] 24.3 造退化数据，训练 SRCNN 做 4× 超分
- [ ] 24.4 理解残差去噪与 Real-ESRGAN / 扩散复原谱系

## 练习

1. 把下采样倍率从 4× 改成 2×，SRCNN 的 PSNR 提升会变大还是变小？为什么？
2. 把噪声强度从 0.1 改成 0.2，去噪网络还能恢复吗？试着重训并观察 PSNR。
3. 给 `make_dataset` 加一个"只在部分区域加噪"的 mask，训练一个**图像修复**版本（提示：输入仍为 3 通道，缺失区域置 0）。
4. （思考）为什么 GAN/扩散复原可能让 PSNR 下降，却让用户更满意？举一个手机相册的实际例子。

## 下章预告

到这里，感知、生成、对齐、复原四块拼图都齐了。下一章是结课项目：**把 CNN 和 DQN 拼起来，让小视看着像素学会打游戏**——从"看懂"到"行动"的最后一跃。
