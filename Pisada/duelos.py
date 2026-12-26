import sys, subprocess, tempfile
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parent


def run(exe, args, tmp, enabled=True, cautious=False):
    mode = (
        ["--anticipa" if cautious else "--pisada", str(folder / "pasos.txt")]
        if enabled
        else ["--ambos"]
    )
    events = subprocess.check_output(
        [str(Path(exe).resolve()), *mode, str(folder.parent / "Captura"), *args],
        cwd=tmp,
    )
    return np.loadtxt(Path(tmp) / "live.csv", delimiter=","), events


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for x in [9, 11, 13, 15, 17, 19]:
            for y in [-6, -4, -2, 1, 3, 5]:
                a, e = run(
                    sys.argv[1],
                    [str(x), str(y), ".33"],
                    tmp,
                    "base" not in sys.argv,
                    "anticipa" in sys.argv,
                )
                d = np.linalg.norm(a[:, 8:10] - a[:, 32:34], axis=1)
                t = d.argmin()
                g = np.linalg.norm(a[:, 8:10] - a[:, 1:3], axis=1)
                success = (
                    (a[:, 8] > a[:, 32] + 1)
                    & (g < 1.3)
                    & (a[:, 15] == 1)
                    & (a[:, 1] > 3)
                )
                print(
                    x,
                    y,
                    round(d[t], 2),
                    a[t, 0],
                    int(max(a[:, 61].max(), a[:, 69].max())),
                    "".join(l.split()[1] for l in e.decode().splitlines()),
                    round(a[:, 1].max(), 1),
                    int(success.any()),
                    round(g[t], 2),
                    flush=True,
                )
