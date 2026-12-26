import numpy as np
from scipy.interpolate import CubicSpline, CubicHermiteSpline, PchipInterpolator
from scipy.spatial.transform import Rotation as Rot
from scipy.ndimage import gaussian_filter1d

D = np.loadtxt("touches.txt")
dt = 0.0005
t = np.arange(0, 10.8, dt)
T = D[:, 0] * dt


def direction(a):
    return np.stack([np.cos(a), np.sin(a)], axis=-1)


def lateral(a):
    return direction(a + np.pi / 2)


def curve(x, y, m):
    return CubicHermiteSpline(x, y, m)


def clip(x):
    return np.clip(x, 0, 1)


def ease(x):
    u = clip(x)
    return u * u * (3 - 2 * u)


def bell(x):
    return np.exp(-x * x)


def rot(a):
    return Rot.from_euler("Z", np.asarray(a).reshape(-1, 1))


def pitch(a):
    return Rot.from_euler("Y", np.asarray(a).reshape(-1, 1))


def roll(a):
    return Rot.from_euler("X", np.asarray(a).reshape(-1, 1))


yaw = np.unwrap(np.arctan2(*np.gradient(D[:, 1:3], T, axis=0).T[::-1]))
yaw[-1] = 0.25
# Angle and lane of the pelvis stay slightly to the left of the ball.
head = CubicSpline(
    np.r_[0, T, 10.1, 11], np.r_[yaw[0], yaw, 0.39, 0.39], bc_type="clamped"
)
A = head(t)
key = D[:, 3:5] - direction(yaw) * 0.31 + lateral(yaw) * 0.136
post = direction(0.38)
root = CubicSpline(
    np.r_[0, T, 9.46, 9.82, 10.2, 10.7, 11.4],
    np.vstack(
        [
            key[0] - direction(0.1) * 0.64,
            key,
            key[-1] + np.array([1.55, 0.42]),
            key[-1] + post * 2.73,
            key[-1] + post * 3.40,
            key[-1] + post * 3.58,
            key[-1] + post * 3.58,
        ]
    ),
    bc_type="clamped",
)
P = root(t)
P += 0.137 * bell((t - 9.11) / 0.16)[:, None] * direction(0.38)
spd = np.linalg.norm(root(t, 1), axis=1)
phase = PchipInterpolator(np.r_[-0.1, T, 9.74, 10.52, 11.5], np.arange(-1, len(T) + 3))(
    t
)
start = ease((t - 0.04) / 0.4)
run = clip(spd / 5)
fade = 1 - ease((t - 9.88) / 0.76)
# Foot anchors. Step frequency follows the intervals between planned touches.
times = np.r_[-0.1, T, 9.74, 10.52, 11.5]
feet = np.zeros((len(t), 2, 13))
feet[:, :, 3] = 1
angles = np.zeros((len(t), 2, 2))


def idx(time):
    return int(np.clip(round(time / dt), 0, len(t) - 1))


def center(s, side):
    j = idx(s)
    return np.r_[
        P[j]
        + lateral(A[j]) * (0.19 if side == 1 else 0.12) * side
        + direction(A[j]) * 0.018,
        0.083,
        A[j],
        0.0,
    ]


for leg in [0, 1]:
    side = 1 - 2 * leg
    stamps = times if leg == 0 else (times[:-1] + times[1:]) / 2
    rows = []

    def add(time, p, v=None):
        rows.append((time, p, np.zeros(5) if v is None else v))

    for j, s in enumerate(stamps):
        ref = center(s, side)
        velocity = spd[idx(s)]
        support = np.clip(0.235 - 0.032 * velocity, 0.069, 0.163)
        if s < 0:
            support = 0.12
        if s > 10.4:
            support = 0.20
        if leg == 1 and s > 10.6:
            ref = center(10.62, side)
        add(s - support, ref)
        add(s + support, ref)
        if j == len(stamps) - 1:
            break
        b = stamps[j + 1]
        level = run[idx((s + b) / 2)]
        if leg == 0 or j >= len(T):
            if s > 10.4:
                continue
            u = s + 0.45 * (b - s)
            v = center(u, side)
            v[:2] -= direction(v[3]) * (0.19 + 0.19 * level)
            v[2] = 0.22 + 0.225 * level
            v[4] = 0.5 + 0.65 * level
            add(u, v, np.r_[direction(v[3]) * spd[idx(u)] * 1.25, 0, 0, 0])
            u = s + 0.67 * (b - s)
            v = center(u, side)
            v[:2] += direction(v[3]) * (0.08 + 0.06 * level)
            v[2] = 0.21 + 0.115 * level
            v[4] = 0.12
            add(u, v, np.r_[direction(v[3]) * spd[idx(u)] * 1.64, -1.0, 0, -3.0])
        else:
            k = T[j]
            shot = j == len(T) - 1
            u = k - (0.135 if shot else 0.122)
            v = center(u, side)
            v[:2] -= direction(v[3]) * (0.24 + 0.18 * level)
            v[2] = 0.50 if shot else 0.27 + 0.11 * level
            v[4] = 1.12 if shot else 0.72
            add(u, v, np.r_[direction(v[3]) * spd[idx(u)] * 0.93, 0, 0, 0])
            dv = np.r_[D[j, 6:8], 0.0, 0.0, 0.0]
            for delta in [-0.013, 0.004 if shot else 0.019]:
                add(k + delta, np.r_[D[j, 3:6], D[j, 8], 0.0] + delta * dv, dv)
            u = k + 0.112
            v = center(u, side)
            v[:2] += direction(v[3]) * (0.475 if shot else 0.145)
            v[2] = 0.41 if shot else 0.158
            v[4] = -0.38 if shot else 0.09
            add(
                u,
                v,
                np.r_[direction(v[3]) * spd[idx(u)] * 0.82, 0.25 if shot else 0, 0, 0],
            )
    X, Y, M = zip(*rows)
    f = curve(X, Y, M)
    samples = f(np.clip(t, X[0], X[-1]))
    tilt = samples[:, 4]
    samples[:, 2] = np.maximum(
        samples[:, 2],
        0.083 * np.cos(tilt) + np.maximum(0.19 * np.sin(tilt), -0.086 * np.sin(tilt)),
    )
    feet[:, leg, :3] = samples[:, :3]
    angles[:, leg] = samples[:, 3:5]
    ankle = rot(samples[:, 3]) * pitch(samples[:, 4])
    feet[:, leg, 3:7] = np.roll(ankle.as_quat(), 1, axis=1)
    feet[:, leg, 7:10] = np.gradient(samples[:, :3], dt, axis=0)
    rates = np.gradient(samples[:, 3:5], dt, axis=0)
    feet[:, leg, 10] = -rates[:, 0] * np.sin(samples[:, 4])
    feet[:, leg, 11] = rates[:, 1]
    feet[:, leg, 12] = rates[:, 0] * np.cos(samples[:, 4])
feet.tofile("boots.bin")
np.savez(
    "path.npz",
    P=P,
    A=A,
    feet=feet,
    angles=angles,
    spd=spd,
    t=t,
    phase=phase,
    run=run,
    start=start,
    fade=fade,
)
for leg in range(2):
    dist = np.linalg.norm(
        feet[:, leg, :2] - P - lateral(A) * (1 - 2 * leg) * 0.095, axis=1
    )
    maxh = feet[:, leg, 2] + np.sqrt(np.maximum(0, 0.87**2 - dist**2))
    print(
        leg,
        "dist",
        dist.max(),
        "height",
        maxh.min(),
        t[maxh.argmin()],
        "peak",
        np.max(np.linalg.norm(feet[:, leg, 7:10], axis=1)),
    )
