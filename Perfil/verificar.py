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


for name in ["steady", "duel", "press"]:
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
                if name == "steady":
                    assert longest < 0.001
                else:
                    assert longest < 0.015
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

    assert a.shape[1] == 100 and np.all(a[:, [61, 69]] < 0)
    assert np.max(a[:, 97]) > 0.7
    baseline = load(Path(__file__).resolve().parents[1] / "Captura" / name)

    def cadence(track):
        idx = (track[:, 0] >= 1.65) & (track[:, 0] < 4.35)
        phase = track[idx, 11]
        return np.mean(np.diff(phase)) * 400

    print(
        name,
        "pasos/s de 1,65 a 4,35 s",
        round(cadence(baseline), 2),
        round(cadence(a), 2),
    )
    if name == "steady":
        assert cadence(a) > cadence(baseline)
        assert a[-1, 84] == 2 and np.linalg.norm(a[-1, 8:10] - [21, 4]) < 0.15
        for xy in ([10, -4], [10, 4]):
            dist = np.linalg.norm(a[:, 8:10] - xy, axis=1)
            k = dist.argmin()
            assert dist[k] < 0.62 and a[k, 13] < 4 and a[k + 150, 13] > 5
            print(
                "giro",
                xy,
                "km/h antes, vértice, salida",
                np.round(a[[k - 150, k, k + 150], 13] * 3.6, 2),
            )
    else:
        assert a[:, 99].max() > 0.4
        print(
            name,
            "pico de velocidad de pelota m/s",
            round(np.linalg.norm(np.diff(a[:, 1:4], axis=0), axis=1).max() * 200, 2),
        )
