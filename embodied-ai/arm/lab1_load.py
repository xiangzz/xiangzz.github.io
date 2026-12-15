"""Lab 1：加载虚拟机械臂，看清一个仿真步到底发生了什么。

运行：
    python lab1_load.py            # 无窗口：跑 1 秒并打印状态
    python lab1_load.py --viewer   # 打开 MuJoCo viewer（拖拽、施力、暂停）
"""
import argparse
import time

import mujoco
import numpy as np


def describe(model):
    print(f"模型：{model.nbody - 1} 个刚体，{model.njnt} 个关节，{model.nu} 个执行器")
    print(f"仿真步长 dt = {model.opt.timestep * 1000:.1f} ms，积分器 = {model.opt.integrator}")
    for j in range(model.njnt):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)
        lo, hi = np.degrees(model.jnt_range[j])
        print(f"  {name}: [{lo:6.1f}, {hi:6.1f}] deg, damping={model.dof_damping[j]:.2f}")
    for a in range(model.nu):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, a)
        lo, hi = model.actuator_ctrlrange[a]
        print(f"  {name}: torque ∈ [{lo:.0f}, {hi:.0f}] N·m")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--viewer", action="store_true")
    ap.add_argument("--seconds", type=float, default=1.0)
    args = ap.parse_args()

    model = mujoco.MjModel.from_xml_path("arm6.xml")
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    describe(model)

    ee = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "ee")
    print("\n初始末端位置：", np.round(data.site_xpos[ee], 4), "m")

    if args.viewer:
        # passive viewer：主线程自己推进物理，viewer 只负责显示
        with mujoco.viewer.launch_passive(model, data) as viewer:
            t0 = time.time()
            while viewer.is_running() and time.time() - t0 < 10:
                step_start = time.time()
                mujoco.mj_step(model, data)
                viewer.sync()
                # 让仿真时间尽量贴近真实时间
                time.sleep(max(0, model.opt.timestep - (time.time() - step_start)))
        return

    n = int(args.seconds / model.opt.timestep)
    for _ in range(n):
        mujoco.mj_step(model, data)
    print(f"跑了 {n} 步（{args.seconds:.1f} s 仿真时间），ctrl 全为 0：")
    print("  qpos =", np.round(data.qpos[:6], 4))
    print("  qvel =", np.round(data.qvel[:6], 4))
    print("  末端 =", np.round(data.site_xpos[ee], 4))
    print("\n观察：没有控制时，重力把手臂压到桌面上——q2 从 0 变到约 0.67 rad，")
    print("      末端从 (0.49, 0, 1.25) 掉到约 (0.37, 0, 0.73)。")
    print("      所以“仿真里能动”不等于“能控制”：下一步给它写力矩。")


if __name__ == "__main__":
    main()
