import sys, subprocess, tempfile
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parent


def run(exe, args, tmp, enabled=True):
    mode = (
        ["--cadencia", str(folder / "pasos.txt")]
        if enabled
        else ["--pisada", str(folder.parent / "Pisada" / "pasos.txt")]
    )
    events = subprocess.check_output(
        [str(Path(exe).resolve()), *mode, str(folder.parent / "Captura"), *args],
        cwd=tmp,
    )
    return np.loadtxt(Path(tmp) / "live.csv", delimiter=","), events


def evaluate(task):
    exe, enabled, x, y, phase = task
    with tempfile.TemporaryDirectory() as tmp:
        a, e = run(exe, [str(x), str(y), str(phase)], tmp, enabled)
    g = np.linalg.norm(a[:, 8:10] - a[:, 1:3], axis=1)
    ok = (a[:, 8] > a[:, 32] + 1) & (g < 1.3) & (a[:, 15] == 1) & (a[:, 1] > 3)
    fell = a[:, [61, 69]].max() >= 0
    spans = np.flatnonzero(np.diff(np.r_[False, ok, False])).reshape(-1, 2)
    sustained = any(end - start >= 41 for start, end in spans) and not fell
    return [
        x,
        y,
        phase,
        int(ok.any()),
        int(fell),
        int(sustained),
        "".join(s.split()[1] for s in e.decode().splitlines()),
    ]


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    from itertools import product
    import csv

    with ThreadPoolExecutor(3) as pool, open("resultados.csv", "w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "grupo",
                "modo",
                "x",
                "y",
                "fase",
                "salida",
                "caida",
                "sostenida",
                "toques",
            ]
        )
        for group, xs, ys, phase in [
            ("ajuste", [9, 11, 13, 15, 17, 19], [-6, -4, -2, 1, 3, 5], 0.33),
            ("reserva", [10, 12, 14, 16, 18, 20], [-5, -3, -1, 2, 4, 6], 0.61),
        ]:
            for enabled in [True, False]:
                mode = "Cadencia" if enabled else "Pisada"
                rows = list(
                    pool.map(
                        evaluate, product([sys.argv[1]], [enabled], xs, ys, [phase])
                    )
                )
                for row in rows:
                    w.writerow([group, mode, *row])
                out.flush()
                print(group, mode, np.sum([r[3:6] for r in rows], axis=0), flush=True)
