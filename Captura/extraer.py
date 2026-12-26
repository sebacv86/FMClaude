"""Read the CMU MotionBuilder BVH convention, ignoring the first T pose."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation


def read(path, trajectory=False):
    tree, data = Path(path).read_text().split("MOTION")
    rows = data.strip().splitlines()
    frames = np.loadtxt(rows[3:])
    parent = []
    xyz = {}
    rot = {}
    col = 0
    for line in tree.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] in ("ROOT", "JOINT", "End"):
            name = t[1]
        elif t[0] == "{":
            parent.append(name)
        elif t[0] == "}":
            parent.pop()
        elif t[0] == "OFFSET":
            offset = np.array(t[1:], float)
        elif t[0] == "CHANNELS":
            if len(parent) == 1:
                xyz[name] = frames[:, :3]
                col += 3
            else:
                p = parent[-2]
                xyz[name] = xyz[p] + rot[p].apply(offset)
            order = "".join(x[0] for x in t[-3:])
            q = Rotation.from_euler(order, frames[:, col : col + 3], degrees=True)
            col += 3
            rot[name] = q if len(parent) == 1 else rot[p] * q
    assert col == frames.shape[1]
    origin = xyz["Hips"]
    f = origin[-1] - origin[0]
    f[1] = 0
    f /= np.linalg.norm(f)
    vertical = np.array([0.0, 1.0, 0.0])
    basis = np.stack([f, np.cross(vertical, f), vertical], axis=1)
    length = sum(
        np.linalg.norm(xyz[u][0] - xyz[v][0])
        for u, v in [("LeftUpLeg", "LeftLeg"), ("LeftLeg", "LeftFoot")]
    )
    if trajectory:
        xyz["trajectory"] = 2 * origin - origin[0]
    return {k: (v - origin) @ basis * (0.87 / length) for k, v in xyz.items()}


def unit(x):
    return x / np.linalg.norm(x, axis=1)[:, None]


def cycle(file):
    p = read(file)
    rows = []
    for side, s in [("Left", 1), ("Right", -1)]:
        foot = p[side + "Foot"]
        ids = np.flatnonzero((foot[1:, 0] <= 0) & (foot[:-1, 0] > 0)) + 1
        if len(ids) < 2:
            continue
        a, b = ids[:2]
        torso = p["LeftArm"] - p["RightArm"]
        angle = np.arctan2(-torso[:, 0], torso[:, 1])
        roll = np.arcsin(unit(torso)[:, 2])
        hip = p[side + "UpLeg"]
        shin = p[side + "Leg"]
        knee = np.arccos(np.clip((unit(shin - hip) * unit(foot - shin)).sum(1), -1, 1))
        u = unit(p[side + "ForeArm"] - p[side + "Arm"]) * [1, s, 1]
        v = unit(p[side + "Hand"] - p[side + "ForeArm"]) * [1, s, 1]
        features = np.column_stack(
            [
                (foot - hip)[:, [0, 2]],
                knee,
                u,
                v,
                s * (angle - angle[a:b].mean()),
                s * (roll - roll[a:b].mean()),
            ]
        )
        samples = np.arange(100) * (b - a) / 100 + a
        rows.append(
            np.stack(
                [np.interp(samples, np.arange(len(t)), t) for t in features.T], axis=1
            )
        )
    from scipy.ndimage import gaussian_filter1d

    return gaussian_filter1d(np.mean(rows, axis=0), 2, axis=0, mode="wrap")


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    for name, ids in [
        ("ritmo", ["09_01", "09_05"]),
        ("rapida", ["78_06"]),
        ("control", ["09_07"]),
        ("control04", ["09_04"]),
        ("control11", ["09_11"]),
    ]:
        profile = np.mean([cycle(root / (i + ".bvh")) for i in ids], axis=0)
        np.savetxt(name + ".txt", profile, fmt="%.7f")
