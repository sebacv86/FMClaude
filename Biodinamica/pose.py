import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d, minimum_filter1d


from caida import simulate
from retorno import plan, rise


def body(raw, opponent, feint, shield, support, reaction):
    stagger = gaussian_filter1d(support[:, 0], 7)
    accel = gaussian_filter1d(np.gradient(support[:, 6:8], 0.005, axis=0), 18, axis=0)
    forward = np.column_stack([np.cos(raw[:, 10]), np.sin(raw[:, 10])])
    across = np.column_stack([-forward[:, 1], forward[:, 0]])
    brake = np.clip(-(accel * forward).sum(1) / 8, 0, 1)
    curve = np.clip((accel * across).sum(1) / 8, -1, 1)
    tilt = gaussian_filter1d(np.clip((support[:, 2:4] * across).sum(1) * 2.8, -1, 1), 8)
    rel = opponent - raw[:, 8:10]
    sep = np.linalg.norm(rel, axis=1)
    close = gaussian_filter1d(np.clip((1.13 - sep) / 0.5, 0, 1), 8)
    lateral = rel[:, 1] * np.cos(raw[:, 10]) - rel[:, 0] * np.sin(raw[:, 10])
    brace = close * np.clip(lateral / 0.45, -1, 1)
    load = gaussian_filter1d(
        np.maximum(np.abs(feint), np.maximum(close, np.abs(shield))), 8
    )
    ball = raw[:, 1:8]
    P = raw[:, 8:10]
    A = gaussian_filter1d(np.unwrap(raw[:, 10]), 5)
    phase = raw[:, 11]
    start = raw[:, 12]
    run = np.clip(raw[:, 13] / 5.7, 0, 1)
    feet = raw[:, 18:32].reshape(len(raw), 2, 7)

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
    strength = smooth(start, 6)
    # Opposite arm and leg, with delayed shoulder response to actual stride.
    stride = ((feet[:, 1, :2] - feet[:, 0, :2]) * forward).sum(1)
    sway = smooth(
        0.35 * strength * np.sin(ang - 0.29) + 0.65 * np.clip(stride / 0.62, -1, 1), 6
    )
    swing = smooth(reaction[:, 0] - reaction[:, 1], 10)
    swing = np.tanh(swing)
    pelvic_drop = smooth(-0.077 * swing * run - 0.045 * curve, 5)
    facing = rot(A - 0.16 * sway * run) * roll(pelvic_drop)
    left = facing.apply([0, 1, 0])
    # Transfer towards the stance foot and sit behind the support on braking.
    P = (
        P
        + (0.027 * swing + 0.013 * curve)[:, None] * left[:, :2]
        - (0.031 * brake)[:, None] * forward
    )
    limit = np.ones(len(raw))
    for i, sign in enumerate((1, -1)):
        d = feet[:, i, :2] - P - sign * 0.095 * left[:, :2]
        limit = np.minimum(
            limit,
            feet[:, i, 2]
            - sign * 0.095 * left[:, 2]
            + np.sqrt(np.maximum(0, 0.862**2 - dot(d, d))),
        )
    # Integrate vertical load twice, removing drift on the stride time scale.
    normal = reaction.sum(1)

    def integrate(x):
        y = np.cumsum(x) * 0.005
        return y - smooth(y, 30)

    bounce = np.clip(integrate(integrate((normal - 1) * 9.81)), -0.042, 0.042)
    height = (
        0.918
        + bounce * strength
        - 0.068 * brake
        - 0.052 * abs(curve)
        - 0.092 * stagger
        - 0.049 * load
        - 0.019 * run
        - 0.022 * np.clip(abs(np.gradient(A, 0.005)), 0, 2)
    )
    height = np.minimum(
        smooth(np.minimum(height, minimum_filter1d(limit, 13)), 6), limit
    )
    hip = np.column_stack([P, height])
    add(hip, facing)
    for i, sign in enumerate((1, -1)):
        origin = hip + sign * 0.095 * left
        ankle = feet[:, i, :3]
        axis = unit(ankle - origin)
        bend = unit(np.cross(axis, left))
        length = np.linalg.norm(ankle - origin, axis=1)
        knee = (origin + ankle) / 2 + np.sqrt(
            np.maximum(0, 0.435**2 - (length / 2) ** 2)
        )[:, None] * bend
        for top, bottom in [(origin, knee), (knee, ankle)]:
            up = unit(top - bottom)
            right = unit(np.cross(up, bend))
            add(top, R.from_matrix(np.stack([np.cross(right, up), right, up], 2)))
        add(ankle, R.from_quat(np.roll(feet[:, i, 3:7], -1, axis=1)))
    acc = smooth(np.gradient(raw[:, 13], 0.005), 19)
    lean = 0.095 + 0.18 * run + 0.028 * np.clip(acc, -8, 8) + stagger * 0.35
    turn = smooth(np.gradient(A, 0.005), 17)
    bank = -np.clip(curve * 0.32 + turn * run * 0.04, -0.27, 0.27) - 0.052 * swing
    bank = (
        bank * (1 - 0.85 * close)
        - 0.29 * feint
        - 0.062 * brace
        - 0.07 * shield * (1 - close)
    )
    bank = bank - 0.32 * stagger * tilt
    lean = lean * (1 - 0.35 * close)
    lean = smooth(lean, 9)
    bank = smooth(bank, 9)
    chest = (
        rot(
            A
            + 0.245 * sway * run * (1 - close)
            + 0.26 * feint
            - 0.17 * shield * (1 - close)
        )
        * roll(bank)
        * pitch(lean)
    )
    spine = hip + [0, 0, 0.092]
    add(spine, chest)
    toward = np.arctan2(ball[:, 1] - P[:, 1], ball[:, 0] - P[:, 0])
    angle = smooth(
        np.clip(np.arctan2(np.sin(toward - A), np.cos(toward - A)), -0.78, 0.78), 17
    )
    head = rot(smooth(A + angle * 0.59, 10)) * pitch(
        0.13
        + 0.24 * stagger
        + 0.30 * np.exp(-sep / 2)
        + 0.17 * np.exp(-np.linalg.norm(ball[:, :2] - P, axis=1) / 2)
    )
    add(spine + chest.apply([0, 0, 0.45]), head)
    for i, sign in enumerate((1, -1)):
        shoulder = spine + chest.apply([0, 0.203 * sign, 0.36])
        spread = (
            0.18
            + 0.13 * run
            + stagger * 0.91
            + abs(curve) * 0.22
            + np.clip(abs(turn) * 0.13, 0, 0.4)
        )
        inside = np.maximum(0, sign * brace)
        spread = (
            spread * (1 - inside)
            + 0.24 * abs(feint)
            + 0.21 * np.maximum(0, -sign * brace)
        )
        arm = (
            chest
            * roll(sign * spread)
            * pitch(
                0.28
                - 0.16 * brake
                - sign * (0.40 + 0.55 * run) * sway * (1 - 0.74 * inside)
                - 0.39 * inside
            )
        )
        add(shoulder, arm)
        add(
            shoulder + arm.apply([0, 0, -0.294]),
            arm * pitch(-0.54 - 0.79 * run - 0.30 * sway * sign + 0.32 * stagger),
        )
    return np.column_stack(frames)


def make(src, dst, records=None):
    raw = np.loadtxt(src, delimiter=",")
    a = body(raw, raw[:, 32:34], raw[:, 56], raw[:, 57], raw[:, 60:68], raw[:, 76:78])
    d = body(
        np.column_stack([raw[:, :8], raw[:, 32:56]]),
        raw[:, 8:10],
        np.zeros(len(raw)),
        np.zeros(len(raw)),
        raw[:, 68:76],
        raw[:, 79:81],
    )
    # Filter the gait independently after rejoining to avoid smoothing across a reset.
    if records is not None:
        for rec in records:
            e, i = rec[:2]
            r = raw[e:]
            z = np.zeros(len(r))
            if i == 0:
                a[e:] = body(
                    r, r[:, 32:34], r[:, 56], r[:, 57], r[:, 60:68], r[:, 76:78]
                )
            else:
                d[e:] = body(
                    np.column_stack([r[:, :8], r[:, 32:56]]),
                    r[:, 8:10],
                    z,
                    z,
                    r[:, 68:76],
                    r[:, 79:81],
                )
    simulate(raw, [a, d])
    if records is None:
        records = []
        for i, f in enumerate([a, d]):
            idx = np.flatnonzero(raw[:, 61 + i * 8] >= 0)
            if len(idx):
                item = plan(raw, f, i, idx[0])
                if item:
                    records.append(item)
        return records
    for rec in records:
        rise([a, d][rec[1]], rec)
    out = np.column_stack(
        [raw[:, :8], a, d, raw[:, 14:18], raw[:, 13], raw[:, 37], raw[:, 56:82]]
    )
    # Keep quaternion representations on the same hemisphere for interpolation.
    for j in [4] + list(range(11, 190, 7)):
        q = out[:, j : j + 4]
        q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]
    assert np.isfinite(out).all()
    np.savetxt(dst, out, delimiter=",", fmt="%.8g")
