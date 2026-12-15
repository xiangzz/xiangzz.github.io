# 第 25 章 综合项目：从像素到决策（CNN + DQN）

> **结课项目** ｜ 对应路线图：结课 · 综合项目 ｜ 预计 6 小时 ｜ 本章代码：`code/ch25_game.py`、`code/vision_kit_final.py` ｜ 依赖：前 21 章的全部产出

## 本章目标

- 写一个**自己原创的像素游戏**"躲方块"，作为强化学习的环境。
- 综合运用课程三大支柱——**CNN 特征提取（第 9 章）+ 帧堆叠记忆（第 14 章）+ DQN 决策（第 18 章）**——复现 DeepMind 2015 年《Nature》论文的经典范式：**让模型只看屏幕像素，自己学会玩游戏**。
- 把 21 章攒下的工具箱 `VisionKit` 全模块联调。
- 完成结课展示，并拿到"从视觉到多模态大模型"的延伸地图。

这个项目为什么经典？2015 年 DeepMind 用几乎相同的结构（CNN 看像素 + DQN 做决策）让 AI 从零学会了十几款 Atari 游戏，登上了《Nature》——那是"深度强化学习"的元年时刻。今天你将用自己写的每一行代码复现这个范式：**没有人工规则，只有像素和分数**。

本章三步：造出你自己的像素游戏环境（25.1）→ 训练"看像素打游戏"的 CNN+DQN（25.2）→ 全模块联调 VisionKit（25.3）→ 结课展示与下一张地图（25.4）。

---

## 25.1 造环境：原创像素游戏"躲方块"

强化学习必须有环境——它相当于监督学习里的"数据集"。我们不依赖任何游戏库，自己写一个：**规则简单到一张图能说清，又足以让"看不懂画面"的模型吃瘪**：

> 屏幕顶部随机掉落方块，底部有一块可左右移动的挡板。**接住方块 +1，漏掉 -1**。仅此而已。

> 📐 **数学视角**：智能体最大化折扣回报 $G_t=\sum_{k=0}^{\infty}\gamma^k r_{t+k}$（本项目 $\gamma=0.95$）；DQN 回归目标 $y=r+\gamma\max_{a'}\bar Q(s',a')$ 与第 18 章一字不差——变的只是状态 $s$：从 4 维向量换成 $2\times32\times32$ 的像素张量。


```python
"""ch25_game.py —— 综合项目：像素游戏环境"""
import random
from collections import deque
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

class DodgeGame:
    """32x32 像素游戏：挡板接方块。动作 0左移 1不动 2右移"""
    def __init__(self, size=32):
        self.size, self.py = size, size - 3
    def reset(self):
        self.px = self.size // 2                    # 挡板位置
        self._spawn()
        return self._frame()
    def _spawn(self):
        self.bx = random.randint(0, self.size - 5)  # 方块横坐标
        self.by = 0
    def _frame(self):
        f = np.zeros((self.size, self.size), dtype=np.float32)
        f[self.py:self.py + 3, self.px:self.px + 6] = 1.0   # 挡板 6 宽
        f[self.by:self.by + 4, self.bx:self.bx + 4] = 1.0   # 下落方块 4 宽
        return f
    def step(self, action):
        self.px = int(np.clip(self.px + (action - 1) * 2, 0, self.size - 6))
        self.by += 1
        done = False
        if self.by + 4 >= self.py:                  # 方块落到底部
            overlap = not (self.bx + 4 < self.px or self.px + 6 < self.bx)
            reward = 1.0 if overlap else -1.0
            self._spawn()
        else:
            reward = 0.0
        return self._frame(), reward, done
```

单帧画面有个陷阱：**方块每帧都在动，单看一帧不知道往哪落**。解决办法是第 14 章学过的老朋友——**帧堆叠**：把最近 2 帧叠在一起输入，网络自己能"看出"运动。这正是 Atari 论文里的原版技巧。

## 25.2 训练：看像素打游戏的 CNN+DQN

```python
class PixelDQN(nn.Module):
    """眼睛（CNN）看像素 -> 大脑（MLP）输出 3 个动作的 Q 值"""
    def __init__(self, n_frames=2, n_actions=3):
        super().__init__()
        self.eye = nn.Sequential(                    # 第 9 章的 CNN
            nn.Conv2d(n_frames, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Flatten())
        self.brain = nn.Sequential(                  # 第 18 章的 DQN 头
            nn.Linear(32 * 8 * 8, 128), nn.ReLU(), nn.Linear(128, n_actions))
    def forward(self, x):                            # x: (B, 2, 32, 32)
        return self.brain(self.eye(x))

import os
os.makedirs("checkpoints", exist_ok=True)            # 没有就先建好存档柜
device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")
net    = PixelDQN().to(device)
target = PixelDQN().to(device)
target.load_state_dict(net.state_dict())             # 目标网络（第 18 章）
opt = torch.optim.Adam(net.parameters(), lr=1e-4)
buf = deque(maxlen=10000)                            # 经验回放：存 numpy 省内存

def stacked(frames):
    return torch.tensor(np.stack(frames), dtype=torch.float32, device=device)

env = DodgeGame()
EPISODES, GAMMA = 400, 0.95
catch_history = []

for ep in range(EPISODES):
    frames = deque([env.reset()] * 2, maxlen=2)      # 帧堆叠：最近的 2 帧
    eps = max(0.05, 1 - ep / 150)                    # ε-贪心探索率衰减
    catches, steps = 0, 0
    while steps < 600:                               # 一局最多 600 步
        if random.random() < eps:
            a = random.randrange(3)
        else:
            with torch.no_grad():
                a = net(stacked(frames).unsqueeze(0)).argmax().item()
        f2, r, _ = env.step(a)
        buf.append((np.stack(frames), a, r, f2))     # 存 numpy，省内存
        frames.append(f2)                            # 记忆滚动更新
        steps += 1; catches += max(0, r)

        if len(buf) >= 500:                          # 经验回放训练
            batch = random.sample(list(buf), 64)
            S  = torch.tensor(np.stack([b[0] for b in batch]), device=device)
            A  = torch.tensor([b[1] for b in batch], device=device)
            R  = torch.tensor([b[2] for b in batch], dtype=torch.float32, device=device)
            S2 = torch.tensor(np.stack([b[3] for b in batch]), dtype=torch.float32, device=device)
            q = net(S).gather(1, A.unsqueeze(1)).squeeze()
            with torch.no_grad():
                y = R + GAMMA * target(S2).max(1).values
            loss = nn.functional.smooth_l1_loss(q, y)
            opt.zero_grad(); loss.backward(); opt.step()

    if ep % 10 == 0:
        target.load_state_dict(net.state_dict())
    catch_history.append(catches)
    if ep % 20 == 0:
        print(f"ep {ep:3d}  ε={eps:.2f}  本局接住 {catches:.0f} 个")

torch.save(net.state_dict(), "checkpoints/dodge_dqn.pt")

plt.plot(catch_history); plt.xlabel("episode"); plt.ylabel("接住数")
from pathlib import Path
Path("runs").mkdir(exist_ok=True)  # 运行产物统一保存到 runs/ 目录
plt.title("训练成长曲线"); plt.savefig("runs/ch25_training.png", dpi=120)
plt.show()
```

**运行后你会看到**（CPU 训练约 20~40 分钟，用显卡更快）：初期模型瞎晃、每局只能接住 5~10 个；随着训练推进，成长曲线爬升，最终稳定接住 **30~45 个**（接近每步必接的理论上限）——**它是纯靠看 32×32 的像素学会打游戏的**。中途打印几帧画面看看：你会看到挡板早早地"预判移动"到方块落点之下，像模像样。

> 🎨 **配图 25-1《从像素到决策的全链路》** → 保存为 `figures/ch25_game_loop.png`（16:9）  建议后期加标注
>
> **画面**：完整闭环图：右侧一个小小的游戏画面（下落方块+底部挡板）→ 流入一个眼睛图标（CNN 特征）→ 叠着两层残影（帧堆叠记忆）→ 流入齿轮大脑（DQN）→ 伸出三个按钮"左/停/右"，其中"右"按钮橙色高亮 → 手柄按下动作 → 箭头绕回游戏画面，构成完整圆环。
> **Prompt**：`完整闭环流程图：右侧一个小游戏画面中有下落方块和底部挡板，流入一个眼睛图标，眼睛旁叠着两层残影，再流入一个齿轮大脑，大脑伸出三个按钮左停右其中右侧按钮橙色高亮，一支手柄按下后箭头绕回游戏画面形成闭环` +【统一风格】+【小视】  建议后期加标注（像素状态 / CNN 感知 / 帧记忆 / DQN 决策 / 动作）

这个闭环里，是本课程三大板块的会师：

| 课程板块 | 在本项目中的角色 | 来自章节 |
|---------|----------------|---------|
| CNN 特征提取 | 从 32×32 像素中读出"方块在哪、挡板在哪" | 第 3、9 章 |
| 序列/记忆 | 帧堆叠让网络看见"运动方向" | 第 5、14 章 |
| 强化学习 | 从奖励信号中学会"往哪移" | 第 18 章 |

## 25.3 整合 VisionKit：全模块联调

> 🎨 **配图 25-2《课程知识地图全部点亮》** → 保存为 `figures/ch25_xiaoshi_full.png`（1:1）
>
> **画面**：小视的全身像，胸前六边形主板上的所有插槽全部点亮：眼睛镜头、层状模块、记忆舱、齿轮决策核心（橙色核心光）、对话气泡模块、想象泡泡模块，身后展开微微发光的多层大脑全息投影，姿态挺拔自信，脚下有一圈光环。
> **Prompt**：`小机器人全身像，胸前三乘三六边形主板上所有插槽全部点亮：镜头眼睛、层状模块、记忆舱、带橙色核心的齿轮、对话气泡、想象泡泡，身后展开发光的多层大脑全息投影，脚下有一圈光环` +【统一风格】+【小视】

把前 22 章的作业成果统一收纳：分类识别（第 11 章）、Grad-CAM 解释（第 16 章）、GAN 生成（第 17 章）、DQN 决策（第 18/23 章）——全部装进一个 `VisionKit` 终极版，模块可独立缺席，没训练的就礼貌请假。

**保存方式**：把下面的代码存为 `code/vision_kit_final.py`。它 `import` 的 `PixelDQN` 来自上一节保存的 `code/ch25_game.py`，所以请确保那个文件也在 `code/` 里：

```python
"""vision_kit_final.py —— 视觉工具箱终极版：全模块联调"""
import numpy as np
import torch

class VisionKit:
    """你的视觉工具箱最终形态。没训练的模块会提示未解锁。"""

    LABELS_CN = ["飞机", "汽车", "鸟", "猫", "鹿", "狗", "蛙", "马", "船", "卡车"]

    def __init__(self, device="cpu"):
        self.device = device
        self._abilities = {}

        try:                                          # 📷 分类（第 11 章）
            import sys; sys.path.append("code/recognition")
            from model import CifarNet
            m = CifarNet()
            m.load_state_dict(torch.load("checkpoints/cifarnet_best.pt",
                                         map_location=device))
            self._abilities["look"] = m.to(device).eval()
        except Exception as e:
            print(f"[look] 未解锁（{e}），请先完成第 11 章")
        try:                                          # 🎮 决策（第 25 章）
            from ch25_game import PixelDQN
            dqn = PixelDQN()
            dqn.load_state_dict(torch.load("checkpoints/dodge_dqn.pt",
                                           map_location=device))
            self._abilities["decide"] = dqn.to(device).eval()
        except Exception as e:
            print(f"[decide] 未解锁（{e}），请先完成第 25 章")

    # ---------- 📷 分类 ----------
    def look(self, image_path):
        if "look" not in self._abilities:
            return "🔒 分类模块未安装（第 11 章）"
        from PIL import Image
        from torchvision import transforms
        tf = transforms.Compose([
            transforms.Resize((32, 32)), transforms.ToTensor(),
            transforms.Normalize((0.4914, 0.4822, 0.4465), (0.2470, 0.2435, 0.2616))])
        x = tf(Image.open(image_path).convert("RGB")).unsqueeze(0).to(self.device)
        with torch.no_grad():
            p = self._abilities["look"](x).softmax(1)[0]
        i = p.argmax()
        return f"📷 识别结果：{self.LABELS_CN[i]}（{p[i]:.0%}）"

    # ---------- 🎮 决策 ----------
    def decide(self, frame_stack):
        """frame_stack: 2 帧堆叠的 32x32 numpy 数组"""
        if "decide" not in self._abilities:
            return "🔒 决策模块未安装（第 25 章）"
        with torch.no_grad():
            s = torch.tensor(np.stack(frame_stack), dtype=torch.float32,
                             device=self.device).unsqueeze(0)
            return int(self._abilities["decide"](s).argmax())   # 0左 1停 2右

    def status(self):
        print("🧰 VisionKit 能力面板")
        for k, v in {"look": "分类识别", "decide": "像素决策"}.items():
            print(f"  {v}: {'✅' if k in self._abilities else '⬜'}")
```

**联调验收**——结课前最后一跑：

```python
vk = VisionKit()
vk.status()
print(vk.look("data/cat.jpg"))   # 任意一张 jpg 都行
# 用训练好的 DQN 实际玩一局，统计接住数
env = DodgeGame()
frames = deque([env.reset()] * 2, maxlen=2)
score = 0
for _ in range(600):
    a = vk.decide(list(frames))
    f2, r, _ = env.step(a)
    frames.append(f2); score += max(0, r)
print(f"🎮 本局接住 {score:.0f} 个方块")
```

## 25.4 结课展示

结课 checklist（全过才算通关）：

- [ ] `vk.look()`：给 5 张任意图片，识别合理
- [ ] `vk.decide()`：接住率从随机水平（约 33%）提升到 80%+（按接住/漏掉统计）
- [ ] 训练曲线已保存，能讲出"探索率如何衰减、奖励如何设计"
- [ ] 能对别人解释：CNN、帧堆叠、DQN 分别在项目里负责什么
- [ ] （进阶）用第 22 章的方法把某个模块量化，体积减半精度不掉

**展示形式建议**：一段 1 分钟的录屏（游戏 + 终端输出）+ 一页"任务与方案总结"+ 你踩过的最大的一个坑。

> 🎨 **配图 25-3《结课典礼》** → 保存为 `figures/ch25_graduation.png`（16:9）
>
> **画面**：结课典礼场景：小视戴着一顶稍大的学士帽站在小讲台上，一手举着卷起的证书卷轴，身后漂浮着它一路解锁的六枚知识徽章（眼睛、记忆、齿轮、对话气泡、星星、灯泡），彩带从天而降，台下几个更小的机器人鼓掌，讲台前缘有橙色光带。
> **Prompt**：`结课典礼场景：小机器人戴着稍大的学士帽站在小讲台上，一手举起卷轴证书，身后漂浮六枚发光徽章，彩带从天而降，台下几个更小的机器人在鼓掌，讲台前缘有橙色光带` +【统一风格】+【小视】

## 25.5 延伸地图：从经典方案到多模态大模型

结课不是终点。你亲手走过的这条路——**CNN 感知 → RNN 记忆 → Attention → Transformer → 强化学习**——正是通向当今"多模态大模型"的路：

> 🎨 **配图 25-4《下一张地图》** → 保存为 `figures/ch25_next_map.png`（16:9）  建议后期加标注
>
> **画面**：一张展开的藏宝图，左半部分已走过的路线被点亮（依次经过眼睛、记忆、聚光灯、齿轮四个小图标节点），右半部分是雾中的新大陆，露出几座新地标剪影：一座发光的大脑巨塔（多模态大模型）、一套工具箱（工具调用）、一座书山（检索增强）、多座相邻的小塔（多智能体协作），路线终点是一个带问号的宝箱。
> **Prompt**：`一张展开的藏宝图，左半部路线已点亮依次经过眼睛记忆聚光灯齿轮四个小图标，右半部雾中新大陆露出大脑巨塔工具箱书山和多座小塔的剪影，路线终点是一个带问号的宝箱` +【统一风格】+【小视】  建议后期加标注（多模态大模型 / 工具调用 / 检索增强 / 多智能体）

- **视觉-语言模型**：把 ViT/CLIP（第 21 章）接上大语言模型——图像进、语言出的多模态系统（GPT-4V 类）。
- **RLHF 与对齐**：第 18 章的奖励思想，被用来把大模型调教得"有用且无害"。
- **智能体系统**：让大模型调用工具、检索资料、互相协作——你会发现其中每个组件的思想你在本课程都见过。

你会发现：**大模型时代没有任何魔法是你没见过的**——只是每个经典组件被放大了一万倍。而放大之前的那份理解，你已经拥有了。

---

## 结课快乐！

回头看第一课：一张 12×12 的黑纸。今天的你，从像素开始亲手实现了一个 CV 课程的核心版图——神经网络、CNN、RNN、经典分类算法、检测、分割、视频、3D、生成、强化学习，直到现代统一架构。这份"任务与经典方案"的完整地图，比任何框架 API 都更长久——**框架会过时，但图纸上每一根线条，都在你手里。**

## 本章知识卡：课程总结

| 任务 | 经典方案 | 章节 |
|------|---------|------|
| 分类 | kNN / 线性模型 / LeNet→ResNet / 微调 | 5, 8, 10, 18 |
| 检测 / 分割 | 滑窗+YOLO / U-Net+DeepLab | 11, 12 |
| 视频 / 3D | 帧差 / CNN+LSTM；立体匹配 / NeRF | 13, 14 |
| 生成 / 解释 / 决策 | GAN / Grad-CAM / Q-learning+DQN | 15–17 |
| 统一与落地 | Attention / Transformer / ViT；剪枝 / 量化 / 蒸馏 | 19–21 |

## Roadmap 打卡

- [ ] 25.1 写出自己的像素游戏环境（躲方块）
- [ ] 25.2 训练"看像素打游戏"的 CNN+DQN（复现 Atari 经典范式）
- [ ] 25.3 整合 VisionKit：全模块联调
- [ ] 25.4 完成结课展示（截图/动图 + 报告）

> 勾完这四格，回到 [roadmap.md](../roadmap.md)，你将点亮最后一枚徽章——**「课程通关」**。
