"""Lab 5：从运动到任务——用状态机完成一次抓取-放置。

运行：
    python lab5_pick.py --cube 0.30 -0.10 --drop 0.26 0.12
    python lab5_pick.py --viewer          # 在 viewer 里看全过程

说明：为了先讲清“任务 = 一串位姿 + 事件”，这里用理想吸盘（吸附后物块位姿跟随末端）。
真实夹爪的接触、摩擦与力控在课程第 9 章展开。
"""
import argparse

import mujoco
import numpy as np

import arm_lib as A

KP = np.array([120, 160, 120, 40, 30, 20.0])
KD = np.array([12, 16, 12, 4, 3, 2.0])


def move(model, data, q_target, seconds, viewer=None):
    n = int(seconds / model.opt.timestep)
    for _ in range(n):
        data.ctrl[:] = A.pd_torque(model, data, data.qpos[:6], data.qvel[:6],
                                   q_target, np.zeros(6), KP, KD, True)
        mujoco.mj_step(model, data)
        if viewer is not None:
            viewer.sync()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", nargs=2, type=float, default=[0.30, -0.10])
    ap.add_argument("--drop", nargs=2, type=float, default=[0.26, 0.12])
    ap.add_argument("--viewer", action="store_true")
    args = ap.parse_args()

    model = mujoco.MjModel.from_xml_path("arm6.xml")
    data = mujoco.MjData(model)
    ee = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "ee")
    cj = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "cube_free")
    adr = model.jnt_qposadr[cj]
    dadr = model.jnt_dofadr[cj]

    data.qpos[adr:adr + 3] = [args.cube[0], args.cube[1], 0.78]
    data.qpos[adr + 3:adr + 7] = [1, 0, 0, 0]
    mujoco.mj_forward(model, data)

    q = np.array([0, 0.3, -0.6, 0, 0, 0.0])
    offset = None
    suction = False
    viewer = None
    if args.viewer:
        viewer = mujoco.viewer.launch_passive(model, data)
        viewer.sync()

    stages = [
        ("1 接近点上方", (args.cube[0], args.cube[1], 0.88), 0.8),
        ("2 下降到抓取高度", (args.cube[0], args.cube[1], 0.78), 0.6),
        ("3 抬起", (args.cube[0], args.cube[1], 0.94), 0.8),
        ("4 移到放置点上方", (args.drop[0], args.drop[1], 0.94), 1.0),
        ("5 下降放置", (args.drop[0], args.drop[1], 0.80), 0.6),
        ("6 释放并抬起", (args.drop[0], args.drop[1], 0.92), 0.5),
    ]
    for name, tgt, dur in stages:
        q = A.ik_analytic_2r(tgt, q)
        if q is None:
            print(f"{name}: 目标 {tgt} 不可达")
            return
        if name.startswith("6"):
            suction = False
        n = int(dur / model.opt.timestep)
        for i in range(n):
            data.ctrl[:] = A.pd_torque(model, data, data.qpos[:6], data.qvel[:6],
                                       q, np.zeros(6), KP, KD, True)
            mujoco.mj_step(model, data)
            if name.startswith("2") and np.linalg.norm(data.site_xpos[ee] - tgt) < 0.03:
                if not suction:
                    suction = True
                    offset = data.qpos[adr:adr + 3].copy() - data.site_xpos[ee].copy()
            if suction:
                data.qpos[adr:adr + 3] = data.site_xpos[ee] + offset
                data.qpos[adr + 3:adr + 7] = [1, 0, 0, 0]
                data.qvel[dadr:dadr + 6] = 0
            if viewer is not None:
                viewer.sync()
        print(f"{name}: q={np.round(q[:3], 3)}  EE={np.round(data.site_xpos[ee], 3)}")

    # 释放后静置，让物块落到桌面
    q_hold = q.copy()
    move(model, data, q_hold, 0.5, viewer)
    cube = data.qpos[adr:adr + 3]
    err = np.linalg.norm(cube[:2] - np.asarray(args.drop))
    dz = abs(cube[2] - 0.77)
    ok = err < 0.03 and dz < 0.03
    print(f"\n物块最终位置 {np.round(cube, 3)}，水平误差 {err * 100:.1f} cm、"
          f"高度偏差 {dz * 100:.1f} cm -> {'成功' if ok else '失败'}")
    if viewer is not None:
        viewer.close()


if __name__ == "__main__":
    main()
