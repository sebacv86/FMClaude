"""Pruebas del controlador en un directorio temporal. No altera la toma."""

from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

exe = Path(sys.argv[1]).resolve()


def sim(*args):
    with tempfile.TemporaryDirectory() as folder:
        result = subprocess.run(
            [str(exe), *map(str, args)], cwd=folder, capture_output=True, text=True
        )
        data = np.loadtxt(Path(folder) / "live.csv", delimiter=",")
        print(args, result.stdout.splitlines()[-1], flush=True)
        assert result.returncode == 0 and np.isfinite(data).all()
        assert np.all(data[-220:, 16] == 1)
        assert np.linalg.norm(data[-1, 1:3] - args[:2]) < 0.8 and data[-1, 37] < 0.36
        return data


base = sim(30, 0)
trial = sim(30, 0, 8.16, 12)
impact = np.flatnonzero(trial[:, 17])[0]
lost = np.flatnonzero(trial[:, 15])[0]
caught = np.flatnonzero(np.diff(trial[:, 15]) < 0)[0] + 1
assert impact < lost < caught and trial[caught, 14] > trial[caught - 1, 14]
np.testing.assert_allclose(base[:impact, 1:16], trial[:impact, 1:16], atol=1e-5)
separation = np.linalg.norm(trial[:, 1:3] - trial[:, 8:10], axis=1)
assert separation[lost:caught].max() > 3
delta = np.linalg.norm(base[:caught, 8:10] - trial[:caught, 8:10], axis=1)
assert delta.max() > 2
print("Desvío, pérdida y recuperación (s)", trial[[impact, lost, caught], 0])
print("Diferencia máxima entre recorridos del jugador hasta recuperar (m)", delta.max())
for xy in [(25, 4), (16, -7), (32, 3), (10, 1), (18, -2), (24, 10), (0, 14), (-10, 3)]:
    sim(*xy)

collisions = losses = recoveries = 0
for x in (8, 8.1, 8.2, 8.3, 8.4):
    for speed in (11.8, 12, 12.2):
        data = sim(30, 0, x, speed)
        collisions += int(data[-1, 17])
        losses += int(np.any(data[:, 15]))
        recoveries += int(np.any((np.diff(data[:, 15]) < 0) & (np.diff(data[:, 14]) > 0)))
print("Choques, pérdidas y recuperaciones", collisions, losses, recoveries)
assert losses == recoveries
