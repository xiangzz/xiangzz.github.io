"""从现有章节拆出 32 讲页面。

用法：
    python tools/make_sessions.py            # 生成所有 extract 类型的讲
    python tools/make_sessions.py s05 s06    # 只生成指定讲
新写的讲（new=True）不生成，由作者直接创建。
"""
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link rel="icon" href="./icons/logo.png" type="image/png">
    <link rel="stylesheet" href="./vendor/katex/katex.min.css">
    <link rel="stylesheet" href="./css/style.css">
    <link rel="stylesheet" href="../prism/prism.css">
</head>
<body>
    <main id="presentation">
        <section class="slide title-slide active">
            <h1>{num} · {title_plain}</h1>
            <p>具身智能（Embodied AI）· 32 讲</p>
            <strong>{subtitle}</strong>
        </section>

        <section class="slide">
            <div class="slide-content">
                <h2>本讲目标与路线</h2>
                <div style="display:flex;gap:34px;align-items:flex-start;flex-wrap:wrap;">
                    <div style="flex:1 1 380px;">
                        <p style="margin:0 0 14px 0;color:#4B5563;"><strong>为什么现在学：</strong>{subtitle}</p>
                        <h3>学完你能</h3>
                        <ul>
{objectives}
                        </ul>
                        <p class="annotation">前置：{prereq}　·　配套：{lab}</p>
                    </div>
                    <div style="flex:1 1 300px;">
                        <h3>本讲路线</h3>
                        <ol style="margin:0;padding-left:1.2em;line-height:1.95;color:#4B5563;">
{route}
                        </ol>
                    </div>
                </div>
            </div>
        </section>

"""

FOOT = """
        <div class="progress-bar-container"><div id="progress-bar"></div></div>
        <div class="controls">
            <button id="prevBtn">上一页</button>
            <span id="slide-counter">1 / X</span>
            <button id="nextBtn">下一页</button>
        </div>
    </main>

    <script src="../prism/prism.js"></script>
    <script src="../prism/prism-autoloader.min.js"></script>
    <script src="./vendor/katex/katex.min.js"></script>
    <script src="./vendor/katex/auto-render.min.js"></script>
    <script src="./js/math.js"></script>
    <script src="./js/answers.js"></script>
    <script src="./js/ppt.js"></script>
    <script src="./js/nav.js"></script>

    <script src="../shared/ai-chat/js/chat-with-ai.js" data-subject="具身智能（Embodied AI）课程"></script>
</body>
</html>
"""

# (num, slug, title, subtitle, objectives[], prereq, lab, sources[(file, start, end|None)], new?)
S = [
    (1, "course-map", "课程地图与环境", "先跑通，再补数学；一张图看清 32 讲的位置",
     ["说清这门课最终要做出什么", "在自己的电脑上装好 MuJoCo 并跑通第一个模型", "选出一条适合自己的学习路线（含无 GPU 路线）"],
     "无", "A1 环境检查", [
        ("0-preliminary.html", "一个问题看清这门课", "考核方式"),
        ("0-preliminary.html", "怎么学才有效", "结课作品"),
        ("0-preliminary.html", "课程知识地图", "要多少次 rollout"),
        ("arm-1-build.html", "仿真栈对比", "MJCF 的五个组成部分"),
        ("arm-1-build.html", "model 与 data", "第一个实验"),
        ("arm-1-build.html", "常见报错", "本章自检清单"),
     ], False),
    (2, "numerics", "数值计算与自动求导", "把忘掉的微积分，用 NumPy 和 PyTorch 重新算一遍",
     ["用数值差分检验导数", "手写一次反向传播", "说清 float32/float64 与数值稳定性"],
     "Python 基础", "Lab 2.1 差分与自动求导", [], True),
    (3, "linear-algebra", "线性代数与几何直觉", "矩阵、特征值、SVD、最小二乘——第 3 章的地基",
     ["解释矩阵乘法在几何上做了什么", "手算 2×2 特征值与条件数", "用 SVD 理解伪逆与最小二乘"],
     "高数基本概念", "Lab 3.1 用 NumPy 做 SVD", [], True),
    (4, "probability", "概率、统计与实验设计", "为什么 50 次成功 40 次不能宣称 80%",
     ["算期望、方差与标准误", "构造并解释 95% 置信区间", "给定精度反推样本量"],
     "概率基本概念", "Lab 4.1 置信区间模拟", [
        ("0-preliminary.html", "要多少次 rollout", "开学前先破除"),
     ], True),
    (5, "arm-model", "机械臂建模与 MJCF", "把一台六轴臂写进 XML，并让物理引擎读懂它",
     ["说出 MJCF 五个块各管什么", "沿坐标链手算零位末端", "解释 model 与 data 的分工"],
     "第 1 讲", "A1 lab1", [
        ("arm-1-build.html", "MJCF 的五个组成部分", "viewer"),
        ("arm-1-build.html", "第一个实验", "常见报错"),
     ], False),
    (6, "forward-kinematics", "正运动学", "从 6 个关节角算出末端在哪",
     ["写出本臂的解析 FK", "用 mj_forward 对照解析解", "解释为什么关节正弦、末端非正弦"],
     "第 5 讲", "A2 lab2", [
        ("arm-2-observe.html", "关节空间", "记录与回放"),
     ], False),
    (7, "jacobian", "雅可比、奇异与工作空间", "哪些方向推得动，哪些方向推不动",
     ["写出 3×6 位置雅可比并用差分验证", "判断伸直与腕奇异", "用采样画出工作空间"],
     "第 6 讲", "A2 lab2", [
        ("arm-2-observe.html", "雅可比", "传感器与状态"),
     ], False),
    (8, "inverse-kinematics", "逆运动学", "给定目标位置，反推关节角",
     ["推导本臂的解析 IK", "实现阻尼最小二乘", "处理多解、限位与不可达"],
     "第 6、7 讲", "A4 lab4", [
        ("arm-4-control.html", "解析 IK（一）", "关节空间 vs 笛卡尔"),
     ], False),
    (9, "trajectory", "轨迹生成", "让关节从 A 到 B，且不抖、不超调",
     ["解释线性插值为什么会冲击", "写出五次多项式", "用 RMSE 评估跟踪质量"],
     "第 8 讲", "A4 lab4", [
        ("arm-4-control.html", "控制回路", "PD 的物理意义"),
        ("arm-4-control.html", "阶跃响应的读法", "解析 IK（一）"),
        ("3-kinematics-dynamics.html", "轨迹生成", "本章自检清单"),
     ], False),
    (10, "dynamics", "空间变换与刚体动力学", "先把旋转与齐次变换讲透，再推到 M、C、g",
     ["写出刚体动力学方程", "说清 RNEA 的递推顺序", "解释计算力矩控制为什么能线性化"],
     "第 6、9 讲", "第 3 章算例", [
        ("3-kinematics-dynamics.html", "旋转的四种表示", "运动学建模两流派"),
        ("3-kinematics-dynamics.html", "齐次变换", "运动学建模两流派"),
        ("3-kinematics-dynamics.html", "刚体动力学", "接触与摩擦"),
     ], False),
    (11, "joint-control", "关节控制与重力补偿", "PD 只负责误差，前馈负责重力",
     ["选定 kp/kd 并解释阻尼比", "用 qfrc_bias 做重力补偿", "解释饱和、极限环与稳态误差"],
     "第 9、10 讲", "A3 lab3 + A4 lab4", [
        ("arm-3-params.html", "实验方法", "实验 2 · 质量"),
        ("arm-4-control.html", "PD 的物理意义", "阶跃响应的读法"),
        ("arm-3-params.html", "实验 5 · 重力补偿", "实验 6 · 关节阻尼"),
     ], False),
    (12, "classical-control", "经典控制：PID、频域与稳定性", "把“调参靠玄学”变成“看裕度”",
     ["解释 P/I/D 各自消除什么问题", "画出一阶/二阶系统的阶跃与频率响应", "用相位裕度判断延迟能吃掉多少"],
     "微积分、复数", "Lab 12.1 PID 整定", [], True),
    (13, "contact-grasp", "接触、摩擦与抓取", "为什么“抓住”不是一个布尔事件",
     ["写出摩擦锥与力闭合条件", "逐列拼出抓取矩阵 G", "判断一个外力旋量能否被抵抗"],
     "第 10 讲", "第 9 章算例", [
        ("3-kinematics-dynamics.html", "接触与摩擦", "阻抗与导纳"),
        ("9-manipulation.html", "抓取的形式化", "抓取生成的四条路线"),
     ], False),
    (14, "task-impedance", "任务空间与阻抗", "从关节控制走到“会做任务”",
     ["把任务写成位姿序列与事件", "写出阻抗控制律并解释刚度", "说清纯位置控制在接触时为何出事"],
     "第 11、13 讲", "A5 lab5", [
        ("arm-5-tasks.html", "任务规格", "抓取位姿"),
        ("9-manipulation.html", "阻抗控制律", "灵巧操作"),
        ("arm-5-tasks.html", "阻抗控制最小式", "视觉"),
     ], False),
    (15, "behavior-cloning", "监督学习与行为克隆", "有示范时，最划算的第一步",
     ["写出 BC 的损失与训练循环", "解释多模态动作被平均的现象", "用 T² 推导分布偏移"],
     "第 9 讲", "第 7 章训练命令", [
        ("7-imitation-learning.html", "行为克隆", "动作分块"),
        ("7-imitation-learning.html", "分布偏移的定量推导", "ACT 的 chunk"),
     ], False),
    (16, "act", "动作分块与 ACT", "一次预测一段动作，把误差挡在块内",
     ["解释动作分块为什么降低 compounding", "写出 ACT 的预测目标", "算 chunk 与 temporal ensemble 的延迟"],
     "第 15 讲", "第 7 章 ACT 训练", [
        ("7-imitation-learning.html", "动作分块 + ACT", "Diffusion Policy"),
        ("7-imitation-learning.html", "ACT 的 chunk", "数据量、任务多样性"),
     ], False),
    (17, "generative-models", "生成模型：VAE、扩散与流匹配", "动作分布是多峰的，回归会平均掉它",
     ["写出 ELBO 与重参数化", "解释扩散的前向/反向过程", "比较 DDPM、DDIM 与流匹配的步数"],
     "第 15 讲", "第 7 章 Diffusion 训练", [
        ("7-imitation-learning.html", "Diffusion Policy", "预训练与大规模机器人数据"),
        ("12-world-models.html", "VAE 与 ELBO", "读懂 λ-return"),
     ], False),
    (18, "rl-basics", "强化学习基础", "MDP、值函数与策略梯度",
     ["把机器人任务写成 MDP", "推导策略梯度", "解释 on/off-policy 与方差"],
     "第 4 讲", "第 6 章 CPU 小实验", [
        ("6-reinforcement-learning.html", "MDP 建模", "PPO 详解"),
        ("6-reinforcement-learning.html", "大规模并行 RL", "奖励设计"),
        ("6-reinforcement-learning.html", "策略梯度定理", "一轮 PPO 的账本"),
     ], False),
    (19, "ppo-sac", "PPO 与 SAC", "机器人界的两个默认算法",
     ["写出 PPO clip 目标并解释截断方向", "解释 SAC 的最大熵目标", "比较样本效率与稳定性"],
     "第 18 讲", "第 6 章训练脚本", [
        ("6-reinforcement-learning.html", "PPO 详解", "大规模并行 RL"),
        ("6-reinforcement-learning.html", "一轮 PPO 的账本", "PPO / SAC / TD3"),
     ], False),
    (20, "offline-rl", "真机 RL 与算法选型", "数据贵的时候，怎么把每个样本用尽",
     ["解释 replay buffer 与 UTD", "比较 RLPD 与 BC 的适用边界", "设计真机训练的安全层"],
     "第 19 讲", "第 6 章真机实验", [
        ("6-reinforcement-learning.html", "SAC", "大规模并行 RL"),
        ("6-reinforcement-learning.html", "真机 RL 的安全层", "评测协议"),
        ("7-imitation-learning.html", "训练实战", "评测协议"),
        ("6-reinforcement-learning.html", "PPO / SAC / TD3", "本章自检清单"),
     ], False),
    (21, "sim2real", "Sim-to-Real", "仿真里学会，真机上不崩",
     ["列出 sim2real 的四类差距", "设计域随机化范围", "用置信区间量化真机退化"],
     "第 19 讲", "第 6/13 章算例", [
        ("6-reinforcement-learning.html", "课程学习与域随机化", "训练故障排查"),
        ("13-deployment-safety.html", "观测一致性", "运行架构"),
        ("13-deployment-safety.html", "sim2real 差距的量化", "上线前部署清单"),
     ], False),
    (22, "vla-intro", "VLA 导论：从规划到端到端", "先看清 VLA 解决什么问题，再谈架构",
     ["解释注意力的 Q/K/V 与复杂度", "说清 tokenizer 与动作 token 的区别", "解释 LoRA 为什么省显存"],
     "深度学习基础", "第 8 章微调代码", [
        ("8-vla-models.html", "VLA 是什么", "核心设计选择"),
        ("8-vla-models.html", "训练数据配方", "微调实战"),
     ], False),
    (23, "vla", "VLA 架构、微调与部署", "动作表示、双系统、LoRA 与延迟",
     ["比较动作表示的三条路线", "解释双系统的频率分工", "跑通一次 LoRA 微调或推理"],
     "第 22 讲", "第 8 章微调", [
        ("8-vla-models.html", "核心设计选择", "跨本体泛化"),
        ("8-vla-models.html", "微调实战", "推理成本"),
        ("8-vla-models.html", "误差累积算例", "高层规划"),
     ], False),
    (24, "camera", "相机模型与视觉前端", "一个像素如何变成三维点，时间戳为何重要",
     ["写出针孔模型与内参矩阵", "解释外参、重投影误差", "做一次手眼标定"],
     "第 3 讲", "第 5 章针孔/时间同步", [
        ("5-perception-state.html", "观测空间选型", "视觉骨干"),
        ("5-perception-state.html", "视觉骨干", "6D 位姿估计"),
        ("5-perception-state.html", "针孔模型", "IMU 预积分"),
        ("5-perception-state.html", "时间同步与延迟预算", "本章自检清单"),
     ], False),
    (25, "pointcloud", "点云与 6D 位姿", "从深度图到可抓取的位姿",
     ["说清 ICP 与特征配准的差别", "解释 ADD/ADD-S 指标", "判断位姿误差对抓取的影响"],
     "第 24 讲", "第 5 章配准实验", [
        ("5-perception-state.html", "6D 位姿估计", "深度传感技术"),
        ("5-perception-state.html", "深度传感技术", "点云处理管线"),
        ("5-perception-state.html", "点云处理管线", "场景表示"),
        ("5-perception-state.html", "位姿估计的验收", "时间同步与延迟预算"),
     ], False),
    (26, "state-estimation", "状态估计与滤波", "把噪声传感器变成可用状态",
     ["写出贝叶斯滤波的预测/更新", "跑通 1D 卡尔曼滤波", "解释 IMU 预积分的作用"],
     "第 4、24 讲", "第 5 章 KF 算例", [
        ("5-perception-state.html", "状态估计：贝叶斯滤波", "人体感知"),
        ("5-perception-state.html", "IMU 预积分", "位姿估计的验收"),
        ("5-perception-state.html", "卡尔曼滤波", "位姿估计的验收"),
     ], False),
    (27, "data", "数据采集与遥操作", "数据是瓶颈，质量比数量更贵",
     ["比较七种采集范式", "解释主从映射与 IK 重定向", "用 Wilson 区间判断数据够不够"],
     "第 14 讲", "第 11 章数据实验", [
        ("11-data-teleoperation.html", "图表：数据金字塔", "遥操作映射"),
        ("11-data-teleoperation.html", "遥操作映射", "ALOHA"),
        ("11-data-teleoperation.html", "时间同步与空间标定", "语言标注"),
        ("11-data-teleoperation.html", "成功率、置信区间", "数据质量检查"),
     ], False),
    (28, "ros2", "ROS 2 + Gazebo + MoveIt", "把算法接成一条能跑的系统",
     ["写出 URDF 与 MJCF 的对应关系", "说清 ros2_control 的三层结构", "用 MoveIt 规划并执行一条轨迹"],
     "第 5 讲；建议有 Ubuntu/WSL2", "A6 命令", [
        ("arm-6-ros.html", "URDF 与 MJCF", "ros2_control 架构"),
        ("arm-6-ros.html", "ros2_control 架构", "Gazebo 加载"),
        ("arm-6-ros.html", "Gazebo 加载", "执行前必读"),
        ("arm-6-ros.html", "最小命令序列", "常见坑"),
     ], False),
    (29, "world-models", "世界模型", "让机器人在“想象”里先试错",
     ["区分世界模型的三种用法", "写出 ELBO 与潜空间 rollout", "解释模型误差如何随 horizon 放大"],
     "第 17、19 讲", "第 12 章 Warp 代码", [
        ("12-world-models.html", "先分清", "图表：世界模型"),
        ("12-world-models.html", "潜变量世界模型", "读懂 λ-return"),
        ("12-world-models.html", "Dreamer", "视频生成路线"),
     ], False),
    (30, "deployment", "部署、实时与安全", "从“能跑”到“敢让人靠近”",
     ["拆解端到端延迟预算", "用 FMEA 排序风险", "写出 CBF 约束并解释 α"],
     "第 28 讲", "第 13 章执行循环", [
        ("13-deployment-safety.html", "端到端延迟预算", "频率分层与解耦"),
        ("13-deployment-safety.html", "实时系统与调度", "推理加速"),
        ("13-deployment-safety.html", "运行架构", "安全层分级"),
        ("13-deployment-safety.html", "安全滤波", "碰撞能量"),
        ("13-deployment-safety.html", "上线前部署清单", "代码示例"),
     ], False),
    (31, "workshop-1", "工作坊 I：选题、基线与数据", "把项目从最后两周提前到第 8 周",
     ["写出可检验的任务书与指标", "跑通一个最小基线", "列出数据与算力预算"],
     "第 14–21 讲", "项目仓库初始化", [], True),
    (32, "workshop-2", "工作坊 II：评测、复现与答辩", "让别人能按你的仓库复现结果",
     ["用 3 个种子与置信区间报告结果", "定位失败模式并做消融", "按评分量规自检"],
     "第 31 讲", "第 14 章清单", [
        ("14-project.html", "工程规范", "答辩问题清单"),
     ], False),
]


def sections(path):
    s = open(os.path.join(BASE, path), encoding="utf-8").read()
    return re.findall(r'<section class="slide[^>]*>.*?</section>', s, re.S)


def h2_of(sec):
    m = re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S)
    return re.sub("<[^>]+>", "", m.group(1)).strip() if m else ""


def pick(secs, start, end):
    idx = [i for i, x in enumerate(secs) if start in h2_of(x)]
    if not idx:
        raise SystemExit(f"找不到起始页：{start}")
    a = idx[0]
    if end is None:
        b = len(secs)
    else:
        b = None
        for i in range(a + 1, len(secs)):
            if end in h2_of(secs[i]):
                b = i
                break
        if b is None:
            raise SystemExit(f"找不到结束页：{start} -> {end}")
    out = []
    for x in secs[a:b]:
        if "slide title-slide" in x:
            continue
        if "学这一章之前" in h2_of(x) or "学这一讲之前" in h2_of(x):
            continue
        out.append(x.replace('class="slide active"', 'class="slide"'))
    return out


def build(entry):
    num, slug, title, sub, objs, prereq, lab, sources, is_new = entry
    if is_new:
        return None
    body = []
    for f, a, b in sources:
        body += pick(sections(f), a, b)
    # 去重：同一标题只保留第一次出现（多段来源可能重叠）
    seen, uniq = set(), []
    for x in body:
        key = re.sub(r"\s+", "", h2_of(x))
        if key and key in seen:
            continue
        seen.add(key)
        uniq.append(x)
    body = uniq

    # 每讲末尾追加源章节的自检清单与自测题（若本讲范围内没有）
    if sources:
        primary = sections(sources[0][0])
        have = "".join(body)
        for x in primary:
            h = h2_of(x)
            if ("自检清单" in h or "自测" in h) and x.split("</h2>")[-1][:40] not in have:
                x = x.replace('</h2>', '</h2>\n                <p class="annotation">本页覆盖整章；页码指参考讲义对应章节，本讲只覆盖其中一部分。</p>', 1)
                body.append(x.replace('class="slide active"', 'class="slide"'))
    obj_html = "\n".join(f"                        <li>{o}</li>" for o in objs)
    route = []
    for x in body:
        h = h2_of(x)
        if not h or "自检清单" in h or "自测" in h:
            continue
        route.append(h if len(h) <= 22 else h[:22] + "…")
        if len(route) >= 8:
            break
    route_html = "\n".join(f"                            <li>{r}</li>" for r in route)
    html = HEAD.format(num=f"S{num:02d}", title=f"S{num:02d} · {title}", title_plain=title,
                       subtitle=sub, objectives=obj_html, prereq=prereq, lab=lab, route=route_html)
    html += "\n\n" + "\n\n".join(body) + FOOT
    fn = f"s{num:02d}-{slug}.html"
    open(os.path.join(BASE, fn), "w", encoding="utf-8").write(html)
    return fn


if __name__ == "__main__":
    only = set(sys.argv[1:])
    made = []
    for e in S:
        if only and e[1] not in only and f"s{e[0]:02d}" not in only:
            continue
        fn = build(e)
        if fn:
            made.append(fn)
    print("generated", len(made), "sessions")
    for f in made:
        print(" ", f)
