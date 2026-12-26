"""Upper body response and two-link arms. The original Jolt ball and boots stay untouched."""

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as R


def smooth(x, sigma):
    return gaussian_filter1d(x, sigma, axis=0)


def spring(goal, omega, damping=0.89):
    # Semi-implicit integration at the recorded 200 Hz.
    value = goal[0].copy()
    rate = np.zeros_like(value)
    y = []
    for x in goal:
        rate = rate + 0.005 * (omega * omega * (x - value) - 2 * damping * omega * rate)
        value = value + 0.005 * rate
        y.append(value)
    return np.array(y)


def quat(q):
    return R.from_quat(np.roll(q, -1, axis=1))


def put(seg, j, p, q):
    seg[:, j, :3] = p
    seg[:, j, 3:] = np.roll(q.as_quat(), 1, axis=1)


def euler(x, y, z):
    return R.from_euler("ZYX", np.column_stack((z, y, x)))


def dot(a, b):
    return (a * b).sum(1)


def unit(x):
    return x / np.maximum(1.0e-8, np.linalg.norm(x, axis=1, keepdims=True))


def align(q, d):
    # Keep the twist of the reference limb while redirecting its long axis.
    y = unit(np.cross(-d, q.apply([1, 0, 0])))
    return R.from_matrix(np.stack((np.cross(y, -d), y, -d), axis=2))


def upper(a, i, seg):
    root = 8 + 24 * i
    yaw = np.unwrap(a[:, root + 2])
    side = np.column_stack((-np.sin(yaw), np.cos(yaw)))
    front = np.column_stack((np.cos(yaw), np.sin(yaw)))
    speed = a[:, root + 5]
    run = smooth(np.clip(speed / 6, 0, 1), 8)
    phase = a[:, root + 3] * 2 * np.pi
    strength = smooth(a[:, root + 4], 6)
    twist, spin, brace, flank = a[:, 87 + 4 * i : 91 + 4 * i].T
    balance = a[:, 60 + 8 * i : 68 + 8 * i]
    stumble = smooth(balance[:, 0], 5)
    v = balance[:, 6:8]
    acc = smooth(np.gradient(v, 0.005, axis=0), 17)
    turn = smooth(np.gradient(yaw, 0.005), 10)
    bank = np.clip(dot(acc, side) / 9.81, -0.89, 0.89)
    accel = np.clip(dot(acc, front) / 9.81, -0.88, 0.88)
    # Lateral loading and a short, delayed counter-movement after impact.
    shock = balance[:, 2:4] * stumble[:, None]
    rebound = spring(shock, 28, 0.55)
    hit = dot(rebound, side)
    stride = dot(seg[:, 6, :2] - seg[:, 3, :2], front)
    swing = smooth(
        0.68 * np.sin(phase + 0.14) * strength + 0.32 * np.tanh(stride * 2), 4
    )
    load = smooth(a[:, 76 + 3 * i : 78 + 3 * i].sum(1), 5)
    gaze = np.unwrap(quat(seg[:, 8, 3:]).as_euler("ZYX")[:, 0])
    lead = np.arctan2(np.sin(gaze - yaw), np.cos(gaze - yaw))
    back = spring(
        np.column_stack(
            (
                -0.33 * bank * (1 - 0.7 * brace)
                - 0.12 * flank * brace
                + 0.44 * hit
                - 0.04 * swing,
                0.095
                + 0.15 * run
                + 0.215 * accel
                + 0.09 * np.maximum(0, -accel)
                + 0.17 * brace
                + 0.12 * stumble
                + 0.027 * (load - 1) * run,
                -0.20 * swing * run * (1 - 0.72 * brace) + 0.28 * lead - 0.025 * turn,
            )
        ),
        40,
        0.84,
    )
    roll, pitch, rotation = back.T
    chest = euler(roll, pitch, yaw + rotation + twist)
    lumbar = euler(0.53 * roll, pitch * 0.60, yaw + 0.32 * (rotation + twist))
    pelvis = seg[:, 0, :3]
    waist = pelvis + lumbar.apply([0, 0, 0.078])
    base = waist + lumbar.apply([0, 0, 0.152]) - chest.apply([0, 0, 0.138])
    put(seg, 7, base, chest)
    head = quat(seg[:, 8, 3:])
    headAngles = head.as_euler("ZYX")
    put(
        seg,
        8,
        base + chest.apply([0, 0, 0.45]),
        euler(0.19 * roll, smooth(headAngles[:, 1], 7) + 0.12 * pitch, smooth(gaze, 6)),
    )
    arms = []
    for j, sign in enumerate((1, -1)):
        # The near arm protects the ribs, the far arm counterbalances.
        inside = brace * np.clip(0.36 + 0.77 * flank * sign, 0, 1)
        outside = brace - inside
        reach = sign * swing
        scapula = spring(
            np.column_stack(
                (
                    0.041 * reach * run + 0.037 * inside,
                    -0.023 * inside,
                    0.023 * np.maximum(reach, 0) * run
                    + 0.038 * inside
                    - 0.026 * sign * hit,
                )
            ),
            48,
        )
        scapula[:, 1] = sign * (0.203 + scapula[:, 1])
        scapula[:, 2] += 0.36
        shoulder = base + chest.apply(scapula)
        abduction = (
            0.153
            + 0.09 * run
            + 0.21 * np.maximum(0, -accel)
            + 0.43 * np.maximum(0, -sign * bank)
            + 0.35 * outside
            + 0.43 * stumble
        ) * (1 - 0.93 * inside)
        # Phase lead compensates for inertia. Elbows trail shoulder drive.
        pump = sign * strength * np.sin(phase + 0.48)
        drive = 0.12 - (0.31 + 0.86 * run) * pump - 0.075 * accel
        # When the marker is directly ahead, keep the hand by the ribs.
        crowded = brace * (1 - np.abs(flank) * 0.65)
        drive = drive * (1 - inside) + inside * (0.32 - 0.12 * flank * sign)
        drive = drive * (1 - crowded) + 0.61 * crowded
        elbow = (-0.58 - 0.94 * run - 0.24 * reach + 0.29 * outside - 0.83 * inside) * (
            1 - crowded
        ) - 0.99 * crowded
        goal = np.column_stack((abduction, drive, np.clip(elbow, -1.97, -0.36)))
        spread, flex, bend = spring(goal, 32, 0.76).T
        arm = chest * euler(sign * spread, flex, sign * (-0.09 * run + 0.22 * inside))
        lower = arm * euler(-sign * 0.26 * run, bend, sign * 0.06 * reach)
        arms.append((9 + 2 * j, shoulder, arm, lower))
    return np.column_stack((waist, np.roll(lumbar.as_quat(), 1, axis=1))), arms


def arms_clear(seg, other, arms):
    torso = other[:, 7, :3]
    axis = quat(other[:, 7, 3:]).apply([0, 0, 1])

    def avoid(p, margin):
        d = p - torso
        gap = d - axis * np.clip(dot(d, axis), 0.04, 0.36)[:, None]
        return unit(gap) * np.maximum(
            0, margin - np.linalg.norm(gap, axis=1, keepdims=True)
        )

    for j, shoulder, arm, forearm in arms:
        u = arm.apply([0, 0, -1])
        v = forearm.apply([0, 0, -1])
        # Project elbow and hand away from the opposing torso. Preserve
        # both link lengths, then reconstruct segment orientations.
        for _ in range(5):
            elbow = shoulder + 0.294 * u
            fore = elbow + 0.20 * v
            hand = elbow + 0.385 * v
            impulse = (
                avoid(elbow, 0.246)
                + 0.4 * avoid(fore, 0.238)
                + 0.2 * avoid(hand, 0.234)
            )
            u = unit(0.294 * u + smooth(impulse, 7))
            v = unit(0.385 * v + smooth(avoid(hand, 0.234) + avoid(fore, 0.238), 7))
        u = unit(smooth(u, 6))
        v = unit(smooth(v, 7))
        put(seg, j, shoulder, align(arm, u))
        put(seg, j + 1, shoulder + 0.294 * u, align(forearm, v))


def apply(raw, frames, retarget=None, clearance=0.129, damp_knees=False):
    bodies = [frames[:, j : j + 91].reshape(-1, 13, 7) for j in [8, 99]]
    for b in bodies:
        absorb(b, damp_knees)
    parts = [upper(raw, i, b) for i, b in enumerate(bodies)]
    if retarget is not None:
        for i, b in enumerate(bodies):
            parts[i] = retarget(raw, i, b, parts[i])
    for i, b in enumerate(bodies):
        arms_clear(b, bodies[1 - i], parts[i][1])
    separate(bodies, clearance)
    result = np.column_stack([frames, parts[0][0], parts[1][0]])
    for k in [*range(11, 190, 7), frames.shape[1] + 3, frames.shape[1] + 10]:
        q = result[:, k : k + 4]
        q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]
    return result


def absorb(seg, damp_knees=False):
    """Fit pelvis height to both knees without altering either boot."""
    from scipy.sparse import eye, diags
    from scipy.sparse.linalg import spsolve

    n = len(seg)
    d = eye(n, format="csr")[1:] - eye(n, format="csr")[:-1]
    d2 = d[1:] - d[:-1]
    legs = seg[:, [1, 4], :3] - seg[:, [3, 6], :3]
    z0 = legs[:, :, 2]
    xy2 = (legs[:, :, :2] ** 2).sum(2)
    ceiling = np.minimum(0.028, (np.sqrt(0.856**2 - xy2) - z0).min(1))
    h = np.zeros(n)
    for _ in range(5):
        z = z0 + h[:, None]
        length = np.sqrt(xy2 + z * z)
        knee = 2 * np.arccos(length / 0.87)
        J = -2 * z / (length * np.sqrt(0.87**2 - length**2))
        # Gauss-Newton step with a penalty for sharp flexion reversals.
        loss = eye(n) + 45 * d.T @ d + 500 * d2.T @ d2
        rhs = -loss @ h
        for i in range(2):
            speed = d @ knee[:, i]
            weight = diags(0.02 + 2 * np.clip((abs(speed) - 0.058) / 0.035, 0, 1))
            if damp_knees:
                # Additional cost above 630 degrees per second at 200 Hz.
                weight = diags(0.15 + 24 * np.clip((abs(speed) - 0.055) / 0.032, 0, 1))
            jac = diags(J[:, i])
            m = d.T @ weight @ d + 5 * d2.T @ d2
            loss = loss + jac @ m @ jac
            rhs -= jac @ (m @ knee[:, i] - d.T @ (weight @ np.clip(speed, -0.05, 0.05)))
        h = np.clip(h + 0.58 * spsolve(loss.tocsc(), rhs), -0.032, ceiling)
    seg[:, [0, 1, 4], 2] += h[:, None]
    for j in (1, 4):
        start = seg[:, j, :3]
        end = seg[:, j + 2, :3]
        axis = unit(end - start)
        mid = (start + end) * 0.5
        old = seg[:, j + 1, :3] - mid
        bend = unit(old - dot(old, axis)[:, None] * axis)
        joint = (
            mid + bend * np.sqrt(0.435**2 - ((end - start) ** 2).sum(1) / 4)[:, None]
        )
        put(seg, j, start, align(quat(seg[:, j, 3:]), unit(joint - start)))
        put(seg, j + 1, joint, align(quat(seg[:, j + 1, 3:]), unit(end - joint)))


def separate(bodies, clearance=0.129):
    # Simultaneous projection on the two arms. Only nearby frames participate.
    close = np.linalg.norm(bodies[0][:, 0, :3] - bodies[1][:, 0, :3], axis=1) < 1.48
    if not close.any():
        return
    spans = []
    for i, b in enumerate(bodies):
        for j in [9, 11]:
            arm = quat(b[:, j, 3:])
            fore = quat(b[:, j + 1, 3:])
            spans.append(
                [b[:, j, :3], arm.apply([0, 0, -1]), fore.apply([0, 0, -1]), arm, fore]
            )
    reach = np.array([0.10, 0.18, 0.25, 0.294, 0.294, 0.294, 0.294, 0.294])
    wrist = np.array([0, 0, 0, 0, 0.095, 0.19, 0.29, 0.395])
    k = np.flatnonzero(close)
    axis = [quat(b[:, 7, 3:]).apply([0, 0, 1])[k] for b in bodies]
    for step in range(14):
        pts = np.stack(
            [
                s[k, None]
                + reach[None, :, None] * u[k, None]
                + wrist[None, :, None] * v[k, None]
                for s, u, v, _, _ in spans
            ]
        )
        correction = np.zeros_like(pts)
        for index in range(4):
            other = 1 - index // 2
            d = pts[index] - bodies[other][k, 7, None, :3]
            ax = axis[other][:, None]
            d -= ax * np.clip(np.sum(d * ax, axis=2, keepdims=True), 0, 0.38)
            norm = np.linalg.norm(d, axis=2, keepdims=True)
            correction[index] += d * np.maximum(0, 0.242 / np.maximum(norm, 1e-6) - 1)
        for x in [0, 1]:
            for y in [2, 3]:
                d = pts[x, :, :, None] - pts[y, :, None, :]
                norm = np.linalg.norm(d, axis=-1, keepdims=True)
                push = 0.46 * d * np.maximum(0, clearance / np.maximum(norm, 1e-6) - 1)
                correction[x] += push.sum(2)
                correction[y] -= push.sum(1)
        for (s, u, v, _, _), c in zip(spans, correction):
            shift = np.zeros_like(s)
            shift[k] = np.sum(c * reach[None, :, None], axis=1)
            u[:] = unit(u + smooth(shift, 8) * 1.9)
            shift[k] = np.sum(c * wrist[None, :, None], axis=1)
            v[:] = unit(v + smooth(shift, 8) * 2.4)
    for index, (s, u, v, arm, fore) in enumerate(spans):
        b = bodies[index // 2]
        j = 9 + 2 * (index % 2)
        put(b, j, s, align(arm, u))
        put(b, j + 1, s + 0.294 * u, align(fore, v))
