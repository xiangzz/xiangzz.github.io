"""生成课件所需的全部实验数字与图。运行：python experiments.py

输出到系统临时目录：arm_metrics.json 与 fig_*.png；数字直接写进正文，可逐条复现。
"""
import json
import os
import tempfile
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import arm_lib as A
import mujoco

RNG = np.random.default_rng(7)
M = {}
OUT = tempfile.gettempdir()


def pd_step(kp2, kd2, T=3.0, gravity=True, decimation=1, tau_limit=None, xml=None):
    m, d = A.load(xml) if xml else A.load()
    q0 = np.zeros(6)
    qd = np.array([0, 0.6, 0, 0, 0, 0.0])
    kp = np.array([60, kp2, 60, 20, 15, 10.0])
    kd = np.array([6, kd2, 6, 2, 1.5, 1.0])
    d.qpos[:6] = q0
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)
    n = int(T / m.opt.timestep)
    ts, qs, taus = [], [], []
    tau = np.zeros(6)
    for i in range(n):
        if i % decimation == 0:
            tau = A.pd_torque(m, d, d.qpos[:6], d.qvel[:6], qd, np.zeros(6), kp, kd, gravity)
            if tau_limit is not None:
                tau[1] = float(np.clip(tau[1], -tau_limit, tau_limit))
        d.ctrl[:] = tau
        mujoco.mj_step(m, d)
        ts.append(d.time)
        qs.append(d.qpos[1])
        taus.append(tau[1])
    ts, qs, taus = map(np.asarray, (ts, qs, taus))
    settle, overshoot, ss = A.step_response(ts, qs, 0.6)
    rise = ts[np.argmax(qs > 0.54)] if np.any(qs > 0.54) else float("nan")
    return dict(t=ts, q=qs, tau=taus, settle=settle, overshoot=overshoot,
                ss=ss, rise=float(rise), tau_max=float(np.abs(taus).max()),
                final=float(qs[-1]))


# ---------- E1 工作空间 ----------
m, d = A.load()
pts = []
rng = np.random.default_rng(1)
for _ in range(20000):
    q = np.array([rng.uniform(-np.pi, np.pi),
                  rng.uniform(*m.jnt_range[1]),
                  rng.uniform(*m.jnt_range[2]), 0, 0, 0])
    p = A.forward(m, d, q)
    pts.append(p)
pts = np.asarray(pts)
r = np.hypot(pts[:, 0], pts[:, 1])
M["workspace"] = dict(max_r=float(r.max()), min_r=float(r.min()),
                      z_max=float(pts[:, 2].max()), z_min=float(pts[:, 2].min()),
                      r_at_table=float(r[pts[:, 2] < 0.80].max()),
                      samples=len(r))
M["model"] = dict(
    timestep=float(m.opt.timestep),
    torque_limits=[float(x) for x in m.actuator_ctrlrange[:, 1]],
    ranges_deg=[[round(float(np.degrees(v)), 1) for v in row] for row in m.jnt_range[:6]],
    masses=[float(m.body_mass[i]) for i in range(1, 8)],
    total_mass=float(m.body_subtreemass[1]),
    upper=0.30, fore=0.49, shoulder_z=0.95,
)

fig, ax = plt.subplots(figsize=(4.6, 3.8))
ax.scatter(r, pts[:, 2], s=0.3, alpha=0.15, c="#2f6f8f")
ax.axhline(0.75, color="#8a6d3b", lw=2, label="table top z=0.75")
ax.axhline(0.95, color="#999", ls="--", lw=1, label="shoulder z=0.95")
ax.set_xlabel("radial distance r [m]"); ax.set_ylabel("z [m]")
ax.set_title("Sampled workspace (20k joint configs)")
ax.set_xlim(0, 0.9); ax.set_ylim(0.35, 1.8); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_workspace.png"), dpi=150)

# ---------- E2 PD 阶跃：增益与重力补偿 ----------
for tag, kw in [("kp20", dict(kp2=20, kd2=2)), ("kp80", dict(kp2=80, kd2=8)),
                ("kp320", dict(kp2=320, kd2=32))]:
    s = pd_step(**kw)
    M[tag] = {k: s[k] for k in ("settle", "overshoot", "ss", "rise", "tau_max", "final")}
s_nog = pd_step(80, 8, gravity=False)
M["nocomp"] = {k: s_nog[k] for k in ("settle", "overshoot", "ss", "rise", "tau_max", "final")}

fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
for tag, lab in [("kp20", "kp=20,kd=2"), ("kp80", "kp=80,kd=8"), ("kp320", "kp=320,kd=32")]:
    s = pd_step(kp2=int(tag[2:]), kd2=int(tag[2:]) // 10)
    ax[0].plot(s["t"], np.degrees(s["q"]), label=lab)
ax[0].axhline(34.38, ls="--", c="k", lw=1, label="target 34.4 deg")
ax[0].set_xlabel("t [s]"); ax[0].set_ylabel("q2 [deg]"); ax[0].legend(fontsize=8)
ax[0].set_title("Joint 2 step response vs PD gain")
ax[1].plot(s_nog["t"], np.degrees(s_nog["q"]), label="no gravity comp")
s = pd_step(80, 8)
ax[1].plot(s["t"], np.degrees(s["q"]), label="with gravity comp")
ax[1].axhline(34.38, ls="--", c="k", lw=1)
ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("q2 [deg]"); ax[1].legend(fontsize=8)
ax[1].set_title("Gravity compensation on/off (kp=80,kd=8)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_step.png"), dpi=150)

# ---------- E3 质量变化 ----------
src = open(A.MODEL_PATH, encoding="utf-8").read()
heavy = src.replace('fromto="0 0 0 0 0 0.30" size="0.030"\n                mass="1.2"',
                    'fromto="0 0 0 0 0 0.30" size="0.030"\n                mass="3.0"')
assert heavy != src
open(os.path.join(OUT, "arm6_heavy.xml"), "w", encoding="utf-8").write(heavy)
s_heavy = pd_step(80, 8, xml=os.path.join(OUT, "arm6_heavy.xml"))
M["heavy"] = {k: s_heavy[k] for k in ("settle", "overshoot", "ss", "rise", "tau_max", "final")}

fig, ax = plt.subplots(figsize=(5, 3.4))
ax.plot(s["t"], np.degrees(s["q"]), label="m2 = 1.2 kg")
ax.plot(s_heavy["t"], np.degrees(s_heavy["q"]), label="m2 = 3.0 kg")
ax.axhline(34.38, ls="--", c="k", lw=1)
ax.set_xlabel("t [s]"); ax.set_ylabel("q2 [deg]"); ax.legend(fontsize=8)
ax.set_title("Same gains, heavier forearm")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_mass.png"), dpi=150)

# ---------- E4 力矩限幅 ----------
s_lim = pd_step(80, 8, tau_limit=15)
M["taulimit"] = {k: s_lim[k] for k in ("settle", "overshoot", "ss", "rise", "tau_max", "final")}
s_lim2 = pd_step(80, 8, tau_limit=8)
M["taulimit8"] = {k: s_lim2[k] for k in ("settle", "overshoot", "ss", "rise", "tau_max", "final")}

fig, ax = plt.subplots(figsize=(5, 3.4))
ax.plot(s["t"], np.degrees(s["q"]), label="limit 80 N·m")
ax.plot(s_lim["t"], np.degrees(s_lim["q"]), label="limit 15 N·m")
ax.plot(s_lim2["t"], np.degrees(s_lim2["q"]), label="limit 8 N·m")
ax.axhline(34.38, ls="--", c="k", lw=1)
ax.set_xlabel("t [s]"); ax.set_ylabel("q2 [deg]"); ax.legend(fontsize=8)
ax.set_title("Torque saturation")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_limit.png"), dpi=150)

# ---------- E5 控制周期 ----------
for tag, dec in [("dec1", 1), ("dec10", 10), ("dec50", 50)]:
    s_dt = pd_step(80, 8, decimation=dec, T=4.0)
    M[tag] = {k: s_dt[k] for k in ("settle", "overshoot", "ss", "rise", "tau_max", "final")}
    M[tag]["dt_ms"] = dec * 2

fig, ax = plt.subplots(figsize=(5, 3.4))
for tag, lab in [("dec1", "2 ms"), ("dec10", "20 ms"), ("dec50", "100 ms")]:
    s_dt = pd_step(80, 8, decimation=int(tag[3:]), T=4.0)
    ax.plot(s_dt["t"], np.degrees(s_dt["q"]), label=lab)
ax.axhline(34.38, ls="--", c="k", lw=1)
ax.set_xlabel("t [s]"); ax.set_ylabel("q2 [deg]"); ax.legend(fontsize=8)
ax.set_title("Control period (zero-order hold)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_dt.png"), dpi=150)

# ---------- E6 IK ----------
targets = [(0.35, -0.15, 0.95), (0.30, 0.10, 1.05), (0.45, 0.00, 1.00),
           (0.25, 0.20, 1.10), (0.40, -0.20, 0.90), (0.20, -0.05, 1.35)]
iks = []
for tgt in targets:
    t0 = time.perf_counter()
    q, err = A.ik_position(m, d, tgt, [0, 0.4, -0.8, 0, 0.4, 0], iters=300)
    dt = (time.perf_counter() - t0) * 1e3
    qa = A.ik_analytic_2r(tgt, [0, 0.4, -0.8, 0, 0, 0])
    err_a = None if qa is None else float(np.linalg.norm(np.asarray(tgt) - A.forward(m, d, qa)))
    iks.append(dict(target=list(tgt), q=np.round(q[:3], 4).tolist(),
                    err=err, ms=dt,
                    q_analytic=None if qa is None else np.round(qa[:3], 4).tolist(),
                    err_analytic=err_a))
M["ik"] = iks

# ---------- E7 轨迹跟踪 ----------
def track(gravity=True):
    m2, d2 = A.load()
    q0 = np.array([0, 0.3, -0.7, 0, 0.4, 0.0])
    q1 = np.array([0.8, 0.6, -0.9, 0.3, 0.4, 0.0])
    T = 1.5
    kp = np.array([60, 80, 60, 20, 15, 10.0])
    kd = np.array([6, 8, 6, 2, 1.5, 1.0])
    d2.qpos[:6] = q0
    d2.qvel[:] = 0
    mujoco.mj_forward(m2, d2)
    ts, qs, ees, errs = [], [], [], []
    for i in range(int(T / m2.opt.timestep) + 400):
        t = d2.time
        qd, qdd = A.quintic(t, T, q0, q1)
        tau = A.pd_torque(m2, d2, d2.qpos[:6], d2.qvel[:6], qd, qdd, kp, kd, gravity)
        d2.ctrl[:] = tau
        mujoco.mj_step(m2, d2)
        ts.append(t); qs.append(d2.qpos[:6].copy())
        ees.append(d2.site_xpos[A.site_id(m2)].copy())
        errs.append(np.linalg.norm(d2.qpos[:6] - qd))
    return np.asarray(ts), np.asarray(qs), np.asarray(ees), np.asarray(errs)

ts, qs, ees, errs = track(True)
ts2, qs2, ees2, errs2 = track(False)
M["track"] = dict(rmse_joint=float(np.sqrt(np.mean(errs ** 2))),
                  max_joint=float(errs.max()),
                  rmse_nocomp=float(np.sqrt(np.mean(errs2 ** 2))),
                  max_nocomp=float(errs2.max()))
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ax[0].plot(ees[:, 0], ees[:, 2], label="with comp")
ax[0].plot(ees2[:, 0], ees2[:, 2], "--", label="no comp")
ax[0].set_xlabel("x [m]"); ax[0].set_ylabel("z [m]"); ax[0].legend(fontsize=8)
ax[0].set_title("EE path in x-z plane")
ax[1].plot(ts, np.degrees(errs), label="with comp")
ax[1].plot(ts2, np.degrees(errs2), "--", label="no comp")
ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("joint tracking error [deg]"); ax[1].legend(fontsize=8)
ax[1].set_title("Quintic joint trajectory tracking")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_track.png"), dpi=150)

# ---------- E8 抓取-放置 ----------
def pick_place(cube_xy, drop_xy, grasp_z=0.80, above=0.10, verbose=False):
    m3, d3 = A.load()
    cube_j = mujoco.mj_name2id(m3, mujoco.mjtObj.mjOBJ_JOINT, "cube_free")
    adr = m3.jnt_qposadr[cube_j]
    d3.qpos[adr:adr + 3] = [cube_xy[0], cube_xy[1], 0.78]
    d3.qpos[adr + 3:adr + 7] = [1, 0, 0, 0]
    mujoco.mj_forward(m3, d3)
    q = np.array([0, 0.3, -0.6, 0, 0, 0.0])
    kp = np.array([120, 160, 120, 40, 30, 20.0])
    kd = np.array([12, 16, 12, 4, 3, 2.0])
    suction = False
    offset = None
    path = []
    events = [("above_pick", (cube_xy[0], cube_xy[1], 0.78 + above), 0.8),
              ("at_pick", (cube_xy[0], cube_xy[1], 0.78), 0.6),
              ("lift", (cube_xy[0], cube_xy[1], 0.78 + 0.16), 0.8),
              ("above_drop", (drop_xy[0], drop_xy[1], 0.78 + 0.16), 1.0),
              ("at_drop", (drop_xy[0], drop_xy[1], 0.80), 0.6),
              ("release", (drop_xy[0], drop_xy[1], 0.92), 0.5)]
    ok = True
    qd = q.copy()
    for name, tgt, dur in events:
        if name == "release":
            suction = False
        qa = A.ik_analytic_2r(tgt, q)
        if qa is None:
            ok = False
            break
        q = qa
        err = 0.0
        qd = q.copy()
        n = int(dur / m3.opt.timestep)
        for _ in range(n):
            tau = A.pd_torque(m3, d3, d3.qpos[:6], d3.qvel[:6], qd, np.zeros(6), kp, kd, True)
            d3.ctrl[:] = tau
            mujoco.mj_step(m3, d3)
            if name == "at_pick" and np.linalg.norm(d3.site_xpos[A.site_id(m3)] - tgt) < 0.03:
                if not suction:
                    suction = True
                    offset = d3.qpos[adr:adr + 3].copy() - d3.site_xpos[A.site_id(m3)].copy()
            if suction:
                d3.qpos[adr:adr + 3] = d3.site_xpos[A.site_id(m3)] + offset
                d3.qpos[adr + 3:adr + 7] = [1, 0, 0, 0]
                d3.qvel[m3.jnt_dofadr[cube_j]:m3.jnt_dofadr[cube_j] + 6] = 0
            path.append(d3.site_xpos[A.site_id(m3)].copy())
        if verbose:
            print(name, "ik_err", round(err, 4), "q", np.round(q[:3], 3))
    # 释放后静置 0.5 s，让方块落到桌面
    n = int(0.5 / m3.opt.timestep)
    for _ in range(n):
        tau = A.pd_torque(m3, d3, d3.qpos[:6], d3.qvel[:6], qd, np.zeros(6), kp, kd, True)
        d3.ctrl[:] = tau
        mujoco.mj_step(m3, d3)
    cube = d3.qpos[adr:adr + 3].copy()
    ok = ok and np.linalg.norm(cube[:2] - np.asarray(drop_xy)) < 0.03 and abs(cube[2] - 0.77) < 0.03
    return ok, cube, np.asarray(path)

trials = []
ok_n = 0
for i in range(10):
    cxy = (RNG.uniform(0.22, 0.32), RNG.uniform(-0.18, 0.12))
    dxy = (RNG.uniform(0.20, 0.32), RNG.uniform(-0.18, 0.14))
    ok, cube, path = pick_place(cxy, dxy)
    ok_n += int(ok)
    trials.append(dict(cube_in=[round(cxy[0], 3), round(cxy[1], 3)],
                       drop=[round(dxy[0], 3), round(dxy[1], 3)],
                       final=[round(float(v), 3) for v in cube], ok=bool(ok)))
M["pick"] = dict(success=ok_n, n=10, trials=trials[:3])

ok, cube, path = pick_place((0.32, -0.10), (0.28, 0.12), verbose=True)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ax[0].plot(path[:, 0], path[:, 2])
ax[0].set_xlabel("x [m]"); ax[0].set_ylabel("z [m]"); ax[0].set_title("EE path: pick and place")
ax[1].plot(path[:, 0], path[:, 1])
ax[1].set_xlabel("x [m]"); ax[1].set_ylabel("y [m]"); ax[1].set_title("Top view")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_pick.png"), dpi=150)

print(json.dumps(M, indent=1, ensure_ascii=False))
open(os.path.join(OUT, "arm_metrics.json"), "w", encoding="utf-8").write(json.dumps(M, indent=1, ensure_ascii=False))
