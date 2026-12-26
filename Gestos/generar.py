"""Blend motion references around contacts in a completed physical replay."""

from pathlib import Path
import sys, subprocess, tempfile, shutil
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from Ambidiestro.generar import motion as baseline, pose, apply, smooth, put, quat, R


def reference(a):
    t = a[:, 0]
    total = np.zeros(len(t))
    vectors = np.zeros((len(t), 15))
    yaw = np.unwrap(a[:, 10])
    for k in np.flatnonzero(np.diff(a[:, 14], prepend=0) > 0):
        if a[k, 15] != 1 or k < 5 or k + 5 >= len(a):
            continue
        before = a[k - 1, 1:3] - a[k - 5, 1:3]
        after = a[k + 5, 1:3] - a[k + 1, 1:3]
        turn = np.arctan2(before[0] * after[1] - before[1] * after[0], before @ after)
        if a[0, 1] > 20:
            kind, side, power = "remate", np.sign(a[0, 9]), 0.84
        elif a[k, 14] == 1 and before[0] < -0.01:
            kind, side, power = "control", 1, 0.72
        elif abs(turn) > 0.13 and np.linalg.norm(before) > 0.004:
            kind, side, power = (
                "corte",
                -np.sign(turn),
                min(0.72, 0.28 + 0.65 * abs(turn)),
            )
        else:
            continue
        ref = np.loadtxt(Path(__file__).with_name(kind + ".txt"))
        local = t - t[k]
        w = power * np.cos(np.pi / 2 * np.clip(local / ref[-1, 0], -1, 1)) ** 2
        row = np.column_stack(
            [np.interp(local, ref[:, 0], col) for col in ref[:, 1:].T]
        )
        if side < 0:
            row[:, 3:] = np.roll(row[:, 3:], 6, axis=1)
            row[:, [0, 2, 4, 7, 10, 13]] *= -1
        vectors += row * w[:, None]
        total += w
    vectors /= np.maximum(total[:, None], 1e-9)
    return yaw, np.minimum(total, 0.85), vectors


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


def motion(a, i, b, parts):
    lumbar, arms = baseline(a, i, b, parts)
    if i:
        return lumbar, arms
    yaw, w, ref = reference(a)
    return fit(b, lumbar, arms, yaw, w, ref)


def fit(b, lumbar, arms, yaw, w, ref):
    q = quat(b[:, 7, 3:])
    facing = R.from_euler("Z", yaw[:, None])
    angles = (facing.inv() * q).as_euler("ZYX")
    goal = np.clip(ref[:, :3], [-0.68, -0.22, -0.34], [0.68, 0.52, 0.34])
    new = facing * R.from_euler("ZYX", angles + w[:, None] * (goal - angles))
    delta = new * q.inv()
    pivot = b[:, 7, :3] + q.apply([0, 0, 0.138])
    base = pivot - new.apply([0, 0, 0.138])
    put(b, 7, base, new)
    b[:, 8, :3] = base + new.apply([0, 0, 0.45])

    def align(rot, k):
        d = rot.apply([0, 0, -1])
        target = facing.apply(unit(ref[:, k : k + 3]))
        axis = np.cross(d, target)
        angle = np.arctan2(np.linalg.norm(axis, axis=1), (d * target).sum(1))
        return R.from_rotvec(unit(axis) * (angle * w)[:, None]) * rot

    out = []
    for j, pos, u, l in arms:
        k = 3 + (j - 9) * 3
        out.append((j, pivot + delta.apply(pos - pivot), align(u, k), align(l, k + 3)))
    return lumbar, out


def build(engine, name, args):
    with tempfile.TemporaryDirectory() as tmp:
        command = [engine, "--ambos", str(root / "Captura"), *args]
        src = Path(tmp) / "live.csv"
        events = subprocess.check_output(command, cwd=tmp)
        a = np.loadtxt(src, delimiter=",")
        if args[0] == "libre":
            from arco import goalkeeper

            keeper = goalkeeper(a, Path(tmp) / "keeper.txt")
            events = subprocess.check_output(command + ["none", "keeper.txt"], cwd=tmp)
            shutil.copyfile(Path(tmp) / "impact.log", name + ".impact")
            a = np.loadtxt(src, delimiter=",")
        if events:
            Path(name + ".log").write_bytes(events)
        shutil.copyfile(src, name + ".csv")
        f = Path(tmp) / "pose.csv"
        pose.make(src, f, [])
        frames = np.loadtxt(f, delimiter=",")[:, :235].copy()
        for i in (0, 1):
            b = frames[:, 8 + 91 * i : 99 + 91 * i].reshape(-1, 13, 7)
            reaction = a[:, 76 + 3 * i : 78 + 3 * i].sum(1)
            sink = smooth(
                a[:, 97 + i] * (0.021 + 0.019 * np.clip(reaction, 0, 1))
                + 0.021 * a[:, 89 + i * 4],
                9,
            )
            b[:, [0, 1, 4], 2] -= sink[:, None]
        out = apply(a, frames, motion, clearance=0.17)
        if args[0] == "libre":
            out[:, 99:190] = keeper[:, :13].reshape(len(a), 91)
            out[:, 242:249] = keeper[:, 13]
        np.savetxt(name + "_run.csv", out, delimiter=",", fmt="%.8g")
        print(name, flush=True)


cases = {
    "pase": ["recibe", "3.75", ".95"],
    "zig": ["conos", "3.75", ".95"],
}
cases.update(
    uno=["libre", "-.16", ".09"],
    dos=["libre", ".10", ".099"],
)
if __name__ == "__main__":
    for name in sys.argv[2:] or cases:
        build(str(Path(sys.argv[1]).resolve()), name, cases[name])
