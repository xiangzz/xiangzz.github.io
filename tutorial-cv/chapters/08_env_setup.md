# 第 8 章 深度学习环境搭建

> **第三阶段 · 项目实战** ｜ 对应路线图：6. 深度学习环境搭建 ｜ 预计 1.5 小时 ｜ 本章代码：`code/ch08_check_env.py`

## 本章目标

- 建立一个**独立、干净**的 Python 环境。
- 装好 PyTorch，并确认小视的算力设备（CPU / Apple 芯片 / NVIDIA 显卡）。
- 跑一次 **CPU vs 加速器** 的速度对比，直观感受"为什么要折腾环境"。
- 建立后面 15 章都会沿用的**项目目录规范**。

第二阶段我们用 NumPy 手搓一切——那是理解原理的必经之路，但速度感人。第三阶段开始换上工业工具 **PyTorch**：自动求导、GPU 加速、一行加载著名数据集。先把厨房盖好。

本章很短，四步走：配环境（8.1）→ 装 PyTorch（8.2）→ 通电测试（8.3）→ 定家规（8.4）。

---

## 8.1 为什么要"虚拟环境"？

> 🎨 **配图 8-1《深度学习厨房的三层架构》** → 保存为 `figures/ch08_stack.png`（16:9）  建议后期加标注
>
> **画面**：一个三层蛋糕式架构图，自下而上三层：最底层是一块发光的芯片图案（硬件加速器），中间层是一个大的齿轮组面板（PyTorch 框架），顶层是一个蟒蛇形状的圆环托着一个小代码窗口（Python 环境）。层与层之间用向上的支撑箭头连接，顶层有一只小机器人在窗口前忙碌。
> **Prompt**：`三层蛋糕式架构图，最底层一块发光的方形芯片，中间层一个齿轮组面板，顶层一个圆环托着一个小代码窗口，层与层之间有向上的支撑箭头，顶层窗口前站着一只小机器人` +【统一风格】+【小视】  建议后期加标注（硬件 / PyTorch / Python 虚拟环境）

你的电脑可能同时跑着很多 Python 项目，各项目依赖的库版本还互相冲突。**虚拟环境**给每个项目一个隔离的"独立厨房"：

```bash
# 方式 A：conda（推荐，能顺便管理 Python 版本）
conda create -n xiaoshi python=3.11
conda activate xiaoshi

# 方式 B：只有 Python 的话，用自带的 venv
python3 -m venv xiaoshi-env
source xiaoshi-env/bin/activate      # Windows: xiaoshi-env\Scripts\activate
```

激活后终端提示符前会出现 `(xiaoshi)`，此后安装的一切只属于这个项目。

## 8.2 安装 PyTorch

**不要**盲目 `pip install torch`——先去 [pytorch.org](https://pytorch.org/get-started/locally/) 按你的系统选择命令（它会自动给出对应 CUDA/CPU 版本的安装指令）。常见三种情况：

```bash
# 没有 NVIDIA 显卡（CPU 版，本教程够用）
pip install torch torchvision

# Apple 芯片（M1/M2/M3/M4）会自动支持 MPS 加速
pip install torch torchvision

# 有 NVIDIA 显卡：按官网命令安装对应的 CUDA 版本
```

再装一点常用件：`pip install matplotlib pillow`（第 11 章起还会用到 `opencv-python`，可先备好）。

## 8.3 验收：小视的厨房通电测试

```python
"""ch08_check_env.py —— 环境通电测试"""
import time
import torch

print("PyTorch 版本:", torch.__version__)

# 1) 自动挑最快的设备：显卡 > Apple 芯片 > CPU
if torch.cuda.is_available():
    device = "cuda"                                # NVIDIA 显卡
elif torch.backends.mps.is_available():
    device = "mps"                                 # Apple 芯片
else:
    device = "cpu"
print("训练设备:", device)

# 2) 张量三连：会创建、会运算、会上设备
x = torch.randn(3, 3, device=device)
y = x @ x.T                                       # 矩阵乘法
print("矩阵乘法结果形状:", y.shape)

# 3) 自动求导（NumPy 做不到、PyTorch 的立身之本）
w = torch.tensor(2.0, requires_grad=True)
loss = w ** 3                                     # loss = w^3
loss.backward()
print("d(loss)/dw 在 w=2 处 =", w.grad)            # 期待 12

# 4) 速度对比：CPU vs 加速器
def benchmark(device, n=4096):
    a = torch.randn(n, n, device=device)
    b = torch.randn(n, n, device=device)
    if device != "cpu":
        torch.mps.synchronize() if device == "mps" else torch.cuda.synchronize()
    t0 = time.time()
    for _ in range(10):
        a @ b
    if device != "cpu":
        torch.mps.synchronize() if device == "mps" else torch.cuda.synchronize()
    return time.time() - t0

t_cpu = benchmark("cpu")
print(f"CPU:  {t_cpu:.2f}s")
if device != "cpu":
    print(f"{device}: {benchmark(device):.2f}s")
```

**运行一下**（数值因机器而异）：

```
PyTorch 版本: 2.13.0
训练设备: mps
矩阵乘法结果形状: torch.Size([3, 3])
d(loss)/dw 在 w=2 处 = tensor(12.)
CPU:  0.73s
mps: 0.57s
```

逐行看一遍：`requires_grad=True` 是在告诉 PyTorch"请帮我记账"——之后一句 `loss.backward()` 就自动算出导数 $3w^2\big|_{w=2}=12$（第 2 章手算过的链式法则，现在框架全包了）；`benchmark` 里的 `synchronize` 是因为加速器"异步作业"——不等它做完就掐表等于作弊。
> 🎨 **配图 8-2《CPU 单车道 vs GPU 高速公路》** → 保存为 `figures/ch08_cpu_gpu.png`（16:9）
>
> **画面**：左右对比图。左侧一条窄窄的单车道，一辆蓝色小车慢慢拉着一大车货物；右侧一条八车道高速公路，八辆小车并排飞驰，路边有橙色路牌。两边的货物总量相同。
> **Prompt**：`左右对比图，左侧一条窄窄的单车道上一辆蓝色小车拉着一大车货物缓慢行驶，右侧一条八车道高速公路上八辆蓝色小车并排飞驰，路边有一块橙色路牌，两侧货物总量相同` +【统一风格】

**运行后你会看到**：4096×4096 的矩阵连乘 10 次，加速器通常快 CPU 一个数量级以上。GPU 之所以擅长深度学习，就是因为它把矩阵乘法变成了"几千个小车并排跑"。

> 📐 **数学视角**：一次 $n\times n$ 矩阵乘法需要 $2n^3$ 次浮点运算（$n^2$ 个输出各做 $n$ 次乘加）。$n=4096$ 时单次就是 $2\times4096^3\approx1.4\times10^{11}$ FLOPs，跑 10 次约 $1.4\times10^{12}$——深度学习就是这类乘法的海量堆叠，谁并行度高谁赢。


:::tip 常见翻车现场
- `import torch` 报错 → 确认终端提示符有 `(xiaoshi)`，库装在了虚拟环境里。
- `torch.cuda.is_available()` 为 False → 多半装成了 CPU 版 PyTorch，回官网按命令重装。
- 下载慢 → 给 pip 换国内镜像：`pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple`
:::

> **到这一步，我们知道了**：环境三件事——隔离、框架、加速器——全部就位。最后立下家规，后面每一章都住在这个结构里。

## 8.4 项目规范：后面 15 章的家

在教程根目录建好这个结构，后面每章都会告诉你新建哪个文件：

```
xiaoshi-lab/
├── code/                  # 每章的实验代码（ch09_lenet.py ...）
├── data/                  # 数据集自动下载到这里
├── checkpoints/           # 训练好的模型权重
└── runs/                  # 训练曲线、可视化结果
```

> 🎨 **配图 8-3《实验环境就绪》** → 保存为 `figures/ch08_kitchen.png`（1:1）
>
> **画面**：小视戴着一顶小小的厨师帽，站在一个整洁的操作台前，操作台上放着几个整齐排列的储物罐（罐身分别画着数据卷、齿轮、奖杯的小图标），墙上挂着一块正在显示上升曲线的小屏幕，灶台火苗是蓝色高科技光环。
> **Prompt**：`小机器人戴着一顶小厨师帽站在整洁的操作台前，台上三个整齐的储物罐分别画着数据卷轴齿轮和奖杯的小图标，墙上挂着一块显示上升折线的小屏幕，灶台的火苗是蓝色科技光环` +【统一风格】+【小视】

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 在课程中的位置 | 一切实战的起点：工程环境 |
| 工具链 | conda/venv 虚拟环境、PyTorch、CUDA / Apple MPS / CPU |
| 关键习惯 | 设备自检、项目目录规范、checkpoints 存档 |

## Roadmap 打卡

- [ ] 8.1 配置 Python 虚拟环境
- [ ] 8.2 安装并验证 PyTorch
- [ ] 8.3 测试算力（GPU / Apple MPS / CPU）
- [ ] 8.4 建立规范的项目目录

## 练习

1. 在 `benchmark` 里把 `n` 改成 512 和 8192，加速比如何变化？（小矩阵加速器反而不占优——为什么？提示：数据搬运也要时间）
2. 把 `loss = w ** 3` 换成 `loss = torch.sin(w)`，`w.grad` 变成多少？用导数表验算。

## 下章预告

厨房就绪，食材进店。下一章用 PyTorch 重写第 3 章的手写卷积——亲手复现经典网络 LeNet，把手写数字识别练到 99%。
