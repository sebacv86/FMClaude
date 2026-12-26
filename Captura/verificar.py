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


for name in ["lane", "base", "steady", "duel", "press"]:
    a = load(name)
    p = load(name + "_run")
    assert p.shape == (len(a), 249) and np.isfinite(p).all()
    np.testing.assert_allclose(a[:, :8], p[:, :8], rtol=1e-6, atol=1e-6)
    b = limbs(p)
    if name == "press":
        assert a[:, 59].max() > 10 and np.max(abs(a[:, [88, 92]])) > 1
    if name in ("press", "duel"):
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
    for i in range(1 if name in ("steady", "lane", "base") else 2):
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
        print(name, i, "picos torso, brazo y rodilla (grados/s)", peaks(seg).round())
        for side in (0, 1):
            foot = seg[:, 3 + 3 * side, :3] + rotation(seg, 3 + 3 * side).apply(
                [0.136, 0, -0.029]
            )
            support = a[:, 76 + i * 3 + side] > 0.25
            mask = support[:-1] & support[1:]
            if mask.any():
                distance = np.linalg.norm(np.diff(foot[:, :2], axis=0), axis=1)
                v = distance[mask] * 200
                spans = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(
                    -1, 2
                )
                longest, start = max((distance[s:e].sum(), s) for s, e in spans)
                if name in ("lane", "base", "steady"):
                    assert longest < 0.001
                print(
                    "pie con carga",
                    side,
                    "media y máximo m/s",
                    v.mean().round(4),
                    v.max().round(3),
                    "máximo por apoyo en cm",
                    round(longest * 100, 2),
                    "desde",
                    a[start, 0],
                    "s",
                )


def compare(name, table):
    ref = np.loadtxt(Path(__file__).with_name(table + ".txt"))
    a = load(name)[200:400]
    b = limbs(load(name + "_run"))[200:400, 0]
    errors = []
    for i in (0, 1):
        q = (a[:, 11] - 0.5 * i) % 1 * len(ref)
        j = q.astype(int)
        r = ref[j] + (q - j)[:, None] * (ref[(j + 1) % len(ref)] - ref[j])
        err = []
        for k in (0, 1):
            v = rotation(b, 9 + i * 2 + k).apply([0, 0, -1]) * [1, 1 - 2 * i, 1]
            u = r[:, 3 + k * 3 : 6 + k * 3]
            u = u / np.linalg.norm(u, axis=1)[:, None]
            err.append(np.arccos(np.clip((v * u).sum(axis=1), -1, 1)))
        d = np.linalg.norm(b[:, 1 + 3 * i, :3] - b[:, 3 + 3 * i, :3], axis=1)
        err.append(abs(2 * np.arccos(np.clip(d / 0.87, 0, 1)) - r[:, 2]))
        errors.append(err)
    line = b[:, 9, :3] - b[:, 11, :3]
    az = np.arctan2(-line[:, 0], line[:, 1])
    roll = np.arcsin(line[:, 2] / np.linalg.norm(line, axis=1))
    shoulder = [
        np.abs(
            x - np.interp(a[:, 11] * 100, np.arange(100), ref[:, k], period=100)
        ).mean()
        for x, k in [(az, 9), (roll, 10)]
    ]
    return np.degrees(np.r_[np.mean(errors, axis=(0, 2)), shoulder])


print(
    "Error medio en grados (brazo, antebrazo, rodilla, giro e inclinación de hombros)"
)
for label, table in [
    ("09_07", "control"),
    ("09_04", "control04"),
    ("09_11", "control11"),
]:
    old, new = compare("base", table), compare("lane", table)
    print(label, old.round(2), new.round(2))
    assert np.all(new < old)
np.testing.assert_allclose(load("base")[:, 8:14], load("lane")[:, 8:14], atol=1e-6)
for name in ("lane", "steady"):
    assert peaks(limbs(load(name + "_run"))[:, 0])[1] < 1050
    a = load(name)
    assert np.ptp(a[:, 95]) > 0.85 and a[:, 95].min() >= 0 and a[:, 95].max() <= 1
    assert np.max(a[:, 13]) > 6.5
