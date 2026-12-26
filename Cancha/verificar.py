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


def margins(b):
    # Sample segment axes independently of the IK projection.
    def points(i, j, lower, upper):
        u = b[:, i, j, :3]
        v = rotation(b[:, i], j).apply([0, 0, 1])
        return u[:, None] + v[:, None] * np.linspace(lower, upper, 9)[None, :, None]

    def gap(a, c):
        return min(
            np.linalg.norm(a - q[:, None], axis=2).min() for q in c.transpose(1, 0, 2)
        )

    arms = [
        np.concatenate(
            [points(i, j, -0.06, -0.294 if j % 2 else -0.41) for j in range(9, 13)],
            axis=1,
        )
        for i in [0, 1]
    ]
    body = min(gap(arms[i], points(1 - i, 7, 0, 0.38)) for i in [0, 1])
    return gap(*arms), body


from evaluar import score
from arco import goalkeeper
from tempfile import TemporaryDirectory

for name in ["ritmo", "zig", "pulso", "uno", "dos", "tres"]:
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
    if name == "ritmo":
        assert a[:, 14].max() == 0 and np.allclose(a[:, 1:3], 0, atol=1e-5)
        assert 3.2 < a[400, 13] < 3.5 and a[:, 13].max() > 6.8
        print("km/h", a[400, 13] * 3.6, a[:, 13].max() * 3.6)
    elif name == "zig":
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
    elif name == "pulso":
        force = a[:, 101::2]
        assert 20 < force.max() <= 320 and a[:, 100::2].max() > 0.01
        h, c = margins(b)
        print("fuerza máxima N", force.max(), "distancias entre ejes", h, c)
        assert h > 0.115 and c > 0.21
    else:
        hit = np.argmax(a[:, 14] > 0)
        assert a[hit, 76] > 1 and a[hit, 77] == 0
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
