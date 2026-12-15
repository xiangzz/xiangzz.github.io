# 第 16 章 可视化与理解：让模型自己解释

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：11. 可视化和理解 ｜ 预计 3 小时 ｜ 本章代码：`code/ch16_gradcam.py` ｜ 依赖：第 11 章训练好的 `checkpoints/cifarnet_best.pt`

## 本章目标

- 理解为什么需要**可解释性**：黑盒模型的信任危机。
- 亲手可视化卷积网络的**中间特征图**。
- 手写 **Grad-CAM**：让小视指出"我盯着哪里下的判断"。
-  **把 Grad-CAM 封装成 `explain()`，加进你的视觉工具箱**。

小视说"这是猫，置信度 72%"。你追问：凭什么？它答不上来，你也答不上来——**参数有百万个，没有一个人类能读**。医疗诊断、自动驾驶里，"凭什么"就是生死问题。

本章三步：先看网络的"草稿纸"——特征图（16.1）→ 手写 Grad-CAM 让它指认关键证据（16.2）→ 封装成 explain() 并认识它的安全镜像——对抗样本（16.3–16.4）。本章打开小视的脑窗。

---

## 16.1 中间特征图：网络的"草稿纸"

> 🎨 **配图 16-1《层层推理的草稿纸》** → 保存为 `figures/ch16_featuremaps.png`（16:9）  建议后期加标注
>
> **画面**：左侧一张猫照片，右侧按"由浅到深"排成三组小图阵列：第一组阵列里是许多边缘和线条的小图（第 1 层），第二组里是纹理和斑块小图（中间层），第三组里是几块模糊但明显对应猫头、猫耳位置的高亮团块（深层），三组之间有蓝色箭头递进，最后一组的猫头位置用橙色圈出。
> **Prompt**：`左侧一张猫照片，右侧排成三组由浅到深的小图阵列：第一组是许多边缘线条小图，第二组是纹理斑块小图，第三组是几块模糊的高亮团块且其中对应猫头位置的团块被橙色圈出，组与组之间有蓝色箭头` +【统一风格】  建议后期加标注（第 1 层 / 中间层 / 深层）

第 3 章讲过"层次特征"，现在亲眼验证：把某张图喂进网络，把每层卷积的输出（特征图）当成灰度图显示——浅层认边缘、深层认部件，一目了然。

```python
"""ch16_gradcam.py —— 打开小视的脑窗"""
import sys; sys.path.append("code/recognition")           # 借用第 11 章的模型
import torch, numpy as np
import matplotlib.pyplot as plt
from torchvision import datasets, transforms
from model import CifarNet

device = "cpu"
model = CifarNet()
model.load_state_dict(torch.load("checkpoints/cifarnet_best.pt", map_location=device))
model.eval()

# 取一张测试图（CIFAR-10 测试集第 0 张是一只猫）
tf = transforms.ToTensor()
test = datasets.CIFAR10("data", train=False, transform=tf)
img, label = test[0]

feats = {}
model.features[-2].register_forward_hook(                 # 挂在最后一个卷积块后
    lambda m, i, o: feats.update(a=o.detach()))
with torch.no_grad():
    model(img.unsqueeze(0))

acts = feats["a"][0]                                      # (128, 8, 8) 张特征图
fig, axes = plt.subplots(4, 8, figsize=(8, 4))
for i, ax in enumerate(axes.flat):
    ax.imshow(acts[i], cmap="viridis"); ax.axis("off")
fig.suptitle("网络最后一层的 32 张特征图：每张都是一个'探测器'的兴奋地图")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.savefig("runs/ch16_featuremaps.png", dpi=120)
plt.show()
```

**运行后你会看到**：128 张 8×8 的小地图，有的在猫耳朵位置亮、有的在背景亮——每个通道就是一个"特征探测器"的兴奋程度分布。

## 16.2 Grad-CAM：让它自己指认"关键证据"

> 🎨 **配图 16-2《Grad-CAM：证据热力图》** → 保存为 `figures/ch16_gradcam_idea.png`（16:9）  建议后期加标注
>
> **画面**：左侧一张猫照片，右侧同一张照片上叠着半透明的热力图：猫的脸部和耳朵区域呈红橙色高亮，背景呈蓝绿色低温，热力图边缘柔和渐变，照片上两只猫耳位置分别有一个小的橙色圆圈强调。
> **Prompt**：`左右两张相同的猫照片，右边那张上叠着半透明热力图，猫脸和耳朵区域呈红橙色高亮，背景呈蓝绿色低温，两耳位置有橙色小圆圈强调` +【统一风格】  建议后期加标注（原图 / Grad-CAM 热力图）

**Grad-CAM** 的思想极漂亮：想知道网络看重哪里？**先让它输出"猫"这个答案，再反过来问——"如果想让这个答案更确定，画面里哪些位置贡献最大？"** 数学上就是对"猫的得分"求梯度，梯度大的位置就是关键证据。

```python
feats, grads = {}, {}

def fwd_hook(m, i, o):
    feats["a"] = o
    o.retain_grad()                        # 请求保留该层输出的梯度

model.features[-2].register_forward_hook(fwd_hook)

x = img.unsqueeze(0)
score = model(x)[0, label]                 # "猫"这个类别的得分
model.zero_grad()
score.backward()

A = feats["a"].detach()[0]                 # (128, 8, 8) 特征图
w = feats["a"].grad[0].mean(dim=(1, 2))    # 每个通道的重要度（梯度全局平均）
cam = torch.relu((w[:, None, None] * A).sum(0))   # 加权求和 -> 热力图
cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

# 叠加显示
fig, axes = plt.subplots(1, 2, figsize=(6, 3))
axes[0].imshow(img.permute(1, 2, 0));            axes[0].set_title("输入")
axes[1].imshow(img.permute(1, 2, 0))
axes[1].imshow(cam.detach(), cmap="jet", alpha=0.5,
               extent=[0, 32, 32, 0]);            axes[1].set_title("Grad-CAM")
for a in axes: a.axis("off")
plt.savefig("runs/ch16_gradcam.png", dpi=150)
plt.show()
```

**运行后你会看到**：热力图的红区落在猫身上（尤其头部）。网络真的是"看着猫"才说是猫的——这一刻，黑盒裂开了一道缝

逐行看一遍：逐行看一遍：`register_forward_hook` 是装在 forward 路上的“窃听器”——不改模型代码就能截获中间特征；`o.retain_grad()` 让中间量的梯度不被释放；`w[:, None, None] * A` 把“通道重要度”乘回“空间激活”——加权热力图就这样叠出来。。

### 真图演示：换一张 CIFAR 之外的照片试试

Grad-CAM 不挑图片——拿一张 CIFAR-10 里根本不存在的照片（`code/imgs/kun.png`，一张"准备起舞"的人物照）同样能看：

![kun.png 的 Grad-CAM 前后对比](../figures/ch16_kun_gradcam.png)

```python
# 与 16.2 同款三件套，只是图换成真照片
import cv2
bgr = cv2.imread("code/imgs/kun.png")
small = cv2.cvtColor(cv2.resize(bgr, (32, 32)),
                     cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
x = torch.tensor(small).permute(2, 0, 1).unsqueeze(0)
x.requires_grad_(True)
pred = model(x)
pred[0].max().backward()                                  # 对"最自信的类"求梯度
# 后续与 Grad-CAM 相同：A、梯度全局平均、加权、ReLU、上采样叠加
```

**运行后你会看到**：热力图不再聚焦在某个物体上，而是散落在背景和衣角——这是一个非常有教育意义的失败案例：**CIFAR-10 里没有"跳舞的人"这个类，模型只能硬套它认识的 10 类，注意力自然无所适从**。Grad-CAM 把这种"域外的不安"直观地暴露了出来——这正是可解释性工具的第二个价值：不只验证模型，还帮我们发现"模型其实看不懂"。

> 📐 **数学视角**：Grad-CAM 三件套：
> $$\alpha_k=\frac{1}{HW}\sum_i\sum_j\frac{\partial y^c}{\partial A^k_{ij}},\qquad L^c=\mathrm{ReLU}\Big(\sum_k \alpha_k A^k\Big)$$
> $\alpha_k$ 是"第 $k$ 个通道对类别 $c$ 的投票权重"，$L^c$ 把投票落回空间位置。**FGSM 攻击**用同一个梯度反着用：$x'=x+\epsilon\,\mathrm{sign}\big(\nabla_x L(\theta,x,y)\big)$——扰动虽小（$\epsilon=0.03$），方向却是"专门为骗这个模型定制"的。
> 📐 **推导：为什么 sign 是最优扰动？** 把损失在 $x$ 附近一阶泰勒展开：$L(x+\delta)\approx L(x)+\nabla_x L^{\top}\delta$。要在约束 $\|\delta\|_\infty\le\epsilon$ 下让损失涨得最多，每个分量都应取"同号最大幅"——$\delta_i=\epsilon\cdot\mathrm{sign}\big((\nabla_x L)_i\big)$，这正是 FGSM。想更强就迭代着走（PGD：多步小步 FGSM + 每步投影回约束球）。


:::tip Grad-CAM 三行原理
权重 = 梯度（哪个通道对答案重要）→ 加权求和特征图（这些通道在哪里兴奋）→ ReLU（只留正贡献）。如果热力图和你的直觉不符，往往说明**模型学歪了**——这正是可解释性最实用的地方：抓"投机取巧"的模型（比如靠水印而不是病灶判断肺片的著名案例）。
:::

## 16.3 封装：为 VisionKit 添加 `explain()`

> 🎨 **配图 16-3《小视学会自我解释》** → 保存为 `figures/ch16_xiaoshi_explain.png`（1:1）
>
> **画面**：小视面前漂浮一张猫照片，它抬起一只机械手指向照片中猫头的位置，手指尖端有一道橙色聚光光束，头顶对话气泡里画着一个小小的热力图缩略图，胸前插槽里"自省模块"亮起蓝白双色光。
> **Prompt**：`小机器人面前漂浮一张猫照片，它抬起机械手指向照片中猫头位置，指尖有一道橙色聚光光束，头顶对话气泡里有一张小小的热力图缩略图，胸前插槽模块亮起蓝白双色光` +【统一风格】+【小视】

把 Grad-CAM 封装进第 11 章的工具箱（加到 `recognition/vision_kit.py` 里）：

```python
class VisionKit:  # 在第 11 章的 VisionKit 中新增方法
    def explain(self, image_path, target_label=None):
        """小视的自白：我盯着哪里下的判断"""
        from PIL import Image
        img = Image.open(image_path).convert("RGB").resize((32, 32))
        x = self.tf(img).unsqueeze(0).to(self.device)
        feats, grads = {}, {}

        def fwd(m, i, o):
            feats["a"] = o; o.retain_grad()

        h = self.model.features[-2].register_forward_hook(fwd)
        if target_label is None:
            with torch.no_grad():
                target_label = self.model(x).argmax(1).item()
        self.model.zero_grad()
        self.model(x)[0, target_label].backward()
        h.remove()

        w = feats["a"].grad[0].mean(dim=(1, 2))
        cam = torch.relu((w[:, None, None] * feats["a"].detach()[0]).sum(0))
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        name = self.LABELS_CN[target_label]
        return cam, f"🧠 我判断这是「{name}」，主要依据图中高亮区域。"
```

从此，模型的每次判断都自带"证据照片"。**能解释自己，是模型获得信任的第一步。**

## 16.4 对抗样本：为什么"可解释"关乎安全

> 🎨 **配图 16-4《一张图的两副面孔》** → 保存为 `figures/ch16_adversarial.png`（16:9）  建议后期加标注
>
> **画面**：左右两张几乎一样的熊猫照片，左张上方标签"熊猫"（正确）；右张表面叠着一层几乎不可见的细密噪点纹理，上方标签却是"长臂猿"（错误），标签旁一个橙色警示三角；两图之间一道细小的"噪声注入"箭头，箭头上写着极小的放大镜图标示意"扰动被放大才能看见"。
> **Prompt**：`左右两张几乎一样的熊猫照片，左张上方正确标签，右张表面叠着一层几乎不可见的细密噪点纹理上方却是错误标签并配一个橙色警示三角，两图之间一道细小的噪声注入箭头` +【统一风格】  建议后期加标注（原图 / +微小扰动 / 被误判）

理解模型"怎么想"还有一层安全意义。**对抗样本**指：对输入加上人眼几乎不可见的扰动，就能让网络彻底改口——经典的熊猫加一层特制噪声被认成长臂猿。构造它最简单的方法叫 **FGSM**，和 Grad-CAM 用的是同一个工具——梯度，只是方向相反：Grad-CAM 问"哪里支持答案"，FGSM 问"往哪个方向骗它"：

```python
"""ch16_fgsm.py —— 五行 FGSM 攻击（需要第 11 章的模型）"""
import torch
import torch.nn as nn
import sys; sys.path.append("code/recognition")
from model import CifarNet
from torchvision import datasets, transforms

model = CifarNet()
model.load_state_dict(torch.load("checkpoints/cifarnet_best.pt", map_location="cpu"))
model.eval()

tf = transforms.ToTensor()
img, label = datasets.CIFAR10("data", train=False, transform=tf)[0]
x = img.unsqueeze(0)
print("攻击前:", model(x).argmax().item())

x_adv = x.clone().requires_grad_(True)          # 对"输入"求导！
loss = nn.CrossEntropyLoss()(model(x_adv), torch.tensor([label]))
x_adv.retain_grad()
model.zero_grad(); loss.backward()

eps = 0.03
x_attacked = x + eps * x_adv.grad.sign()         # FGSM：沿梯度方向加一步
print("攻击后:", model(x_attacked).argmax().item())
```

**运行后你会看到**：仅仅 `eps=0.03` 的扰动，预测就翻转了。这对可解释性研究是重要提醒：**高置信度不等于可靠**，部署视觉系统（自动驾驶、安防）必须考虑对抗鲁棒性。防御思路（对抗训练、输入净化等）是进阶话题，先记住问题本身。

> **到这一步，我们知道了**：模型不再可信不可知——热力图能验证它、对抗样本能攻击它。下一章换一个视角：让模型学会"无中生有"。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 模型可解释性（调试、可信 AI、安全） |
| 经典方法 | 特征图可视化、Grad-CAM（类激活图）、FGSM 对抗攻击 |
| 关键技术 | 钩子（hook）、梯度加权、热力图叠加、输入梯度 |

## Roadmap 打卡

- [ ] 16.1 可视化卷积特征图
- [ ] 16.2 手写 Grad-CAM 类激活热力图
- [ ] 16.3 为 VisionKit 增加 explain() 解释功能
- [ ] 16.4 理解对抗样本，跑通五行 FGSM 攻击

## 练习

1. 对同一张图分别对"猫"和"狗"类别做 Grad-CAM，热力图位置有差异吗？
2. 故意喂一张完全不是 CIFAR-10 类别的图（比如一朵花），观察热力图和置信度——模型会"诚实地说不知道"吗？
3. （思考）如果模型靠背景（草地）识别狗，Grad-CAM 会怎么暴露它？这种发现对改进数据集有什么帮助？

## 下章预告

模型会看、会认、会解释了，但这一切都属于"判别式"模型。下一章换一个视角：**生成对抗模型**——让两个网络互相欺骗、共同进化，从噪声中凭空画出数字。
