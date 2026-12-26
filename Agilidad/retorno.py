"""Assisted get-up. Distances in metres, angles in radians."""

import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.interpolate import PchipInterpolator
from caida import parent

offsets = np.array(
    [
        [0, 0, 0],
        [0, 0.095, 0],
        [0, 0, -0.435],
        [0, 0, -0.435],
        [0, -0.095, 0],
        [0, 0, -0.435],
        [0, 0, -0.435],
        [0, 0, 0.092],
        [0, 0, 0.45],
        [0, 0.203, 0.36],
        [0, 0, -0.294],
        [0, -0.203, 0.36],
        [0, 0, -0.294],
    ]
)


def rotations(frame):
    return R.from_quat(np.roll(frame[:, 3:], -1, axis=1))


def direction(v):
    return np.arctan2(v[1], v[0])


def plan(raw, frames, i, start):
    # Wait for the pelvis to settle after the first ground contact.
    poses = frames.reshape(-1, 13, 7)
    for k in range(start + 184, min(start + 300, len(raw) - 320)):
        if (
            poses[k, 0, 2] < 0.28
            or (
                poses[k, 0, 2] < 0.38
                and np.linalg.norm(poses[k, 0, :3] - poses[k - 20, 0, :3]) < 0.01
            )
        ) and np.linalg.norm(poses[k, 0, :3] - poses[k - 20, 0, :3]) < 0.046:
            break
    else:
        return None
    landing = poses[k]
    up = rotations(landing)[7].apply([1, 0, 0])[2] > 0
    ahead = (landing[0, :2] - landing[8, :2]) * (1 if up else -1)
    yaw = direction(ahead)
    facing = direction(raw[k, 1:3] - landing[0, :2])
    delta = np.arctan2(np.sin(facing - yaw), np.cos(facing - yaw))
    heading = yaw + np.clip(delta, -1.08, 1.08)
    pos = landing[0, :2] + (0.53 if up else 0.27) * np.array(
        [np.cos(heading), np.sin(heading)]
    )
    return [k + 265 if up else k + 302, i, *pos, heading, k, int(up), yaw]


def rise(frames, record):
    end, i, x, y, heading, k, supine, yaw = record
    body = frames.reshape(-1, 13, 7)
    first = body[k].copy()
    last = body[end].copy()
    u = np.linspace(0, 1, end - k + 1)
    keys = [0, 0.22, 0.42, 0.61, 0.79, 1]

    def curve(values):
        return PchipInterpolator(keys, values)(u)

    t = curve([0, 0.08, 0.31, 0.71, 0.94, 1])
    roots = first[0, :3] + (last[0, :3] - first[0, :3]) * t[:, None]
    roots[:, 2] = curve(
        [
            first[0, 2],
            0.155 if supine else 0.235,
            0.245 if supine else 0.46,
            0.46,
            0.735,
            last[0, 2],
        ]
    )
    az = yaw + (heading - yaw) * curve([0, 0.2, 0.65, 0.94, 1, 1])

    def orient(pitch, roll=0):
        return (
            R.from_euler("z", az[:, None])
            * R.from_euler("y", pitch[:, None])
            * R.from_euler("x", np.broadcast_to(roll, az.shape)[:, None])
        )

    rots = [None] * 13
    rots[0] = orient(
        curve(
            [-1.5, -1, -0.19, 0.2, 0.15, 0]
            if supine
            else [1.5, 1.25, 0.82, 0.48, 0.17, 0]
        )
    )
    rots[7] = orient(
        curve(
            [-1.5, -0.67, 0.12, 0.85, 0.58, 0.22]
            if supine
            else [1.54, 1.19, 0.96, 0.91, 0.56, 0.22]
        )
    )
    rots[8] = orient(
        curve(
            [-1.2, -0.25, 0.35, 0.43, 0.26, 0.23]
            if supine
            else [1.54, 0.9, 0.7, 0.46, 0.3, 0.23]
        )
    )
    for j, sign in enumerate([1, -1]):
        # Flex the knee and move the ankles under the trunk, with staggered stance.
        leg = 1 + 3 * j
        reach = curve(
            [
                0.56,
                0.49,
                0.38 + sign * 0.09,
                0.19 + sign * 0.105,
                0.042 + sign * 0.042,
                0,
            ]
            if supine
            else [
                -0.74,
                -0.65,
                -0.37 + sign * 0.27,
                0.04 + sign * 0.21,
                0.025 + sign * 0.065,
                0,
            ]
        )
        sole = curve(
            [0.1, 0.09, 0.083, 0.083, 0.083, 0.083]
            if supine
            else [0.13, 0.17, 0.18, 0.112 if j else 0.083, 0.083, 0.083]
        )
        dz = roots[:, 2] - sole
        mid = -np.arctan2(reach, dz)
        bend = np.arccos(np.clip(np.hypot(dz, reach) / 0.87, 0.13, 1))
        if not supine:
            mid = np.minimum(mid, 1.16)
            bend = np.minimum(bend, 1.27)
        rots[leg] = orient(mid - bend, sign * 0.054)
        rots[leg + 1] = orient(mid + bend, sign * 0.047)
        rots[leg + 2] = orient(
            curve(
                [-0.9, -0.35, 0, 0, 0, 0] if supine else [1.6, 1.42, 0.93, 0.25, 0, 0]
            )
        )
        arm = 9 + 2 * j
        rots[arm] = orient(
            curve(
                [0.2, 0.77, 0.84, 0.12, -0.44 + sign * 0.3, -0.14]
                if supine
                else [1.0, 0.65, 0.26, -0.21, -0.34 + sign * 0.23, -0.14]
            ),
            sign * curve([0.6, 0.46, 0.46, 0.58, 0.35, 0.25]),
        )
        rots[arm + 1] = orient(
            curve(
                [-0.2, -0.53, -0.16, -0.89, -1.12 + sign * 0.23, -0.86]
                if supine
                else [-0.24, -0.45, -0.23, -0.53, -1.12 + sign * 0.24, -0.86]
            ),
            sign * 0.24,
        )
    # Blend rotations rather than joint positions so bone lengths stay constant.
    result = np.zeros((len(u), 13, 7))
    result[:, 0, :3] = roots
    for j in range(13):
        r = rots[j]
        for target, weight in [
            (first, 1 - np.clip(u / 0.32, 0, 1)),
            (last, np.clip((u - 0.78) / 0.22, 0, 1)),
        ]:
            w = weight * weight * (3 - 2 * weight)
            r = r * R.from_rotvec(
                (r.inv() * rotations(target)[j]).as_rotvec() * w[:, None]
            )
        rots[j] = r
        result[:, j, 3:] = np.roll(r.as_quat(), 1, axis=1)
        if j:
            p = parent[j]
            result[:, j, :3] = result[:, p, :3] + rots[p].apply(offsets[j])
    # Flex the legs about the hip instead of lifting the pelvis to clear the floor.
    for j in (1, 4):

        def lift_link(start, stop, target):
            origin = result[:, start, :3]
            delta = result[:, stop, :3] - origin
            length = np.linalg.norm(delta, axis=1)
            axis = np.column_stack([delta[:, 1], -delta[:, 0], np.zeros(len(u))])
            axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-6)
            pitch = np.arcsin(
                np.clip(
                    (target - origin[:, 2]) / np.maximum(length, 0.01), -0.998, 0.998
                )
            )
            angle = np.maximum(
                0.0,
                pitch
                - np.arcsin(np.clip(delta[:, 2] / np.maximum(length, 0.01), -1, 1)),
            )
            rot = R.from_rotvec(
                axis
                * angle[:, None]
                * np.clip(u[:, None] * 26, 0, 1)
                * np.clip((1 - u[:, None]) * 18, 0, 1)
            )
            for n in range(start, stop):
                rots[n] = rot * rots[n]
                result[:, n, 3:] = np.roll(rots[n].as_quat(), 1, axis=1)
                result[:, n + 1, :3] = result[:, n, :3] + rots[n].apply(offsets[n + 1])

        if supine:
            need = np.maximum.reduce(
                [
                    0.057 - rots[j + 2].apply([x, 0, -0.026])[:, 2]
                    for x in (-0.034, 0.134)
                ]
            )
            lift_link(j, j + 2, need)
    # Close the arm chain to the ground during the push, elbow pointing out.
    for j, sign in ((9, 1), (11, -1)):
        shoulder = result[:, j, :3]
        elbow = result[:, j + 1, :3]
        hand = elbow + rots[j + 1].apply([0, 0, -0.39])
        w = np.clip(u * 12, 0, 1) * np.clip((0.64 - u) * 6, 0, 1)
        hand[:, 2] += np.maximum(0, 0.043 - hand[:, 2])
        hand[:, 2] += w * np.minimum(0, 0.044 - hand[:, 2])
        vec = hand - shoulder
        dist = np.linalg.norm(vec, axis=1)
        axis = vec / np.maximum(0.001, dist[:, None])
        length = np.clip(dist, 0.102, 0.683)
        along = (length**2 + 0.294**2 - 0.39**2) / (2 * length)
        hint = (elbow - shoulder) + orient(0 * u).apply([-0.08, 0.12 * sign, 0]) * w[
            :, None
        ]
        hint -= axis * (hint * axis).sum(1)[:, None]
        hint /= np.maximum(0.001, np.linalg.norm(hint, axis=1)[:, None])
        bend = (
            shoulder
            + axis * along[:, None]
            + hint * np.sqrt(np.maximum(0, 0.294**2 - along**2))[:, None]
        )
        blend = np.clip(u * 17, 0, 1) * np.clip((0.76 - u) * 10, 0, 1)
        for m, direction in [
            (j, bend - shoulder),
            (j + 1, shoulder + axis * length[:, None] - bend),
        ]:
            old = rots[m].apply([0, 0, -1])
            direction /= np.linalg.norm(direction, axis=1, keepdims=True)
            cross = np.cross(old, direction)
            a = np.linalg.norm(cross, axis=1)
            change = np.arctan2(a, (old * direction).sum(1)) * blend
            rots[m] = (
                R.from_rotvec(cross * (change / np.maximum(a, 0.0001))[:, None])
                * rots[m]
            )
            result[:, m, 3:] = np.roll(rots[m].as_quat(), 1, axis=1)
        result[:, j + 1, :3] = shoulder + rots[j].apply([0, 0, -0.294])
    # Ground clearance for feet, knees, hands and elbows.
    correction = np.zeros(len(u))
    for j in (3, 6, 2, 5, 10, 12):
        for point, radius in (
            [((-0.034, 0, -0.026), 0.057), ((0.134, 0, -0.026), 0.057)]
            if j in (3, 6)
            else (
                [((0, 0, -0.39), 0.036), ((0, 0, 0), 0.045)]
                if j >= 10
                else [((0, 0, 0), 0.064)]
            )
        ):
            z = result[:, j, 2] + rots[j].apply(point)[:, 2]
            correction = np.maximum(correction, radius - z)
    result[:, :, 2] += (
        correction[:, None]
        * np.clip(u[:, None] * 16, 0, 1)
        * np.clip((1 - u[:, None]) * 16, 0, 1)
    )
    body[k:end] = result[:-1]
