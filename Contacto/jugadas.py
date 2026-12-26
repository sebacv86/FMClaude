from pathlib import Path
import sys, tempfile, subprocess, shutil
import numpy as np
from cadena import apply

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Agilidad"))
from pose import make


def simulate(engine):
    with tempfile.TemporaryDirectory() as tmp:
        for name, params in [
            ("steady", ["steady"]),
            ("duel", ["16", "-5", ".33"]),
            ("press", ["12", "-5", ".33"]),
        ]:
            events = subprocess.check_output([engine, "--contact", *params], cwd=tmp)
            src = Path(tmp) / "live.csv"
            a = np.loadtxt(src, delimiter=",")
            if np.any(a[:, [61, 69]] >= 0):
                raise ValueError(f"{name}: unexpected loss of support")
            shutil.copyfile(src, name + ".csv")
            if events:
                Path(name + ".log").write_bytes(events)
            path = Path(tmp) / "body.csv"
            make(src, path, [])
            p = np.loadtxt(path, delimiter=",")
            if name == "press":
                # Isolate the upper-body change on the exact same dynamics.
                np.savetxt("reference_run.csv", p, delimiter=",", fmt="%.8g")
            result = apply(a, p)
            np.savetxt(name + "_run.csv", result, delimiter=",", fmt="%.8g")
            print(name, result.shape, flush=True)


if __name__ == "__main__":
    simulate(str(Path(sys.argv[1]).resolve()))
