import sys
from dynamics import dyn, c, h, m, np

# Time indexes of contacts, duration, foot side.
centers = [4, 11, 18, 25, 32, 39, 46, 54, 63, 73, 84, 96, 109, 123, 138]
dur = [4, 4, 4, 4, 4, 4, 5, 6, 7, 8, 10, 12, 14, 17, 26]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 149
inds = np.arange(N)
speed = np.interp(inds, [0, 42, 61, 87, 114, 137], [6.94, 6.94, 5.65, 2.95, 1.0, 0])
yaw = 0.57 * np.clip((inds - 31) / 61, 0, 1)
path = np.cumsum(np.array([np.cos(yaw), np.sin(yaw)]) * speed * h, 1)
path -= path[:, 0:1]
opt = c.Opti()
z = opt.variable(39, N)
Q = z[:27, :]
W = z[27:, :]
init = np.zeros((39, N))
init[:2] = path
init[2] = 0.92
init[3] = yaw
phase = np.interp(inds, centers, np.arange(len(centers))) * np.pi
phase[:4] = (inds[:4] - 4) * np.pi / 7
run = np.minimum(1, speed / 4)
init[18] = 0.12 + 0.19 * run
init[19] = -0.13 * np.sin(phase) * run
init[20] = 0.1 - 0.16 * run
for i, s in enumerate([1, -1]):
    a = phase + np.pi * i
    init[6 + i * 6 + 2] = -0.32 + run * (0.06 + 0.85 * np.sin(a))
    init[6 + i * 6 + 3] = 0.58 + run * (0.6 - 0.61 * np.cos(a) + 0.4 * np.sin(a))
    init[6 + i * 6 + 4] = -0.24 - 0.13 * run
    init[21 + i * 3] = s * (0.18 + 0.05 * run)
    init[22 + i * 3] = 0.25 + 0.17 * run - 0.72 * np.sin(a) * run
    init[23 + i * 3] = -0.62 - 0.91 * run
contact = np.zeros((2, N), bool)
for j, (a, l) in enumerate(zip(centers, dur)):
    contact[j % 2, max(0, a - l // 2) : a + (l + 1) // 2] = True
contact[1, 134:] = True
cost = 0
limits = np.array(
    [170, 230, 365, 285, 225, 95] * 2 + [220, 145, 48] + [70, 110, 85] * 2
)


def bound(low, x, high):
    opt.subject_to(opt.bounded(low, x, high))


def sq(y):
    return c.sumsqr(y)


last = [None, None]
for k in range(N):
    x = Q[:, k]
    y = W[:, k]
    opt.subject_to(x[2] >= 0.71)
    bound(-0.5, x[4:6], 0.5)
    bound(m.jnt_range[1:, 0], x[6:], m.jnt_range[1:, 1])
    e = x - init[:27, k]
    cost += (
        130 * sq(e[:2])
        + 70 * sq(e[2])
        + 6 * sq(e[3])
        + 5 * sq(e[4:6])
        + 4 * sq(e[18:21])
        + 2 * sq(e[21:])
        + 0.3 * sq(e[6:18])
    )
    cost += 5 * sq(e[6:8]) + 5 * sq(e[12:14])
    prev = Q[:, max(0, k - 1)]
    nxt = Q[:, min(N - 1, k + 1)]
    T, P = dyn(prev, x, nxt, y)
    if k > 0 and k < N - 1:
        opt.subject_to(T[:6] / 300 == 0)
        bound(-1, T[6:] / limits, 1)
        cost += (
            0.58 * sq(T[6:] / limits)
            + 3 * sq(nxt + prev - 2 * x)
            + 8 * sq((nxt + prev - 2 * x)[3:6])
        )
    if k > 0:
        cost += 0.7 * sq(x - prev) + 0.055 * sq(y - W[:, k - 1])
    for i in range(2):
        a = P[11 * i : 11 * i + 11]
        w = y[6 * i : 6 * i + 6]
        toe = a[:3]
        heel = a[3:6]
        opt.subject_to(heel[2] >= 0.055 * c.sqrt(a[6] ** 2 + 1e-8))
        if contact[i, k]:
            init[27 + i * 6 + 2, k] = 1.4
            opt.subject_to(toe[2] == 0)
            opt.subject_to(a[6] == 0)
            if last[i] is not None:
                opt.subject_to(toe[:2] == last[i][:2])
                opt.subject_to(a[7] == last[i][7])
            last[i] = a
            bound(0, w[2], 3.8)
            bound(-w[2] * 0.85, w[:2], w[2] * 0.85)
            bound(-w[2] * 0.34, w[3], w[2] * 0.34)
            bound(0, w[4], w[2] * 1.95)
            bound(-w[2] * 0.36, w[5], w[2] * 0.36)
            cost += 0.18 * sq(w) + 60 * w[4] * heel[2] + 1.5 * sq(a[7] - np.sin(yaw[k]))
        else:
            opt.subject_to(w == 0)
            last[i] = None
            away = np.where(contact[i])[0]
            u = min(abs(away - k), default=0)
            opt.subject_to(
                toe[2] >= 0.055 * c.sqrt(a[6] ** 2 + 1e-8) + min(0.045, 0.013 * u)
            )
            cost += 3 * sq(heel[2] - (0.1 + 0.3 * run[k]))
        # Separate knees and shins laterally
        s = 1 - 2 * i
        opt.subject_to(
            s * ((a[9] - x[1]) * np.cos(yaw[k]) - (a[8] - x[0]) * np.sin(yaw[k]))
            >= 0.072
        )
        opt.subject_to(
            s * ((toe[1] - x[1]) * np.cos(yaw[k]) - (toe[0] - x[0]) * np.sin(yaw[k]))
            >= 0.032
        )
opt.minimize(cost)
opt.set_initial(z, init)
opt.solver(
    "ipopt",
    {"expand": False, "print_time": True},
    {
        "max_iter": 75,
        "tol": 1e-3,
        "acceptable_tol": 0.002,
        "print_level": 5,
        "linear_solver": "mumps",
    },
)
try:
    sol = opt.solve()
except RuntimeError:
    # Preserve a feasible but nonoptimal iterate only at the iteration limit.
    if opt.stats()["return_status"] != "Maximum_Iterations_Exceeded":
        raise
    residual = opt.stats()["iterations"]["inf_pr"][-1]
    if residual > 0.001:
        raise
    print("Iteration limit. Feasibility residual", residual, file=sys.stderr)
    sol = opt.debug
np.save("move.npy", sol.value(z))
