"""Lab 3：改一个参数，看运动怎么变——增益、质量、力矩上限、控制周期。

运行：python lab3_params.py
输出：终端对比表 + out/params_*.png
"""
import os
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

import arm_lib as A

os.makedirs("out", exist_ok=True)
TARGET = 0.6


def run(kp2=80, kd2=8, gravity=True, decimation=1, tau_limit=None, xml=None, T=4.0):
    m, d = A.load(xml) if xml else A.load()
    kp = np.array([60, kp2, 60, 20, 15, 10.0])
    kd = np.array([6, kd2, 6, 2, 1.5, 1.0])
    qd = np.array([0, TARGET, 0, 0, 0, 0.0])
    d.qpos[:6] = 0
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)
    ts, qs, taus = [], [], []
    tau = np.zeros(6)
    for i in range(int(T / m.opt.timestep)):
        if i % decimation == 0:
            tau = A.pd_torque(m, d, d.qpos[:6], d.qvel[:6], qd, np.zeros(6), kp, kd, gravity)
            if tau_limit is not None:
                tau[1] = float(np.clip(tau[1], -tau_limit, tau_limit))
        d.ctrl[:] = tau
        mujoco.mj_step(m, d)
        ts.append(d.time); qs.append(d.qpos[1]); taus.append(tau[1])
    ts, qs = np.asarray(ts), np.asarray(qs)
    settle, over, ss = A.step_response(ts, qs, TARGET)
    return ts, qs, dict(settle=settle, overshoot=over, ss=ss,
                        tau_max=float(np.abs(taus).max()))


def show(name, r):
    s = "never" if r["settle"] == float("inf") else f"{r['settle'] * 1000:.0f} ms"
    print(f"{name:<26} settle={s:>8}  overshoot={r['overshoot'] * 100:5.1f}%  "
          f"ss_err={np.degrees(r['ss']):5.2f} deg  |tau|max={r['tau_max']:5.1f}")


print("== 1. PD 增益 ==")
for kp, kd in [(20, 2), (80, 8), (320, 32)]:
    show(f"kp={kp}, kd={kd}", run(kp, kd)[2])

print("\n== 2. 前臂质量（其余不变） ==")
src = open("arm6.xml", encoding="utf-8").read()
heavy = src.replace('fromto="0 0 0 0 0 0.30" size="0.030"\n                mass="1.2"',
                    'fromto="0 0 0 0 0 0.30" size="0.030"\n                mass="3.0"')
HEAVY = os.path.join(tempfile.gettempdir(), "arm6_heavy_lab.xml")
open(HEAVY, "w", encoding="utf-8").write(heavy)
show("m2=1.2 kg", run()[2])
show("m2=3.0 kg", run(xml=HEAVY)[2])

print("\n== 3. 力矩上限 ==")
for lim in (None, 15, 8):
    show(f"limit={lim if lim else 80} N*m", run(tau_limit=lim)[2])

print("\n== 4. 控制周期 ==")
for dec in (1, 10, 50):
    show(f"{dec * 2} ms", run(decimation=dec)[2])

print("\n== 5. 重力补偿 ==")
show("with comp", run(gravity=True)[2])
show("no comp", run(gravity=False)[2])

# 出图
fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
for kp, kd, lab in [(20, 2, "kp=20"), (80, 8, "kp=80"), (320, 32, "kp=320")]:
    ts, qs, _ = run(kp, kd)
    ax[0].plot(ts, np.degrees(qs), label=lab)
ax[0].axhline(np.degrees(TARGET), ls="--", c="k", lw=1)
ax[0].set_xlabel("t [s]"); ax[0].set_ylabel("q2 [deg]"); ax[0].legend(); ax[0].set_title("PD gain")
for dec, lab in [(1, "2 ms"), (10, "20 ms"), (50, "100 ms")]:
    ts, qs, _ = run(decimation=dec)
    ax[1].plot(ts, np.degrees(qs), label=lab)
ax[1].axhline(np.degrees(TARGET), ls="--", c="k", lw=1)
ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("q2 [deg]"); ax[1].legend(); ax[1].set_title("Control period")
fig.tight_layout(); fig.savefig("out/params_gain_dt.png", dpi=150)
print("\n已写出 out/params_gain_dt.png")
