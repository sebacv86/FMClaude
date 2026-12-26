from pathlib import Path
import sys, subprocess, tempfile, shutil
import numpy as np

root = Path(__file__).resolve().parent
sys.path[:0] = [str(root.parent / "Agilidad"), str(root.parent / "Contacto")]
import pose
from cadena import quat, put, unit, apply, euler, smooth, R

curves = np.stack([np.loadtxt(root / (name + ".txt")) for name in ["ritmo", "rapida"]])


def cycle(phase, fast):
    q = (phase % 1) * 100
    j = q.astype(int) % 100
    m = (q - np.floor(q))[:, None]
    samples = curves[:, j] * (1 - m) + curves[:, (j + 1) % 100] * m
    return samples[0] + fast[:, None] * (samples[1] - samples[0])


def retarget(a, i, b, parts):
    lumbar, arms = parts
    k = 8 + 24 * i
    yaw = np.unwrap(a[:, k + 2])
    speed = a[:, k + 5]
    phase = a[:, k + 3]
    u = np.clip((speed - 4.25) / 2.45, 0, 1)
    fast = smooth(u * u * (3 - 2 * u), 9)
    w = smooth(0.91 * a[:, 95 + i], 9)
    left, right = (cycle(phase - j * 0.5, fast) for j in range(2))
    chest = quat(b[:, 7, 3:])
    angles = chest.as_euler("ZYX")
    # CMU measures the line between shoulder joints including scapular motion.
    axis = unit(arms[0][1] - arms[1][1])
    heading = np.arctan2(-axis[:, 0], axis[:, 1]) - yaw
    axial = np.arctan2(np.sin(heading), np.cos(heading))
    bank = np.arcsin(np.clip(axis[:, 2], -1, 1))
    shift = (left - right) * 0.5
    # Match the cyclic component and retain the low-frequency lean on turns.
    twist = shift[:, 9] - (axial - smooth(axial, 60))
    roll = shift[:, 10] - (bank - smooth(bank, 60))
    new = euler(angles[:, 2] + w * roll, angles[:, 1], angles[:, 0] + w * twist)
    delta = new * chest.inv()
    pivot = b[:, 7, :3] + chest.apply([0, 0, 0.138])
    p = pivot - new.apply([0, 0, 0.138])
    put(b, 7, p, new)
    b[:, 8, :3] = p + new.apply([0, 0, 0.45])
    facing = R.from_euler("Z", yaw[:, None])
    out = []
    for (j, s, arm, fore), ref, sign in zip(arms, [left, right], [1, -1]):
        shoulder = pivot + delta.apply(s - pivot)

        def follow(q, x):
            v = facing.apply(x * [1, sign, 1])
            d = q.apply([0, 0, -1])
            # Shortest swing preserves twist even across the local X axis.
            target = unit(d + w[:, None] * (v - d))
            return (
                R.from_quat(
                    np.column_stack((np.cross(d, target), 1 + (d * target).sum(axis=1)))
                )
                * q
            )

        out.append((j, shoulder, follow(arm, ref[:, 3:6]), follow(fore, ref[:, 6:9])))
    return lumbar, out


def build(engine):
    with tempfile.TemporaryDirectory() as tmp:
        for name, args in [
            ("lane", ["lane"]),
            ("base", ["lane"]),
            ("steady", ["steady"]),
            ("press", ["12", "-5", ".33"]),
            ("duel", ["16", "-5", ".33"]),
        ]:
            mode = ["--contact"] if name == "base" else ["--capture", str(root)]
            events = subprocess.check_output([engine, *mode, *args], cwd=tmp)
            if events:
                Path(name + ".log").write_bytes(events)
            src = Path(tmp) / "live.csv"
            a = np.loadtxt(src, delimiter=",")
            if np.any(a[:, [61, 69]] >= 0):
                raise ValueError(name + " fall")
            shutil.copyfile(src, name + ".csv")
            f = Path(tmp) / "pose.csv"
            pose.make(src, f, [])
            frames = np.loadtxt(f, delimiter=",")[:, :235].copy()
            out = apply(a, frames, None if name == "base" else retarget)
            np.savetxt(name + "_run.csv", out, delimiter=",", fmt="%.8g")
            print(name, flush=True)


if __name__ == "__main__":
    build(str(Path(sys.argv[1]).resolve()))
