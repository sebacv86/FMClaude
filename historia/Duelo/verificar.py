"""Ensayos de 10 segundos. El ejecutable escribe en una carpeta temporal."""

import io
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

exe = Path(sys.argv[1]).resolve()
counts = np.zeros(3, dtype=int)
for x in range(9, 23, 2):
    for y in (2, -3, 4, -5, 6, -7):
        with tempfile.TemporaryDirectory() as path:
            events = np.loadtxt(
                io.BytesIO(
                    subprocess.check_output([str(exe), str(x), str(y)], cwd=path)
                ),
                ndmin=2,
            )
            data = np.loadtxt(Path(path) / "live.csv", delimiter=",")
        assert data.shape == (2000, 56) and np.isfinite(data).all()
        gap = np.linalg.norm(data[:, 8:10] - data[:, 32:34], axis=1)
        assert gap.min() > 0.86999
        for j in (18, 25, 42, 49):
            assert (
                np.linalg.norm(np.diff(data[:, j : j + 2], axis=0), axis=1).max()
                <= 0.06001
            )
            assert abs(np.diff(data[:, j + 2])).max() <= 0.02001
        seq = "".join(map(str, events[:, 1].astype(int)))
        counts += [int("2" in seq), int("22" in seq), int("21" in seq)]
        peak = data[:, 17].max()
        print(x, y, seq, round(peak, 2), round(gap.min(), 3))
        if (x, y) == (9, 4):
            assert "12222111" in seq
            assert events[2, 4] > 0 and events[2, 6] < 0
            assert peak < 8
print("Rojo toca / rojo repite / azul vuelve a tocar", *counts)
