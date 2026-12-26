from model import mj, np, header, player
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

m = mj.MjModel.from_xml_string(header + player(0) + "</worldbody></mujoco>")
d = mj.MjData(m)
from interpolate import samples

frames = []
com = []
for time in samples(m, d):
    com.append(d.subtree_com[1].copy())
    frames.append(
        np.r_[time, np.zeros(7), np.hstack([d.xpos[1:], d.xquat[1:]]).flatten()]
    )
f = np.array(frames)
for j in range(13):
    a = f[:, 11 + 7 * j : 15 + 7 * j]
    for k in range(1, len(f)):
        if a[k] @ a[k - 1] < 0:
            a[k] *= -1
from scipy.ndimage import gaussian_filter1d

v = gaussian_filter1d(np.gradient(np.array(com)[:, :2], 0.005, axis=0), 12, axis=0)
f[:, 1] = 3.6 * np.linalg.norm(v, axis=1)
print("speed per 0.2s", np.round(f[::40, 1], 2))
print("path", f[::100, 8:11])
np.savetxt("fast.csv", f, delimiter=",", fmt="%.8g")
