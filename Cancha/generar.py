from pathlib import Path
import sys, subprocess, tempfile, shutil
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from Perfil.generar import guard, pose, apply, smooth, euler, put, quat, R
from cadena import spring


def motion(a, i, b, parts):
    lumbar, arms = guard(a, i, b, parts)
    speed = a[:, 13 + 24 * i]
    phase = a[:, 11 + 24 * i] * 2 * np.pi
    drive = smooth(np.clip(speed / 6, 0, 1), 10)
    shot = np.zeros(len(a))
    if a[0, 1] > 20 and i == 0:
        hit = a[np.argmax(a[:, 14] > 0), 0]
        shot = np.exp(-(((a[:, 0] - hit) / 0.19) ** 2))
        twist = shot * np.tanh((a[:, 0] - hit) * 10) * 0.38
        q = quat(b[:, 7, 3:])
        delta = euler(-0.19 * shot, -0.16 * shot, twist)
        pivot = b[:, 7, :3] + q.apply([0, 0, 0.138])
        p = pivot - (delta * q).apply([0, 0, 0.138])
        put(b, 7, p, delta * q)
        b[:, 8, :3] = p + (delta * q).apply([0, 0, 0.45])
        arms = [
            (j, pivot + delta.apply(pos - pivot), delta * upper, delta * lower)
            for j, pos, upper, lower in arms
        ]
    out = []
    for j, pos, upper, lower in arms:
        s = 1 if j == 9 else -1
        k = 100 + 4 * i + j - 9
        compression = a[:, k]
        load = a[:, k + 1] / 320
        # Distinct elbow timing in recovery, flexion under load and release.
        recoil = spring(np.column_stack([compression * 9, load]), 35, 0.73)
        fold = recoil[:, 0] + recoil[:, 1] * 0.25
        reach = drive * (
            0.055 * np.sin(phase - 0.6) * s + 0.036 * np.sin(2 * phase + 0.4 * s)
        )
        open_arm = shot * (0.68 if s > 0 else 0.27)
        spread = s * (open_arm - 0.45 * fold + 0.04 * drive)
        upper = upper * euler(spread, reach + fold + 0.33 * s * shot, 0 * shot)
        lower = lower * euler(
            0.7 * spread, 2 * reach - 0.72 * fold + 0.43 * s * shot, 0.09 * s * drive
        )
        out.append((j, pos, upper, lower))
    return lumbar, out


def build(engine, name, args):
    with tempfile.TemporaryDirectory() as tmp:
        command = [engine, "--cancha", str(root / "Captura"), *args]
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
    "ritmo": ["lane"],
    "pulso": ["12", "-5", ".33"],
    "zig": ["conos", "3.75", ".95"],
}
cases.update(
    uno=["libre", "-.16", ".09"],
    dos=["libre", ".10", ".099"],
    tres=["libre", ".145", ".092"],
)
if __name__ == "__main__":
    for name in sys.argv[2:] or cases:
        build(str(Path(sys.argv[1]).resolve()), name, cases[name])
