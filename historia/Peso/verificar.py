"""Regresión de las tres tomas. Las posiciones se muestrean a 200 Hz."""

import numpy as np

for name, start, end, i in [
    ("uno", 0, 5, 1),
    ("dos", 1, 5, 0),
    ("tres", 2.65, 7.65, 1),
]:
    raw = np.loadtxt(name + ".csv", delimiter=",")
    frames = np.loadtxt(name + "_run.csv", delimiter=",")
    assert np.isfinite(frames).all() and frames.shape == (2000, 216)
    np.testing.assert_allclose(raw[:, :8], frames[:, :8], rtol=1e-6, atol=1e-7)
    c = 60 + 8 * i
    mask = (raw[:, 0] >= start) & (raw[:, 0] < end)
    data = raw[mask]
    skeleton = frames[mask, 8 + 91 * i : 99 + 91 * i].reshape(-1, 13, 7)
    np.testing.assert_allclose(
        np.linalg.norm(skeleton[:, :, 3:], axis=-1), 1, atol=1e-6
    )
    print(name, "máx. km/h", round(data[:, 13 + 24 * i].max() * 3.6, 2))
    if name == "uno":
        peak = data[:, c].argmax()
        assert (
            data[:, c + 1].max() < 0
            and data[peak, c] > 0.75
            and data[peak, c + 5] > 0.045
        )
        assert data[peak + 180, c] < 0.15 and skeleton[:, 0, 2].min() > 0.57
        print("Tropiezo recuperado, pico en", data[peak, 0])
        continue
    onset = np.flatnonzero(data[:, c + 1] >= 0)[0]
    assert data[: onset + 1, 58].max() > 60
    assert data[onset, c + 5] > 0.1 if name == "dos" else data[onset, c + 5] < 0.01
    post = skeleton[onset:, :, :3]
    assert post[0, 0, 2] > 0.6 and post[200, 0, 2] < 0.25
    # Spheres centered on the joint enclosing each rendered segment, plus ball radius.
    radius = np.array(
        [0.21, 0.54, 0.52, 0.23, 0.54, 0.52, 0.23, 0.56, 0.28, 0.37, 0.45, 0.37, 0.45]
    )
    dist = np.linalg.norm(post - data[onset:, None, 1:4], axis=2) - radius - 0.11
    assert dist.min() > 0
    print(
        "Pérdida en",
        data[onset, c + 1],
        "margen mínimo con pelota (m)",
        round(dist.min(), 3),
    )
    print("Altura pelvis en caída y un segundo después", post[[0, 200], 0, 2])
