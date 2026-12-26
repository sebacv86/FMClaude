import numpy as np
import contacto
from pathlib import Path
import subprocess, sys, tempfile
from pose import make

from itertools import islice

with (
    (Path(__file__).resolve().parents[1] / "Retorno" / "uno_run.csv").open() as before,
    open("antes_run.csv", "w") as dst,
):
    dst.writelines(islice(before, 425))
for name, x, y in [
    ("uno", 15, 6),
    ("dos", 16, 3),
    ("tres", 18, -5),
    ("cuatro", 18, -6),
]:
    with tempfile.TemporaryDirectory() as temp:
        args = [str(Path(sys.argv[1]).resolve()), str(x), str(y), ".33"]
        src = Path(temp) / "live.csv"
        subprocess.check_output(args, cwd=temp)
        records = make(src, None)
        path = Path(name + ".plan").resolve()
        path.write_text("".join(" ".join(map(str, a[:5])) + "\n" for a in records))
        print(name, records, flush=True)
        events = subprocess.check_output([*args, str(path)], cwd=temp)
        dst = name + "_run.csv"
        make(src, dst, records)
        if records:
            samples = np.loadtxt(dst, delimiter=",")
            track = Path(temp) / "capsules.txt"
            intervals = contacto.export(track, samples, records)
            np.savetxt(name + "_control.csv", samples[:, :4], delimiter=",", fmt="%.8g")
            for iteration in range(12):
                events = subprocess.check_output(
                    [*args, str(path), str(track)], cwd=temp
                )
                make(src, dst, records)
                result = np.loadtxt(dst, delimiter=",")
                mismatch = max(
                    np.max(np.abs(result[interval, span] - samples[interval, span]))
                    for interval, span in intervals
                )
                print("pose residual", mismatch, flush=True)
                if mismatch < 0.002:
                    # Show exactly the poses used by the Jolt collision pass.
                    for interval, span in intervals:
                        result[interval, span] = samples[interval, span]
                    np.savetxt(dst, result, delimiter=",", fmt="%.8g")
                    break
                samples = result
                intervals = contacto.export(track, samples, records)
            else:
                raise RuntimeError("Contact and pose passes did not converge")
        Path(name + ".log").write_bytes(events)
        Path(name + ".csv").write_bytes(src.read_bytes())
        Path(name + ".impact").write_bytes((Path(temp) / "impact.log").read_bytes())
