import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from model import mj, player, header, np
import casadi as c

from scipy.spatial.transform import Rotation

m = mj.MjModel.from_xml_string(header + player(0) + "</worldbody></mujoco>")
h = 0.03
# Mesh coordinates: pelvis xyz, yaw, roll, pitch and 21 local joint coordinates
V = c.vertcat


def rot(i, a):
    x = c.cos(a)
    y = c.sin(a)
    if i == 0:
        return c.blockcat([[1, 0, 0], [0, x, -y], [0, y, x]])
    if i == 1:
        return c.blockcat([[x, 0, y], [0, 1, 0], [-y, 0, x]])
    return c.blockcat([[x, -y, 0], [y, x, 0], [0, 0, 1]])


q = c.SX.sym("q", 27)
pos = [None, q[:3]]
R = [None, rot(2, q[3]) @ rot(0, q[4]) @ rot(1, q[5])]
features = []
pot = 0
for i in range(1, m.nbody):
    if i > 1:
        a = m.body_parentid[i]
        pos.append(pos[a] + R[a] @ m.body_pos[i])
        r = R[a]
        for j in range(m.body_jntadr[i], m.body_jntadr[i] + m.body_jntnum[i]):
            r = r @ rot(np.argmax(m.jnt_axis[j]), q[5 + j])
        R.append(r)
    mass = m.body_mass[i]
    center = pos[i] + R[i] @ m.body_ipos[i]
    pot += mass * 9.81 * center[2]
    features.append(center * np.sqrt(mass))
    I = m.body_inertia[i]
    axes = Rotation.from_quat(np.roll(m.body_iquat[i], -1)).as_matrix()
    features.append(c.vec(R[i] @ (axes * np.sqrt(np.maximum(0, I.sum() / 2 - I)))))
F = V(*features)

fk = c.Function("fk", [q], [F])
prev = c.SX.sym("prev", 27)
nxt = c.SX.sym("nxt", 27)
tau = c.jtimes(F, q, (fk(prev) + fk(nxt) - 2 * F) / (h * h), True) + c.gradient(pot, q)
tau[6:] += 0.035 * (prev[6:] + nxt[6:] - 2 * q[6:]) / (h * h) + (nxt[6:] - prev[6:]) / (
    2 * h
)
w = c.SX.sym("w", 12)
parts = []
for b, j in [(4, 0), (7, 6)]:
    toe = pos[b] + R[b] @ V(0.19, 0, -0.083)
    heel = pos[b] + R[b] @ V(-0.083, 0, -0.083)
    # Ground wrench expressed at toe, with pitch moment toward heel
    omega = sum(c.skew(R[b][:, k]) @ c.jacobian(R[b][:, k], q) for k in range(3)) / 2
    tau -= (
        c.jacobian(toe, q).T @ w[j : j + 3] * 750
        + omega.T @ R[b] @ w[j + 3 : j + 6] * 100
    )
    parts.append(V(toe, heel, R[b][2, 1], R[b][1, 0], pos[b - 1]))
dyn = c.Function("dyn", [prev, q, nxt, w], [tau, V(*parts)], {"never_inline": True})
print("nodes", dyn.n_nodes())
