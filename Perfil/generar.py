"""Reproducible football footwork trials with the Captura motion library."""

from pathlib import Path
import subprocess, sys, tempfile, shutil
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from Captura.jugadas import pose, apply, retarget, quat, put, smooth, R
from cadena import spring, euler


def guard(a, i, b, parts):
    lumbar, arms = retarget(a, i, b, parts)
    brace, flank = a[:, 89 + i * 4 : 91 + i * 4].T
    adjust = a[:, 97 + i]
    yaw = np.unwrap(a[:, 10 + i * 24])
    turn = smooth(np.gradient(yaw, 0.005), 13)
    # Lean on the outside foot before turning, return with a delay after contact.
    impact = a[:, 59] / 76
    response = spring(
        np.column_stack(
            [brace * flank, adjust * np.tanh(turn * 0.4), impact * flank * 40]
        ),
        25,
        0.75,
    )
    near, lead, kick = response.T
    q = quat(b[:, 7, 3:])
    delta = (
        R.from_euler("Z", yaw[:, None])
        * euler(
            -0.064 * near + 0.043 * kick, 0.052 * adjust, 0.12 * lead - 0.056 * near
        )
        * R.from_euler("Z", -yaw[:, None])
    )
    origin = b[:, 7, :3] + q.apply([0, 0, 0.138])
    chest = delta * q
    base = origin - chest.apply([0, 0, 0.138])
    put(b, 7, base, chest)
    b[:, 8, :3] = base + chest.apply([0, 0, 0.45])
    out = []
    for (j, p, arm, fore), s in zip(arms, [1, -1]):
        inside = np.maximum(0, near * s)
        free = np.maximum(0, -near * s)
        spread = 0.19 * free + 0.14 * np.maximum(-lead * s, 0) - 0.06 * inside
        swing = 0.19 * lead * s + 0.11 * inside
        out.append(
            (
                j,
                origin + delta.apply(p - origin),
                delta * arm * euler(s * spread, swing, 0 * lead),
                delta * fore * euler(s * spread * 0.6, swing - 0.24 * inside, 0 * lead),
            )
        )
    return lumbar, out


def build(engine):
    with tempfile.TemporaryDirectory() as temp:
        for name, args in [
            ("steady", ["steady"]),
            ("press", ["12", "-5", ".33"]),
            ("duel", ["16", "-5", ".33"]),
        ]:
            events = subprocess.check_output(
                [engine, "--perfil", str(root / "Captura"), *args], cwd=temp
            )
            if events:
                Path(name + ".log").write_bytes(events)
            src = Path(temp) / "live.csv"
            a = np.loadtxt(src, delimiter=",")
            if np.any(a[:, [61, 69]] >= 0):
                raise ValueError(name + " fall")
            shutil.copyfile(src, name + ".csv")
            f = Path(temp) / "pose.csv"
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
            out = apply(a, frames, guard, clearance=0.165)
            np.savetxt(name + "_run.csv", out, delimiter=",", fmt="%.8g")
            print(name, flush=True)


if __name__ == "__main__":
    build(str(Path(sys.argv[1]).resolve()))
