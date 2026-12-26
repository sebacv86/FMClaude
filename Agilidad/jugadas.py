"""Run the same course with and without a perturbation and a 1v1."""

from pathlib import Path
import sys, subprocess, tempfile, importlib.util
import numpy as np
import pose

base = Path(__file__).resolve().parents[1] / "Biodinamica"
spec = importlib.util.spec_from_file_location("anterior", base / "pose.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
for name, args in [
    ("route", ["route"]),
    ("old", ["old"]),
    ("steady", ["steady"]),
    ("duel", ["16", "-5", ".33"]),
]:
    with tempfile.TemporaryDirectory() as d:
        events = subprocess.check_output(
            [str(Path(sys.argv[1]).resolve()), *args], cwd=d
        )
        raw = Path(name + ".csv")
        raw.write_bytes((Path(d) / "live.csv").read_bytes())
        a = np.loadtxt(raw, delimiter=",")
        if np.any(a[:, [61, 69]] >= 0):
            raise RuntimeError("Unexpected fall in " + name)
        if name == "duel":
            Path("duel.log").write_bytes(events)
        (old if name == "old" else pose).make(raw, name + "_run.csv", [])
