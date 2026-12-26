"""Comprueba continuidad y contactos en los tres registros de 200 Hz."""

from pathlib import Path
import numpy as np


def check(name, i, end):
    state = np.loadtxt(name + ".csv", delimiter=",")
    pose = np.loadtxt(name + "_run.csv", delimiter=",")
    hits = np.loadtxt(name + ".log", ndmin=2)
    seg = pose[:, 8 + 91 * i : 99 + 91 * i].reshape(-1, 13, 7)
    assert np.isfinite(pose).all()
    np.testing.assert_allclose(state[:, :8], pose[:, :8], atol=1e-6, rtol=1e-6)
    np.testing.assert_allclose(np.linalg.norm(seg[:, :, 3:], axis=-1), 1, atol=1e-6)
    for limb in [1, 2, 4, 5, 9, 11]:
        length = np.linalg.norm(seg[:, limb + 1, :3] - seg[:, limb, :3], axis=1)
        np.testing.assert_allclose(length, 0.435 if limb < 7 else 0.294, atol=3e-5)
    status = state[:, 61 + i * 8]
    if name == "uno":
        assert np.all(status < 0)
        peak = np.argmax(state[:1000, 68])
        assert state[peak, 68] > 0.65 and state[peak + 200, 68] < 0.18
        print("uno: tropiezo", state[peak, 0], "s. Recuperación sin caída")
        return
    start = np.flatnonzero(status >= 0)[0]
    back = int(Path(name + ".plan").read_text().split()[0])
    assert status[back - 1] >= 0 and status[back] < 0
    assert seg[start + 200, 0, 2] < 0.28 and seg[back, 0, 2] > 0.74
    step = np.linalg.norm(np.diff(seg[start : back + 5, 0, :3], axis=0), axis=1)
    assert step.max() < 0.04
    assert np.all(
        hits[(hits[:, 0] >= state[start, 0]) & (hits[:, 0] < back / 200), 1] != i + 1
    )
    bounds = np.array(
        [0.21, 0.54, 0.52, 0.23, 0.54, 0.52, 0.23, 0.56, 0.28, 0.37, 0.45, 0.37, 0.45]
    )
    margin = (
        np.linalg.norm(seg[start:back, :, :3] - pose[start:back, None, 1:4], axis=-1)
        - bounds
        - 0.11
    )
    assert margin.min() > 0
    sprint = state[back : round(end * 200), 13 + i * 24].max() * 3.6
    assert sprint > 15
    print(
        name,
        "caída",
        status[start],
        "retorno",
        back / 200,
        "s, pico posterior",
        round(sprint, 2),
        "km/h, margen",
        round(margin.min(), 3),
        "m, avance máximo de pelvis en 5 ms",
        round(step.max(), 4),
        "m",
    )
    if name == "tres":
        post = hits[
            (hits[:, 0] > back / 200) & (hits[:, 0] < end) & (hits[:, 1] == i + 1)
        ]
        assert len(post) > 0
        print("Toques del rojo después de volver (s)", post[:, 0])
        assert np.linalg.norm(post[0, 4:6] - post[0, 6:8]) > 1


for test in [("uno", 1, 5), ("dos", 0, 7), ("tres", 1, 12.3)]:
    check(*test)
