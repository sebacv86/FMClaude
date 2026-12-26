from pathlib import Path
import subprocess
import sys
import tempfile
from pose import make
import numpy as np


def main():
    exe = Path(sys.argv[1]).resolve()
    for name, x, y in [("uno", 10, 4), ("dos", 19, 1.5), ("tres", 12, -2)]:
        with tempfile.TemporaryDirectory() as tmp:
            events = subprocess.check_output([str(exe), str(x), str(y)], cwd=tmp)
            Path(name + ".log").write_bytes(events)
            src = Path(tmp) / "live.csv"
            Path(name + ".csv").write_bytes(src.read_bytes())
            make(src, name + "_run.csv")
            a = np.loadtxt(src, delimiter=",")
            print(
                name,
                "contacto hombros en muestras",
                sum(a[:, 59] > 0),
                "máx amague",
                max(abs(a[:, 56])),
            )


if __name__ == "__main__":
    main()
