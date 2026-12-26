"""Paired grid for comparing dribbling policies, without rendering."""

import numpy as np
import tempfile, sys, subprocess
from pathlib import Path


def score(a, spacing):
    passed = 0
    for j in range(5):
        x = (j + 1) * spacing
        for k in (1, 8):
            crossed = np.flatnonzero(a[:, k] >= x)
            if not len(crossed) or (-1) ** j * a[crossed[0], k + 1] < 0.25:
                return passed
        if np.linalg.norm(a[:, 1:3] - [x, 0], axis=1).min() < 0.24:
            break
        passed += 1
    return passed


if __name__ == "__main__":
    engine = str(Path(sys.argv[1]).resolve())
    curves = str(Path(__file__).resolve().parents[1] / "Captura")
    scores = []
    with tempfile.TemporaryDirectory() as tmp:
        for spacing in [3, 3.5, 3.75, 4, 4.25]:
            for width in [0.95, 1.1, 1.3, 1.45]:
                subprocess.run(
                    [engine, "--cancha", curves, "conos", str(spacing), str(width)],
                    cwd=tmp,
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
                a = np.loadtxt(Path(tmp) / "live.csv", delimiter=",")
                scores.append(score(a, spacing))
                print(spacing, width, scores[-1], flush=True)
    print(
        "Completados",
        scores.count(5),
        "de",
        len(scores),
        "media de conos",
        np.mean(scores),
    )
