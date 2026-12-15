# 第 18 章 强化学习：从 Q-learning 到 DQN

> **第四阶段 · 计算机视觉进阶** ｜ 对应路线图：13. 强化学习 ｜ 预计 5 小时 ｜ 本章代码：`code/ch18_gridworld.py`、`code/ch18_dqn.py` ｜ 依赖：`numpy`、`torch`；DQN 部分：`pip install gymnasium`

## 本章目标

- 理解**Agent-环境循环**：奖励、状态、动作——Agent 的定义正式落地。
- 用 **Q-learning** 玩通一个自制网格世界（纯 NumPy）。
- 理解 **DQN** 四大组件，让神经网络学会玩 CartPole。
-  **把决策能力封装成 `decide()`，加进你的视觉工具箱**。

前面学的是"理解图像"。CV 还有一类更重要的问题：**看到了，然后怎么办？** 自动驾驶该转向还是刹车？游戏 AI 该往左还是往右？强化学习（RL）研究的就是这件事：**没有标准答案，只有试错和奖励，如何学会做出好决策？**

本章三步：先搭起 Agent-环境循环的世界观（18.1）→ 用表格 Q-learning 玩通网格世界（18.2）→ 升级到深度版 DQN 玩 CartPole（18.3–18.4），最后把决策能力封装进 VisionKit（18.5）。

---

## 18.1 Agent-环境循环：强化学习的核心框架

> 🎨 **配图 18-1《Agent-环境循环》** → 保存为 `figures/ch18_agent_env.png`（16:9）  建议后期加标注
>
> **画面**：核心大图：左侧是小视（胸口有神经网络纹路的机器人），右侧是一个简化的方格世界场景；两条粗弧线构成闭环：上方弧线从小视指向世界（一个手柄图标，标"动作 a"），下方弧线从世界指回小视，分成两股——一股送出一个眼睛图标（标"状态 s"），一股送出一枚金色星星（标"奖励 r"），星星用橙色发光强调。整体构成一个醒目的顺时针循环。
> **Prompt**：`核心大图：左侧一个胸口有电路纹路的小机器人，右侧一个简化方格世界，两条粗弧线构成顺时针闭环，上方弧线携带一个游戏手柄图标，下方弧线分两股分别携带一个眼睛图标和一枚发光的橙色星星` +【统一风格】+【小视】  建议后期加标注（Agent / 环境 / 动作 a / 状态 s / 奖励 r）

每一轮循环发生三件事：

1. Agent 看到环境的**状态** `s`（游戏画面、棋盘、传感器读数）
2. Agent 做出一个**动作** `a`
3. 环境反馈：新状态 `s'` 和一个**奖励** `r`（得分 +1、掉坑 -1、活着 0）

**学习目标：调整策略，让未来累计奖励最大。** 没有老师告诉它"该按哪个键"——只有事后到账的奖励。这和训练小狗握手是同一套逻辑，也和人类学骑车惊人地像。

## 18.2 Q-learning：给每个"局面-动作"打分

> 🎨 **配图 18-2《Q 表：小视的攻略本》** → 保存为 `figures/ch18_qtable.png`（16:9）  建议后期加标注
>
> **画面**：左边一个 4×4 网格世界：左上角格子站着小视，右下角格子里一个宝箱发橙光，其中一个格子里画着尖刺陷阱；右边一张 4×4 的表格，每个格子里画着四个小箭头（上下左右），其中最优方向的箭头加粗为橙色，从网格到表格有一道"记录"箭头。
> **Prompt**：`左边一个4x4网格世界：左上角一个小机器人，右下角一个发光宝箱，其中一个格子有尖刺陷阱，右边一张4x4表格，每个格子里有四个小方向箭头，最优方向的箭头加粗为橙色，一道记录箭头从网格指向表格` +【统一风格】+【小视】  建议后期加标注（状态网格 / Q 值表）

**Q-learning** 的核心是一本"攻略本"：`Q[s][a]` = "在局面 s 出招 a，未来能赚多少分"。每次经历后修订攻略：

```
Q[s][a] ← Q[s][a] + α·( r + γ·max Q[s'][*] − Q[s][a] )
                          └── 眼下的奖励 + 对未来的最佳预期 ──┘
```

- `γ`（折扣因子）："未来的一分，今天值几分"——0.9 表示眼光放远
- 括号里整体是"**预期差**"：实际经历比攻略预期好就加分，差就扣分

> 📐 **手算一次更新**：设 $Q(s,a)=0.5$，本步奖励 $r=1$，下一状态 $\max_{a'}Q(s',a')=2$，取 $\alpha=0.1,\ \gamma=0.9$：
> $$Q(s,a)\leftarrow 0.5+0.1\times\big[\underbrace{1+0.9\times2}_{\text{TD 目标}=2.8}-0.5\big]=0.73$$
> TD 误差 $=2.8-0.5=2.3>0$：比预期好，向上修正。DQN 只是把这一步变成回归：$L=\big(Q(s,a)-y\big)^2,\ y=r+\gamma\max_{a'}Q_{\bar\theta}(s',a')$。
> 📐 **延伸推导：策略梯度（REINFORCE）**。DQN 学"价值"，另一条路直接学"策略" $\pi_\theta(a|s)$。对期望回报 $J(\theta)=\mathbb{E}_{\tau\sim\pi_\theta}[G(\tau)]$ 用 likelihood-ratio 技巧求导：
> $$\nabla_\theta J=\mathbb{E}_{\tau\sim\pi_\theta}\Big[\sum_t \nabla_\theta\log\pi_\theta(a_t|s_t)\cdot G_t\Big]$$
> 直觉：回报高的动作，"选它的概率"往上调。今天的 PPO 等主力 RL 算法都长在这条推导上。


```python
"""ch18_gridworld.py —— 网格世界寻宝"""
import numpy as np

class GridWorld:
    """4x4：S(0,0)出发，G(3,3)宝箱+1，X(1,2)陷阱-1，每走一步-0.01"""
    def __init__(self):
        self.goal, self.trap = (3, 3), (1, 2)
    def reset(self):
        self.pos = (0, 0); return self.pos
    def step(self, a):                       # a: 0上 1下 2左 3右
        r, c = self.pos
        self.pos = (max(0, min(3, r + (a == 1) - (a == 0))),
                    max(0, min(3, c + (a == 3) - (a == 2))))
        if self.pos == self.goal: return self.pos,  1.0, True
        if self.pos == self.trap: return self.pos, -1.0, True
        return self.pos, -0.01, False

rng = np.random.default_rng(0)
env = GridWorld()
Q = np.zeros((4, 4, 4))                      # 攻略本：Q[行][列][动作]

for ep in range(500):
    s = env.reset()
    while True:
        # ε-贪心：90% 查攻略，10% 随机探索
        a = rng.integers(4) if rng.random() < 0.1 else Q[s].argmax()
        s2, r, done = env.step(int(a))
        best_future = 0 if done else Q[s2].max()
        Q[s][a] += 0.1 * (r + 0.9 * best_future - Q[s][a])   # 修订攻略
        s = s2
        if done: break

# 毕业考试：纯按攻略走一遍
s = env.reset()
path = [s]
for _ in range(20):
    s, r, done = env.step(int(Q[s].argmax()))
    path.append(s)
    if done: break
print("小视的通关路线:", path)   # 一路避开陷阱直达 (3,3)
```

逐行看一遍：`Q[s].argmax()` 是"查攻略选最优动作"；`best_future = 0 if done else Q[s2].max()`——回合结束就没有"未来"；`Q[s][a] += 0.1 * (r + 0.9*best_future - Q[s][a])` 括号里是**预期差**：比预期好就加分、差就扣分。三行就是 Q-learning 的全部。

**运行后你会看到**：500 局试错后，小视沿一条高效路线避开陷阱


### 延伸：从 DQN 到 RLHF

DQN 学"价值"，另一条路直接学"策略" $\pi_\theta(a|s)$。**REINFORCE** 用 likelihood-ratio 技巧推导出策略梯度：
$$\nabla_\theta J=\mathbb{E}\Big[\sum_t \nabla_\theta\log\pi_\theta(a_t|s_t)\cdot G_t\Big]$$
直觉：回报高的动作，"选它的概率"往上调。**PPO**（Proximal Policy Optimization）在 REINFORCE 上加了 clip 操作限制更新幅度，训练更稳定——是 RLHF（Reinforcement Learning from Human Feedback）的核心算法。

**RLHF 的三步**就是 ChatGPT 对齐训练的完整流程：

| 步骤 | 做什么 | 与本课的连接 |
|------|--------|-------------|
| SFT | 用标注对话微调 LLM | 第 11 章微调 |
| 奖励模型 | 用人类偏好对训练 RM | 本章奖励信号 |
| PPO | 用 RM 的分数做 RL 训练 LLM | 本章 DQN（换成 PPO）|

**你只需要知道往哪看（CLIP 的对齐能力）和怎么问（LLM 的推理能力），两者的结合就是多模态 AI**。

**从游戏到语言模型**：RL 的思想已经从"打游戏"扩展到了"训练大语言模型"。**RLHF（Reinforcement Learning from Human Feedback）** 用人类偏好数据训练一个奖励模型，再用 **PPO**（Proximal Policy Optimization）让 LLM 的输出最大化这个奖励——这就是 ChatGPT 对齐训练的核心。PPO 本质上是 policy gradient 的改进版：用 clipped surrogate objective 约束每次更新的幅度，训练更稳定。理解了本章的 Q-learning 和策略梯度，PPO 的数学就只剩一个 clip 操作。、直取宝箱。**没有人给过一张地图**——所有"知识"都写在那本 Q 表里。你可以在训练前打印 `Q`（全是 0）与训练后对比，看"攻略"如何从无到有。

> 🎨 **配图 18-3《探索 vs 利用》** → 保存为 `figures/ch18_explore.png`（16:9）  建议后期加标注
>
> **画面**：小视站在一个岔路口：左边一条熟悉的路，路牌上画着一枚小金币（已知的小奖励）；右边一条雾气笼罩的未知之路，远处隐约有一个大宝箱的轮廓（可能的更大奖励）。小视一手托腮犹豫，脚边地上画着一个 9:1 的比例饼图徽章。
> **Prompt**：`小机器人站在岔路口，左边一条熟悉小路路牌上画着一枚小金币，右边一条雾气笼罩的未知小路远处隐约有大宝箱轮廓，小机器人一手托腮犹豫，脚边有一个九比一比例的小饼图徽章` +【统一风格】+【小视】  建议后期加标注（利用 90% / 探索 10%）

**为什么需要那 10% 的随机？** 如果永远只走已知最好的路，就永远发现不了更好的路。**利用**（exploitation，吃老本）与**探索**（exploration，冒险）的平衡是 RL 的永恒主题—— ε-贪心就是最简单的平衡术。

## 18.3 DQN：当状态多到攻略本写不下

网格世界只有 16 个局面，写表够了。但 Atari 游戏的画面有天文数字种可能——表写不下了。**DQN（Deep Q-Network, 2013/2015）** 的想法直接了当：**用神经网络代替攻略本**——输入画面，输出每个动作的 Q 值。

> 🎨 **配图 18-4《DQN：用眼睛玩游戏》** → 保存为 `figures/ch18_dqn.png`（16:9）  建议后期加标注
>
> **画面**：从左到右：一张游戏画面（弹球/挡板简笔画）流入一个多层小网络方块（CNN），输出一排三个格子标注着三个动作的分数（左/停/右），分数最高的格子橙色高亮，接着流入一个小手柄图标按下的动作；画面下方环绕一个"经验回放"的环形储物带（装着许多小画面记忆碎片）和另一个稍暗的"目标网络"方块，两者用虚线连到主网络。
> **Prompt**：`从左到右：一张弹球游戏简笔画流入一个多层小网络方块，输出一排三个动作分数格子其中最高分的用橙色高亮，接着连接一个小手柄图标，下方环绕一个装满记忆碎片的环形储物带和一个颜色稍暗的网络方块，两者用虚线连到主网络` +【统一风格】  建议后期加标注（状态画面 / Q 网络 / Q 值 / 动作 / 经验回放 / 目标网络）

训练它有两大发明（都属于"如何让网络在动荡中稳定学习"）：

1. **经验回放**：把每步经历 `(s, a, r, s', done)` 存进一个大池子，学习时随机抽一批——打散时序相关性，一段经历还能反复学。
2. **目标网络**：用一份"慢半拍"的复制品网络来算学习目标，避免"自己追自己的影子"导致震荡。

```python
"""ch18_dqn.py —— DQN 玩 CartPole（顶杆不倒）  pip install gymnasium"""
import random
from collections import deque
import numpy as np
import torch
import torch.nn as nn
import gymnasium as gym

device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available() else "cpu")
env = gym.make("CartPole-v1")

net    = nn.Sequential(nn.Linear(4, 64), nn.ReLU(),
                       nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 2)).to(device)
target = nn.Sequential(nn.Linear(4, 64), nn.ReLU(),
                       nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 2)).to(device)
target.load_state_dict(net.state_dict())          # 慢半拍的复制品
opt = torch.optim.Adam(net.parameters(), lr=1e-3)
buf = deque(maxlen=5000)

for ep in range(300):
    s, _ = env.reset()
    eps = max(0.05, 1 - ep / 50)                  # 探索率从 1 缓降到 0.05
    total, done = 0, False
    while not done:
        if random.random() < eps:
            a = env.action_space.sample()         # 探索
        else:
            with torch.no_grad():
                a = net(torch.tensor(s, dtype=torch.float32, device=device)).argmax().item()
        s2, r, term, trunc, _ = env.step(a)
        done = term or trunc
        buf.append((s, a, r, s2, float(done)))    # 经验回放
        s = s2; total += r

        if len(buf) < 300: continue
        batch = random.sample(buf, 64)
        S, A, R, S2, D = map(np.array, zip(*batch))
        S  = torch.tensor(S, dtype=torch.float32, device=device)
        A  = torch.tensor(A, device=device).unsqueeze(1)
        R  = torch.tensor(R, dtype=torch.float32, device=device)
        S2 = torch.tensor(S2, dtype=torch.float32, device=device)
        D  = torch.tensor(D, dtype=torch.float32, device=device)

        q = net(S).gather(1, A).squeeze()                       # 我估的 Q(s,a)
        with torch.no_grad():
            q_next = target(S2).max(1).values                   # 复制品估的未来
            y = R + 0.99 * q_next * (1 - D)                     # 贝尔曼目标
        loss = nn.functional.mse_loss(q, y)
        opt.zero_grad(); loss.backward(); opt.step()

    if ep % 10 == 0:
        target.load_state_dict(net.state_dict())                # 每 10 局同步复制品
        print(f"ep {ep:3d}  ε={eps:.2f}  本局坚持 {total:.0f} 步")
```

**运行后你会看到**：初期几步就倒（ε 高、网络乱猜），几十局后坚持步数肉眼可见地上涨，两三百局后经常打满 500 步（CartPole 的满分）——**网络从"杆要倒了"的画面里自己悟出了物理直觉**。同一套 DQN 换成输入游戏画面（CNN），就是 2015 年横扫 Atari 的那篇 Nature 论文——**这正是第 25 章毕业项目将做的事**。

## 18.4 封装：为 VisionKit 添加 `decide()`

> 🎨 **配图 18-5《决策中枢降临》** → 保存为 `figures/ch18_xiaoshi_decide.png`（1:1）
>
> **画面**：小视的头部后方展开一个发光的多层齿轮大脑全息投影，双眼盯着面前一个小小的游戏画面，一只机械手正按下悬浮的手柄按钮，胸前插槽的"决策模块"亮起炽烈的橙色核心光，气场与之前章节明显不同。
> **Prompt**：`小机器人头部后方展开一个发光的多层齿轮大脑全息投影，双眼盯着面前一个小游戏画面，一只机械手按下悬浮的手柄按钮，胸前插槽模块亮起炽烈的橙色核心光` +【统一风格】+【小视】

```python
class VisionKit:  # 在第 11 章的 VisionKit 中新增
    def decide(self, state):
        """小视的决断：给定当前状态，返回要做的动作"""
        with torch.no_grad():
            s = torch.tensor(state, dtype=torch.float32, device=self.device)
            return int(self.policy_net(s).argmax())   # 选 Q 值最高的动作
```

至此，强化学习的两大经典算法——**表格型 Q-learning** 与 **深度 DQN**——都进入了你的武器库；配上前面章节的 CNN，"看像素做决策"的全部零件已经就位（第 25 章综合项目见分晓）。

> **到这一步，我们知道了**：从表格法到深度法，强化学习的两大经典都进了武器库；配上前面章节的 CNN，"看像素做决策"的零件已经齐了——第 25 章综合项目见分晓。

## 本章知识卡：任务与经典方案

| 项目 | 内容 |
|------|------|
| 任务 | 序列决策（游戏 AI、机器人控制） |
| 经典算法 | Q-learning（表格法）、DQN（深度 Q 网络） |
| 关键技术 | Agent-环境循环、奖励、ε-贪心、经验回放、目标网络 |

## Roadmap 打卡

- [ ] 18.1 理解 Agent-环境循环（强化学习的核心框架）
- [ ] 18.2 用 Q-learning 玩通自制网格世界
- [ ] 18.3 理解 DQN 的四大组件（Q 网络/经验回放/目标网络/ε-贪心）
- [ ] 18.4 用 DQN 玩 CartPole
- [ ] 18.5 为 VisionKit 增加 decide() 决策功能

## 练习

1. 把网格世界的 `0.9`（γ）改成 0.5 和 0.99，通关路线变保守还是更激进？
2. 把 ε-贪心删掉（永远 `Q[s].argmax()`），从全 0 的 Q 表出发还能学出来吗？（体会"探索是学习的前提"）
3. 在 DQN 里把经验回放换成"只用最近一条经验"重训，训练曲线抖成什么样？

## 下章预告

从零训练又慢又费数据，而人类从不这样做——我们站在前人肩膀上。下一章：迁移学习，把 ImageNet 上的千万级"见识"移植到自己的任务里。
