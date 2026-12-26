from model import mj, np, header, player
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline

x = np.load("move.npy")[:27].T
m = mj.MjModel.from_xml_string(header + player(0) + "</worldbody></mujoco>")
d = mj.MjData(m)
from interpolate import samples

worst = {}
for time in samples(m, d):
    for j in range(d.ncon):
        co = d.contact[j]
        a, b = tuple(m.body(m.geom_bodyid[g]).name for g in co.geom)
        worst[(a, b)] = max(worst.get((a, b), 0), -1000 * co.dist)
print("Max overlap [mm]", worst)
