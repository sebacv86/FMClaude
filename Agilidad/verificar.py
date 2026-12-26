"""Regression tests for the four short drills at 200 Hz."""

import numpy as np
from scipy.spatial.transform import Rotation as R


def sample(name):
    return np.loadtxt(str(name) + ".csv", delimiter=",")


def support(a, i):
    f = a[:, 18 + 24 * i : 32 + 24 * i].reshape(-1, 2, 7)
    q = R.from_quat(np.roll(f[:, :, 3:].reshape(-1, 4), -1, 1))
    tip = f[:, :, :3] + q.apply([0.136, 0, -0.029]).reshape(-1, 2, 3)
    yaw = q.as_euler("ZYX")[:, 0].reshape(-1, 2)
    keep = (
        (f[:, :, 2] < 0.084)
        & (a[:, 61 + i * 8, None] < 0)
        & (a[:, 13 + i * 24, None] > 1)
    )
    m = keep[1:] & keep[:-1]
    spin = abs(np.diff(np.unwrap(yaw, axis=0), axis=0)) * 200 * 180 / np.pi
    return np.column_stack(
        [
            spin[m],
            np.linalg.norm(np.diff(f[:, :, :2], axis=0), axis=2)[m] * 200,
            np.linalg.norm(np.diff(tip[:, :, :2], axis=0), axis=2)[m] * 200,
        ]
    )


def validate(name):
    state = sample(name)
    poses = sample(name + "_run")
    assert np.isfinite(poses).all() and np.isfinite(state).all()
    assert len(state) == len(poses) == (1250 if name == "duel" else 1600)
    np.testing.assert_allclose(poses[:, :8], state[:, :8], atol=1e-6, rtol=1e-6)
    np.testing.assert_allclose(np.diff(state[:, 0]), 0.005, atol=1e-8)
    assert (state[:, [61, 69]] < 0).all()
    for i in range(2):
        seg = poses[:, 8 + i * 91 : 99 + i * 91].reshape(-1, 13, 7)
        np.testing.assert_allclose(np.linalg.norm(seg[:, :, 3:], axis=-1), 1, atol=1e-6)
        for j in (1, 2, 4, 5, 9, 11):
            np.testing.assert_allclose(
                np.linalg.norm(seg[:, j, :3] - seg[:, j + 1, :3], axis=1),
                0.435 if j < 7 else 0.294,
                atol=3e-5,
            )
        delta = np.diff(seg[:, 0, :3], axis=0)
        assert np.linalg.norm(delta, axis=1).max() < 0.04
        l, r, f = state[:, 76 + 3 * i : 79 + 3 * i].T
        assert np.all(f <= 0.92 * 9.81 * (l + r) + 1e-6) and np.all(f[l + r == 0] == 0)
        if i == 0:
            vertical = np.max(abs(delta[:, 2])) * 200
            reach = np.linalg.norm(seg[:, [1, 4], :3] - seg[:, [3, 6], :3], axis=2)
            flex = np.degrees(np.arccos(np.clip(reach / 0.87, 0, 1))) * 2
            knee = abs(np.diff(flex, axis=0)).max() * 200
    metrics = support(state, 0)
    print(
        name,
        "km/h, pico vertical (m/s), pico de flexoextensión (°/s), intervalos planos, puntera (mm/s)",
        state[:, 13].max() * 3.6,
        vertical,
        knee,
        len(metrics),
        metrics[:, 2].mean() * 1000,
    )
    if name == "duel":
        hits = np.loadtxt("duel.log", ndmin=2)
        assert len(hits) >= 4 and set(hits[:, 1]) == {1, 2}
        assert np.max(np.linalg.norm(hits[:, 4:6] - hits[:, 6:8], axis=1)) > 2
        assert np.max(np.linalg.norm(state[:, 1:3] - state[:, 8:10], axis=1)) > 1.5
        return
    gates = np.flatnonzero(np.diff(state[:, 84])) + 1
    assert len(gates) == 2
    over = [state[gates[0] : gates[1], 8].max() - 10, state[gates[1] :, 9].max() - 4]
    stop = np.linalg.norm(state[-1, 8:10] - [21, 4])
    print("exceso tras los dos giros (m)", over, "error al parar (m)", stop)
    assert state[-1, 13] < 0.05
    if name != "old":
        assert 6.4 < state[:, 13].max() < 7 and stop < 0.10
        for k, sign in zip(gates, [1, -1]):
            assert state[k - 100 : k, 82].max() > 0.5
            assert (state[k - 50 : k + 120, 83] * sign).max() > 0.5
        assert np.max(state[-60:, 13]) < 0.02
    return np.array([*over, vertical, knee, metrics[:, 2].mean(), stop])


old = validate("old")
new = validate("route")
assert np.all(new < old)
validate("duel")
validate("steady")
a = sample("route")
b = sample("steady")
np.testing.assert_allclose(a[:250], b[:250])
assert a[250, 60] > 0.7 and a[450, 60] < 0.1 and b[:, 60].max() == 0


# The first loaded left step after the shove must change place and timing.
def catch(a):
    return 250 + np.flatnonzero(a[250:, 76] > 0.01)[0]


i, j = catch(a), catch(b)
print("primer apoyo izquierdo tras el impulso y en el control (s)", i / 200, j / 200)
assert i < j and abs(a[i, 19] - b[j, 19]) > 0.08
contact = b[:, 76:78] > 0.001
start = np.flatnonzero((~contact[:-1] & contact[1:]).any(axis=1)) + 1
k = start[(start >= 200) & (start < 320)]
print("cadencia en recta (pasos/s)", 200 / np.diff(k).mean())
assert 3.2 < 200 / np.diff(k).mean() < 4.2
