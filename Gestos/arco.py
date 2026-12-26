"""Kinematic dive with delayed observation and a second Jolt collision pass."""

import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d


def unit(v):
    return v / np.linalg.norm(v, axis=1)[:, None]


def step(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def goalkeeper(a, path):
    # Only the first 50 ms after contact are available to the keeper.
    t = a[:, 0]
    hit = np.argmax(a[:, 14] > 0)
    velocity = (a[hit + 10, 1:4] - a[hit, 1:4]) / 0.05
    vx, vy, vz = velocity
    target = 19 * vy / vx
    side = np.sign(target)
    arrival = (np.exp(0.0128 * 19) - 1) / (0.0128 * vx)
    high = np.clip(0.11 + vz * 19 / vx - 4.905 * arrival**2, 0, 1.85)
    now = t - t[hit] - 0.18
    load = step(now / 0.16)
    age = np.maximum(0, now - 0.16)
    flight = step(age / (0.5275 - 0.08))
    reach = step((now - 0.08) / 0.5275)
    # Fold the trailing leg and roll onto the side as the hip descends.
    landing = step((age - 0.43) / 0.24)
    # Lateral push, flight and a damped slide on the hip.
    vy0 = np.clip((abs(target) - 1.31) / max(0.3, arrival - 0.34), 1.0, 3.25)
    y = side * (
        0.15 * load
        + vy0
        * (
            np.minimum(age, 0.56)
            + 0.14 * (1 - np.exp(-np.maximum(0, age - 0.56) / 0.14))
        )
    )
    z = (
        0.81
        - (0.81 * 0.173967) * np.sin(np.pi * load)
        + (0.96 + 0.94 * high) * age
        - 4.905 * age**2
    )
    z = gaussian_filter1d(np.maximum(0.077 + 0.095 * np.cos(np.pi / 2 - 1.53), z), 5)
    angle = -side * (
        0.24 * load + (1.29 - 0.23 * high) * flight + 0.23 * high * landing
    )
    angle = angle * (1 - landing) - side * 1.53 * landing
    tilt = R.from_euler("X", angle[:, None])
    facing = tilt * R.from_euler("Z", np.pi)
    b = np.zeros((len(t), 14, 7))

    def vec(x, y, z):
        return np.column_stack(np.broadcast_arrays(x, y, z, np.zeros_like(t))[:3])

    def put(j, p, q):
        b[:, j, :3] = p
        b[:, j, 3:] = np.roll(q.as_quat(), 1, axis=-1)

    def link(j, p, d):
        axis = -unit(d)
        lateral = unit(np.cross(axis, vec(-1, 0, 0)))
        put(
            j,
            p,
            R.from_matrix(np.stack([np.cross(lateral, axis), lateral, axis], axis=2)),
        )

    hip = vec(41.12 - 0.16 * flight, y, z)
    put(0, hip, facing)
    chest = (
        facing
        * R.from_euler("Z", (-side * 1.06 * landing)[:, None])
        * R.from_euler("Y", (0.26 - 0.19 * reach)[:, None])
    )
    put(13, hip + facing.apply([0, 0, 0.078]), facing)
    spine = hip + facing.apply([0, 0, 0.23]) - chest.apply([0, 0, 0.138])
    put(7, spine, chest)
    put(
        8,
        spine + chest.apply([0, 0, 0.45]),
        chest * R.from_euler("X", (-side * 0.38 * reach)[:, None]),
    )
    for i, s in enumerate([1, -1]):
        origin = hip + facing.apply([0, s * 0.095, 0])
        foot = vec(41.13, -s * 0.31, 0.086)
        leave = step((age + 0.04 + 0.045 * (s * side < 0)) / 0.36)[:, None]
        shift = facing.apply(vec(0.045 + s * 0.115, 0.18 * s, -0.78))
        end = foot + leave * (origin + shift - foot)
        # A bent knee lets the boot follow the ground without levering the hip up.
        floor = 0.096 + (0.16 if s * side > 0 else 0.0) * landing
        end[:, 2] = np.maximum(end[:, 2], floor)
        end[:, 0] += landing * (0.22 + 0.09 * s * side)
        settle = step((age - 0.54) / 0.37)
        if s * side > 0:
            end[:, 2] += (0.144 - end[:, 2]) * settle
            end[:, 0] -= 0.36 * settle
        delta = end - origin
        end = (
            origin
            + unit(delta) * np.minimum(0.86, np.linalg.norm(delta, axis=1))[:, None]
        )
        axis = unit(end - origin)
        forward = vec(-1, 0, 0)
        bend = unit(forward - axis * (axis * forward).sum(1)[:, None])
        joint = (end + origin) / 2 + bend * np.sqrt(
            0.435**2 - ((end - origin) ** 2).sum(1) / 4
        )[:, None]
        link(1 + i * 3, origin, joint - origin)
        link(2 + i * 3, joint, end - joint)
        put(3 + i * 3, end, facing * R.from_euler("Y", (0.5 * flight)[:, None]))
        shoulder = spine + chest.apply([0, s * 0.203, 0.36])
        initial = vec(-0.49, -s * 0.48, -0.72)
        goal = vec(-0.26, side, 0.30 * high - 0.22 + 0.19 * s * side + landing * 0.24)
        upper = unit(initial + (goal - initial) * reach[:, None])
        fore = unit(
            vec(-0.94, -s * 0.11, -0.32) * (1 - reach[:, None])
            + reach[:, None]
            * vec(-0.31, side, 0.31 * high - 0.33 + 0.21 * s * side + landing * 0.33)
        )
        # Support on the low forearm, free hand comes forward for balance.
        low = s * side < 0
        rest = vec(-0.30 if low else -0.75, side * 0.78, 0.08 if low else -0.35)
        upper = unit(upper * (1 - landing[:, None]) + rest * landing[:, None])
        fore = unit(
            fore * (1 - landing[:, None])
            + vec(-0.76, side * 0.47, -0.04 if low else -0.15) * landing[:, None]
        )
        link(9 + i * 2, shoulder, upper)
        link(10 + i * 2, shoulder + 0.294 * upper, fore)
    # Use the rendered bones as capsule axes, including the gloves.
    rows = []
    lowest = np.ones(len(t)) * 10
    for j in range(13):
        length, radius, offset = [
            (0.12, 0.105, 0.0),
            (0.435, 0.077, 0),
            (0.435, 0.058, 0),
            (0.12, 0.055, 0),
            (0.435, 0.077, 0),
            (0.435, 0.058, 0),
            (0.12, 0.055, 0),
            (0.32, 0.144, 0.06),
            (0.10, 0.104, 0.07),
            (0.294, 0.06, 0),
            (0.41, 0.067, 0),
            (0.294, 0.06, 0),
            (0.41, 0.067, 0),
        ][j]
        q = R.from_quat(np.roll(b[:, j, 3:], -1, axis=1))
        sign = 1 if j in (7, 8) else -1
        axis = q.apply([0, 0, sign])
        half = length * 0.5
        center = b[:, j, :3] + axis * (half + offset)
        if j in (3, 6, 0):
            center = b[:, j, :3].copy()
            half = 0.002
        lowest = np.minimum(lowest, center[:, 2] - abs(axis[:, 2]) * half - radius)
        rows.append(
            np.column_stack(
                [
                    vec(half, radius, 0)[:, :2],
                    center,
                    (q * R.from_euler("X", np.pi / 2)).as_quat(),
                ]
            )
        )
    lift = np.maximum(0, -lowest)
    b[:, :, 2] += lift[:, None]
    for row in rows:
        row[:, 4] += lift
    for j in range(14):
        q = b[:, j, 3:]
        q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]
    np.savetxt(
        path, np.column_stack([np.arange(len(t)), np.ones(len(t)), *rows]), fmt="%.9g"
    )
    return b
