# 第 17 章 生成模型：从 GAN 到 VAE 与扩散模型

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：12. 生成对抗模型（扩展）｜ 预计 6 小时 ｜ 本章代码：`code/ch17_gan.py`、`code/ch17_vae.py`、`code/ch17_diffusion.py` ｜ 依赖：`torch`、`torchvision`、`matplotlib`

## 本章目标

- 理解**生成模型**与判别模型的区别。
- 掌握 GAN 的博弈思想，从零训练一个 GAN，**凭空生成手写数字**。
- 理解 **VAE** 的隐变量思想与重参数化技巧。
- 理解**扩散模型**的加噪-去噪框架，亲手实现一个可采样的极简版。
- 建立**生成模型谱系**：自回归 / VAE / GAN / 扩散，各自解决什么问题。

此前学过的模型都是"判别式"的——给图，打分。生成模型反其道而行：**没有图，造一张**。它是 AI 绘画、数字人、数据合成的共同祖先。本章沿历史主线学三大经典：GAN（互相欺骗）、VAE（压缩-重建）、扩散模型（学会去噪）。

本章路线：先看 GAN 的博弈思想并动手训练（17.1–17.3）→ 再学 VAE 的隐空间（17.4）与扩散模型（17.5）→ 最后把四大家族的谱系画成一张图（17.6）。

---

## 17.1 造假者与鉴宝师的军备竞赛

> 🎨 **配图 17-1《GAN 的两位主角》** → 保存为 `figures/ch17_gan_duo.png`（16:9）  建议后期加标注
>
> **画面**：左右两个角色：左边一个戴贝雷帽的机器人"画家"，调色盘上旋转着一团噪声漩涡，正往画架上落笔；右边一个戴单片眼镜的机器人"鉴宝师"，手持放大镜审视递来的画作，头顶有两个指示灯"真"（绿）和"假"（红）。画家到鉴宝师之间有一道递画的箭头，鉴宝师的放大镜反光用橙色点缀。
> **Prompt**：`左右两个机器人角色，左边戴贝雷帽的机器人画家拿着调色盘对画架落笔，右边戴单片眼镜的机器人鉴宝师举着放大镜审视画作，头顶有绿色真的指示灯和红色假的指示灯，一道递画箭头从画家指向鉴宝师` +【统一风格】  建议后期加标注（生成器 G / 判别器 D）

GAN（生成对抗网络）的设定是一场双人博弈：

- **生成器 G（造假者）**：输入一串随机噪声，输出一张"假图"，目标是**骗过 D**。
- **判别器 D（鉴宝师）**：输入一张图，输出"真（来自真实数据集）/假（G 造的）"的判断，目标是**不被骗**。

两人共同进化：D 越精明，G 被迫造假越逼真；G 越逼真，D 又得练出更毒的眼力。**纳什均衡出现在 G 的赝品与真迹无法区分的那一刻**——此时 G 已经学会了数据的分布。没人直接教 G 画画，"压力"就是它的老师。

> 📐 **数学视角**：原始博弈目标：
> $$\min_G\max_D\ V(D,G)=\mathbb{E}_{x\sim p_{data}}[\log D(x)]+\mathbb{E}_{z\sim p_z}[\log(1-D(G(z)))]$$
> $D$ 想两项都大（真图判 1、假图判 0），$G$ 想第二项小——"教 G 时标签全是 ones"就是把 $\log(1-D(G(z)))$ 换成更好优化的 $-\log D(G(z))$。
> 📐 **推导：最优判别器长什么样？** 固定 $G$，对目标函数逐点求导并令其为零：
> $$\frac{p_{data}(x)}{D(x)}=\frac{p_g(x)}{1-D(x)}\Longrightarrow D^*(x)=\frac{p_{data}(x)}{p_{data}(x)+p_g(x)}$$
> **读出两个结论**：①两分布重合时 $D^*=0.5$——鉴宝师只能瞎猜，这正是博弈的均衡点；②把 $D^*$ 代回目标，GAN 等价于最小化 $2\,\mathrm{JS}(p_{data}\|p_g)$（Jensen-Shannon 散度）——"让生成分布靠近真实分布"从此有了严格表述。


## 17.2 动手：从噪声里生成手写数字

> 🎨 **配图 17-2《GAN 的完整流水线》** → 保存为 `figures/ch17_gan_arch.png`（16:9）  建议后期加标注
>
> **画面**：从左到右的流程图：最左一团随机噪点（标着随机噪声），流入一个方块（生成器 G），出来一张模糊的手写数字图片；上方另一条支路是一叠清晰的手写数字图片（真实数据）；模糊图与真实图分别流入一个方块（判别器 D），D 伸出两个输出箭头："真"（绿色）与"假"（红色），其中"真/假"箭头用橙色强调。一条虚线回授箭头从 D 的判断绕回 G（"骗过它！"）。
> **Prompt**：`从左到右的流程图：最左一团随机噪点流入一个方块后输出一张模糊的手写数字图，上方一条支路是一叠清晰的手写数字图，两条支路分别流入一个判别方块，判别方块伸出绿色真和红色假两个输出箭头，还有一条虚线回授箭头绕回生成方块` +【统一风格】  建议后期加标注（噪声 z / 生成器 G / 真实样本 / 判别器 D / 真/假）

```python
"""ch17_gan.py —— 小视学画画"""
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
import matplotlib.pyplot as plt

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")

ds = datasets.MNIST("data", train=True, download=True,
                    transform=transforms.Compose([
                        transforms.ToTensor(),
                        transforms.Normalize((0.5,), (0.5,))]))   # 像素压到 [-1,1]
loader = DataLoader(ds, batch_size=128, shuffle=True, drop_last=True)

G = nn.Sequential(                     # 造假者：32 维噪声 -> 784 维"图片"
    nn.Linear(32, 128), nn.ReLU(),
    nn.Linear(128, 784), nn.Tanh()).to(device)
D = nn.Sequential(                     # 鉴宝师：784 维图片 -> 真假分数
    nn.Linear(784, 128), nn.LeakyReLU(0.2),
    nn.Linear(128, 1), nn.Sigmoid()).to(device)

optG = torch.optim.Adam(G.parameters(), lr=2e-4)
optD = torch.optim.Adam(D.parameters(), lr=2e-4)
bce = nn.BCELoss()

for epoch in range(10):
    for real, _ in loader:
        real = real.view(len(real), -1).to(device)
        # ── 第 1 步：教鉴宝师（D）认真假 ──
        optD.zero_grad()
        z = torch.randn(len(real), 32, device=device)
        lossD = (bce(D(real), torch.ones(len(real), 1, device=device))    # 真图->判"真"
               + bce(D(G(z).detach()), torch.zeros(len(real), 1, device=device)))  # 假图->判"假"
        lossD.backward(); optD.step()
        # ── 第 2 步：教造假者（G）骗人 ──
        optG.zero_grad()
        lossG = bce(D(G(z)), torch.ones(len(z), 1, device=device))  # 假图却盼着被判"真"
        lossG.backward(); optG.step()
    print(f"epoch {epoch}: D loss={lossD.item():.3f}  G loss={lossG.item():.3f}")
```

三个容易看漏的细节，全是 GAN 的灵魂：

1. `G(z).detach()`：教 D 时，别让错误也传给 G—— **D 的课不能上到别人头上**。
2. 教 G 时标签是 `ones`：**G 的目标就是把假图判成真**（骗过 D），它从 D 的判断里获得改进方向。
3. 两人轮流更新——**任何一方不能碾压对方**，一旦 D 太强（lossD≈0），G 得不到有效梯度，训练崩盘。

训练完，让小视交作业：

```python
G.eval()
z = torch.randn(16, 32, device=device)
with torch.no_grad():
    fakes = G(z).reshape(-1, 1, 28, 28).cpu()

fig, axes = plt.subplots(2, 8, figsize=(10, 3))
for ax, im in zip(axes.flat, fakes):
    ax.imshow((im[0] + 1) / 2, cmap="gray")    # 从 [-1,1] 映射回 [0,1]
    ax.axis("off")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch17_samples.png", dpi=120)
plt.show()
```

**运行后你会看到**：16 张前所未见的手写数字

逐行看一遍：训练循环逐行：`G(z).detach()` 是**教 D 时别让错误传给 G**；教 G 时标签用 `ones`——G 的目标就是把假图判成真；`lossD` 与 `lossG` 各自 `zero_grad/step`——两位选手轮流更新，谁也不能越权。——它们不在 MNIST 里的任何一张图上，却明显"是"手写数字。CPU 训练 10 个 epoch 即可看到成型的笔画（想更清晰：加 epoch、把 Linear 换成卷积层，就是 DCGAN）。

## 17.3 GAN 的脾气与它的时代

> 🎨 **配图 17-3《想象模块点亮》** → 保存为 `figures/ch17_xiaoshi_imagine.png`（1:1）
>
> **画面**：小视头顶上方漂浮着一团彩色的想象泡泡，泡泡里是几张模糊渐变清晰的手写数字图样，小视一只眼睛眨着，胸前插槽的"想象模块"泛着渐变的紫蓝色光，画架与调色盘小道具摆在脚边。
> **Prompt**：`小机器人头顶上方漂浮一团彩色想象泡泡，泡泡里是几张由模糊到清晰的手写数字图样，小机器人眨着一只眼，胸前插槽模块泛着渐变紫蓝色光，脚边摆着小画架和调色盘` +【统一风格】+【小视】

GAN 天才但难养，两个著名的脾气：

- **模式崩塌（mode collapse）**：G 发现某一种赝品能骗过 D，就摆烂只造这一种——你让它生成 0~9，它只会写"1"。药方包括给 D 喂多样样本、WGAN 改进损失等。
- **训练不稳**：两人博弈的天平随时可能翻。学习率、网络容量都要小心配平。

2014–2021 年是 GAN 的黄金时代（StyleGAN 的人脸生成惊艳世界），但它终究不是终点——接下来两节，我们看生成模型的另外两条大路线，最后在 17.6 节画出完整谱系。

## 17.4 VAE：把图像压进隐空间，再解压回来

> 🎨 **配图 17-4《VAE：瓶颈与隐空间插值》** → 保存为 `figures/ch17_vae.png`（16:9）  建议后期加标注
>
> **画面**：左侧一张数字图片流入编码器方块，压缩成隐空间中一个发光小球（瓶颈处画一个窄口沙漏），再经解码器方块还原成图片；隐空间是一条横轴，上面并排放着"十字"和"方块"两个光点，之间画出一条渐变的插值滑轨，滑轨中间的图样半十字半方块。
> **Prompt**：`左侧一张小图流入编码器方块经过一个窄口沙漏瓶颈变成隐空间轴上一个发光小球，再经解码器方块还原成图片，隐空间横轴上两个光点之间画一条渐变插值滑轨，中间的图样半十字半方块` +【统一风格】  建议后期加标注（编码器 / 隐空间 / 解码器）

VAE（变分自编码器）的思路是"压缩-重建"：**编码器**把图像压成一个低维隐向量 z，**解码器**再从 z 还原图像。为了让它学会"生成"而不只是"会背图"，它做了两件聪明事：

1. **让隐空间是连续的**：训练时从 z 的分布里**采样**（而不是取固定点），迫使相近的 z 解码出相近的图像——于是在隐空间里两点之间滑动，就能得到连续变形的"新样本"。
2. **重参数化技巧**：`z = μ + σ·ε`（ε 是随机噪声）——把"随机性"挪到网络输入之外，梯度就能正常回传。

> 📐 **数学视角**：VAE 最大化对数似然的变分下界（ELBO）：
> $$\log p(x)\ \ge\ \underbrace{\mathbb{E}_{q(z|x)}[\log p(x|z)]}_{\text{重建项}}-\underbrace{D_{\mathrm{KL}}\big(q(z|x)\,\|\,p(z)\big)}_{\text{正则项}}$$
> 代码里 `bce` 是重建项、`kld` 是正则项；重参数化 $z=\mu+\sigma\odot\epsilon,\ \epsilon\sim\mathcal{N}(0,I)$ 让"采样"变得可导。


```python
"""ch17_vae.py —— 最小 VAE：隐空间插值"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)
def make_sample(kind):
    img = rng.random((8, 8)) * 0.3
    if kind == 0:
        img[4, :] = 1; img[:, 4] = 1
    else:
        img[2:6, 2:6] = 1
    return img

X = torch.tensor([make_sample(k) for _ in range(300) for k in (0, 1)],
                 dtype=torch.float32).reshape(-1, 64)

class VAE(nn.Module):
    def __init__(self, z=2):
        super().__init__()
        self.enc    = nn.Sequential(nn.Linear(64, 32), nn.ReLU())
        self.mu     = nn.Linear(32, z)
        self.logvar = nn.Linear(32, z)
        self.dec    = nn.Sequential(nn.Linear(z, 32), nn.ReLU(),
                                    nn.Linear(32, 64), nn.Sigmoid())
    def forward(self, x):
        h = self.enc(x)
        mu, logvar = self.mu(h), self.logvar(h)
        zz = mu + torch.randn_like(mu) * (0.5 * logvar).exp()   # 重参数化
        return self.dec(zz), mu, logvar

vae = VAE()
opt = torch.optim.Adam(vae.parameters(), lr=1e-3)
for step in range(2000):
    x = X[torch.randint(0, len(X), (64,))]
    recon, mu, logvar = vae(x)
    bce = F.binary_cross_entropy(recon, x, reduction="sum") / len(x)  # 重建像不像
    kld = (-0.5 * (1 + logvar - mu**2 - logvar.exp()).sum(1)).mean()  # 隐空间要规整
    loss = bce + kld
    opt.zero_grad(); loss.backward(); opt.step()

# 隐空间插值：十字与方块之间连续变形
with torch.no_grad():
    a, b = X[0], X[1]
    za, zb = vae.mu(vae.enc(a)), vae.mu(vae.enc(b))
    fig, axes = plt.subplots(1, 8, figsize=(12, 2))
    for i, ax in enumerate(axes):
        t = i / 7
        ax.imshow(vae.dec(za * (1 - t) + zb * t).reshape(8, 8), cmap="gray")
        ax.axis("off")
    plt.savefig("runs/ch17_vae_interp.png", dpi=120)
    plt.show()
```

**运行后你会看到**：8 帧插值图从十字平滑过渡到方块——隐空间真的是"连续的形状空间"。VAE 的训练稳定（单一损失、不博弈），代价是生成结果偏模糊；它的遗产是**隐空间**这个概念——Stable Diffusion 正是在 VAE 的隐空间里做扩散。

## 17.5 扩散模型：学会"去噪"，就会生成

> 🎨 **配图 17-5《加噪与去噪的往返》** → 保存为 `figures/ch17_diffusion.png`（16:9）  建议后期加标注
>
> **画面**：一条水平渐变带：最左一张清晰数字图，向右经过 5 个逐渐模糊、噪点越来越多的中间态，最右是一团纯噪声；带子下方一个网络方块，一道反向长箭头从噪声端指回清晰图端，标着"学习去噪"；反向箭头用橙色强调。
> **Prompt**：`一条水平渐变带从左到右：清晰数字图经过五个越来越模糊的中间态到一团纯噪声，下方一个网络方块，一道橙色反向长箭头从噪声端指回清晰端表示学习去噪` +【统一风格】  建议后期加标注（前向加噪 / 神经网络 / 反向去噪）

扩散模型的思想简单到令人微笑：**教网络把"加过噪的图"还原回去；学会之后，从纯噪声开始反复去噪，就能"还原"出一张世界上不存在的图**。它的聪明之处在训练效率——前向加噪是固定的数学过程，**任意噪声等级的带噪样本都能一步算出**（不用真的一步步加）：

```
x_t = √ᾱ_t · x₀ + √(1-ᾱ_t) · ε        （ᾱ_t 是噪声调度的累积量，ε 是噪声）
```

网络的任务只有一个：看到 x_t 和时刻 t，预测 ε。我们用二维点云把整个 DDPM 写完（麻雀虽小，采样公式与 Stable Diffusion 同款）：

> 📐 **数学视角**：前向是固定的高斯扩散：
> $$q(x_t|x_{t-1})=\mathcal{N}\big(x_t;\sqrt{1-\beta_t}\,x_{t-1},\beta_tI\big)\Longrightarrow q(x_t|x_0)=\mathcal{N}\big(x_t;\sqrt{\bar\alpha_t}\,x_0,(1-\bar\alpha_t)I\big)$$
> 其中 $\bar\alpha_t=\prod_{s=1}^{t}(1-\beta_s)$（代码里的 `abar`）——所以**任意时刻的带噪样本都能一步算出**。训练损失惊人地简单：$L=\mathbb{E}\big[\|\epsilon-\epsilon_\theta(x_t,t)\|^2\big]$；采样按
> $$x_{t-1}=\frac{1}{\sqrt{\alpha_t}}\Big(x_t-\frac{1-\alpha_t}{\sqrt{1-\bar\alpha_t}}\,\epsilon_\theta\Big)+\sigma_t z$$
> 迭代——正是采样循环那五行。


```python
"""ch17_diffusion.py —— 极简 DDPM：从噪声生成点云"""
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

# ---------- 数据：二维"瑞士卷"点云 ----------
t = torch.rand(4096) * 1.5 * np.pi
data = torch.stack([t * torch.cos(t), t * torch.sin(t)], dim=1) / 5

# ---------- 前向调度 ----------
T = 50
betas  = torch.linspace(1e-4, 0.02, T)
alphas = 1 - betas
abar   = torch.cumprod(alphas, 0)                 # \bar{alpha}_t

net = nn.Sequential(nn.Linear(3, 64), nn.SiLU(),
                    nn.Linear(64, 64), nn.SiLU(),
                    nn.Linear(64, 2))             # 输入 (x, y, t) -> 预测噪声 (x, y)
opt = torch.optim.Adam(net.parameters(), lr=1e-3)

for step in range(6000):
    x0 = data[torch.randint(0, len(data), (256,))]
    tt = torch.randint(0, T, (256,))
    noise = torch.randn_like(x0)
    a = abar[tt].unsqueeze(1)
    xt = a.sqrt() * x0 + (1 - a).sqrt() * noise     # 一步加噪
    pred = net(torch.cat([xt, (tt / T).unsqueeze(1)], dim=1))
    loss = ((pred - noise) ** 2).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 1500 == 0:
        print(f"step {step}: 去噪损失={loss.item():.4f}")

# ---------- 反向采样：从纯噪声一步步去噪 ----------
x = torch.randn(1024, 2)
for t in reversed(range(T)):
    tt = torch.full((1024,), t)
    pred = net(torch.cat([x, (tt / T).unsqueeze(1)], dim=1))
    x = (x - (1 - alphas[t]) / (1 - abar[t]).sqrt() * pred) / alphas[t].sqrt()
    if t > 0:
        x = x + betas[t].sqrt() * torch.randn_like(x)

fig, axes = plt.subplots(1, 2, figsize=(8, 4))
axes[0].scatter(x[:, 0].detach(), x[:, 1].detach(), s=3)
axes[0].set_title("模型采样（从纯噪声生成）")
axes[1].scatter(data[:, 0], data[:, 1], s=3); axes[1].set_title("真实数据分布")
plt.savefig("runs/ch17_ddpm.png", dpi=120)
plt.show()
```

**运行后你会看到**：左边的采样点云长出了和右边真实数据同款的"卷"形——模型从纯噪声里"走"出了数据分布。把这里的 2 维点云换成"VAE 隐空间里的图像张量"、把小 MLP 换成 U-Net（第 13 章的编码器-解码器！），再加文字引导（CLIP，第 21 章），就是 Stable Diffusion 的完整骨架。

### 延伸：Stable Diffusion——把扩散搬进隐空间

DDPM 在像素空间做扩散，对 512×512 图像来说计算量巨大。**Latent Diffusion**（Stable Diffusion 的核心）的突破：先用 VAE（17.4）把图像压缩到 $\frac{1}{8}$ 分辨率的隐空间，**在隐空间里做扩散**，最后用 VAE 解码回像素——计算量降 64 倍。文本引导则通过**交叉注意力**（第 21 章）把 CLIP 文本 embedding 注入每层 UNet。

$$\epsilon_\theta(x_t, t, \underbrace{c_{\text{text}}}_{\text{CLIP 条件}}) \quad \text{替代} \quad \epsilon_\theta(x_t, t)$$

这个"三件套"（VAE 压缩 + U-Net 去噪 + CLIP 文本引导）就是 Stable Diffusion 的完整骨架。

## 17.6 生成模型谱系：一图看懂四大家族

| 家族 | 代表 | 核心思想 | 今天的位置 |
|------|------|---------|-----------|
| 自回归 | PixelRNN、DALL·E 一代 | 像"文字接龙"一样逐块生成 | 多模态大模型的生成路线 |
| VAE | VAE、VQ-VAE | 隐空间压缩重建 | 很少单独生成；隐空间骨干（SD 的 VAE） |
| GAN | GAN、StyleGAN | 对抗博弈 | 曾是王者；现多用于超分、细节润色 |
| 扩散 | DDPM、Stable Diffusion | 学习逐步去噪 | **当前文生图/文生视频的主流** |

四大家族没有绝对优劣：要稳定训练选 VAE/扩散，要高分辨率细节历史上靠 GAN，要多模态"接龙"看自回归。**它们共用的地基——CNN、编码器-解码器、注意力——你全部已经学过。**

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 图像生成 |
| 经典模型 | GAN（对抗博弈）、VAE（隐变量+重参数化）、DDPM/扩散（去噪生成）、自回归 |
| 关键技术 | 对抗损失、隐空间插值、噪声调度与一步加噪、 ancestral 采样 |
| 谱系记忆 | 稳定训练选 VAE/扩散，历史细节看 GAN，多模态接龙看自回归 |

## Roadmap 打卡

- [ ] 17.1 理解生成 vs 判别、对抗博弈思想
- [ ] 17.2 搭建生成器 G 与判别器 D
- [ ] 17.3 训练 GAN 生成手写数字
- [ ] 17.4 理解 VAE 的隐空间与重参数化，跑通隐空间插值
- [ ] 17.5 理解扩散模型框架，跑通极简 DDPM 采样
- [ ] 17.6 画出生成模型四大家族谱系

## 练习

1. 把 GAN 的噪声维度从 32 改成 4 和 256，生成质量与多样性如何变化？
2. 只训 D 不训 G（删掉第 2 步），20 个 epoch 后假图什么样？（体会"没有对手就退化"）
3. 把 VAE 的隐维度 z 从 2 改成 32，插值结果和重建质量分别怎么变？（隐空间变大：重建更好、插值更"跳跃"）
4. 把扩散模型的 T 从 50 改成 10，采样质量如何变化？（步数与质量的经典权衡）
5. （思考）模式崩塌时，D 的损失会怎么变化？为什么双方势均力敌反而是健康状态？

## 下章预告

判别、生成之外，CV 还有第三种任务：**决策**。下一章学习强化学习——Q-learning 与 DQN，看模型如何在没有标准答案、只有奖励的世界里学会做出好决策。
