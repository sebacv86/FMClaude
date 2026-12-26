from model import mj, np, header, player, sys, ball, Path, solve_banded

speed = float(sys.argv[1]) if len(sys.argv) > 1 else 1.52
# Predict the ball's position from the rolling initial condition.
ball = ball.replace("-1.57 0", "4.09 -4.50")
bm = mj.MjModel.from_xml_string(header + ball + "</worldbody></mujoco>")
bd = mj.MjData(bm)
bd.qvel[1] = speed
bd.qvel[3] = -speed / 0.11
mj.mj_step(bm, bd, nstep=8900)
target = bd.qpos[:2].copy()
variant = int(sys.argv[2]) if len(sys.argv) > 2 else 0
target += (
    np.array([-0.30 * (variant % 2), -0.225 * (variant // 2)])
    if variant < 4
    else np.array([0.155, -0.225 * (variant - 4)])
)
print("target", target)
Path("speed.txt").write_text(str(speed))
Path("pitch.xml").write_text(header + ball + player(0) + "</worldbody></mujoco>")
Path("rebound.xml").write_text(
    header
    + '<geom name="post" type="cylinder" pos="4.249 -1.73 .20" size=".05 .20"/>'
    + ball
    + player(0)
    + "</worldbody></mujoco>"
)
m = mj.MjModel.from_xml_string(header + player(0) + "</worldbody></mujoco>")
d = mj.MjData(m)
dt = 0.005
t = np.arange(0, 6, dt)


def ease(a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u**3 * (10 + u * (-15 + 6 * u))


def vec(a):
    return np.stack([np.cos(a), np.sin(a)], -1)


def side(a):
    return vec(a + np.pi / 2)


def grad(y):
    return np.gradient(y, dt, axis=0)


ang = 0.55 * (1 - ease(1.2, 3.1))
steps = [
    (0.55, 0.93, 0.24),
    (1.03, 1.39, 0.66),
    (1.33, 1.73, 1.20),
    (1.67, 2.07, 1.79),
    (2.01, 2.41, 2.38),
    (2.35, 2.75, 2.93),
    (2.83, 3.19, 3.33),
    (3.3, 3.64, 3.61),
    (3.76, 4.1, 3.9),
    (4.19, 4.87, 4.04),
]
p = np.zeros((2, len(t), 2))
z = np.zeros((2, len(t)))
tilt = z.copy()
heading = np.full_like(z, 0.55)
left = np.full(len(t), 0.5)
for i, s in enumerate([1, -1]):
    p[i] = s * 0.095 * side(0.55)
walk = np.zeros(2)
prev = 0
for j, (a, b, L) in enumerate(steps):
    yaw = np.interp(b + 0.12, t, ang)
    walk += (L - prev) * vec(yaw)
    prev = L
    i = j % 2
    s = 1 - 2 * i
    aim = walk + s * 0.095 * side(yaw)
    if j == 6:
        print("walk", walk)
        offset = target + np.array([-0.35, 0.095]) - np.array([0.57, 0]) - walk
    if j >= 6:
        aim += offset * min(1, (j - 5) / 3)
    u = np.clip((t - a) / (b - a), 0, 1)
    w = ease(a + 0.029, b - 0.029)
    if j < 9:
        p[i] += (aim - p[i, -1]) * w[:, None]
        heading[i] += (yaw - heading[i, -1]) * w
        hump = np.sin(np.pi * u) ** 2
        z[i] += (0.145 if 1 <= j <= 5 else 0.095) * hump * (1.4 - 0.8 * u)
        tilt[i] += (0.49 if 1 <= j <= 5 else 0.28) * hump * (1.6 - 1.6 * u)
    else:
        p[i] += (aim - p[i, -1]) * (ease(4.31, 4.59)[:, None]) + (
            -0.08 * ease(4.19, 4.31) + 0.22 * ease(4.31, 4.59) - 0.14 * ease(4.59, 4.87)
        )[:, None] * vec(0.0)
        z[i] += (
            0.15 * ease(4.19, 4.31)
            - 0.122 * ease(4.31, 4.45)
            + 0.12 * ease(4.45, 4.60)
            - 0.148 * ease(4.6, 4.87)
        )
        tilt[i] += 0.42 * (ease(4.19, 4.31) - ease(4.31, 4.45))
    if j == 0:
        left -= 0.5 * ease(0.19, a)
    else:
        prevb = steps[j - 1][1]
        left += (-1) ** (j + 1) * ease(min(a, prevb), max(a, prevb))
left -= 0.5 * ease(4.87, 5.25)
feet = p + 0.042 * vec(heading)
cop = feet[0] * left[:, None] + feet[1] * (1 - left[:, None])
q = np.zeros((len(t), m.nq))
q[:, 3] = np.cos(ang / 2)
q[:, 6] = np.sin(ang / 2)
run = ease(0.36, 1.18) - ease(2.67, 3.45)
q[:, 2] = 0.907 - 0.028 * run
stride = ((p[0] - p[1]) * vec(ang)).sum(1)
q[:, 19] = (
    0.105
    + 0.16 * run
    + 0.12 * ease(3.96, 4.24)
    - 0.16 * ease(4.34, 4.65)
    + 0.04 * ease(4.7, 5.1)
)
q[:, 20] = 0.31 * stride
q[:, 21] = 0.21 - 0.21 * run
for i, s in enumerate([1, -1]):
    q[:, 22 + 3 * i] = s * (0.22 + 0.32 * (ease(3.93, 4.34) - ease(4.6, 5.06)))
    q[:, 23 + 3 * i] = 0.27 + 0.09 * run + s * 0.99 * stride
    q[:, 24 + 3 * i] = -0.63 - 0.65 * run


def solve(err, k):
    k /= dt**2
    A = np.full((3, len(t)), -k)
    A[1] = 1 + 2 * k
    A[1, [0, -1]] = 1 + k
    return solve_banded((1, 1), A, err)


q[:, :2] = solve(cop, 0.101)
# COM vertical excursion around each flight, with a near-ballistic apex
bump = np.zeros(len(t))
for mid in [1.36, 1.70, 2.04, 2.38]:
    bump += 0.037 * np.exp(-0.5 * ((t - mid) / 0.061) ** 2)
for it in range(11):
    for i, s in enumerate([1, -1]):
        h = q[:, 2] - 0.083 - z[i]
        diff = p[i] - q[:, :2] - s * 0.095 * side(ang)
        dx = (diff * vec(heading[i])).sum(1)
        dy = (diff * side(heading[i])).sum(1)
        r = np.arctan2(dy, h)
        length = np.sqrt(dx**2 + h**2 + dy**2)
        knee = 2 * np.arccos(np.clip(length / 0.87, 0, 0.99995))
        hip = -np.arcsin(dx / length) - knee / 2
        q[:, 7 + 6 * i : 13 + 6 * i] = np.stack(
            [heading[i] - ang, r, hip, knee, tilt[i] - hip - knee, -r], 1
        )
    v = np.delete(grad(q), 3, 1)
    v[:, 5] = grad(ang)
    acc = grad(v)
    forces = np.zeros_like(v)
    com = np.zeros(len(t))
    for j in range(len(t)):
        d.qpos[:] = q[j]
        d.qvel[:] = v[j]
        mj.mj_forward(m, d)
        com[j] = d.subtree_com[1, 2]
        d.qacc[:] = acc[j]
        mj.mj_rne(m, d, 1, forces[j])
        if it == 10:
            F = forces[j, :3].copy()
            yaw = forces[j, 5] - np.cross(np.r_[cop[j] - q[j, :2], -q[j, 2]], F)[2]
            for i, s in enumerate([1, -1]):
                w = left[j] if not i else 1 - left[j]
                mj.mj_applyFT(
                    m,
                    d,
                    -F * w,
                    np.array([0, 0, -yaw * w]),
                    np.r_[feet[i, j], 0],
                    m.body(f"foot0{s}").id,
                    forces[j],
                )
    if it == 10:
        break
    moment = forces[:, 3, None] * side(ang) - forces[:, 4, None] * vec(ang)
    err = (
        (q[:, :2] - cop) * forces[:, 2, None] + moment - q[:, 2:3] * forces[:, :2]
    ) / 730
    print(
        it,
        t[length.argmax()],
        length.max(),
        abs(err).max(),
        forces[:, 2].min(),
        forces[:, 2].max(),
    )
    q[:, :2] -= 0.78 * solve(err, 0.101)
    if not it:
        height = com[0] - 0.086 * run + bump
    q[:, 2] += 0.92 * (height - com)
print("torques", np.max(abs(forces[:, 6:]), axis=0))
np.savetxt(
    f"plan{variant}.txt",
    np.column_stack([q, v, forces[:, 6:] + v[:, 6:], left]),
    fmt="%.10g",
)
