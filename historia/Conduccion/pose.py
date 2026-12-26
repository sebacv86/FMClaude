import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

p = np.load("path.npz")
s = slice(None, None, 10)
t, P, A, phase, run, start, fade, feet = [
    p[x][s] for x in ("t", "P", "A", "phase", "run", "start", "fade", "feet")
]
ball = np.loadtxt("ball.csv", delimiter=",")
hits = np.where(np.diff(np.r_[0, ball[:, 14] > 0]) > 0)[0]
ball = ball[np.maximum(0, np.arange(len(t)) * 10 - 1)]


def ease(a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def bell(a, b):
    return np.exp(-(((t - a) / b) ** 2))


def smooth(a, sigma):
    return gaussian_filter1d(a, sigma, axis=0)


def rot(a):
    return R.from_euler("Z", a[:, None])


def pitch(a):
    return R.from_euler("Y", a[:, None])


def roll(a):
    return R.from_euler("X", a[:, None])


def unit(x):
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def dot(a, b):
    return (a * b).sum(1)


def add(p, q):
    frames.append(np.column_stack([p, np.roll(q.as_quat(), 1, axis=1)]))


frames = []
ang = phase * 2 * np.pi
strength = start * fade
swing = strength * np.cos(ang - 0.46)
sway = strength * np.sin(ang - 0.46)
facing = rot(A - 0.115 * sway * run - 0.2 * bell(8.98, 0.145) + 0.19 * bell(9.23, 0.18))
fwd = facing.apply([1, 0, 0])
left = facing.apply([0, 1, 0])
P = P + 0.022 * swing[:, None] * left[:, :2]
limit = np.ones(len(t))
for i, sign in enumerate((1, -1)):
    d = feet[:, i, :2] - P - sign * 0.095 * left[:, :2]
    limit = np.minimum(limit, feet[:, i, 2] + np.sqrt(0.862**2 - dot(d, d)))
height = (
    0.913
    - 0.042 * run
    - 0.034 * strength * np.cos(2 * ang)
    + 0.032 * run * strength
    - 0.023 * bell(6.1, 0.42)
    - 0.066 * bell(9.08, 0.156)
)
# Lower the pelvis smoothly to stay within leg reach at each plant.
height = smooth(np.minimum(height, minimum_filter1d(limit, 12)), 5)
height = np.minimum(height, limit)
hip = np.column_stack([P, height])
add(hip, facing)
for i, sign in enumerate((1, -1)):
    origin = hip + sign * 0.095 * left
    ankle = feet[:, i, :3]
    axis = unit(ankle - origin)
    bend = unit(np.cross(axis, left))
    length = np.linalg.norm(ankle - origin, axis=1)
    knee = (origin + ankle) / 2 + np.sqrt(0.435**2 - (length / 2) ** 2)[:, None] * bend
    for top, bottom in [(origin, knee), (knee, ankle)]:
        up = unit(top - bottom)
        right = unit(np.cross(up, bend))
        add(top, R.from_matrix(np.stack([np.cross(right, up), right, up], 2)))
    add(ankle, R.from_quat(np.roll(feet[:, i, 3:7], -1, axis=1)))
lean = (
    0.07
    + 0.22 * run
    + 0.08 * bell(1.88, 0.88)
    - 0.09 * bell(5.1, 1.3)
    + 0.16 * bell(9.27, 0.23)
)
bank = (
    -np.clip(smooth(np.gradient(A, 0.005), 14) * run * 0.32, -0.28, 0.28) - 0.06 * swing
)
chest = (
    rot(A + 0.14 * sway * run + 0.29 * bell(8.95, 0.16) - 0.32 * bell(9.22, 0.17))
    * roll(bank)
    * pitch(lean)
)
spine = hip + [0, 0, 0.092]
add(spine, chest)
head = rot(A + 0.11 * np.gradient(A, 0.005)) * pitch(
    0.24 + 0.11 * swing - 0.17 * bell(8.31, 0.38) - 0.20 * ease(9.12, 9.37)
)
add(spine + chest.apply([0, 0, 0.45]), head)
for i, sign in enumerate((1, -1)):
    shoulder = spine + chest.apply([0, 0.203 * sign, 0.36])
    spread = 0.19 + 0.11 * run + 0.45 * bell(9.02, 0.23) + 0.18 * bell(6.28, 0.4)
    arm = (
        chest
        * roll(sign * spread)
        * pitch(
            0.21
            - sign * (0.38 + 0.32 * run) * strength * np.cos(ang + 0.24)
            - sign * 0.33 * bell(9.08, 0.15)
        )
    )
    add(shoulder, arm)
    add(
        shoulder + arm.apply([0, 0, -0.294]),
        arm * pitch(-0.52 - 0.89 * run + 0.14 * sway * sign),
    )
speed = np.linalg.norm(smooth(np.gradient(P, 0.005, axis=0), 12), axis=1) * 3.6
print("speed", speed[::100].round(1), "heights", height.min(), height.max())
# Contact indicator is held on screen briefly so that it can be seen at 30 fps.
count = np.searchsorted(hits * 0.0005, t + 0.00001)
since = t - np.r_[-10, hits * 0.0005][count]
stats = np.column_stack(
    [speed, count, since, ball[:, 1], np.linalg.norm(ball[:, 8:11], axis=1) * 3.6]
)
np.savetxt(
    "run.csv",
    np.column_stack([t, ball[:, 1:8], *frames, stats]),
    delimiter=",",
    fmt="%.9g",
)
cross = np.flatnonzero(
    (ball[:, 1] > 42.17) & (abs(ball[:, 2]) < 3.55) & (ball[:, 3] < 2.33)
)
finish = t[cross[0]] if len(cross) else 999.0
np.savetxt(
    "result.csv",
    np.array([[len(hits), ball[int(hits[-1] / 10), 1], finish]]),
    fmt="%.6f",
    delimiter=",",
)
