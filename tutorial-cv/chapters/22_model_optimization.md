# 第 22 章 模型优化、加速与压缩

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：20. 模型优化加速压缩剪枝（含 18. 知识蒸馏）｜ 预计 3 小时 ｜ 本章代码：`code/ch22_compress.py` ｜ 依赖：第 11 章 `checkpoints/cifarnet_best.pt`；可选：`onnx`、`onnxruntime`、`onnxscript`

## 本章目标

- 学会统计**参数量与模型体积**——优化的第一课是"知道自己有多胖"。
- 动手**剪枝**与**量化**，把模型压小、跑快。
- 理解**知识蒸馏**：大师压缩成教材，学生学教材。
- 把模型导出为 **ONNX**，用推理引擎加速部署。

模型如今越来越强，但身价也不菲：动辄上亿参数的模型，手机跑不动、云端烧不起。**模型压缩**研究的就是：怎么把模型瘦身 4~10 倍，而精度几乎不掉。这四板斧——剪枝、量化、蒸馏、加速部署——是所有大厂落地 AI 的日常操作。

本章四板斧：先体检（参数量与体积，22.1）→ 剪枝（22.2）→ 量化（22.3）→ 蒸馏（22.4）→ 导出 ONNX 上路（22.5）。

---

## 22.1 先体检：模型有多胖？

```python
"""ch22_compress.py —— 模型瘦身计划"""
import io, time
import torch
import torch.nn as nn
import sys; sys.path.append("code/recognition")
from model import CifarNet

model = CifarNet()
model.load_state_dict(torch.load("checkpoints/cifarnet_best.pt", map_location="cpu"))
model.eval()

def model_size(m):
    buf = io.BytesIO(); torch.save(m.state_dict(), buf)
    return buf.getbuffer().nbytes / 1e6        # MB

def quick_accuracy(m, n_batches=20):
    from torchvision import datasets, transforms
    tf = transforms.ToTensor()
    test = datasets.CIFAR10("data", train=False, transform=tf)
    loader = torch.utils.data.DataLoader(test, batch_size=256)
    correct = total = 0
    with torch.no_grad():
        for i, (x, y) in enumerate(loader):
            if i >= n_batches: break
            correct += (m(x).argmax(1) == y).sum().item(); total += len(y)
    return correct / total

n_params = sum(p.numel() for p in model.parameters())
print(f"参数量: {n_params/1e6:.2f}M  体积: {model_size(model):.2f}MB  精度: {quick_accuracy(model):.2%}")
```

## 22.2 剪枝：剪掉不重要的连接

> 🎨 **配图 22-1《剪刀与稀疏网络》** → 保存为 `figures/ch22_pruning.png`（16:9）  建议后期加标注
>
> **画面**：左侧一张浓密的网状连线图（层与层之间连线密密麻麻），其中许多连线画成暗淡的灰色、少数连线粗亮；一把大剪刀正在剪断几条最暗淡的线，剪断处有小小的橙色闪光；右侧同一张网但暗线已消失、整体清爽稀疏，角落一个 50% 的圆形徽章。
> **Prompt**：`左侧一张浓密的层间网状连线图，多数连线暗淡灰色少数粗亮，一把大剪刀正在剪断最暗的几条连线并有橙色小闪光，右侧同一张网但暗线已消失显得清爽稀疏` +【统一风格】  建议后期加标注（剪枝前 / 剪掉权重接近 0 的连接 / 剪枝后）

观察：训练好的网络里大量权重接近 0——它们对输出几乎没有贡献。**剪枝**就是把"贡献最小"的权重置零（按 |权重| 大小排序，剪掉最不重要的一批）。极端情况下网络可剪掉 90% 的连接而精度只掉一两个点：

```python
from torch.nn.utils import prune

conv = model.features[0]                          # 第一层卷积
prune.l1_unstructured(conv, name="weight", amount=0.5)   # 剪掉 |权重| 最小的 50%

sparsity = (conv.weight == 0).float().mean().item()
print(f"该层稀疏度: {sparsity:.0%}")

prune.remove(conv, "weight")          # 把剪枝结果固化成普通张量（后续量化需要）
print(f"剪枝后精度: {quick_accuracy(model):.2%}")   # 通常只掉一点点
```

逐行看一遍：`prune.l1_unstructured(conv, "weight", 0.5)` 按 |权重| 从小到大剪掉一半；`prune.remove` 把"掩码 + 原权重"固化成普通张量——不固化就无法继续量化。

:::tip 真正的加速
剪枝后权重是"稀疏"了，但普通硬件仍按稠密矩阵算——需要搭配稀疏计算库/专用芯片才能兑现速度。**剪枝的科研价值大，工程兑现常与量化组合使用。**
:::

## 22.3 量化：用更短的尺子量世界
## 22.3 量化：用更短的尺子量世界

> 🎨 **配图 22-2《量化的尺子》** → 保存为 `figures/ch22_quantize.png`（16:9）  建议后期加标注
>
> **画面**：左右对比：左边一把精细的刻度尺，密集刻度 0.01 格，正在测量一只齿轮（浮点 32 位，标着 4 字节）；右边一把粗疏的刻度尺，只有稀疏大格，测量同一个齿轮（整数 8 位，标着 1 字节），尺子下方齿轮形状基本不变、只有边缘轻微锯齿；右边用橙色描边并挂一个"体积 ÷4"的小徽章。
> **Prompt**：`左右两把测量同一只齿轮的刻度尺：左边刻度密集精细标注四字节，右边刻度粗疏稀少标注一字节且用橙色描边并挂一枚除以四的小徽章，齿轮形状基本一致只有边缘轻微锯齿` +【统一风格】  建议后期加标注（FP32 / INT8）

训练时用 32 位浮点（fp32）是为了梯度精细；**部署时往往 8 位整数（int8）就够**——体积直接除以 4，CPU 上的 int8 运算还更快。动态量化一行搞定：

```python
# Apple 芯片上没有 x86 的 fbgemm 引擎，先切到 qnnpack
if "qnnpack" in torch.backends.quantized.supported_engines:
    torch.backends.quantized.engine = "qnnpack"
q_model = torch.ao.quantization.quantize_dynamic(
    model, {nn.Linear}, dtype=torch.qint8)

print(f"量化后体积: {model_size(q_model):.2f}MB")      # 明显变小
print(f"量化后精度: {quick_accuracy(q_model):.2%}")     # 通常掉 1% 以内
```

**运行后你会看到**：模型轻了一截，精度几乎没动

**运行后你会看到**：模型轻了一截，精度几乎没动。

**大模型时代的压缩**：GPTQ（训练后逐层量化）、AWQ（激活感知量化）已把 70B 参数的 LLM 压缩到单张消费级显卡上运行。`torch.compile`（PyTorch 2.0+）则通过 JIT 编译加速推理，一行代码即可提速 30–200%。

**大模型时代的压缩**：GPTQ（训练后逐层量化）、AWQ（激活感知量化）已把 70B 参数的 LLM 压缩到单张消费级显卡上运行。`torch.compile`（PyTorch 2.0+）则通过 JIT 编译加速推理，一行代码即可提速 30–200%。。**"训练要精细，部署可粗糙"**——量化是性价比最高的压缩，从手机 App 到大模型服务端都在用。

> 📐 **数学视角**：线性量化 $x_q=\mathrm{clip}\big(\mathrm{round}(x/s)+z,\ 0,\ 255\big)$，反量化 $\hat x=s(x_q-z)$，缩放 $s=\frac{x_{max}-x_{min}}{255}$——fp32 的 4 字节变 int8 的 1 字节，体积正好 $\div4$。知识蒸馏让学生模仿温度软化后的教师分布：
> $$p_i^{(T)}=\frac{\exp(z_i/T)}{\sum_j\exp(z_j/T)},\qquad L=\alpha\,\mathrm{KL}\big(p^{(T)}_{\text{teacher}}\|p^{(T)}_{\text{student}}\big)+(1-\alpha)\,\mathrm{CE}(y,p_{\text{student}})$$
> $T>1$ 把 one-hot"烧"成软标签——猫 0.87、狗 0.10 的暗知识全在分母里。
剪枝后权重是"稀疏"了，但普通硬件仍按稠密矩阵算——需要搭配稀疏计算库/专用芯片才能兑现速度。**剪枝的科研价值大，工程兑现常与量化组合使用。**
:::

## 22.3 量化：用更短的尺子量世界

> 🎨 **配图 22-2《量化的尺子》** → 保存为 `figures/ch22_quantize.png`（16:9）  建议后期加标注
>
> **画面**：左右对比：左边一把精细的刻度尺，密集刻度 0.01 格，正在测量一只齿轮（浮点 32 位，标着 4 字节）；右边一把粗疏的刻度尺，只有稀疏大格，测量同一个齿轮（整数 8 位，标着 1 字节），尺子下方齿轮形状基本不变、只有边缘轻微锯齿；右边用橙色描边并挂一个"体积 ÷4"的小徽章。
> **Prompt**：`左右两把测量同一只齿轮的刻度尺：左边刻度密集精细标注四字节，右边刻度粗疏稀少标注一字节且用橙色描边并挂一枚除以四的小徽章，齿轮形状基本一致只有边缘轻微锯齿` +【统一风格】  建议后期加标注（FP32 / INT8）

训练时用 32 位浮点（fp32）是为了梯度精细；**部署时往往 8 位整数（int8）就够**——体积直接除以 4，CPU 上的 int8 运算还更快。动态量化一行搞定：

```python
# Apple 芯片上没有 x86 的 fbgemm 引擎，先切到 qnnpack
if "qnnpack" in torch.backends.quantized.supported_engines:
    torch.backends.quantized.engine = "qnnpack"
q_model = torch.ao.quantization.quantize_dynamic(
    model, {nn.Linear}, dtype=torch.qint8)

print(f"量化后体积: {model_size(q_model):.2f}MB")      # 明显变小
print(f"量化后精度: {quick_accuracy(q_model):.2%}")     # 通常掉 1% 以内
```

**运行后你会看到**：模型轻了一截，精度几乎没动。**"训练要精细，部署可粗糙"**——量化是性价比最高的压缩，从手机 App 到大模型服务端都在用。

> 📐 **数学视角**：线性量化 $x_q=\mathrm{clip}\big(\mathrm{round}(x/s)+z,\ 0,\ 255\big)$，反量化 $\hat x=s(x_q-z)$，缩放 $s=\frac{x_{max}-x_{min}}{255}$——fp32 的 4 字节变 int8 的 1 字节，体积正好 $\div4$。知识蒸馏让学生模仿温度软化后的教师分布：
> $$p_i^{(T)}=\frac{\exp(z_i/T)}{\sum_j\exp(z_j/T)},\qquad L=\alpha\,\mathrm{KL}\big(p^{(T)}_{\text{teacher}}\|p^{(T)}_{\text{student}}\big)+(1-\alpha)\,\mathrm{CE}(y,p_{\text{student}})$$
> $T>1$ 把 one-hot"烧"成软标签——猫 0.87、狗 0.10 的暗知识全在分母里。


## 22.4 知识蒸馏：把大师压缩成教材

> 🎨 **配图 22-3《大师与学生》** → 保存为 `figures/ch22_distill.png`（16:9）  建议后期加标注
>
> **画面**：左侧一头高大的发光大象（标着大师，身体是层状网络纹理），正对着一本发光的教材页吹气，教材里浮现出浓缩的知识图谱；右侧一只小象（标着学生）捧着同一本教材认真学习，头顶冒出小灯泡。教材用橙色描边强调。
> **Prompt**：`左侧一头高大的发光大象对着一本发光教材页吹气教材里浮现浓缩知识图谱，右侧一只小象捧着同一本教材认真学习头顶冒出小灯泡，教材用橙色描边` +【统一风格】  建议后期加标注（大模型教师 / 小模型学生 / 软标签）

**知识蒸馏**的思路更巧妙：不直接抄大师的"答案"（猫=1，狗=0 这种硬标签），而是让学生**模仿大师的"思考过程"**（软标签：猫 0.87、狗 0.10、浣熊 0.03）——后者包含"猫和狗有点像"这种丰富的暗知识。小模型从"教材"里学，往往比从原始标签学得更好：

```
学生损失 = α·(学生输出 与 老师软输出的差距) + (1-α)·(学生输出 与 真实标签的差距)
```

（第 19 章你已经会了全部零件：加载预训练大模型 = 老师，自建小模型 = 学生，训练循环照旧。完整实现留作练习。）

## 22.5 部署：导出 ONNX，换上竞速引擎

PyTorch 适合研究，部署界更爱 **ONNX**（开放神经网络交换格式）——把模型"翻译"成通用格式，交给专用推理引擎（如 onnxruntime）执行，速度和跨平台性都更好：

```python
# pip install onnx onnxruntime onnxscript
import numpy as np
dummy = torch.randn(1, 3, 32, 32)
torch.onnx.export(model, dummy, "checkpoints/cifarnet.onnx",
                  input_names=["image"], output_names=["logits"])   # logits = 未经 softmax 的原始得分（第 6 章的 z）

import onnxruntime as ort
sess = ort.InferenceSession("checkpoints/cifarnet.onnx")
x = np.random.randn(1, 3, 32, 32).astype(np.float32)

def bench(fn, n=200):
    t0 = time.time()
    for _ in range(n): fn()
    return (time.time() - t0) / n * 1000

print(f"PyTorch 推理: {bench(lambda: model(torch.from_numpy(x))):.2f} ms/张")
print(f"ONNX 引擎:    {bench(lambda: sess.run(None, {'image': x})):.2f} ms/张")
```

在生产环境里，这套"**训练（PyTorch）→ 压缩（量化/蒸馏）→ 导出（ONNX/TensorRT）→ 部署（服务器/手机/边缘盒）**"的流水线，就是模型从实验室走向亿级用户的最后一公里。

> 🎨 **配图 22-4《轻装上阵的小视》** → 保存为 `figures/ch22_xiaoshi_light.png`（1:1）
>
> **画面**：小视背上背着一个轻便的小背包，正轻盈地跃过一个山涧，身后地上留着一堆刚卸下的笨重铁箱（标着压缩前的旧装备），胸前的模块们都轻量化成纤薄芯片的样子，动作活泼有力，落点处有一面小旗。
> **Prompt**：`小机器人背着轻便小背包轻盈跃过山涧，身后地上留着一堆刚卸下的笨重铁箱，胸前模块都变成纤薄芯片的样子，落点处有一面小旗` +【统一风格】+【小视】

> **到这一步，我们知道了**：剪枝删连接、量化降精度、蒸馏传衣钵、ONNX 通用化——落地的最后一公里打通。第四阶段毕业！

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 模型落地：压缩、加速、部署 |
| 经典技术 | 剪枝（pruning）、量化（quantization）、知识蒸馏（distillation）、ONNX 导出 |
| 关键认识 | 训练要精细，部署可粗糙；体积÷4 常常精度几乎不掉 |

> **第四阶段毕业！** 概念、模型、实战、落地全部走完，只差最后一战——综合项目。

## Roadmap 打卡

- [ ] 22.1 统计参数量与模型体积
- [ ] 22.2 动手剪枝
- [ ] 22.3 动手量化
- [ ] 22.4 理解知识蒸馏
- [ ] 22.5 导出 ONNX 并对比推理速度

## 练习

1. 把剪枝 `amount` 从 0.1 试到 0.9，画出"稀疏度-精度"曲线，找出悬崖在哪。
2. 把量化应用到第 19 章的 ResNet-18（提示：`quantize_dynamic` 对卷积需用 `fx` 模式，先对 Linear 做即可），对比体积与精度。
3. （挑战·蒸馏）用第 11 章的 CifarNet 当老师，搭一个只有它 1/4 通道数的小网络当学生，用软标签（温度 T=4）训练，与硬标签直训对比。

## 下一章

一切就绪。终章：综合项目——用 CNN + DQN 复现"看像素玩游戏"的经典范式，并为全部课程做一次总复习。
