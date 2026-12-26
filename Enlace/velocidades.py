"""Compare the same requests in both controllers, including the 5.131 m/s CMU stride."""

import tempfile
import sys
from pathlib import Path

import numpy as np
from generar import build, root


def evaluate(exe, speed, previous):
    with tempfile.TemporaryDirectory() as folder:
        a, b = build(exe, Path(folder), speed, previous)
    for i in (1, 2, 4, 5):
        np.testing.assert_allclose(
            np.linalg.norm(b[:, i, :3] - b[:, i + 1, :3], axis=1), 0.435, atol=2e-6
        )
    if not previous:
        assert abs(b[:, 0, 2] - a[:, 160]).max() < 0.045
    k = np.degrees(
        2
        * np.arccos(
            np.clip(
                np.linalg.norm(b[:, [1, 4], :3] - b[:, [3, 6], :3], axis=2) / 0.87, 0, 1
            )
        )
    )
    w = slice(670, 820)
    assert abs(a[w, 13].mean() * 3.6 - speed) < 0.2
    velocity = np.abs(np.diff(k[w], axis=0)) * 200
    stats = np.array(
        [np.percentile(velocity, 95), np.max(abs(np.diff(k, axis=0))) * 200]
    )
    print(
        speed,
        "Enlace" if previous else "Apoyo",
        "P95 en tramo rápido y pico total (°/s)",
        stats,
    )
    if speed == 18.4716:
        bank = np.loadtxt(root / "Cadencia" / "pasos.txt").reshape(-1, 100, 25)
        phase = np.rint((a[w, 11:12] - [0, 0.5]) * 100).astype(int) % 100
        print(
            "Diferencia de flexión frente a CMU 143_42, segundo ciclo",
            np.mean(abs(k[w] - np.degrees(bank[78, phase, 4]))),
        )
    return stats


if __name__ == "__main__":
    for speed in (18, 18.4716, 21, 25):
        before, after = [
            evaluate(Path(sys.argv[1]).resolve(), speed, previous)
            for previous in (True, False)
        ]
        assert (after < before).all()
