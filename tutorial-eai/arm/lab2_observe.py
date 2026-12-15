"""Lab 2：观察机械臂的运动——正运动学、关节轨迹与末端轨迹。

运行：
    python lab2_observe.py             # 打印 FK 对照表，输出 out/fk_check.csv 与 out/ee_path.png
    python lab2_observe.py --viewer    # 在 viewer 里看正弦运动
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

A, B, SHOULDER_Z = 0.30, 0.49, 0.95   # 肩→肘、肘→末端、肩高


def fk_analytic(q):
    """本臂的解析 FK（腕关节为 0）：先算平面，再绕 z 轴转 q1。"""
    x_r = A * np.sin(q[1]) + B * np.cos(q[1] + q[2])
    z = SHOULDER_Z + A * np.cos(q[1]) - B * np.sin(q[1] + q[2])
    return np.array([x_r * np.cos(q[0]), x_r * np.sin(q[0]), z])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--viewer", action="store_true")
    args = ap.parse_args()

    model = mujoco.MjModel.from_xml_path("arm6.xml")
    data = mujoco.MjData(model)
    ee = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "ee")

    print(f"{'q1':>6} {'q2':>6} {'q3':>6} | {'解析 x,y,z':^26} | {'MuJoCo x,y,z':^26} | 误差")
    for q in ([0, 0, 0, 0, 0, 0], [0, 0.45, -0.9, 0, 0, 0],
              [0.8, 0.3, -0.5, 0, 0, 0], [-0.6, -0.2, 0.4, 0, 0, 0]):
        p1 = fk_analytic(q)
        data.qpos[:6] = q
        mujoco.mj_forward(model, data)
        p2 = data.site_xpos[ee].copy()
        print(f"{q[0]:6.2f} {q[1]:6.2f} {q[2]:6.2f} | {np.round(p1, 4)} | {np.round(p2, 4)} | {np.linalg.norm(p1 - p2):.2e}")

    os.makedirs("out", exist_ok=True)
    rows = []
    path = []
    n = 2000
    if args.viewer:
        with mujoco.viewer.launch_passive(model, data) as v:
            for i in range(n):
                t = i * model.opt.timestep
                q = np.zeros(6)
                q[0] = 0.5 * np.sin(2 * np.pi * 0.25 * t)
                q[1] = 0.45 + 0.35 * np.sin(2 * np.pi * 0.4 * t)
                q[2] = -0.9 + 0.30 * np.sin(2 * np.pi * 0.4 * t + 0.8)
                data.qpos[:6] = q
                mujoco.mj_forward(model, data)
                v.sync()
                path.append(data.site_xpos[ee].copy())
                rows.append([t, *q, *data.site_xpos[ee]])
    else:
        for i in range(n):
            t = i * model.opt.timestep
            q = np.zeros(6)
            q[0] = 0.5 * np.sin(2 * np.pi * 0.25 * t)
            q[1] = 0.45 + 0.35 * np.sin(2 * np.pi * 0.4 * t)
            q[2] = -0.9 + 0.30 * np.sin(2 * np.pi * 0.4 * t + 0.8)
            data.qpos[:6] = q
            mujoco.mj_forward(model, data)
            path.append(data.site_xpos[ee].copy())
            rows.append([t, *q, *data.site_xpos[ee]])
    np.savetxt("out/fk_check.csv", np.asarray(rows), delimiter=",",
               header="t,q1,q2,q3,q4,q5,q6,x,y,z", comments="")
    path = np.asarray(path)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].plot(path[:, 0], path[:, 2])
    ax[0].set_xlabel("x [m]"); ax[0].set_ylabel("z [m]"); ax[0].set_title("EE path (x-z side view)")
    arr = np.asarray(rows)
    ax[1].plot(arr[:, 0], arr[:, 2], label="q2")
    ax[1].plot(arr[:, 0], arr[:, 3], label="q3")
    ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("angle [rad]"); ax[1].legend(); ax[1].set_title("Joint trajectories")
    fig.tight_layout(); fig.savefig("out/ee_path.png", dpi=150)
    print("\n已写出 out/fk_check.csv 与 out/ee_path.png")
    print("结论：关节是正弦，末端轨迹却不是正弦——FK 是非线性的。")


if __name__ == "__main__":
    main()
