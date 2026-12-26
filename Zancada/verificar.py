"""Physical track and pose regression at 200 Hz. Units are SI except angles."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

root = Path(__file__).resolve().parents[1]
bank = np.loadtxt(root / "Cadencia" / "pasos.txt").reshape(-1, 100, 25)
window = slice(225, 440)


def rotation(x):
    return Rotation.from_quat(np.roll(x[:, 3:], -1, axis=1))


def check(name, old):
    key = name + ("Antes" if old else "")
    a = np.loadtxt(key + ".csv", delimiter=",")
    raw = np.loadtxt(key + "_run.csv", delimiter=",")
    assert (
        a.shape == (1600, 160) and raw.shape == (1600, 100) and np.isfinite(raw).all()
    )
    np.testing.assert_allclose(raw[:, :2], a[:, [0, 13]], atol=1e-7)
    b = raw[:, 2:].reshape(-1, 14, 7)
    np.testing.assert_allclose(np.linalg.norm(b[:, :, 3:], axis=2), 1, atol=2e-6)
    assert np.max(np.linalg.norm(np.diff(b[:, 0, :3], axis=0), axis=1)) < 0.04
    assert np.all(a[:, 61] < 0) and np.all(a[:, 14] == 0)
    load = a[:, 76:78]
    assert (a[load.sum(axis=1) == 0, 78] == 0).all()
    for j in [1, 2, 4, 5, 9, 11]:
        length = 0.435 if j < 7 else 0.294
        np.testing.assert_allclose(
            np.linalg.norm(b[:, j, :3] - b[:, j + 1, :3], axis=1), length, atol=2e-6
        )
        q = rotation(b[:, j])
        np.testing.assert_allclose(
            b[:, j, :3] + q.apply([0, 0, -length]), b[:, j + 1, :3], atol=2e-6
        )
    if old and name == "sprint":
        previous = np.loadtxt(root / "Cadencia" / "freno_run.csv", delimiter=",")
        np.testing.assert_allclose(
            raw[:, 2:], np.c_[previous[:, 8:99], previous[:, 235:242]], atol=1e-6
        )
    for j in (10, 12):
        q = rotation(b[:, j])
        assert np.max(np.degrees((q[1:] * q[:-1].inv()).magnitude())) < 6
    slips = []
    lead = []
    errors = []
    peaks = []
    ankle_err = []
    for i in (0, 1):
        j = 1 + 3 * i
        ankle = b[:, j + 2]
        np.testing.assert_allclose(
            a[:, 18 + 7 * i : 21 + 7 * i], ankle[:, :3], atol=1e-6
        )
        q = rotation(ankle)
        np.testing.assert_allclose(
            abs(np.sum(ankle[:, 3:] * a[:, 21 + 7 * i : 25 + 7 * i], axis=1)),
            1,
            atol=2e-6,
        )
        tip = ankle[:, :3] + q.apply([0.136, 0, -0.029])
        heel = ankle[:, :3] + q.apply([-0.031, 0, -0.029])
        assert min(tip[:, 2].min(), heel[:, 2].min()) > 0.05399
        d = np.linalg.norm(np.diff(tip[:, :2], axis=0), axis=1)
        mask = load[:, i] > 0.25
        spans = np.flatnonzero(
            np.diff(np.r_[False, mask[1:] & mask[:-1], False])
        ).reshape(-1, 2)
        slips.extend(d[x:y].sum() for x, y in spans)
        lead.append(np.max(ankle[window, 0] - b[window, 0, 0]))
        phase = (a[:, 11] - 0.5 * i) % 1
        ref = bank[
            100 if name == "trote" else 77, np.rint(phase * 100).astype(int) % 100
        ]
        rel = ankle[:, :3] - b[:, j, :3]
        knee = 2 * np.arccos(np.clip(np.linalg.norm(rel, axis=1) / 0.87, 0, 1))
        peaks.append(np.max(np.abs(np.degrees(np.diff(knee)))) * 200)
        errors.append(np.mean(abs(np.degrees(knee[window] - ref[window, 4]))))
        ankle_err.append(np.mean(abs(rel[window, 0] - ref[window, 2])))
    assert len(slips) > 20 and max(slips) < 0.001
    speed = a[window, 13].mean() * 3.6
    assert 10 < speed < 12 if name == "trote" else 23 < speed < 25
    if not old:
        assert min(lead) > (0.25 if name == "trote" else 0.36)
        if name == "sprint":
            assert a[500:800, 13].min() < 1.5 and a[900:1200, 13].max() > 6
    print(
        key,
        "km/h %.2f, apoyos %d, deriva máxima %.4f mm, avance %.3f m, pico rodilla %.1f grados/s, error rodilla %.2f grados, error tobillo %.1f cm"
        % (
            speed,
            len(slips),
            max(slips) * 1000,
            np.mean(lead),
            max(peaks),
            np.mean(errors),
            100 * np.mean(ankle_err),
        ),
    )
    return np.mean(errors), np.mean(ankle_err), max(peaks)


if __name__ == "__main__":
    for name in ("trote", "sprint"):
        prev = check(name, True)
        new = check(name, False)
        assert new[1] < prev[1]
        if name == "trote":
            assert new[0] < prev[0]
        else:
            assert new[2] < prev[2]
