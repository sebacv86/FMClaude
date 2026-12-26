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


import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Cancha.evaluar import score
from generar import cases, folder


def slip(a, seg, i):
    spans = []
    for side in range(2):
        j = 3 + side * 3
        toe = seg[:, j, :3] + rotation(seg, j).apply([0.136, 0, -0.029])
        delta = np.linalg.norm(np.diff(toe[:, :2], axis=0), axis=1)
        loaded = a[:, 76 + i * 3 + side] > 0.25
        for start, end in np.flatnonzero(
            np.diff(np.r_[False, loaded[:-1] & loaded[1:], False])
        ).reshape(-1, 2):
            spans.append(delta[start:end].sum() * 1000)
    return np.array(spans)


for name in cases:
    a, p = load(name), load(name + "_run")
    assert a.shape[1] == 160 and np.isfinite(p).all() and p.shape == (len(a), 249)
    np.testing.assert_allclose(a[:, :8], p[:, :8], atol=1e-6, rtol=1e-6)
    for i in range(2 if name != "cambio" else 1):
        seg = limbs(p)[:, i]
        np.testing.assert_allclose(np.linalg.norm(seg[:, :, 3:], axis=2), 1, atol=1e-6)
        for j in (1, 2, 4, 5, 9, 11):
            np.testing.assert_allclose(
                np.linalg.norm(seg[:, j, :3] - seg[:, j + 1, :3], axis=1),
                0.435 if j < 7 else 0.294,
                atol=3e-5,
            )
        for j in (0, 1):
            k = 18 + i * 24 + j * 7
            np.testing.assert_allclose(
                seg[:, 3 + j * 3, :3], a[:, k : k + 3], atol=1e-6, rtol=1e-6
            )
        assert np.linalg.norm(np.diff(seg[:, 0, :3], axis=0), axis=1).max() < 0.04
        l, r, f = a[:, 76 + 3 * i : 79 + 3 * i].T
        assert np.all(f[l + r == 0] == 0)
        ids = a[:, 108 + 26 * i]
        assert len(np.unique(ids)) >= 2 and np.all((ids >= 0) & (ids < 6))
        slipmm = slip(a, seg, i)
        assert slipmm.max() < 15
        print(
            name,
            i,
            "picos",
            peaks(seg).round(),
            "apoyos",
            len(slipmm),
            "mm P95/max",
            np.percentile(slipmm, [95, 100]).round(3),
        )
    if name == "cambio":
        assert score(a, 3.75) == 5
        old = folder.parent / "Gestos"
        seg = limbs(load(old / "zig_run"))[:, 0]
        print(
            "Gestos",
            peaks(seg).round(),
            np.percentile(slip(load(old / "zig"), seg, 0), [95, 100]),
        )
    else:
        assert min(np.linalg.norm(a[:, 8:10] - a[:, 32:34], axis=1)) < 0.8
        teams = set(np.loadtxt(name + ".log")[:, 1])
        assert teams == ({1} if name == "finta" else {1, 2})
