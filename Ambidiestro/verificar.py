"""Check same-input posture, unaltered Jolt tracks, segment lengths and contact clearance."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R


def load(n):
    return np.loadtxt(str(n) + ".csv", delimiter=",")


def limbs(data):
    return data[:, 8:190].reshape(-1, 2, 13, 7)


def rotation(seg, j):
    return R.from_quat(np.roll(seg[:, j, 3:], -1, axis=1))


def peaks(b):
    def omega(j):
        q = rotation(b, j)
        return np.degrees((q[:-1].inv() * q[1:]).magnitude()).max() * 200

    d = np.linalg.norm(b[:, [1, 4], :3] - b[:, [3, 6], :3], axis=2)
    knee = 2 * np.degrees(np.arccos(np.clip(d / 0.87, 0, 1)))
    return np.array(
        [
            omega(7),
            max(omega(j) for j in range(9, 13)),
            abs(np.diff(knee, axis=0)).max() * 200,
        ]
    )


from evaluar import score
from arco import goalkeeper
from tempfile import TemporaryDirectory

for name in ["zig", "uno", "dos"]:
    a = load(name)
    p = load(name + "_run")
    assert a.shape[1] == 108 and p.shape == (len(a), 249) and np.isfinite(p).all()
    np.testing.assert_allclose(a[:, :8], p[:, :8], rtol=1e-6, atol=1e-6)
    b = limbs(p)
    for i in (0, 1):
        seg = b[:, i]
        np.testing.assert_allclose(np.linalg.norm(seg[:, :, 3:], axis=2), 1, atol=1e-6)
        for j in (1, 2, 4, 5, 9, 11):
            np.testing.assert_allclose(
                np.linalg.norm(seg[:, j, :3] - seg[:, j + 1, :3], axis=1),
                0.435 if j < 7 else 0.294,
                atol=3e-5,
            )
        if i == 1 and name in ("uno", "dos", "tres"):
            continue
        assert np.max(np.linalg.norm(np.diff(seg[:, 0, :3], axis=0), axis=1)) < 0.04
        for j in (0, 1):
            k = 18 + i * 24 + 7 * j
            np.testing.assert_allclose(
                seg[:, 3 + 3 * j, :3], a[:, k : k + 3], rtol=1e-6, atol=1e-6
            )
        l, r, f = a[:, 76 + i * 3 : 79 + i * 3].T
        assert np.all(f[l + r == 0] == 0)
    print(name, "picos torso, brazo, rodilla (grados/s)", peaks(b[:, 0]).round())
    if name == "zig":
        log = np.loadtxt("zig.log")
        left, right = [np.sum(log[:, 8] == j) for j in (1, 2)]
        assert min(left, right) >= 3 and left + right == a[-1, 14]
        print("izquierda, derecha", left, right)
        ref = load(Path(__file__).resolve().parents[1] / "Cancha" / "zig_run")
        print("picos anteriores", peaks(limbs(ref)[:, 0]).round())
        assert np.max(np.linalg.norm(a[:2600, 1:3] - a[:2600, 8:10], axis=1)) < 1.5
        assert score(a, 3.75) == 5
        for x in np.arange(1, 6) * 3.75:
            assert (
                min(
                    np.linalg.norm(a[:, k : k + 2] - [x, 0], axis=1).min()
                    for k in (18, 25)
                )
                > 0.36
            )
        print(
            "toques en video",
            a[2599, 14],
            "separación máxima en metros",
            np.linalg.norm(a[:2600, 1:3] - a[:2600, 8:10], axis=1).max(),
        )
    else:
        hit = np.argmax(a[:, 14] > 0)
        leg = 0 if name == "uno" else 1
        assert np.loadtxt(name + ".log", ndmin=2)[0, -1] == leg + 1
        assert a[hit, 77 - leg] > 1 and a[hit, 76 + leg] == 0
        previous = limbs(
            load(Path(__file__).resolve().parents[1] / "Cancha" / (name + "_run"))
        )
        print(
            "altura final pelvis antes y ahora", previous[-1, 1, 0, 2], b[-1, 1, 0, 2]
        )
        assert np.max(b[-30:, 1, 0, 2]) < 0.20
        assert np.max(b[-30:, 1, 7, 2]) < 0.22
        assert np.min(b[-1, 1, [1, 4], 2]) <= 0.079
        assert np.max(b[-1, 1, [3, 6], 2]) < 0.18
        flight = np.linalg.norm(np.diff(a[:, 1:4], axis=0), axis=1) * 720
        goal = np.any((a[:, 1] > 42.11) & (abs(a[:, 2]) < 3.55) & (a[:, 3] < 2.33))
        print("km/h", flight.max(), "gol", goal)
        assert goal == (name != "dos")
        if name == "dos":
            impacts = np.loadtxt("dos.impact", ndmin=2)
            assert impacts[0, 2] in (10, 12) and impacts[0, 5] < 0
            # Alter future samples to make sure the dive cannot read the outcome.
            a[hit + 11 :, 1:4] = 0
            with TemporaryDirectory() as tmp:
                k = goalkeeper(a, Path(tmp) / "prueba.txt")
            np.testing.assert_allclose(
                k[:, :13, :3], b[:, 1, :, :3], rtol=1e-6, atol=1e-6
            )

if __name__ == "__main__":
    import subprocess, sys
    from generar import cases

    root = Path(__file__).resolve().parents[1]
    exe = str(Path(sys.argv[1]).resolve())
    for shot in ("uno", "dos"):
        with TemporaryDirectory() as tmp:
            cmd = [exe, "--ambos", str(root / "Captura"), *cases[shot]]
            normal = subprocess.check_output(cmd, cwd=tmp)
            p = load(Path(tmp) / "live")
            control = subprocess.check_output(cmd + ["sin-contacto"], cwd=tmp)
            q = load(Path(tmp) / "live")
            assert normal and not control
            np.testing.assert_allclose(p[:, 18:32], q[:, 18:32], atol=1e-6)
            drift = np.linalg.norm(q[:, 1:4] - q[0, 1:4], axis=1).max()
            assert drift < 1e-6 and p[:, 1].max() > 42
            print(shot, "desplazamiento máximo sin botines en m", drift)
