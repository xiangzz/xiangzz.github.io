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
EPISODES, GAMMA = 2, 0.95
catch_history = []

for ep in range(EPISODES):
    frames = deque([env.reset()] * 2, maxlen=2)      # 帧堆叠：最近的 2 帧
    eps = max(0.05, 1 - ep / 150)                    # ε-贪心探索率衰减
    catches, steps = 0, 0
    while steps < 120:                               # 一局最多 600 步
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
plt.close()
