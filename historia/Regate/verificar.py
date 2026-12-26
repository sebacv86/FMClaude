"""Comprueba los intervalos que aparecen en la película a 200 muestras/s."""

import numpy as np
from scipy.spatial.transform import Rotation


def shoe(a, j):
    r = Rotation.from_quat(np.roll(a[:, j + 3 : j + 7], -1, axis=1))
    return a[:, None, j : j + 3] + np.stack(
        [r.apply([t, 0, -0.029]) for t in np.linspace(-0.031, 0.136, 17)], axis=1
    )


for name, start, end in [("uno", 0, 4), ("dos", 5.92, 9.92), ("tres", 5.88, 9.88)]:
    raw = np.loadtxt(name + ".csv", delimiter=",")
    assert raw.shape == (2000, 60) and np.isfinite(raw).all()
    a = raw[(raw[:, 0] >= start) & (raw[:, 0] < end)]
    e = np.loadtxt(name + ".log", ndmin=2)
    events = e[(e[:, 0] >= start) & (e[:, 0] < end)]
    assert (a[:, 59] >= 0).all() and (a[:, 59] <= a[:, 58] + 1e-6).all()
    gap = np.linalg.norm(a[:, 8:10] - a[:, 32:34], axis=1)
    assert gap.min() > 0.41
    for j in [18, 25, 42, 49]:
        assert np.linalg.norm(np.diff(a[:, j : j + 2], axis=0), axis=1).max() <= 0.06001
        assert abs(np.diff(a[:, j + 2])).max() < 0.02001
    clearance = min(
        np.linalg.norm(
            shoe(a, j)[:, :, None, :] - shoe(a, k)[:, None, :, :], axis=-1
        ).min()
        - 0.108
        for j in (18, 25)
        for k in (42, 49)
    )
    # Maximal distance to nearest sample on each segment is half a grid cell.
    assert clearance > .167/16
    print(
        name,
        "toques",
        events[:, 1].astype(int),
        "separación mínima de centros (m)",
        round(gap.min(), 3),
        "distancia estimada entre botines rivales (m)",
        round(clearance, 3),
    )
    if name == "uno":
        peak = np.argmax(a[:, 56])
        cut = events[(events[:, 0] > a[peak, 0]) & (events[:, 1] == 1)][0]
        assert a[peak, 56] > 0.7 and cut[7] < -2
        print("Amague y corte (s)", a[peak, 0], cut[0])
    else:
        parallel = np.cos(a[:, 10] - a[:, 34]) > 0.6
        hit = (a[:, 59] > 0) & parallel
        assert hit.sum() > 20
        print(
            "Muestras de contacto lateral",
            hit.sum(),
            "inicio y fin (s)",
            a[hit, 0][[0, -1]],
        )
        if name == "dos":
            assert (events[:, 1] == 1).all() and len(events) >= 3
