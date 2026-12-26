import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from model import mj


def samples(m, d):
    """Interpolate the offline mesh, limiting sole overshoot in the display poses."""
    z = np.load("move.npy")
    t = np.arange(z.shape[1]) * 0.03
    spline = CubicSpline(t, z[:27].T)
    for time in np.arange(0.06, t[-1] - 0.045, 0.005):
        q = spline(time)
        d.qpos[:3] = q[:3]
        d.qpos[3:7] = np.roll(Rotation.from_euler("ZXY", q[3:6]).as_quat(), 1)
        d.qpos[7:] = q[6:]
        mj.mj_forward(m, d)
        for leg, body in enumerate([4, 7]):
            # Knee and hip close symmetrically. Ankle counter-rotates so that
            # the interpolated foot orientation is unchanged.
            for _ in range(5):
                g = m.body_geomadr[body]
                up = d.geom_xmat[g].reshape(3, 3)[2, :]
                bottom = d.geom_xpos[g, 2] - abs(up) @ m.geom_size[g]
                if bottom >= -1e-7:
                    break
                j = 9 + 6 * leg
                hip, knee = d.qpos[j : j + 2]
                k = hip + 0.5 * knee
                length = 0.87 * np.cos(knee / 2)
                reach = length * np.sin(k)
                height = length * np.cos(k)
                axis = d.xmat[body - 2].reshape(3, 3) @ np.array(
                    [-np.sin(hip), 0, np.cos(hip)]
                )
                height -= (0.00001 - bottom) / max(0.65, axis[2])
                new_knee = 2 * np.arccos(np.clip(np.hypot(reach, height) / 0.87, 0, 1))
                new_hip = np.arctan2(reach, height) - 0.5 * new_knee
                d.qpos[j + 2] += knee + hip - new_hip - new_knee
                d.qpos[j : j + 2] = new_hip, new_knee
                mj.mj_forward(m, d)
        yield time
