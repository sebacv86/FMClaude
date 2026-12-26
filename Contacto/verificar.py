"""Check same-input posture, unaltered Jolt tracks, segment lengths and contact clearance."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R

base = Path(__file__).resolve().parents[1] / "Agilidad"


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


for name in ["steady", "duel", "press"]:
    a = load(name)
    p = load(name + "_run")
    assert p.shape == (len(a), 249) and np.isfinite(p).all()
    np.testing.assert_allclose(a[:, :8], p[:, :8], rtol=1e-6, atol=1e-6)
    b = limbs(p)
    ref = load("reference_run" if name == "press" else base / (name + "_run"))
    if name == "press":
        np.testing.assert_array_equal(p[:, :8], ref[:, :8])
        assert a[:, 59].max() > 10 and np.max(abs(a[:, [88, 92]])) > 1
    if name != "steady":
        hits = np.loadtxt(name + ".log", ndmin=2)
        assert set(hits[:, 1]) == {1.0, 2.0}
        assert np.max(np.linalg.norm(hits[:, 4:6] - hits[:, 6:8], axis=1)) > 2
        hands, body = margins(b)
        print(
            name,
            "separación mínima de ejes brazo/brazo y brazo/torso (m)",
            round(hands, 3),
            round(body, 3),
        )
        assert hands > 0.115 and body > 0.21
    for i in range(1 if name == "steady" else 2):
        seg = b[:, i]
        np.testing.assert_allclose(np.linalg.norm(seg[:, :, 3:], axis=2), 1, atol=1e-6)
        for j in (1, 2, 4, 5, 9, 11):
            np.testing.assert_allclose(
                np.linalg.norm(seg[:, j, :3] - seg[:, j + 1, :3], axis=1),
                0.435 if j < 7 else 0.294,
                atol=3e-5,
            )
        for j in (0, 1):
            k = 18 + 24 * i + 7 * j
            np.testing.assert_allclose(
                seg[:, 3 + 3 * j, :3], a[:, k : k + 3], atol=1e-6, rtol=1e-6
            )
        assert np.max(np.linalg.norm(np.diff(seg[:, 0, :3], axis=0), axis=1)) < 0.04
        l, r, f = a[:, 76 + 3 * i : 79 + 3 * i].T
        assert np.all(f[l + r == 0] == 0)
        before = peaks(limbs(ref)[:, i])
        after = peaks(seg)
        print(
            name,
            i,
            "picos torso, brazo y rodilla (°/s)",
            np.rint(before),
            "->",
            np.rint(after),
        )
        assert after[2] < before[2] and after[1] < before[1]
        if name == "press":
            assert after[0] < before[0]
