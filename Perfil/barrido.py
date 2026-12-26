"""Vary defender distance and initial stride phase. Measure until the first fall."""

from pathlib import Path
import sys, tempfile, subprocess
import numpy as np
from scipy.spatial.transform import Rotation


def trial(engine, mode, x, phase):
    profiles = Path(__file__).resolve().parents[1] / "Captura"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [engine, mode, str(profiles), str(x), "-5", str(phase)],
            check=True,
            cwd=tmp,
            stdout=subprocess.DEVNULL,
        )
        a = np.loadtxt(Path(tmp) / "live.csv", delimiter=",")
    assert np.isfinite(a).all()
    falls = np.flatnonzero(np.any(a[:, [61, 69]] >= 0, axis=1))
    if len(falls):
        a = a[: falls[0]]
    longest = 0
    for j in range(4):
        k = 18 + 24 * (j // 2) + 7 * (j % 2)
        foot = a[:, k : k + 3] + Rotation.from_quat(
            np.roll(a[:, k + 3 : k + 7], -1, axis=1)
        ).apply([0.136, 0, -0.029])
        distance = np.linalg.norm(np.diff(foot[:, :2], axis=0), axis=1)
        support = a[:, 76 + j // 2 * 3 + j % 2] > 0.25
        spans = np.flatnonzero(
            np.diff(np.r_[False, support[1:] & support[:-1], False])
        ).reshape(-1, 2)
        for s, e in spans:
            longest = max(longest, distance[s:e].sum())
    return [longest * 100, int(len(falls) > 0), a[-1, 0]]


if __name__ == "__main__":
    engine = str(Path(sys.argv[1]).resolve())
    for mode in ("--capture", "--perfil"):
        results = []
        for x in (11, 13, 15, 17):
            for phase in (0.1, 0.35, 0.6, 0.85):
                values = trial(engine, mode, x, phase)
                print(
                    mode,
                    x,
                    phase,
                    "cm, caída, segundos",
                    np.round(values, 3),
                    flush=True,
                )
                results.append(values)
        slip, fall, duration = np.array(results).T
        print(
            mode,
            "mediana y máximo en cm",
            np.round([np.median(slip), slip.max()], 2),
            "caídas",
            int(fall.sum()),
            "tiempo observado",
            duration.sum(),
        )
