"""Off-ball running. Keep each Jolt boot transform intact during retargeting."""

import numpy as np
from pathlib import Path
import sys, subprocess, tempfile, shutil
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d as blur

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "Contacto"))
from cadena import put, unit, euler, spring, smooth


def step(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def body(a, previous=False):
    n = len(a)
    b = np.zeros((n, 14, 7))
    phase = a[:, 11] * 2 * np.pi
    speed = smooth(a[:, 13], 6)
    fast = step((speed - 2.6) / 4.1)
    run = step(speed / 2.7)
    acc = np.clip(blur(np.gradient(speed, 0.005), 15) / 8, -1, 1)
    zero = speed * 0

    def vec(x, y, z):
        return np.column_stack((zero + x, zero + y, zero + z))

    def down(d):
        z = -unit(d)
        x = unit(np.cross(vec(0, 1, 0), z))
        return R.from_matrix(np.stack([x, np.cross(z, x), z], axis=2))

    for i in range(2):
        b[:, 3 + 3 * i] = a[:, 18 + i * 7 : 25 + i * 7]
    # Swing-side pelvis advances before heel strike. Counter-rotate the rib cage.
    turn = (0.087 + 0.105 * fast) * np.sin(phase + 0.63) * run
    muscles = a[:, 168:].reshape(n, 2, 5)
    quad, glute, calf, flexor, ham = (muscles[:, :, j] for j in range(5))
    extension = 0.6 * glute + 0.4 * calf
    # Delayed diagonal drive from stance leg and opposite hip flexor.
    sling = spring(
        extension[:, 0] - extension[:, 1] + 0.65 * (flexor[:, 1] - flexor[:, 0]), 42
    )
    turn += 0.038 * sling * run
    shift = a[:, 162]
    drive = a[:, 163]
    brake = np.maximum(-drive, 0)
    recoil = a[:, 164]
    roll = (
        1.32 * shift + 0.014 * np.cos(phase) * run + 0.018 * (quad[:, 0] - quad[:, 1])
    )
    pelvis = euler(roll, 0.09 + 0.055 * acc, turn)
    lateral = pelvis.apply([0, 1, 0])
    hip = vec(a[:, 8], a[:, 9] + shift, a[:, 160])
    # Limit reach with a smooth anticipatory envelope before contact.
    limits = []
    for i, s in enumerate([1, -1]):
        v = b[:, 3 + 3 * i, :3] - s * 0.095 * lateral
        r2 = ((v[:, :2] - hip[:, :2]) ** 2).sum(1)
        limits.append(v[:, 2] + np.sqrt(np.maximum(0, 0.858**2 - r2)))
    h = np.minimum(hip[:, 2], np.min(limits, axis=0))
    pad = np.pad(h, 30, mode="edge")
    env = np.min(
        [
            pad[30 + j : 30 + j + n] + 0.5 * 19 * (0.005 * j) ** 2
            for j in range(-30, 31)
        ],
        axis=0,
    )
    # Small compliance at load acceptance. Keep the original solution for A/B.
    offset = 0.005 if previous else 0.005 - 0.006 * recoil
    hip[:, 2] = blur(env, 6) + offset * (1 - fast)
    for _ in range(4):
        hip[:, 2] -= 1.5 * blur(
            np.maximum(0, hip[:, 2] - h + 0.005), 4 if previous else 5
        )
    put(b, 0, hip, pelvis)
    for i, s in enumerate([1, -1]):
        j = 1 + i * 3
        start = hip + s * 0.095 * lateral
        end = b[:, j + 2, :3]
        axis = unit(end - start)
        knee = (start + end) / 2 + unit(
            np.cross(
                axis, vec(-s * (0.04 + 0.06 * glute[:, i] - 0.03 * flexor[:, i]), 1, 0)
            )
        ) * np.sqrt(np.maximum(0, 0.435**2 - ((end - start) ** 2).sum(1) / 4))[
            :, None
        ]
        put(b, j, start, down(knee - start))
        put(b, j + 1, knee, down(end - knee))
    # Stabilize gaze while integrating the arm drive of the captured strides.
    bank = np.loadtxt(root / "Cadencia" / "pasos.txt").reshape(-1, 100, 25)
    cycle = bank[[1, 3, 4, 6, 99]].mean(0)

    def sample(q):
        x = q % 1 * 100
        k = x.astype(int)
        return (
            cycle[k % 100] * (1 - (x - k)[:, None])
            + cycle[(k + 1) % 100] * (x - k)[:, None]
        )

    l = sample(a[:, 11])
    r = sample(a[:, 11] + 0.5)
    twist = (l[:, 10] - r[:, 10]) * 0.5 * run * (0.82 + 0.46 * fast)
    lean = 0.042 + 0.069 * run + 0.107 * fast + 0.265 * drive + 0.048 * (recoil - 0.35)
    # The measured thigh differential accounts for actual foot placement.
    thighs = b[:, 2, 0] - b[:, 5, 0]
    twist = 0.52 * blur(twist, 4) + spring(
        0.14 * thighs - (0.44 if previous else 0.44 + 0.14 * fast) * turn, 53, 0.79
    )
    oblique = spring(0.66 * twist + 0.34 * turn, 48)
    lean = blur(lean, 5)
    waist = hip + pelvis.apply([0, 0, 0.078])
    lumbar = euler(roll * 0.5, lean * 0.74, oblique)
    chest = euler(-roll * 0.65, lean, twist)
    base = waist + lumbar.apply([0, 0, 0.178]) - chest.apply([0, 0, 0.138])
    put(b, 13, waist, lumbar)
    put(b, 7, base, chest)
    head = base + chest.apply([0, 0, 0.455])
    put(b, 8, head, euler(-roll * 0.15, 0.035 + blur(lean, 12) * 0.16, twist * 0.18))
    for i, s in enumerate([1, -1]):
        ref = [l, r][i]
        q = phase - i * np.pi
        arm = np.arctan2(ref[:, 13], -ref[:, 15])
        arm = (
            (arm - np.arctan2(cycle[:, 13], -cycle[:, 15]).mean())
            * (1.10 + 0.62 * fast + 0.20 * np.maximum(0, drive))
            * run
            - (0.26 + 0.045 * fast) * run
            - 0.10 * (1 - run)
        )
        elbow = 1.59 + 0.25 * np.sin(q - 0.32) + 0.13 * fast - 0.83 * (1 - run)
        arm += 0.095 * drive - 0.045 * recoil
        # The propulsive side brings its arm forward as the other knee rises.
        arm += 0.17 * (extension[:, i] - flexor[:, i]) + 0.08 * (
            ham[:, 1 - i] - ham[:, i]
        )
        elbow += 0.105 * (calf[:, i] - ham[:, i])
        lift = 0.13 + 0.195 * brake + 0.07 * np.sin(q - 0.36)
        upper = unit(vec(np.sin(arm), s * lift, -np.cos(arm)))
        fore = unit(
            vec(
                np.sin(arm + elbow),
                -s * (0.13 + 0.21 * np.sin(q - 0.25)) * run,
                -np.cos(arm + elbow),
            )
        )
        shoulder = base + chest.apply([0, s * 0.215, 0.345])
        put(b, 9 + i * 2, shoulder, down(upper))
        put(b, 10 + i * 2, shoulder + 0.294 * upper, down(fore))
    b[:, :, 3:][1:] *= np.cumprod(
        np.where((b[1:, :, 3:] * b[:-1, :, 3:]).sum(2) < 0, -1, 1), axis=0
    )[:, :, None]
    return b.reshape(n, -1)


def build(exe, output, speed=None, previous=False):
    with tempfile.TemporaryDirectory() as tmp:
        # MinGW reads narrow filenames. Keep the C++ arguments ASCII even
        # when the user unzips the portable build under a Unicode path.
        shutil.copyfile(root / "Cadencia" / "pasos.txt", Path(tmp) / "pasos.txt")
        for filename in ("rapida.txt", "ritmo.txt"):
            shutil.copyfile(root / "Captura" / filename, Path(tmp) / filename)
        args = [
            exe,
            "--enlace" if previous else "--apoyo",
            "pasos.txt",
            ".",
            "lane",
            "serie",
        ]
        if speed is not None:
            args.append(str(speed))
        subprocess.run(args, cwd=tmp, check=True)
        src = Path(tmp) / "live.csv"
        a = np.loadtxt(src, delimiter=",")
        result = body(a, previous)
        if a.shape != (1600, 178) or not np.isfinite(result).all():
            raise ValueError("Invalid run")
        if speed is None:
            shutil.copyfile(src, output / ("enlace.csv" if previous else "serie.csv"))
        np.savetxt(
            output / ("antes_run.csv" if previous else "serie_run.csv"),
            np.c_[a[:, 0], a[:, 13], result],
            delimiter=",",
            fmt="%.9g",
        )

        return a, result.reshape(-1, 14, 7)


if __name__ == "__main__":
    exe = Path(sys.argv[1]).resolve()
    output = Path(sys.argv[2]) if len(sys.argv) == 4 else Path.cwd()
    speed = int(sys.argv[3]) if len(sys.argv) == 4 else None
    for previous in (True, False):
        build(exe, output, speed, previous)
