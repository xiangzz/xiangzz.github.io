# 面试考点对照：6-reinforcement-learning

- 课程页面：../6-reinforcement-learning.html
- 主要目标：能把机器人任务建成 MDP/POMDP，选对动作空间与算法，掌握 PPO/SAC 原理与大规模并行训练架构，会设计奖励、做 sim-to-real 随机化并解释训练失败

## 建模基础

### 什么任务适合 RL？如何把机器人任务建成 MDP/POMDP？

- RL 主场判据：奖励可明确定义 + 刚体接触仿真保真度够 + 可 GPU 大规模并行采样——locomotion、全身控制、后空翻这类"没有人类示范可抄"的动态任务；精细操作/柔性物通常模仿学习更划算
- MDP 落地：observation（本体状态+指令+可选特权信息）、action（限幅 [-1,1] 再映射物理量纲）、reward（任务项+正则项加权和）
- termination（任务语义结束，bootstrap 不加 γV(s')）与 truncation（时间片结束，必须加 γV(s')，否则 value 学偏）必须区分
- 实际取值：episode 长度 locomotion 常 20 s、操作 2-10 s；γ=0.99 最常见（有效视野 1/(1−γ)=100 步）
- POMDP 三种处理：观测历史堆叠（legged_gym 默认，最简单）；RNN/Transformer 隐状态（表达强但训练不稳、部署要维护隐状态）；特权信息训练+蒸馏部署（教师看仿真真值，学生只看真实观测；Walk-These-Ways、Extreme Parkour 的 2023 后主流路线）

## 动作空间与算法选型

### 四种动作空间怎么选？为什么策略输出高斯分布而不是确定性动作？

- 关节力矩 τ：最灵活最难学（高频稀疏易震荡），需 1 kHz，安全性差；仅学术基准与极致动态动作
- 关节位置目标 q_des：策略 50 Hz + 板载 PD 500-1000 Hz，τ=Kp(q_des−q)−Kd·q̇ 在策略与电机间加了物理限幅层，四足/人形事实标准；前提是 PD 增益调好且仿真真机同一组
- 末端位姿增量 Δx：低维语义直接、需下层 IK、工作空间限幅直观，适合操作任务；关节速度用于工业臂点位
- 高斯随机策略三个理由：方差提供探索；log-prob 是策略梯度/ratio/PPO 的前提；多模态动作下（绕障左右皆可）确定性期望动作可能恰是最差动作
- 离散动作：RT-1/OpenVLA 把连续动作分箱成 token 走自回归分类，适配 Transformer 与交叉熵，代价是精度损失

### 画出 RL 算法族谱：并行仿真和真机各选什么？

- value-based（DQN）：稳定性差、难并行，机器人使用度低；on-policy PG（REINFORCE/A2C）：样本效率低方差大，只作基线
- actor-critic 信赖域（PPO/TRPO）：稳定性高、极易并行，legged_gym/Isaac Lab/MuJoCo Playground 默认
- off-policy（DDPG/TD3/SAC）：replay 复用样本效率最高，DDPG 不稳、TD3/SAC 好，真机小样本主力；model-based（Dreamer v3、TD-MPC2）：样本效率最高但模型偏差复合，上升中
- 结论：并行仿真选 PPO（吞吐与稳定压倒样本效率，一夜十亿步）；真机选 SAC/RLPD（10⁵ 步/小时，每个样本都要榨干）——由采样预算决定，不是口味问题

## PPO 与 SAC

### PPO 的 clip 目标和 GAE 是什么？为什么用 clip 而不是 KL 惩罚？

- 重要性比 r_t(θ)=π_θ(a|s)/π_old(a|s)；裁剪目标 L=E[min(r·Â, clip(r,1−ε,1+ε)·Â)]，ε≈0.2
- GAE：Â_t=Σ(γλ)^l δ_{t+l}，δ_t=r_t+γV(s_{t+1})−V(s_t)；λ 是偏差-方差旋钮（λ=1 蒙特卡洛无偏高方差，λ=0 单步 TD），常用 γ=0.99、λ=0.95
- 为什么 clip 不用 KL 约束：TRPO 需要二阶优化（Fisher 积+共轭梯度+线搜索），贵且难以在 4096 并行环境流水里高效跑；clip 用一阶 SGD 得到类似"单步别更新太远"，20 行实现、天然批量
- 工程细节缺一不可：value clipping、entropy bonus（0.001-0.01）、mini-batch 内 advantage 归一化、KL 早停（实测 KL>1.5×目标即中止本轮 epoch）
- 总损失 L=−L^CLIP+c1·L^VF−c2·H[π]

### SAC 的最大熵框架包含哪些机制？为什么真机 RL 必须 off-policy？RLPD 是什么？

- 目标 J(π)=ΣE[r+α·H(π(·|s))]；熵项作用：鼓励探索、保留多模态、正则化提升鲁棒性
- 双 Q 取最小抑制 Q 值高估（同 TD3 clipped double-Q）；目标网络软更新 ρ≈0.005；自动温度 α 把目标熵 H̄=−dim(A) 作约束用对偶梯度下降在线调
- 采样账：仿真 4096 envs×50 Hz≈7×10⁷ 步/小时，真机单机器人仅 10⁵ 步/小时；on-policy 用完即扔在真机上折算数百到上万小时不可接受，replay buffer（10⁶ 级）让每样本复用几十次
- RLPD（2023）：replay 中 1:1 混入离线演示与新真机样本 + LayerNorm + 高 UTD 比，数十分钟真机交互学会接触任务——"少量真机+演示"路线代表
- 真机 RL 先例共同点：安全层兜底 + off-policy + 任务奖励简单（插孔、四旋翼姿态、ANYmal 残差策略）

## 并行训练与奖励设计

### legged_gym/Isaac Lab 里 num_envs、num_steps_per_env、num_mini_batches 是什么关系？

- batch=num_envs×num_steps_per_env（如 4096×24≈98k 样本/次更新）；mini-batch=batch/num_mini_batches；同一 batch 重复 num_learning_epochs 轮（PPO 的样本复用）
- 吞吐 ∝ num_envs×num_steps_per_env；显存主要被 num_envs 的物理状态与 rollout 缓存占用（RTX 4090 上 4096 envs 四足任务约 8-12 GB）
- num_steps_per_env 太小则 GAE 截断多、更新 overhead 大；太大则更新间隔长；24-64 是甜区；desired_kl（0.01）用于自适应学习率
- 架构谱系：legged_gym（ETH 2021）→ Isaac Lab（2024）；rsl_rl 约 2000 行极简 PPO 被广泛复用；MuJoCo Playground（DeepMind 2024）用 MJX 上 GPU，单卡 8192 环境、Ant <1 分钟练成、无 Omniverse 依赖
- 参考数字：ANYmal 平地行走 4096 envs×1500 iter≈20-40 分钟收敛

### 四足速度跟踪的奖励由哪些项组成？什么是 potential-based shaping 和 reward hacking？

- 任务项：线速度跟踪 exp(−4‖v_xy−v_cmd‖²) 权重 +1.0、角速度跟踪 +0.5（exp 核比二次惩罚平滑抗噪）
- 正则项：基座姿态（−0.05~−0.5）、足端接触力（−0.01~−0.1）、动作变化率（−0.01，抑抖动）、力矩（−0.0002）、关节加速度（−2.5e−7，抑制真机杀手级高频颤振）、能耗（−0.001）；摔倒终止惩罚 −100~−200，存活奖励慎用（过大导致苟着不动）
- potential-based shaping：只有 F(s,s')=γΦ(s')−Φ(s) 形式保证最优策略不变（Ng et al. 1999）；随手加"离目标近给分"可能诱导绕路刷分
- reward hacking 实例：滑步骗速度奖励、腿穿透地形借力、贴终止边界刷存活；对策是加步频/足序约束、穿透惩罚、录视频逐帧检查而不是只看曲线
- 奖励权重是超参而非真理：必须在自己的机器人上做消融

### 课程学习与域随机化怎么做？训练故障的现象-原因-处理是什么？

- ETH terrain curriculum：地形划成难度网格，走得远升级、摔倒降级，按能力自动分配训练分布；另有指令幅值递进（±0.3→±1.5 m/s）与扰动强度递进
- 域随机化清单：push robot（每 4 s 突加 ±1 m/s）、基座质量 ±3 kg、足端摩擦 [0.4,1.5]、关节摩擦/阻尼乘性扰动、观测噪声（acc 0.3 m/s²、gyro 0.2 rad/s）；执行器延迟 10-40 ms 是最易漏项——不建模则真机高频震荡甚至发散；随机化过宽会逼出保守的"平均最优"策略
- 排查铁律：先验证环境与奖励实现无 bug（手写策略能否拿高分）再调超参；80% 的"算法问题"是观测拼错、归一化不一致或终止条件写反
- 典型故障：策略抖动（动作惩罚不够/频率不匹配→加 action rate 惩罚、50 Hz 策略+1 kHz PD decimation）；卡局部最优（奖励稀疏/初始化差→curriculum+稠密 exp 核+随机初始姿态）；value 不收敛（reward scale 过大→回报缩放到 O(1-10)+归一化）；仿真好真机倒（缺延迟/观测不一致/PD 增益不匹配→逐项 diff 观测代码、加延迟重训、系统辨识）

## 安全与评测

### 真机 RL 的安全层怎么搭？如何设计可信的评测协议？

- 四层防线：动作限幅+低通滤波（截止 5-10 Hz）→ 关节软限位（提前 3-5°）/力矩裁剪（额定 70-80%）→ 异常检测（|roll|>45°、通信超时即进阻尼/趴下模式，不试图救回）→ 物理兜底（吊装安全绳、独立于软件的硬件急停）
- sim-to-real 验收清单：仿真 ≥3 seed 成功率达标；鲁棒性矩阵通过；真机观测与仿真同工况统计量对齐；训练含实测延迟分布；吊装下 10 次指令无异常；急停演练后才解绳
- 评测统计要求：≥3（论文级 5-10）个 seed 报均值±标准差；每配置 ≥20-50 次 rollout（n=20 时成功率 95% 置信区间宽达 ±20%，用 Wilson 区间并明确成功判据）
- 鲁棒性矩阵：推力（0.5-3 m/s）×地形（平地/碎石/楼梯）×负载（0-20% 体重）逐格报告；能耗用 cost of transport：COT=P/(m·g·v)，四足优秀值约 0.1-0.3
- 原则：单次成功没有统计意义，仿真成绩不是真机承诺；sim-to-real gap 本身就是重要结果，跨工作对比必须确认观测与随机化设置一致
