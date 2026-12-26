"""Transfer the 13 MuJoCo collision shapes into the Jolt ball simulation."""

import numpy as np
from scipy.spatial.transform import Rotation as R
from caida import mj, skeleton


def export(path, samples, records):
    m = mj.MjModel.from_xml_string(
        "<mujoco><worldbody>" + skeleton(0) + "</worldbody></mujoco>"
    )
    ids = [m.body_geomadr[m.body(f"p0_{j}").id] for j in range(13)]
    local = R.from_quat(np.roll(m.geom_quat[ids], -1, axis=1)) * R.from_euler(
        "x", np.pi / 2
    )
    shapes = m.geom_size[ids, :2][:, ::-1]
    intervals = []
    with path.open("w") as out:
        for end, i, *_ in records:
            start = int(np.flatnonzero(samples[:, 201 + 8 * i] >= 0)[0])
            start = max(0, start - 48)
            span = slice(8 + 91 * i, 99 + 91 * i)
            intervals.append((slice(start, end), span))
            frames = samples[start : end + 1, span].reshape(-1, 13, 7)
            for k, frame in enumerate(frames, start):
                rot = R.from_quat(np.roll(frame[:, 3:], -1, axis=1))
                centers = frame[:, :3] + rot.apply(m.geom_pos[ids])
                row = np.column_stack((shapes, centers, (rot * local).as_quat()))
                out.write(f"{k} {i} " + " ".join("%.9g" % x for x in row.flat) + "\n")
    return intervals
