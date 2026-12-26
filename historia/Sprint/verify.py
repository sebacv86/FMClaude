from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d


def read(name):
    a = np.loadtxt(name + ".csv", delimiter=",")
    assert np.isfinite(a).all()
    return a


def reaction():
    a, b, c = [read("trial" + str(i)) for i in range(3)]
    pred = read("target1")
    hit = float(
        next(
            x.split()[1]
            for x in Path("trial1.log").read_text().splitlines()
            if x.startswith("POST")
        )
    )
    changed = pred[pred[:, 3] > 0.1][0, 0]
    assert changed > hit and changed - hit <= 0.05
    assert np.array_equal(b[b[:, 0] < changed], c[c[:, 0] < changed])
    print(
        "impact, read, prediction distance",
        hit,
        changed,
        np.linalg.norm(pred[0, 1:3] - pred[-1, 1:3]),
    )
    for i, d in enumerate((a, b, c)):
        v = np.gradient(d[:, 1:3], 0.005, axis=0)
        print(
            "trial",
            i,
            "final x",
            d[-1, 1],
            "peak forward",
            v[:, 0].max(),
            "min hip height",
            d[:, 10].min(),
        )
        assert len(d) == 1101 and d[:, 10].min() > 0.74
        assert (v[:, 0].max() > 3) == (i != 2)
    print("support adjustment", np.linalg.norm(b[890, 29:31] - c[890, 29:31]))


def sprint():
    from dynamics import dyn

    z = np.load("move.npy")
    x = z[:27].T
    T = []
    feet = []
    for j in range(1, len(x) - 1):
        tau, parts = dyn(x[j - 1], x[j], x[j + 1], z[27:, j])
        T.append(np.array(tau).flatten())
        feet.append(np.array(parts).reshape(2, 11))
    T = np.array(T)
    feet = np.array(feet)
    print("max base force/moment residual", abs(T[:, :6]).max(axis=0))
    assert abs(T[:, :6]).max() < 1
    limits = np.array(
        [170, 230, 365, 285, 225, 95] * 2 + [220, 145, 48] + [70, 110, 85] * 2
    )
    print("peak fraction of torque limit", np.max(abs(T[:, 6:]) / limits))
    assert np.max(abs(T[:, 6:]) / limits) < 1.01
    assert feet[:, :, [2, 5]].min() > -0.0002
    print("flight duration, time without support")
    force = z[29] + z[35]
    print(
        np.diff(
            np.where(np.diff(np.r_[0, force < 0.01, 0]))[0].reshape(-1, 2), axis=1
        ).flatten()
        * 0.03
    )
    for i in range(2):
        planted = z[29 + i * 6, 1:-1] > 0.02
        slip = np.diff(feet[:, i, :3], axis=0)[planted[1:] & planted[:-1]]
        print("toe slip in contact", np.max(np.linalg.norm(slip, axis=1)))
    f = read("fast")
    print(
        "max speed, initial mean, last mean",
        f[:, 1].max(),
        f[:180, 1].mean(),
        f[-30:, 1].mean(),
    )
    print("heading pelvis", np.degrees(x[[2, -3], 3]))
    print("progress", np.linalg.norm(f[-1, 8:10] - f[0, 8:10]))
    assert f[:180, 1].mean() > 23 and f[-30:, 1].mean() < 2


if __name__ == "__main__":
    reaction()
    if Path("fast.csv").exists():
        sprint()
