# 第 13 章 语义分割实战：U-Net 与图像抠图

> **第三阶段 · 项目实战** ｜ 对应路线图：9. 语义分割 ｜ 预计 4 小时 ｜ 本章代码：`code/ch13_segment.py` ｜ 依赖：`torch`、`torchvision`、`matplotlib`、`Pillow`

## 本章目标

- 理解语义分割：**给每个像素发一张"身份证"**。
- 掌握"编码器-解码器"结构，搭出你的第一个 **U-Net**。
- 在合成数据上训练 MiniU-Net，并亲手完成一次**图像抠图**。
- 体验工业级预训练分割模型。

边界框是"方的"，但猫有尾巴、人有发梢。想要像素级的精准——自动驾驶判断"路到哪儿为止"、影视抠像、医疗肿瘤勾边——都需要**语义分割**。

---

本章三步：先分清三种"颗粒度"（13.1）→ 亲手训练一个 MiniU-Net（13.2）→ 把它变成生产力：抠图与工业级模型（13.3–13.4）。

## 13.1 分类、检测、分割：三种颗粒度

> 🎨 **配图 13-1《颗粒度三部曲》** → 保存为 `figures/ch13_granularity.png`（16:9）  建议后期加标注
>
> **画面**：三格并排，都是同一张"沙发上的猫"简笔画：第一格整幅图外框一个大框、右上角一个小猫图标（分类）；第二格猫身上一个框、沙发身上一个框（检测）；第三格猫的每个像素被涂成蓝色、沙发像素被涂成绿色、背景白色（分割），第三格用橙色描边强调。
> **Prompt**：`三格并排的同一张简笔画"沙发上的猫"：第一格整幅图套一个大矩形框右上角一个小猫图标，第二格猫和沙发身上各套一个矩形框，第三格猫的身体像素被涂成蓝色沙发像素被涂成绿色背景留白且整格用橙色描边` +【统一风格】  建议后期加标注（分类 / 检测 / 分割）

分割模型的输出是与原图同尺寸的"类别图"（mask）。实现它的经典结构是**编码器-解码器**：

- **编码器**：一层层卷积+池化（第 3 章那套），把图压缩成"浓缩理解"——知道有什么。
- **解码器**：再一层层放大回来，同时用编码器各层的"跳线"补充细节——知道在哪。

最著名的便是 U-Net——因为整个结构画出来像一个大写的 U。

> 🎨 **配图 13-2《U-Net：下潜与上浮》** → 保存为 `figures/ch13_unet.png`（16:9）  建议后期加标注
>
> **画面**：一个巨大的 U 形流程：左侧一串从大到小的方块沿斜坡下行（编码器，标着下潜），U 形底部是最小的方块，右侧一串从小到大的方块沿斜坡上行（解码器，标着上浮），U 的两臂之间有多条水平虚线"跳线"连接对应深度的方块（跳线用橙色虚线强调），最右端输出一张与输入同尺寸的着色掩码图。
> **Prompt**：`一个巨大的U形流程图，左侧一串从大到小的蓝色方块沿斜坡下行，底部一个最小方块，右侧一串从小到大的方块上行，两臂之间多条橙色水平虚线连接对应深度的方块，右端输出一张与输入同尺寸的彩色掩码图` +【统一风格】  建议后期加标注（编码器 / 解码器 / 跳跃连接）

## 13.2 动手：造分割数据 + 训练 MiniU-Net

```python
"""ch13_segment.py —— 小视的像素级视力"""
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")
rng = np.random.default_rng(0)

# ---- 合成数据：64x64 画布上随机放一个形状，掩码=形状所在像素 ----
def make_pair(size=64):
    img = rng.random((size, size)) * 0.3
    mask = np.zeros((size, size))
    kind = rng.integers(2)
    x, y = rng.integers(12, size-24), rng.integers(12, size-24)
    if kind == 0:                                   # 圆
        yy, xx = np.mgrid[:size, :size]
        m = (xx - x)**2 + (yy - y)**2 < 10**2
        img[m], mask[m] = 1.0, 1
    else:                                           # 方
        img[y:y+16, x:x+16] = 1
        mask[y:y+16, x:x+16] = 1
    return img, mask

pairs = [make_pair() for _ in range(400)]
X = torch.tensor([p[0] for p in pairs], dtype=torch.float32).unsqueeze(1).to(device)
Y = torch.tensor([p[1] for p in pairs], dtype=torch.float32).unsqueeze(1).to(device)

# ---- MiniU-Net：麻雀虽小，五脏俱全 ----
class MiniUNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = nn.Sequential(nn.Conv2d(1, 8, 3, padding=1), nn.ReLU())       # 64x64
        self.down = nn.Sequential(nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(),
                                  nn.MaxPool2d(2))                                # 32x32
        self.up   = nn.ConvTranspose2d(16, 8, 2, stride=2)                        # 回到 64x64
        self.out  = nn.Conv2d(8 + 8, 1, 1)            # 编码特征 + 跳线特征 -> 每像素一个分数
    def forward(self, x):
        s1 = self.enc(x)                              # 浅层细节
        s2 = self.down(s1)                            # 深层语义
        u  = self.up(s2)
        return self.out(torch.cat([u, s1], dim=1))    # 跳线拼接：语义+细节

model = MiniUNet().to(device)
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = nn.BCEWithLogitsLoss()                      # 每个像素独立的二分类损失

for step in range(1500):
    idx = torch.randint(0, len(X), (32,))
    opt.zero_grad()
    loss = loss_fn(model(X[idx]), Y[idx])
    loss.backward(); opt.step()
    if step % 300 == 0:
        print(f"step {step}: loss={loss.item():.4f}")

# ---- 看效果 ----
model.eval()
with torch.no_grad():
    pred = (model(X[:3]) > 0).float().cpu()
fig, axes = plt.subplots(3, 3, figsize=(8, 8))
for i in range(3):
    for j, im in enumerate([X[i, 0].cpu(), Y[i, 0].cpu(), pred[i, 0]]):
        axes[i, j].imshow(im, cmap="gray"); axes[i, j].axis("off")
axes[0, 0].set_title("输入"); axes[0, 1].set_title("真实掩码"); axes[0, 2].set_title("小视预测")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch13_unet_result.png", dpi=120)
plt.show()      # 预测掩码与真实掩码几乎一致

```

**运行后你会看到**：模型输出的掩码图轮廓干净、位置准确。注意最后那个 `Conv2d(…, 1, 1)` 的含义：**它对每一个像素位置都输出一个分数**——"你是形状的概率"，这就是像素级分类。

> 📐 **数学视角**：`BCEWithLogitsLoss` 是逐像素二元交叉熵：
> $$L=-\frac{1}{HW}\sum_{i,j}\Big[y_{ij}\log p_{ij}+(1-y_{ij})\log(1-p_{ij})\Big],\qquad p_{ij}=\sigma(z_{ij})$$
> 掩码质量则常用像素版 IoU：$\mathrm{IoU}=\dfrac{|P\cap Y|}{|P\cup Y|}$——第 12 章检测框的那个公式，在像素集合上的重演。
> 📐 **姊妹指标 Dice**：$\mathrm{Dice}=\frac{2|P\cap Y|}{|P|+|Y|}$——与 IoU 单调等价（$\mathrm{IoU}=\frac{\mathrm{Dice}}{2-\mathrm{Dice}}$），梯度性质更平滑，医学分割论文偏爱它。**手算**：预测与真值各 30 像素、重叠 24 → $\mathrm{IoU}=24/36\approx0.67$，$\mathrm{Dice}=48/60=0.8$。


## 13.3 图像抠图：把"分割"变成生产力

> 🎨 **配图 13-3《抠图与 Alpha》** → 保存为 `figures/ch13_matting.png`（16:9）  建议后期加标注
>
> **画面**：左边一张"像素完美分割"的图，旁边浮出一个带羽化半透明边缘的蒙版图层（边缘呈渐变的半透明，像洋葱皮）；中间一道混合滑块旋钮；右边同一主体被合成到一片海滩新背景上，主体边缘自然融合。半透明蒙版用橙色描边强调。
> **Prompt**：`左右两张画面中间一个混合滑块旋钮，左侧一张分割好的主体图旁边浮出一张边缘呈渐变半透明的蒙版图层用橙色描边强调，右侧同一主体被合成到海滩新背景上且边缘自然融合` +【统一风格】  建议后期加标注（原图 / alpha 蒙版 / 合成结果）

影视抠像的专业叫法是**图像抠图（image matting）**：它比分割更进一步——头发丝、玻璃这类"半透明边界"不是非 0 即 1，而是一个 0~1 的**透明度 α**。合成公式一行：

```python
# 拿 12.2 预测的掩码玩一次合成：把形状贴到"海边"
fg = X[0, 0].cpu().numpy()
alpha = pred[0, 0].numpy()[:, :, None]                 # 0~1 的透明度
bg = np.zeros((*fg.shape, 3)); bg[:] = [0.3, 0.6, 0.9] # 蓝色海景背景
composite = fg[:, :, None] * alpha + bg * (1 - alpha)  # 前景×α + 背景×(1-α)
plt.imshow(composite); plt.axis("off")
plt.savefig("runs/ch13_matting.png", dpi=120)
```

把 `alpha` 换成精确的头发丝级蒙版，就是"一键换背景"App 的核心。工业级抠图会在分割之上再预测精细的 α 通道（soft matting），思想一脉相承。

> **到这一步，我们知道了**：分割是抠图的地基，α 透明度是抠图的灵魂。下一节请出工业级的现成模型。

## 13.4 工业级体验：DeepLab 一行调用

还是拿 `code/imgs/kun.png` 来演示（首次运行会自动下载约 1.6 亿参数的预训练权重）：

# 第 13 章 语义分割实战：U-Net 与图像抠图

> **第三阶段 · 项目实战** ｜ 对应路线图：9. 语义分割 ｜ 预计 4 小时 ｜ 本章代码：`code/ch13_segment.py` ｜ 依赖：`torch`、`torchvision`、`matplotlib`、`Pillow`

## 本章目标

- 理解语义分割：**给每个像素发一张"身份证"**。
- 掌握"编码器-解码器"结构，搭出你的第一个 **U-Net**。
- 在合成数据上训练 MiniU-Net，并亲手完成一次**图像抠图**。
- 体验工业级预训练分割模型。

边界框是"方的"，但猫有尾巴、人有发梢。想要像素级的精准——自动驾驶判断"路到哪儿为止"、影视抠像、医疗肿瘤勾边——都需要**语义分割**。

---

本章三步：先分清三种"颗粒度"（13.1）→ 亲手训练一个 MiniU-Net（13.2）→ 把它变成生产力：抠图与工业级模型（13.3–13.4）。

## 13.1 分类、检测、分割：三种颗粒度

> 🎨 **配图 13-1《颗粒度三部曲》** → 保存为 `figures/ch13_granularity.png`（16:9）  建议后期加标注
>
> **画面**：三格并排，都是同一张"沙发上的猫"简笔画：第一格整幅图外框一个大框、右上角一个小猫图标（分类）；第二格猫身上一个框、沙发身上一个框（检测）；第三格猫的每个像素被涂成蓝色、沙发像素被涂成绿色、背景白色（分割），第三格用橙色描边强调。
> **Prompt**：`三格并排的同一张简笔画"沙发上的猫"：第一格整幅图套一个大矩形框右上角一个小猫图标，第二格猫和沙发身上各套一个矩形框，第三格猫的身体像素被涂成蓝色沙发像素被涂成绿色背景留白且整格用橙色描边` +【统一风格】  建议后期加标注（分类 / 检测 / 分割）

分割模型的输出是与原图同尺寸的"类别图"（mask）。实现它的经典结构是**编码器-解码器**：

- **编码器**：一层层卷积+池化（第 3 章那套），把图压缩成"浓缩理解"——知道有什么。
- **解码器**：再一层层放大回来，同时用编码器各层的"跳线"补充细节——知道在哪。

最著名的便是 U-Net——因为整个结构画出来像一个大写的 U。

> 🎨 **配图 13-2《U-Net：下潜与上浮》** → 保存为 `figures/ch13_unet.png`（16:9）  建议后期加标注
>
> **画面**：一个巨大的 U 形流程：左侧一串从大到小的方块沿斜坡下行（编码器，标着下潜），U 形底部是最小的方块，右侧一串从小到大的方块沿斜坡上行（解码器，标着上浮），U 的两臂之间有多条水平虚线"跳线"连接对应深度的方块（跳线用橙色虚线强调），最右端输出一张与输入同尺寸的着色掩码图。
> **Prompt**：`一个巨大的U形流程图，左侧一串从大到小的蓝色方块沿斜坡下行，底部一个最小方块，右侧一串从小到大的方块上行，两臂之间多条橙色水平虚线连接对应深度的方块，右端输出一张与输入同尺寸的彩色掩码图` +【统一风格】  建议后期加标注（编码器 / 解码器 / 跳跃连接）

## 13.2 动手：造分割数据 + 训练 MiniU-Net

```python
"""ch13_segment.py —— 小视的像素级视力"""
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")
rng = np.random.default_rng(0)

# ---- 合成数据：64x64 画布上随机放一个形状，掩码=形状所在像素 ----
def make_pair(size=64):
    img = rng.random((size, size)) * 0.3
    mask = np.zeros((size, size))
    kind = rng.integers(2)
    x, y = rng.integers(12, size-24), rng.integers(12, size-24)
    if kind == 0:                                   # 圆
        yy, xx = np.mgrid[:size, :size]
        m = (xx - x)**2 + (yy - y)**2 < 10**2
        img[m], mask[m] = 1.0, 1
    else:                                           # 方
        img[y:y+16, x:x+16] = 1
        mask[y:y+16, x:x+16] = 1
    return img, mask

pairs = [make_pair() for _ in range(400)]
X = torch.tensor([p[0] for p in pairs], dtype=torch.float32).unsqueeze(1).to(device)
Y = torch.tensor([p[1] for p in pairs], dtype=torch.float32).unsqueeze(1).to(device)

# ---- MiniU-Net：麻雀虽小，五脏俱全 ----
class MiniUNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = nn.Sequential(nn.Conv2d(1, 8, 3, padding=1), nn.ReLU())       # 64x64
        self.down = nn.Sequential(nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(),
                                  nn.MaxPool2d(2))                                # 32x32
        self.up   = nn.ConvTranspose2d(16, 8, 2, stride=2)                        # 回到 64x64
        self.out  = nn.Conv2d(8 + 8, 1, 1)            # 编码特征 + 跳线特征 -> 每像素一个分数
    def forward(self, x):
        s1 = self.enc(x)                              # 浅层细节
        s2 = self.down(s1)                            # 深层语义
        u  = self.up(s2)
        return self.out(torch.cat([u, s1], dim=1))    # 跳线拼接：语义+细节

model = MiniUNet().to(device)
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = nn.BCEWithLogitsLoss()                      # 每个像素独立的二分类损失

for step in range(1500):
    idx = torch.randint(0, len(X), (32,))
    opt.zero_grad()
    loss = loss_fn(model(X[idx]), Y[idx])
    loss.backward(); opt.step()
    if step % 300 == 0:
        print(f"step {step}: loss={loss.item():.4f}")

# ---- 看效果 ----
model.eval()
with torch.no_grad():
    pred = (model(X[:3]) > 0).float().cpu()
fig, axes = plt.subplots(3, 3, figsize=(8, 8))
for i in range(3):
    for j, im in enumerate([X[i, 0].cpu(), Y[i, 0].cpu(), pred[i, 0]]):
        axes[i, j].imshow(im, cmap="gray"); axes[i, j].axis("off")
axes[0, 0].set_title("输入"); axes[0, 1].set_title("真实掩码"); axes[0, 2].set_title("小视预测")
plt.savefig("runs/ch13_unet_result.png", dpi=120)
plt.show()      # 预测掩码与真实掩码几乎一致
```

逐行看一遍：`self.down(s1)` 把 64×64 压到 32×32（编码器看整体）；`self.up(s2)` 再放大回来（解码器补细节）；`torch.cat([u, s1], dim=1)` 是**跳跃连接**——把浅层边缘细节直接补给深层，掩码边缘才锐利。

**运行后你会看到**：模型输出的掩码图轮廓干净、位置准确。注意最后那个 `Conv2d(…, 1, 1)` 的含义：**它对每一个像素位置都输出一个分数**——"你是形状的概率"，这就是像素级分类。

> 📐 **数学视角**：`BCEWithLogitsLoss` 是逐像素二元交叉熵：
> $$L=-\frac{1}{HW}\sum_{i,j}\Big[y_{ij}\log p_{ij}+(1-y_{ij})\log(1-p_{ij})\Big],\qquad p_{ij}=\sigma(z_{ij})$$
> 掩码质量则常用像素版 IoU：$\mathrm{IoU}=\dfrac{|P\cap Y|}{|P\cup Y|}$——第 12 章检测框的那个公式，在像素集合上的重演。
> 📐 **姊妹指标 Dice**：$\mathrm{Dice}=\frac{2|P\cap Y|}{|P|+|Y|}$——与 IoU 单调等价（$\mathrm{IoU}=\frac{\mathrm{Dice}}{2-\mathrm{Dice}}$），梯度性质更平滑，医学分割论文偏爱它。**手算**：预测与真值各 30 像素、重叠 24 → $\mathrm{IoU}=24/36\approx0.67$，$\mathrm{Dice}=48/60=0.8$。


## 13.3 图像抠图：把"分割"变成生产力

> 🎨 **配图 13-3《抠图与 Alpha》** → 保存为 `figures/ch13_matting.png`（16:9）  建议后期加标注
>
> **画面**：左边一张"像素完美分割"的图，旁边浮出一个带羽化半透明边缘的蒙版图层（边缘呈渐变的半透明，像洋葱皮）；中间一道混合滑块旋钮；右边同一主体被合成到一片海滩新背景上，主体边缘自然融合。半透明蒙版用橙色描边强调。
> **Prompt**：`左右两张画面中间一个混合滑块旋钮，左侧一张分割好的主体图旁边浮出一张边缘呈渐变半透明的蒙版图层用橙色描边强调，右侧同一主体被合成到海滩新背景上且边缘自然融合` +【统一风格】  建议后期加标注（原图 / alpha 蒙版 / 合成结果）

影视抠像的专业叫法是**图像抠图（image matting）**：它比分割更进一步——头发丝、玻璃这类"半透明边界"不是非 0 即 1，而是一个 0~1 的**透明度 α**。合成公式一行：

```python
# 拿 12.2 预测的掩码玩一次合成：把形状贴到"海边"
fg = X[0, 0].cpu().numpy()
alpha = pred[0, 0].numpy()[:, :, None]                 # 0~1 的透明度
bg = np.zeros((*fg.shape, 3)); bg[:] = [0.3, 0.6, 0.9] # 蓝色海景背景
composite = fg[:, :, None] * alpha + bg * (1 - alpha)  # 前景×α + 背景×(1-α)
plt.imshow(composite); plt.axis("off")
plt.savefig("runs/ch13_matting.png", dpi=120)
```

把 `alpha` 换成精确的头发丝级蒙版，就是"一键换背景"App 的核心。工业级抠图会在分割之上再预测精细的 α 通道（soft matting），思想一脉相承。

> **到这一步，我们知道了**：分割是抠图的地基，α 透明度是抠图的灵魂。下一节请出工业级的现成模型。

## 13.4 工业级体验：DeepLab 一行调用

还是拿 `code/imgs/kun.png` 来演示（首次运行会自动下载约 1.6 亿参数的预训练权重）：

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt
import torch
from torchvision.models.segmentation import deeplabv3_resnet50, DeepLabV3_ResNet50_Weights

weights = DeepLabV3_ResNet50_Weights.DEFAULT            # 首次运行自动下载权重
model = deeplabv3_resnet50(weights=weights).eval()

bgr = cv2.imread("code/imgs/kun.png")
h, w = bgr.shape[:2]
scale = 480 / max(h, w)
rgb = cv2.cvtColor(cv2.resize(bgr, (int(w*scale), int(h*scale))),
                   cv2.COLOR_BGR2RGB)

# 预处理：缩放 -> BGR 转 RGB -> /255 -> 按均值方差归一化（ImageNet 口味）
x = cv2.resize(rgb, (520, 520))[:, :, ::-1].astype(np.float32) / 255.0
x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).astype(np.float32)
x = torch.from_numpy(x).permute(2, 0, 1).unsqueeze(0)   # (1, 3, 520, 520)

with torch.no_grad():
    out = model(x)["out"]                               # (1, 21, 520, 520) PASCAL 21 类
mask = out.argmax(1)[0].numpy().astype(np.uint8)
mask = cv2.resize(mask, (rgb.shape[1], rgb.shape[0]),
                  interpolation=cv2.INTER_NEAREST)      # 缩回原图尺寸

person = (mask == 15).astype(np.float32)                # PASCAL 里 15 = "人"
m3 = np.dstack([person] * 3)
overlay = (rgb * (1 - m3 * 0.55)
           + np.array([230., 90., 30.]) * m3 * 0.55).astype(np.uint8)

fig, axes = plt.subplots(1, 2, figsize=(11, 5.5))
axes[0].imshow(rgb);     axes[0].set_title("before")
axes[1].imshow(overlay); axes[1].set_title("after: DeepLab person")
for a in axes: a.axis("off")
plt.savefig("figures/ch13_kun_deeplab.png", dpi=120)
plt.show()
print("人物像素占比:", (person > 0).mean())
```

![kun.png 语义分割前后对比](../figures/ch13_kun_deeplab.png)

**运行后你会看到**：右图里整个人物被橙色覆盖、背景保持原样——DeepLab 在这张图上把约 1/4 的像素判为"人"。它是怎么"白嫖"到这么强的？答案是站在 ImageNet 与 COCO 的肩膀上，这就是第 19 章《迁移学习》的主题。

> **到这一步，我们知道了**：从手造 MiniU-Net 到一行调用 DeepLab，分割任务的两条路——自己训练与站在巨人肩上——都走通了。

> **到这一步，我们知道了**：从手造 MiniU-Net 到一行调用 DeepLab，分割任务的两条路——自己训练与站在巨人肩上——都走通了。

## 本章知识卡：任务与经典方案

### 延伸：从 DeepLab 到 SAM

DeepLab（2018）之后，分割领域发生了两次范式转变：

**实例分割**：语义分割只回答"这个像素属于'人'这个类"，不区分"是哪个人"。**Mask R-CNN**（2017）在 Faster R-CNN 的检测框内再预测一个掩码，实现了"每个物体一个掩码"——这就是实例分割。**全景分割**（Panoptic Segmentation）则把语义分割（"天、路、建筑"）和实例分割（"这个人和那个人"）统一到一个输出里。

**SAM（Segment Anything Model, 2023）**：Meta 用 11 亿张掩码训练的"分割基础模型"。它的革命性在于**可提示性（promptable）**——你给它一个点、一个框、甚至一段文字，它就返回一个精确的掩码。不需要训练、不需要标注，**零样本**就能分割它从未见过的物体。

SAM 的架构是我们已学过的三件套的组合：

| 组件 | 作用 | 对应章节 |
|------|------|---------|
| 图像编码器 | ViT 提取全局特征 | 第 21 章 |
| 提示编码器 | 把点/框/文字编码成 token | 第 20 章 |
| 掩码解码器 | 轻量注意力输出掩码 | 第 19 章 |

:::tip 分割的三个"颗粒度"
**语义分割**（每个像素属于哪个类）→ **实例分割**（每个物体一个掩码）→ **全景分割**（两者合体：背景用语义、前景用实例）。SAM 本质是"类无关的实例分割"——它不告诉你"这是猫"，只告诉你"这是一个独立物体的边界"。
:::

| 项目 | 内容 |
|------|------|
| 任务 | 语义分割、图像抠图（matting） |
| 经典模型 | 编码器-解码器、U-Net、DeepLab |
| 关键技术 | 跳跃连接、转置卷积上采样、逐像素分类、Alpha 透明度合成 |

## Roadmap 打卡

- [ ] 13.1 理解分割与"编码器-解码器"结构
- [ ] 13.2 造一个带掩码的合成数据集
- [ ] 13.3 训练你的第一个 MiniU-Net
- [ ] 13.4 体验预训练分割模型 + 完成一次"抠图"

## 练习

1. 在 `make_pair` 里加第三种形状（三角形），`out` 层改成 3 通道输出 + `CrossEntropyLoss`（提示：掩码变成 0/1/2 的类别图）。
2. 把跳线 `torch.cat([u, s1])` 删掉直接 `self.out(u)`，掩码的边缘质量如何变化？（亲自感受跳跃连接的价值）
3. （思考）抠图和分割的区别是什么？为什么头发丝必须用 α 透明度而不能硬分类？

## 下章预告

静态图像之外，世界是流动的。下一章：视频理解——帧差、光流，以及把第 5 章的 RNN 接上 CNN 的经典组合。

```

![kun.png 语义分割前后对比](../figures/ch13_kun_deeplab.png)

**运行后你会看到**：右图里整个人物被橙色覆盖、背景保持原样——DeepLab 在这张图上把约 1/4 的像素判为"人"。它是怎么"白嫖"到这么强的？答案是站在 ImageNet 与 COCO 的肩膀上，这就是第 19 章《迁移学习》的主题。

> **到这一步，我们知道了**：从手造 MiniU-Net 到一行调用 DeepLab，分割任务的两条路——自己训练与站在巨人肩上——都走通了。

> **到这一步，我们知道了**：从手造 MiniU-Net 到一行调用 DeepLab，分割任务的两条路——自己训练与站在巨人肩上——都走通了。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 语义分割、图像抠图（matting） |
| 经典模型 | 编码器-解码器、U-Net、DeepLab |
| 关键技术 | 跳跃连接、转置卷积上采样、逐像素分类、Alpha 透明度合成 |

## Roadmap 打卡

- [ ] 13.1 理解分割与"编码器-解码器"结构
- [ ] 13.2 造一个带掩码的合成数据集
- [ ] 13.3 训练你的第一个 MiniU-Net
- [ ] 13.4 体验预训练分割模型 + 完成一次"抠图"

## 练习

1. 在 `make_pair` 里加第三种形状（三角形），`out` 层改成 3 通道输出 + `CrossEntropyLoss`（提示：掩码变成 0/1/2 的类别图）。
2. 把跳线 `torch.cat([u, s1])` 删掉直接 `self.out(u)`，掩码的边缘质量如何变化？（亲自感受跳跃连接的价值）
3. （思考）抠图和分割的区别是什么？为什么头发丝必须用 α 透明度而不能硬分类？

## 下章预告

静态图像之外，世界是流动的。下一章：视频理解——帧差、光流，以及把第 5 章的 RNN 接上 CNN 的经典组合。
