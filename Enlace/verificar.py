"""Physical track and pose regression at 200 Hz. Units are SI except angles."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation


def rotation(x):
    return Rotation.from_quat(np.roll(x[:, 3:], -1, axis=1))


def check(key):
    old = key == "antes"
    source = Path("enlace.csv") if old else Path("serie.csv")
    a = np.loadtxt(source, delimiter=",")
    raw = np.loadtxt(key + "_run.csv", delimiter=",")
    assert (
        a.shape == (1600, 178) and raw.shape == (1600, 100) and np.isfinite(raw).all()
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
    for j in (10, 12):
        q = rotation(b[:, j])
        assert np.max(np.degrees((q[1:] * q[:-1].inv()).magnitude())) < 6
    slips = []
    velocities = []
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
        rel = ankle[:, :3] - b[:, j, :3]
        knee = 2 * np.arccos(np.clip(np.linalg.norm(rel, axis=1) / 0.87, 0, 1))
        velocities.extend(abs(np.degrees(np.diff(knee))) * 200)
    assert len(slips) > 20 and max(slips) < 0.001
    normal = load.sum(1)
    vz2 = abs(np.diff(b[:, 0, 2], 2)) * 200**2
    stats = np.array(
        [np.percentile(vz2, 99), np.percentile(velocities, 95), max(velocities)]
    )
    speed = a[:, 13] * 3.6
    print(
        key,
        "apoyos",
        len(slips),
        "deriva máxima mm",
        max(slips) * 1000,
        "pelvis P99, rodilla P95 y pico",
        stats,
        "km/h",
        speed[200:400].mean(),
        speed[640:820].mean(),
        speed[1040],
        speed[1310],
        speed[-1],
    )
    assert 10 < speed[200:400].mean() < 12 and 23 < speed[640:820].mean() < 25
    assert speed[1040] < 11 and speed[1310] > 19 and speed[-1] < 3
    if not old:
        assert (
            np.isfinite(a).all() and normal.min() >= 0 and 0.95 < normal.mean() < 1.05
        )
        assert 0.78 < a[:, 160].min() and a[:, 160].max() < 0.94
        assert abs(b[:, 0, 2] - a[:, 160]).max() < 0.045
        # No elastic contribution during flight. The reduced mass is ballistic.
        # Integrate ten substeps per sample, including contacts between samples.
        impulse = np.diff(a[:, 167])
        assert impulse.min() >= 0
        np.testing.assert_allclose(
            np.diff(a[:, 161]), 9.81 * (impulse - 0.005), atol=2e-7
        )
        flight = impulse == 0
        assert flight.sum() > 200
        np.testing.assert_allclose(np.diff(a[:, 161])[flight] * 200, -9.81, atol=0.002)
        assert a[normal == 0, 165].max() == 0 and a[:, 165].max() > 0
        for i, sign in enumerate([1, -1]):
            # The lateral response follows the load with a delay.
            assert sign * a[12:, 162][load[:-12, i] > 1].mean() > 0.009
        assert a[450:550, 163].max() > 0.5 and a[870:1000, 163].min() < -0.5
    # Compare both knees at matching stride phase in steady-speed windows.
    bank = np.loadtxt(
        Path(__file__).resolve().parents[1] / "Cadencia" / "pasos.txt"
    ).reshape(-1, 100, 25)
    errors = []
    for k, t in [(100, slice(200, 400)), (77, slice(640, 820))]:
        residuals = []
        for i in range(2):
            j = 1 + i * 3
            phase = np.rint((a[t, 11] - 0.5 * i) * 100).astype(int) % 100
            ref = bank[k, phase, 4]
            knee = 2 * np.arccos(
                np.clip(
                    np.linalg.norm(b[t, j, :3] - b[t, j + 2, :3], axis=1) / 0.87, 0, 1
                )
            )
            residuals.extend(abs(np.degrees(knee - ref)))
        errors.append(np.mean(residuals))
    print(key, "error medio de flexión en trote y sprint (grados)", errors)
    # In a sprint, the arms should oppose the thighs and the chest should
    # counter-rotate with the pelvis. Check both legs separately.
    sprint = b[640:820]
    yaw = [rotation(sprint[:, j]).as_euler("ZYX")[:, 0] for j in (0, 7)]
    counter = np.corrcoef(*yaw)[0, 1]
    opposition = np.corrcoef(
        sprint[:, 2, 0] - sprint[:, 5, 0], sprint[:, 10, 0] - sprint[:, 12, 0]
    )[0, 1]
    print("rotación pelvis-tórax y oposición de brazos", counter, opposition)
    assert opposition < -0.8
    if not old:
        m = a[:, 168:].reshape(-1, 2, 5)
        assert m.min() >= 0 and m.max() <= 1 and m.max(axis=0).min() > 0.25
        assert np.abs(np.diff(m, axis=0)).max() < 0.20
        assert counter < -0.55
        # At matched phases check for small bilateral differences in heel lift.
        phases = a[620:840, 11]
        samples = np.linspace(phases[0], phases[-1] - 0.5, 150)
        asym = np.abs(
            np.interp(samples, phases, a[620:840, 20])
            - np.interp(samples + 0.5, phases, a[620:840, 27])
        )
        print("diferencia media entre alturas de tobillos, mm", asym.mean() * 1000)
        assert 0.001 < asym.mean() < 0.025
    return np.r_[stats, errors, counter]


if __name__ == "__main__":
    previous = check("antes")
    current = check("serie")
    assert current[0] < previous[0] and current[2] < previous[2]
    assert np.all(current[3:] < previous[3:])
    assert current[1] < previous[1]
