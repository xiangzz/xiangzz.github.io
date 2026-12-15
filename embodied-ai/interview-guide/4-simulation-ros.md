# 面试考点对照：4-simulation-ros.html

- 课程页面：../4-simulation-ros.html
- 主要目标：围绕物理引擎选型、GPU 并行仿真、ROS 2 通信与 sim-to-real，讲清“每个近似的代价与缓解手段”

## 物理引擎与接触模型

### MuJoCo、Isaac Sim（PhysX 5）、Drake 的接触模型有什么本质区别？

- MuJoCo：软接触（允许微小穿透），接触力 = 虚拟弹簧-阻尼（solref 时间常数/阻尼比、solimp 形状），摩擦锥凸化后整体是凸问题，Newton/CG/PGS 求解；广义坐标
- PhysX 5（Isaac Sim/Isaac Lab）：最大坐标 + TGS/PGS 迭代求解，GPU 刚体管线换吞吐，单次解的收敛精度低于 MuJoCo Newton
- Drake：hydroelastic 接触，把接触面建模为连续压力场积分出 wrench，力分布物理一致、可复现，适合严谨验证；计算较重
- 结论表述：没有“正确”的引擎，只有对具体任务误差可控的近似；同一模型跨引擎成功率差 10–20 个百分点是常态
- Genesis（2024）宣称多求解器统一与极高吞吐，但其速度宣称存在社区基准争议，选型以自己机型可复现 benchmark 为准

### 广义坐标和最大坐标各有什么优劣？

- 广义坐标：状态 = 关节角 q（n 维），关节约束内建、无漂移、维度小；MuJoCo/Drake/Pinocchio
- 最大坐标：每个刚体独立存位置 + 四元数（6/7 维 × 刚体数），关节与接触约束都交给求解器；PhysX/Bullet
- 最大坐标易并行（每刚体独立状态）、适合 GPU；广义坐标方程更紧凑但拓扑变化（闭环）处理复杂
- 同一机器人两种表示下数值行为不一致，是跨引擎结果差异的来源之一

### dt、积分器与接触稳定性怎么权衡？什么是 warm start？

- 接触是刚性约束，显式积分 dt 过大 → 接触力振荡 → 能量爆炸（物体弹飞）；半隐式 Euler（辛、便宜）要求 dt ≲ 2–4 ms；隐式积分（MuJoCo implicitfast）允许大步长但每步贵
- RK4 在有接触不连续的系统里高阶精度无意义且贵，接触任务基本不用
- MuJoCo solref 时间常数必须 ≥ 2·dt，否则虚拟弹簧发散；调硬接触 ≈ 变相要求缩小 dt
- 控制步 = decimation × 物理步（如 4 × 5 ms = 50 Hz 策略）；warm start 用上一步约束力作初值，迭代求解器收敛快数倍，但引入历史依赖——复现实验要对齐该开关

## GPU 并行与资产

### GPU 并行仿真为什么是数量级的改变？给出典型数字

- CPU 单环境实时率 1–3× ≈ 10²–10³ steps/s，10⁸ 步要数天到数周；CPU 64 进程 ≈ 10⁴ steps/s
- GPU 4096 环境（MJX/Isaac Lab，单张 4090）≈ 10⁵–10⁷ steps/s，10⁸ 步只要数十分钟
- 参考量级：ANYmal 步态 4096 环境 × 4096 步/迭代（≈1.7×10⁷ 步/迭代）约 20 分钟训完；RL 样本复杂度没变，是采样价格变了
- MJX 实现：jax.vmap 把单环境 mjx.step 批量化，jax.jit 编译整个 rollout，策略前向同卡执行、采样零拷贝
- Isaac Lab 对应物是 ManagerBasedRLEnv，scene.num_envs 一行改并行度

### URDF、MJCF、USD、SDF、glTF 各自的定位与局限？

- URDF：ROS 生态机器人树描述；局限是只支持树结构（无闭环）、无场景与物理参数
- MJCF：MuJoCo 原生，URDF 超集（闭环、tendon、执行器模型、接触参数、关键帧），但生态绑定 MuJoCo
- USD：NVIDIA/Pixar 场景描述，分层组合（reference/payload/override）+ 物理 schema，Omniverse 基石
- SDF：Gazebo 世界与模型，URDF 超集含光源/传感器；glTF：“3D 界 JPEG”，只有网格与 PBR 材质、无物理语义
- 凹形网格必须做 convex decomposition（V-HACD 经典、CoACD 2023 更薄更贴合）才能高效碰撞；资产库：Objaverse（80 万+）、YCB（标准质量属性）、PartNet-Mobility/GAPartNet（铰接部件）、RoboCasa（厨房场景）

## ROS 2 与实时系统

### 话题、服务、动作有什么区别？QoS 最常踩什么坑？

- 话题：发布-订阅、异步、多对多，适合高频传感器流与控制指令；服务：请求-响应、同步阻塞，适合一次性调用；动作：目标/反馈/结果组合，适合长任务（导航），支持取消
- QoS 三要素：reliability（RELIABLE 重传 vs BEST_EFFORT 丢弃）、durability（TRANSIENT_LOCAL 补发最后一条 vs VOLATILE）、history（KEEP_LAST depth）
- 最大坑：发布/订阅两端 QoS 不兼容时连接根本不建立，现象是“话题存在但收不到数据”；用 ros2 topic info -v 查两端
- 底层是 DDS（去中心化发现、实时能力）；换 FastDDS/CycloneDDS 行为有差异
- tf2 是带时间戳的坐标树服务，时间戳不同步抛 extrapolation 错误；robot_state_publisher 由 URDF + /joint_states 发布全树 TF；rosbag2 录制回放是复现实验标配

### 为什么控制指令话题要用 BEST_EFFORT + KEEP_LAST(1)？

- 控制指令价值随时间衰减：500 Hz 控制下一条延迟 50 ms 的旧指令比没有指令更危险
- RELIABLE 会重传 + 排队，网络抖动时指令积压，机器人执行的是“过去的你”
- BEST_EFFORT + depth=1 保证下游永远拿最新一帧；丢帧由控制器零阶保持（ZOH）吸收
- Python GIL 与定时器抖动决定 rclpy 适合 ≤500 Hz 原型；1 kHz 以上力矩环需 C++ 节点或实时线程

### 说出机器人控制系统的频率分层（数量级）

- 电流环/FOC：8–20 kHz（驱动器 MCU/FPGA）；力矩环：1 kHz；关节位置环：200–1000 Hz
- 状态估计：200–500 Hz；WBC 全身控制：500–1000 Hz（QP 预算 1–2 ms）；MPC：100–500 Hz（QP 预算 2–10 ms）
- RL 小 MLP 策略：50–200 Hz（前向 <1 ms，瓶颈在观测管线）；VLA 大模型：2–20 Hz，靠 action chunking 输出动作块由下层高频插值消化
- 设计原则：每层周期 ≤ 上层所控带宽的 1/10；层间用动作块 + 平滑插值解耦；任何一层卡顿时下层 ZOH 或衰减到安全姿态

## Sim-to-real

### sim-to-real gap 有哪四类来源？locomotion 里哪类最致命？

- 物理参数：摩擦（±50% 常见）、质量/质心、惯量、接触刚度阻尼 → 打滑、步态节奏不符
- 执行器：指令延迟 5–25 ms、齿轮背隙、扭矩饱和、速度相关扭矩衰减、热降额 → 高频振荡、跟踪误差随负载增大
- 传感器：噪声谱、延迟、IMU 漂移、编码器量化、相机曝光 → 状态估计发散、视觉策略失效
- 环境与通信：控制抖动、丢包、光照、地面坡度、风
- 经验排序：对 locomotion，执行器 gap > 传感器 gap > 物理参数 gap，所以 actuator net / 延迟随机化收益最大
- gap 是分布层面的：仿真只是真实分布的一个采样，缓解手段按“覆盖分布”而非“逼近单点”设计

### 域随机化怎么做？过度随机化有什么代价？替代方案是什么？

- 视觉域随机化（Tobin et al. 2017）：纹理、光照、相机位姿/内参、干扰物；动力学随机化：质量、摩擦、执行器增益、延迟、随机推力
- 配置要点：摩擦跨数量级用 log-uniform；延迟 uniform 5–25 ms；随机推力按间隔注入（Isaac Lab events 风格，每 episode 重采样）
- 过度随机化：范围宽到覆盖真实分布 3 倍，策略保守到真机也“不敢动”；先窄后宽，用真机成功率反推收窄维度
- 替代/互补：sysid（最小二乘或可微仿真拟合参数，“找准中心”与随机化“覆盖分布”叠加）；actuator net（Hwangbo et al. 2019 ANYmal，真机指令-响应数据训练电机模型嵌入仿真器）
- real2sim2real 流程：扫描重建（SfM/NeRF/3DGS）→ 凸分解 + 质量摩擦辨识 → 训练评测 → 真机少量微调，失败案例回灌

### 复现一篇仿真论文，成功率虚高时先查哪三件事？什么情况不该用仿真？

- ① 穿透“隔空取物”：碰撞体缺失或接触太软，物体穿模后被“吸”起来；② 执行器无上限：力矩/速度不限幅、PD 增益随便设，真机直接饱和；③ 观测泄漏特权信息：物体真值位姿、接触力、未来状态混入观测，真机没有这些量
- 不该用仿真的场景：透明/反光/薄壁柔性物体的视觉任务；亚毫米接触几何主导的精细装配（插销、卡扣）；软体与流体（MPM/SPH/FEM 昂贵且不成熟）
- 混合策略是默认答案：仿真预训练拿 80% 能力 + 真机少量微调补 20%，仿真始终兼任安全评测场（真机前 100 次 rollout）
