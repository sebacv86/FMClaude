from pathlib import Path
import subprocess, sys, tempfile
from pose import make

for name, x, y in [("uno", 15, 6), ("dos", 16, 3), ("tres", 18, -5)]:
    with tempfile.TemporaryDirectory() as tmp:
        events = subprocess.check_output(
            [str(Path(sys.argv[1]).resolve()), str(x), str(y)], cwd=tmp
        )
        Path(name + ".log").write_bytes(events)
        src = Path(tmp) / "live.csv"
        Path(name + ".csv").write_bytes(src.read_bytes())
        make(src, name + "_run.csv")
