from pathlib import Path
import subprocess, sys, tempfile
from pose import make

for name, x, y in [("uno", 15, 6), ("dos", 16, 3), ("tres", 18, -5)]:
    with tempfile.TemporaryDirectory() as temp:
        args = [str(Path(sys.argv[1]).resolve()), str(x), str(y), ".33"]
        src = Path(temp) / "live.csv"
        subprocess.check_output(args, cwd=temp)
        records = make(src, None)
        path = Path(name + ".plan").resolve()
        path.write_text("".join(" ".join(map(str, a[:5])) + "\n" for a in records))
        print(name, records, flush=True)
        events = subprocess.check_output([*args, str(path)], cwd=temp)
        Path(name + ".log").write_bytes(events)
        Path(name + ".csv").write_bytes(src.read_bytes())
        make(src, name + "_run.csv", records)
