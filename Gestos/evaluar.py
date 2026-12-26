"""Evaluate first touch followed by dribbling through five gates."""

import sys, subprocess, tempfile
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from Cancha.evaluar import score


def run(exe, mode, d, w):
    with tempfile.TemporaryDirectory() as tmp:
        events = subprocess.check_output(
            [exe, mode, str(root / "Captura"), "recibe", str(d), str(w)], cwd=tmp
        )
        a = np.loadtxt(Path(tmp) / "live.csv", delimiter=",", usecols=range(10))
        passed = score(a, d)
        end = np.flatnonzero(a[:, 8] >= 5 * d)
        n = end[0] + 1 if len(end) else len(a)
        first = np.argmax(a[:, 0] >= float(events.split()[0])) if events else 0
        gap = np.linalg.norm(a[first:n, 1:3] - a[first:n, 8:10], axis=1)
        feet = [
            int(row.split()[-1])
            for row in events.splitlines()
            if float(row.split()[0]) <= a[n - 1, 0]
        ]
        return passed, feet.count(1), feet.count(2), round(gap.max(), 3), a[n - 1, 0]


if __name__ == "__main__":
    exe = str(Path(sys.argv[1]).resolve())
    for title, spacing, width in [
        ("base", [3, 3.5, 3.75, 4, 4.25], [0.95, 1.1, 1.3, 1.45]),
        ("extra", [2.8, 3.2, 3.65, 4.1, 4.45], [0.88, 1.02, 1.22, 1.53]),
    ]:
        for mode in ["--ambos"]:
            values = []
            print(
                "grupo modo separación amplitud conos izquierda derecha distancia máxima tiempo"
            )
            for d in spacing:
                for w in width:
                    r = run(exe, mode, d, w)
                    print(title, mode, d, w, *r, flush=True)
                    values.append(r)
            ok, l, r, gap, time = np.array(values).T
            print(
                "resumen",
                title,
                mode,
                "completados",
                sum(ok == 5),
                "ambos pies",
                sum((l > 0) & (r > 0)),
                "mediana de separación máxima",
                np.median(gap),
                flush=True,
            )
