"""Free articulated dynamics after support fails. SI, +Z up."""

import os

os.environ.setdefault("MUJOCO_GL", "disable")
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation as R

parent = [-1, 0, 1, 2, 0, 4, 5, 0, 7, 7, 9, 7, 11]


def skeleton(n):
    def part(i, pos, geom, children="", angle=1.45, k=20, d=3):
        name = f"p{n}_{i}"
        if i == 0:
            joint = "<freejoint/>"
        else:
            kind = f'type="ball" range="0 {angle}"'
            if i in [2, 5, 10, 12]:
                limits = "0 2.55" if i < 7 else "-2.5 0"
                kind = f'type="hinge" axis="0 1 0" range="{limits}"'
            joint = f'<joint {kind} stiffness="{k}" damping="{d}" armature=".015"/>'
        return f'<body name="{name}" pos="{pos}">{joint}{geom}{children}</body>'

    def capsule(points, r, m):
        return f'<geom type="capsule" fromto="{points}" size="{r}" mass="{m}"/>'

    legs = arms = ""
    for j, s in enumerate([1, -1]):
        foot = part(
            3 + 3 * j,
            "0 0 -.435",
            capsule("-.035 0 -.023 .135 0 -.023", 0.059, 1.1),
            angle=0.98,
            k=12,
            d=1.2,
        )
        shin = part(
            2 + 3 * j,
            "0 0 -.435",
            capsule("0 0 -.015 0 0 -.393", 0.063, 3.6),
            foot,
            k=5,
            d=2,
        )
        legs += part(
            1 + 3 * j,
            f"0 {0.095 * s} 0",
            capsule("0 0 -.055 0 0 -.39", 0.086, 7.6),
            shin,
            2.15,
            16,
            4,
        )
        lower = part(
            10 + 2 * j,
            "0 0 -.294",
            capsule("0 0 -.012 0 0 -.387", 0.045, 1.65),
            k=3,
            d=0.8,
        )
        arms += part(
            9 + 2 * j,
            f"0 {0.203 * s} .36",
            capsule("0 0 -.018 0 0 -.26", 0.066, 2.15),
            lower,
            2.65,
            6,
            1.9,
        )
    head = part(
        8, "0 0 .45", capsule(".013 0 .11 .013 0 .15", 0.11, 5), angle=0.77, k=44, d=4
    )
    chest = part(
        7,
        "0 0 .092",
        capsule("0 0 .07 0 0 .305", 0.148, 25),
        head + arms,
        0.91,
        115,
        10,
    )
    return part(0, "0 0 1", capsule("0 -.055 0 0 .055 0", 0.116, 13.8), legs + chest)


def simulate(raw, bodies):
    starts = [np.flatnonzero(raw[:, 61 + 8 * i] >= 0) for i in (0, 1)]
    active = [i for i in (0, 1) if len(starts[i])]
    if not active:
        return
    # Simultaneous falls share one world. Independent events start on their own sample.
    for start in sorted(set(starts[i][0] for i in active)):
        ids = [i for i in active if starts[i][0] == start]
        obstacle = ""
        if len(ids) == 1:
            obstacle = '<body mocap="true" name="rival"><geom type="capsule" size=".175 .26" pos="0 0 .16"/></body>'
        xml = (
            """<mujoco><compiler angle="radian"/><option timestep=".001" integrator="implicitfast" iterations="40"/>
        <default><geom friction=".68 .015 .002" solref=".009 1" solimp=".94 .99 .002"/></default>
        <worldbody><geom type="plane" size="50 50 .1"/>"""
            + obstacle
            + "".join(skeleton(i) for i in ids)
            + "</worldbody></mujoco>"
        )
        m = mj.MjModel.from_xml_string(xml)
        d = mj.MjData(m)
        bodies_id = {}
        for i in ids:
            c = 60 + i * 8
            frame = bodies[i][start].reshape(13, 7)
            before = bodies[i][max(0, start - 5)].reshape(13, 7)
            last = R.from_quat(np.roll(before[:, 3:], -1, axis=1))
            rot = R.from_quat(np.roll(frame[:, 3:], -1, axis=1))
            idx = [m.body(f"p{i}_{j}").id for j in range(13)]
            bodies_id[i] = idx
            for j, bid in enumerate(idx):
                joint = m.body_jntadr[bid]
                q = m.jnt_qposadr[joint]
                v = m.jnt_dofadr[joint]
                if j == 0:
                    d.qpos[q : q + 7] = frame[0]
                    d.qvel[v : v + 2] = raw[start, c + 6 : c + 8]
                    # Pitch/roll from impact torque about the COM.
                    x, y = raw[start, c + 2 : c + 4]
                    d.qvel[v + 3 : v + 6] = rot[0].inv().apply([-y * 5.4, x * 5.4, 0])
                else:
                    rel = rot[parent[j]].inv() * rot[j]
                    previous = last[parent[j]].inv() * last[j]
                    spin = np.clip((previous.inv() * rel).as_rotvec() / 0.025, -6, 6)
                    if m.jnt_type[joint] == mj.mjtJoint.mjJNT_HINGE:
                        d.qvel[v] = spin[1]
                        m.qpos_spring[q] = (
                            (0.95 if j == 2 else 0.36) if j in (2, 5) else -0.92
                        )
                        d.qpos[q] = rel.as_rotvec()[1]
                    else:
                        d.qvel[v : v + 3] = spin
                        if j in (1, 4, 9, 11):
                            # Flex the hips and reach forward to cushion the fall.
                            rest = {
                                1: [0.12, -0.68, 0],
                                4: [-0.1, -0.22, 0],
                                9: [0.51, -0.94, 0],
                                11: [-0.51, -0.94, 0],
                            }[j]
                            m.qpos_spring[q : q + 4] = np.roll(
                                R.from_rotvec(rest).as_quat(), 1
                            )
                            if j >= 9:
                                m.jnt_stiffness[joint] = 19
                        d.qpos[q : q + 4] = np.roll(rel.as_quat(), 1)
        for k in range(start, min(start + 305, len(raw))):
            # Relax the protective reach once momentum has dissipated.
            for idx in bodies_id.values():
                for arm in (9, 11):
                    m.jnt_stiffness[m.body_jntadr[idx[arm]]] = 1.5 + 17.5 * np.clip(
                        (start + 159 - k) / 75, 0, 1
                    )
            if len(ids) == 1:
                opponent = bodies[1 - ids[0]][k]
                d.mocap_pos[0] = opponent[:3]
                d.mocap_quat[0] = opponent[3:7]
            mj.mj_forward(m, d)
            for i, idx in bodies_id.items():
                bodies[i][k] = np.column_stack([d.xpos[idx], d.xquat[idx]]).ravel()
            for step in range(5):
                mj.mj_step(m, d)
