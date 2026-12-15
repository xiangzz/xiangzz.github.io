"""六轴机械臂实验库：加载模型、正运动学、PD 控制、阻尼最小二乘 IK。

与课件 arm6.xml 配套使用；所有实验脚本只用这里的函数，保证正文数字可复现。
"""
import numpy as np
import mujoco

MODEL_PATH = __file__.replace("arm_lib.py", "arm6.xml")
NJ = 6
SITE = "ee"


def load(path=MODEL_PATH):
    model = mujoco.MjModel.from_xml_path(path)
    data = mujoco.MjData(model)
    return model, data


def site_id(model):
    return mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, SITE)


def forward(model, data, q):
    data.qpos[:NJ] = q
    mujoco.mj_forward(model, data)
    return data.site_xpos[site_id(model)].copy()


def rot_of_ee(model, data):
    return data.site_xmat[site_id(model)].reshape(3, 3).copy()


def jacobian(model, data, q):
    data.qpos[:NJ] = q
    mujoco.mj_forward(model, data)
    jp = np.zeros((3, model.nv))
    jr = np.zeros((3, model.nv))
    mujoco.mj_jacSite(model, data, jp, jr, site_id(model))
    return jp[:, :NJ].copy(), jr[:, :NJ].copy()


def gravity_torque(model, data, q):
    data.qpos[:NJ] = q
    data.qvel[:] = 0.0
    mujoco.mj_forward(model, data)
    return data.qfrc_bias[:NJ].copy()


def pd_torque(model, data, q, qd, q_des, qd_des, kp, kd, gravity=True):
    tau = kp * (q_des - q) + kd * (qd_des - qd)
    if gravity:
        tau = tau + data.qfrc_bias[:NJ]
    return np.clip(tau, model.actuator_ctrlrange[:, 0], model.actuator_ctrlrange[:, 1])


def simulate(model, data, q0, q_des, kp, kd, T=2.0, decimation=1, gravity=True,
             record=False):
    """从 q0 出发保持 q_des，返回时间/关节/力矩序列。decimation 为控制周期/仿真步长。"""
    data.qpos[:NJ] = q0
    data.qvel[:] = 0.0
    mujoco.mj_forward(model, data)
    kp = np.broadcast_to(np.asarray(kp, float), (NJ,))
    kd = np.broadcast_to(np.asarray(kd, float), (NJ,))
    q_des = np.broadcast_to(np.asarray(q_des, float), (NJ,))
    n = int(T / model.opt.timestep)
    logs = {"t": [], "q": [], "tau": []}
    tau = np.zeros(NJ)
    for i in range(n):
        if i % decimation == 0:
            tau = pd_torque(model, data, data.qpos[:NJ], data.qvel[:NJ],
                            q_des, np.zeros(NJ), kp, kd, gravity)
        data.ctrl[:] = tau
        mujoco.mj_step(model, data)
        if record:
            logs["t"].append(data.time)
            logs["q"].append(data.qpos[:NJ].copy())
            logs["tau"].append(tau.copy())
    if record:
        return {k: np.asarray(v) for k, v in logs.items()}
    return data.qpos[:NJ].copy()


def step_response(t, q, target, band=0.02):
    """2% 稳定时间、超调、稳态误差；若末端误差仍超带，稳定时间记为 inf。"""
    err = np.abs(q - target)
    tol = band * max(abs(target), 1e-6)
    if err[-1] > tol:
        settle = float("inf")
    else:
        idx = np.where(err > tol)[0]
        settle = float(t[idx[-1] + 1]) if len(idx) and idx[-1] + 1 < len(t) else float(t[0])
    overshoot = max(0.0, (q.max() - target) / abs(target)) if target > 0 else 0.0
    return settle, float(overshoot), float(abs(q[-1] - target))


def ik_position(model, data, target, q0, iters=200, lam=0.05, tol=1e-4, step=1.0):
    """阻尼最小二乘位置 IK，只动 j1–j3，返回 q 与残差。"""
    q = np.array(q0, float)
    for _ in range(iters):
        p = forward(model, data, q)
        e = np.asarray(target, float) - p
        if np.linalg.norm(e) < tol:
            break
        jp, _ = jacobian(model, data, q)
        j = jp[:, :3]
        dq = j.T @ np.linalg.solve(j @ j.T + lam ** 2 * np.eye(3), e)
        q[:3] = np.clip(q[:3] + step * dq, model.jnt_range[:3, 0], model.jnt_range[:3, 1])
    return q, float(np.linalg.norm(np.asarray(target) - forward(model, data, q)))


def quintic(t, T, q0, q1):
    s = np.clip(t / T, 0.0, 1.0)
    h = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5
    return q0 + (q1 - q0) * h, (q1 - q0) * (30 * s ** 2 - 60 * s ** 3 + 30 * s ** 4) / T


SHOULDER_Z = 0.95   # 桌面 0.75 + 底座 0.10 + 肩部连杆 0.10
UPPER = 0.30        # 肩→肘
FORE = 0.49         # 肘→末端（腕关节置零时）


def ik_analytic_2r(target, seed, a=UPPER, b=FORE, shoulder_z=SHOULDER_Z):
    """基座偏航 + 平面 2R 的解析 IK（腕关节置零）。返回 q 或 None（不可达）。

    几何：肩→肘沿局部 +z（长 a），肘→末端沿局部 +x（长 b），
    因此 x = a sin q2 + b cos(q2+q3)，z = a cos q2 - b sin(q2+q3)。
    """
    x, y, z = np.asarray(target, float)
    q1 = np.arctan2(y, x)
    r = float(np.hypot(x, y))
    dz = float(z - shoulder_z)
    s3 = (a * a + b * b - r * r - dz * dz) / (2 * a * b)
    if abs(s3) > 1.0:
        return None
    cands = []
    for q3 in (np.arcsin(s3), np.pi - np.arcsin(s3)):
        q3 = (q3 + np.pi) % (2 * np.pi) - np.pi
        q2 = np.arctan2(r, dz) - np.arctan2(b * np.cos(q3), a - b * np.sin(q3))
        q2 = (q2 + np.pi) % (2 * np.pi) - np.pi
        q = np.array([q1, q2, q3, 0.0, 0.0, 0.0])
        if not (-1.75 <= q2 <= 1.75 and -2.60 <= q3 <= 2.60):
            continue
        cands.append(q)
    if not cands:
        return None
    return min(cands, key=lambda q: float(np.linalg.norm(q[:3] - np.asarray(seed)[:3])))


