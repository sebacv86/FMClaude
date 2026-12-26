import os

os.environ["MUJOCO_GL"] = "disable"
import mujoco as mj, numpy as np
from scipy.linalg import solve_banded
from pathlib import Path

axes = ["1 0 0", "0 1 0", "0 0 1"]


def joint(i, l, h):
    return f'<joint axis="{axes[i]}" range="{l} {h}" />'


def body(name, pos, spec, geom):
    return f'<body name="{name}" pos="{pos}">' + "".join(joint(*j) for j in spec) + geom


def cap(to, r, m):
    return f'<geom type="capsule" fromto="0 0 0 {to}" size="{r}" mass="{m}"/>'


def player(n, x=0, y=0, rot=0):
    b = f'<body name="hip{n}" pos="{x} {y} 0" euler="0 0 {rot}"><freejoint/><geom type="box" size=".09 .145 .081" mass="10"/>'
    for s in [1, -1]:
        b += body(
            f"thigh{n}{s}",
            f"0 {s * 0.095} 0",
            [(2, -0.85, 0.85), (0, -0.65, 0.65), (1, -2, 1)],
            cap("0 0 -.435", 0.072, 7.5),
        )
        b += body(
            f"shin{n}{s}", "0 0 -.435", [(1, 0, 2.45)], cap("0 0 -.36", 0.048, 3.65)
        )
        b += body(
            f"foot{n}{s}",
            "0 0 -.435",
            [(1, -0.83, 0.93), (0, -0.53, 0.53)],
            f'<geom name="boot{n}{s}" type="box" pos=".052 0 -.032" size=".138 .055 .051" mass="1.1" friction="1.25 .035 .001"/>',
        )
        b += "</body>" * 3
    b += body(
        f"torso{n}",
        "0 0 .092",
        [(1, -0.4, 0.55), (2, -0.65, 0.65)],
        '<geom type="box" pos="0 0 .208" size=".105 .162 .205" mass="27"/>',
    )
    b += (
        body(
            f"head{n}",
            "0 0 .45",
            [(1, -0.55, 0.8)],
            '<geom type="ellipsoid" pos=".017 0 .124" size=".103 .081 .121" mass="5.4"/>',
        )
        + "</body>"
    )
    for s in [1, -1]:
        b += body(
            f"arm{n}{s}",
            f"0 {s * 0.203} .36",
            [(0, -1.6, 1.6), (1, -2.5, 1.2)],
            cap("0 0 -.294", 0.05, 2.05),
        )
        b += (
            body(
                f"elbow{n}{s}",
                "0 0 -.294",
                [(1, -2.5, 0)],
                cap("0 0 -.36", 0.043, 1.72),
            )
            + "</body></body>"
        )
    return b + "</body></body>"


header = """<mujoco><compiler angle="radian"/><option timestep=".0005" integrator="implicitfast" cone="elliptic" impratio="10"/>
<default><joint armature=".035" damping="1"/><geom solref=".004 1" solimp=".96 .99 .001"/></default><worldbody>
<geom type="plane" size="20 20 .1" friction="1.1 .004 .001"/>"""
ball = """<body name="ball" pos="-1.57 0 .11"><freejoint/><inertial pos="0 0 0" mass=".43" diaginertia=".00347 .00347 .00347"/><geom name="ball" type="sphere" size=".11" priority="1" solref=".002 .38" friction=".56 .002 .003" condim="6"/></body>"""
import sys
