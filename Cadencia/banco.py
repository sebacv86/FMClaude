"""Compile complete left-to-left strides from CMU MotionBuilder files."""

from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d as blur
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Captura.extraer import read, unit
from Gestos.extraer_gestos import profile


def cycles(path):
    p = read(path, trajectory=True)
    vel = blur(np.gradient(p.pop("trajectory"), axis=0) * 120, 9, axis=0)
    speed = np.linalg.norm(vel[:, :2], axis=1)
    heading = np.unwrap(np.arctan2(vel[:, 1], vel[:, 0]))
    rot = Rotation.from_euler("z", -heading[:, None])
    local = {k: rot.apply(v) for k, v in p.items()}
    j = {
        s[0].lower() + k: local[s + n]
        for s in ["Left", "Right"]
        for k, n in zip("hsew", ["UpLeg", "Arm", "ForeArm", "Hand"])
    }
    data = [speed, blur(np.gradient(heading) * 120, 8)]
    for s in ["Left", "Right"]:
        hip, knee, ankle = [local[s + k] for k in ["UpLeg", "Leg", "Foot"]]
        flex = np.arccos(np.clip((unit(knee - hip) * unit(ankle - knee)).sum(1), -1, 1))
        data.extend([(ankle - hip)[:, [0, 2]], flex, (knee - hip)[:, 1]])
    data.append(profile(j, np.zeros(len(speed))))
    rows = np.column_stack(data)
    x = rows[:, 2]
    ids = np.flatnonzero((x[1:] <= 0) & (x[:-1] > 0)) + 1
    for a, b in zip(ids, ids[1:]):
        if not 46 < b - a < 138 or min(speed[a:b]) < 0.64:
            continue
        grid = np.arange(100) * (b - a) / 100 + a
        clip = np.stack([np.interp(grid, np.arange(len(x)), c) for c in rows.T], axis=1)
        if abs(clip[50, 6]) > 0.24:
            continue
        print(
            path.stem,
            a,
            b,
            *clip[:, :2].mean(0).round(3),
            round(clip[-1, 0] - clip[0, 0], 3)
        )
        result = blur(clip, 2, axis=0, mode="wrap")
        result[:, :2] = blur(clip[:, :2], 2, axis=0, mode="nearest")
        yield result


if __name__ == "__main__":
    bank = [
        c
        for path in (
            Path(sys.argv[1]) / (name + ".bvh")
            for name in Path(__file__).with_name("fuentes.txt").read_text().split()
        )
        for c in cycles(path)
    ]
    np.savetxt("pasos.txt", np.vstack(bank), fmt="%.6f")
