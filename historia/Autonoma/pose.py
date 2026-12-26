import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

raw = np.loadtxt("live.csv", delimiter=",")
t = raw[:, 0]
P = raw[:, 8:10]
A = raw[:, 10]
phase = raw[:, 11]
start = raw[:, 12]
fade = 1.0
run = np.clip(raw[:, 13] / 5.7, 0, 1)
feet = raw[:, 18:32].reshape(len(t), 2, 7)
ball = raw[:, 1:8]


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
facing = rot(A - 0.115 * sway * run)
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
    - 0.026 * np.clip(abs(np.gradient(A, 0.005)), 0, 2)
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
acc = smooth(np.gradient(raw[:, 13], 0.005), 19)
lean = 0.095 + 0.18 * run + 0.013 * acc
turn = smooth(np.gradient(A, 0.005), 17)
bank = -np.clip(turn * run * 0.14, -0.27, 0.27) - 0.052 * swing
chest = rot(A + 0.145 * sway * run) * roll(bank) * pitch(lean)
spine = hip + [0, 0, 0.092]
add(spine, chest)
toward = np.arctan2(ball[:, 1] - P[:, 1], ball[:, 0] - P[:, 0])
angle = smooth(np.clip(np.angle(np.exp(1j * (toward - A))), -0.78, 0.78), 17)
head = rot(A + angle * 0.75) * pitch(0.32 + 0.05 * swing - 0.11 * run)
add(spine + chest.apply([0, 0, 0.45]), head)
for i, sign in enumerate((1, -1)):
    shoulder = spine + chest.apply([0, 0.203 * sign, 0.36])
    spread = 0.19 + 0.11 * run + np.clip(abs(turn) * 0.13, 0, 0.4)
    arm = (
        chest
        * roll(sign * spread)
        * pitch(0.21 - sign * (0.38 + 0.32 * run) * strength * np.cos(ang + 0.24))
    )
    add(shoulder, arm)
    add(
        shoulder + arm.apply([0, 0, -0.294]),
        arm * pitch(-0.52 - 0.89 * run + 0.14 * sway * sign),
    )
distance = np.linalg.norm(ball[:, :2] - raw[:, 8:10], axis=1)
target = np.linalg.norm(ball[:, :2] - raw[:, 35:37], axis=1)
touches = raw[:, 14]
last = np.maximum.accumulate(np.where(np.diff(touches, prepend=0) > 0, t, -100))
stats = np.column_stack(
    [
        smooth(raw[:, 13], 10) * 3.6,
        touches,
        t - last,
        distance,
        target,
        raw[:, 15:18],
        raw[:, 32:37],
    ]
)
out = np.column_stack([t, ball, *frames, stats])
assert np.isfinite(out).all()
np.savetxt("run.csv", out, delimiter=",", fmt="%.8g")
print(
    "height",
    height.min(),
    height.max(),
    "speed",
    stats[:, 0].max(),
    "dimensions",
    out.shape,
)
