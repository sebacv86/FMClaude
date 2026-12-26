from pathlib import Path
import numpy as np
import sys, tempfile, shutil
from duelos import run, folder

sys.path.insert(0, str(folder.parent))
from Gestos.generar import motion, fit, pose, apply, quat, put, R, smooth, unit
from cadena import align


def sample(a, i):
    start = 109 + i * 26
    return smooth(a[:, start : start + 25], 10)


def solve(a, i, b, parts):
    ref = sample(a, i)
    yaw = np.unwrap(a[:, 10 + i * 24])
    facing = R.from_euler("Z", yaw[:, None])
    active = smooth(np.clip(a[:, 13 + i * 24] / 2.6, 0, 1), 9)
    for side, j in enumerate([1, 4]):
        hip, knee, foot = [b[:, j + k, :3] for k in range(3)]
        axis = unit(foot - hip)
        middle = (hip + foot) * 0.5
        normal = unit(knee - middle)
        # Abduction is attenuated near extension. Keep both limb lengths exact.
        offset = ref[:, 5 + side * 4] - facing.inv().apply(knee - hip)[:, 1]
        lateral = facing.apply([0, 1, 0])
        bend = normal + lateral * (active * np.clip(2.8 * offset, -0.25, 0.25))[:, None]
        bend = unit(bend - axis * np.sum(axis * bend, axis=1)[:, None])
        joint = middle + bend * np.linalg.norm(knee - middle, axis=1)[:, None]
        put(b, j, hip, align(quat(b[:, j, 3:]), unit(joint - hip)))
        put(b, j + 1, joint, align(quat(b[:, j + 1, 3:]), unit(foot - joint)))
    lumbar, arms = motion(a, i, b, parts)
    w = 0.48 * active * (1 - 0.78 * a[:, 89 + 4 * i]) * (1 - 0.45 * a[:, 97 + i])
    return fit(b, lumbar, arms, yaw, w, ref[:, 10:])


def reconstruct(src, a):
    tmp = Path(src).parent
    f = Path(tmp) / "pose.csv"
    pose.make(src, f, [])
    frames = np.loadtxt(f, delimiter=",")[:, :235].copy()
    for i in range(2):
        b = frames[:, 8 + i * 91 : 99 + i * 91].reshape(-1, 13, 7)
        ref = sample(a, i)
        force = a[:, 76 + 3 * i : 78 + 3 * i]
        diff = b[:, [1, 4], :3] - b[:, [3, 6], :3]
        length = np.linalg.norm(diff, axis=2)
        desired = 0.87 * np.cos(ref[:, [4, 8]] / 2)
        weight = 0.14 + np.clip(force, 0, 1)
        dz = np.sum((desired - length) * weight, 1) / weight.sum(1)
        load = np.clip(force.sum(1), 0, 1)
        sink = 0.033 * a[:, 97 + i] + 0.022 * a[:, 89 + 4 * i] + 0.014 * load
        dh = smooth(np.clip(0.53 * dz, -0.046, 0.014) - sink, 10)
        b[:, [0, 1, 4], 2] += dh[:, None]
    return apply(a, frames, solve, clearance=0.17, damp_knees=True)


def build(exe, name, args):
    with tempfile.TemporaryDirectory() as tmp:
        a, events = run(exe, args, tmp)
        assert a.shape[1] == 160 and (a[:, [61, 69]] < 0).all()
        src = Path(tmp) / "live.csv"
        shutil.copyfile(src, name + ".csv")
        if events:
            Path(name + ".log").write_bytes(events)
        out = reconstruct(src,a)
        np.savetxt(name + "_run.csv", out, delimiter=",", fmt="%.8g")
        print(name, np.unique(a[:, [108, 134]]), flush=True)


cases = {
    "robo": ["11", "-6", ".33"],
    "salida": ["18", "-5", ".61"],
    "recorte": ["11", "3", ".33"],
    "freno": ["lane"],
    "cambio": ["conos", "3.75", ".95"],
}
if __name__ == "__main__":
    for name in sys.argv[2:] or cases:
        build(sys.argv[1], name, cases[name])
