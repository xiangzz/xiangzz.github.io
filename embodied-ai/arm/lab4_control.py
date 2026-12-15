"""Lab 4：写控制代码——PD + 重力补偿、五次多项式轨迹、解析 IK。

运行：
    python lab4_control.py            # 打印指标，写 out/control_*.png
    python lab4_control.py --viewer   # 在 viewer 里看轨迹跟踪（会先算完再回放）
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

import arm_lib as A

os.makedirs("out", exist_ok=True)


def step(gravity=True):
    m, d = A.load()
    qd = np.array([0, 0.6, 0, 0, 0, 0.0])
    kp = np.array([60, 80, 60, 20, 15, 10.0])
    kd = np.array([6, 8, 6, 2, 1.5, 1.0])
    d.qpos[:6] = 0
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)
    ts, qs = [], []
    for _ in range(int(2.0 / m.opt.timestep)):
        d.ctrl[:] = A.pd_torque(m, d, d.qpos[:6], d.qvel[:6], qd, np.zeros(6), kp, kd, gravity)
        mujoco.mj_step(m, d)
        ts.append(d.time); qs.append(d.qpos[1])
    return np.asarray(ts), np.asarray(qs)


print("== 1. 阶跃：重力补偿开/关 ==")
for g in (True, False):
    ts, qs = step(g)
    s, o, e = A.step_response(ts, qs, 0.6)
    print(f"gravity_comp={g!s:<5}  final={qs[-1]:.4f} rad  ss_err={np.degrees(e):.2f} deg  "
          f"overshoot={o * 100:.1f}%")


def track(gravity=True):
    m, d = A.load()
    q0 = np.array([0, 0.3, -0.7, 0, 0.4, 0.0])
    q1 = np.array([0.8, 0.6, -0.9, 0.3, 0.4, 0.0])
    T = 1.5
    kp = np.array([60, 80, 60, 20, 15, 10.0])
    kd = np.array([6, 8, 6, 2, 1.5, 1.0])
    d.qpos[:6] = q0
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)
    ts, ees, errs = [], [], []
    for _ in range(int(T / m.opt.timestep) + 400):
        qd, qdd = A.quintic(d.time, T, q0, q1)
        d.ctrl[:] = A.pd_torque(m, d, d.qpos[:6], d.qvel[:6], qd, qdd, kp, kd, gravity)
        mujoco.mj_step(m, d)
        ts.append(d.time)
        ees.append(d.site_xpos[A.site_id(m)].copy())
        errs.append(np.linalg.norm(d.qpos[:6] - qd))
    return np.asarray(ts), np.asarray(ees), np.asarray(errs)


print("\n== 2. 五次多项式轨迹跟踪（1.5 s 走完） ==")
ts, ees, errs = track(True)
ts2, ees2, errs2 = track(False)
print(f"with comp: RMSE={np.degrees(np.sqrt(np.mean(errs ** 2))):.2f} deg, "
      f"max={np.degrees(errs.max()):.2f} deg")
print(f"no   comp: RMSE={np.degrees(np.sqrt(np.mean(errs2 ** 2))):.2f} deg, "
      f"max={np.degrees(errs2.max()):.2f} deg")

print("\n== 3. 解析 IK（腕关节置零） ==")
m, d = A.load()
for tgt in [(0.35, -0.15, 0.95), (0.30, -0.10, 0.78), (0.20, -0.05, 1.35), (0.60, 0.20, 1.00)]:
    q = A.ik_analytic_2r(tgt, [0, 0.3, -0.6, 0, 0, 0])
    if q is None:
        print(tgt, "-> 不可达（超出关节限位或工作空间）")
        continue
    err = np.linalg.norm(A.forward(m, d, q) - np.asarray(tgt))
    print(f"{tgt} -> q={np.round(q[:3], 3)}  residual={err:.2e} m")

fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
ax[0].plot(ees[:, 0], ees[:, 2], label="with comp")
ax[0].plot(ees2[:, 0], ees2[:, 2], "--", label="no comp")
ax[0].set_xlabel("x [m]"); ax[0].set_ylabel("z [m]"); ax[0].legend(); ax[0].set_title("EE path")
ax[1].plot(ts, np.degrees(errs), label="with comp")
ax[1].plot(ts2, np.degrees(errs2), "--", label="no comp")
ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("joint error [deg]"); ax[1].legend()
ax[1].set_title("Tracking error")
fig.tight_layout(); fig.savefig("out/control_track.png", dpi=150)
print("\n已写出 out/control_track.png")

if __name__ == "__main__" and "--viewer" in __import__("sys").argv:
    m, d = A.load()
    q = np.array([0, 0.45, -0.9, 0, 0.6, 0.0])
    kp = np.array([60, 80, 60, 20, 15, 10.0])
    kd = np.array([6, 8, 6, 2, 1.5, 1.0])
    d.qpos[:6] = q
    mujoco.mj_forward(m, d)
    with mujoco.viewer.launch_passive(m, d) as v:
        for _ in range(3000):
            d.ctrl[:] = A.pd_torque(m, d, d.qpos[:6], d.qvel[:6], q, np.zeros(6), kp, kd, True)
            mujoco.mj_step(m, d)
            v.sync()
