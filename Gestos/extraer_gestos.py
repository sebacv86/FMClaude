"""Build player-relative torso angles and arm directions from external motion data."""

import sys, json, gzip, csv
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d as blur
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from Captura.extraer import read, unit


def profile(j, heading):
    rot = R.from_euler("z", -np.asarray(heading).reshape(-1, 1))

    def diff(a, b):
        return rot.apply(j[a] - j[b])

    spine = unit(diff("ls", "lh") + diff("rs", "rh"))
    axis = unit(diff("ls", "rs"))
    cols = [
        np.arctan2(-axis[:, 0], axis[:, 1]),
        np.arctan2(spine[:, 0], spine[:, 2]),
        np.arcsin(axis[:, 2]),
    ]
    for s in "lr":
        cols.extend([unit(diff(s + "e", s + "s")), unit(diff(s + "w", s + "e"))])
    return np.column_stack(cols)


def extract(src):
    kicks = []
    for code in ["02", "03", "05", "06"]:
        p = read(src / f"10_{code}.bvh")
        v = np.gradient(p["RightFoot"], axis=0)
        k = np.linalg.norm(v, axis=1).argmax()
        j = {
            s[0].lower() + key: p[s + name]
            for s in ["Left", "Right"]
            for key, name in zip("hsew", ["UpLeg", "Arm", "ForeArm", "Hand"])
        }
        kicks.append(profile(j, np.arctan2(v[k, 1], v[k, 0]))[k - 42 : k + 43])
    np.savetxt(
        "remate.txt",
        np.c_[np.arange(-42, 43) / 120, np.mean(kicks, axis=0)],
        fmt="%.6f",
    )
    frames = [json.loads(line) for line in gzip.open(src / "phase.gz")]
    for name, center in [("control", 114), ("corte", 212)]:
        players = [
            next(p for p in f["player_data"] if p["player_id"] == 965698)
            for f in frames[center - 17 : center + 18]
        ]
        v = np.gradient(
            blur(np.array([[p["x"], p["y"]] for p in players]), 4, axis=0), axis=0
        )
        j = {
            s
            + key: blur(
                np.array([p["joints"][s + part]["xyz"] for p in players]), 1.3, axis=0
            )
            for s in "lr"
            for key, part in zip("hsew", ["Hip", "Shoulder", "Elbow", "Wrist"])
        }
        ref = profile(
            j, np.arctan2(v[:, 1], v[:, 0]) - (np.pi / 2 if name == "control" else 0)
        )[6:-6]
        np.savetxt(name + ".txt", np.c_[np.arange(-11, 12) / 25, ref], fmt="%.6f")
    stats = []
    for i in range(1, 9):
        with open(src / f"g{i}") as f:
            rows = list(csv.reader(f))
        k = [s.split(":")[-1] for s in rows[2]].index("CentreOfMass") + 2
        z = np.array([float(r[k] or "nan") for r in rows[5:] if len(r) == len(rows[5])])
        stats.append([1 - np.nanmin(z) / z[0], (len(z) - 1 - np.nanargmin(z)) / 400])
    print("Medianas de descenso relativo y tiempo restante", np.median(stats, axis=0))


if __name__ == "__main__":
    extract(Path(sys.argv[1]))
