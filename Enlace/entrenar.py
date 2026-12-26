"""Build training replays. All coordinates in metres, z up. Jolt runs at 2 kHz."""

import sys, tempfile, subprocess
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from generar import body, step, root
from cadena import put, unit, euler, smooth, quat


def vec(x, y, z):
    return np.column_stack(np.broadcast_arrays(x, y, z))


def down(v):
    z = -unit(v)
    x = unit(np.cross([0, 1, 0], z))
    return R.from_matrix(np.stack([x, np.cross(z, x), z], axis=2))


def rotate(b, yaw, origin, center):
    r = R.from_euler("Z", yaw[:, None])
    for j in range(14):
        put(b, j, center + r.apply(b[:, j, :3] - origin), r * quat(b[:, j, 3:]))


def legs(b, yaw):
    lateral = quat(b[:, 0, 3:]).apply([0, 0.095, 0])
    r = R.from_euler("Z", yaw[:, None])
    for j, s in [(1, 1), (4, -1)]:
        hip = b[:, 0, :3] + s * lateral
        end = b[:, j + 2, :3]
        d = r.inv().apply(end - hip)
        bend = unit(np.cross(d, [-s * 0.055, 1, 0]))
        mid = (
            d * 0.5
            + bend * np.sqrt(np.maximum(0, 0.435**2 - (d * d).sum(1) / 4))[:, None]
        )
        put(b, j, hip, r * down(mid))
        put(b, j + 1, hip + r.apply(mid), r * down(d - mid))
        assert np.linalg.norm(d, axis=1).max() < 0.87001, np.linalg.norm(
            d, axis=1
        ).max()


def route(a, turn):
    b = body(a).reshape(-1, 14, 7)
    t = a[:, 0]
    s = a[:, 8] - a[0, 8]
    w = np.pi / 5.4
    # Map the integrated travel to a lane of equal arc length.
    yaw = (
        np.pi * step((t - 3.57) / 1.15) if turn else np.arcsin(0.94 * w * np.cos(w * s))
    )
    bearing = (yaw[1:] + yaw[:-1]) * 0.5
    center = np.cumsum(
        vec(np.diff(s) * np.cos(bearing), np.diff(s) * np.sin(bearing), 0), 0
    )
    center = np.vstack(([0, 0, 0], center))
    origin = vec(a[:, 8], a[:, 9], 0)
    rotate(b, yaw, origin, center)
    # Pivot the boot about its loaded toe. Spread the correction over swing.
    for side, j in enumerate((3, 6)):
        foot = b[:, j]
        q = quat(foot[:, 3:])
        tip = foot[:, :3] + q.apply([0.136, 0, -0.029])
        mask = a[:, 76 + side] > 0.01
        dates = np.arange(len(t), dtype=float)
        anchors = dates.copy()
        for l, h in np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2):
            anchors[l:h] = (l + h - 1) * 0.5
        offsets = np.zeros((len(t), 3))
        for k in np.where(mask)[0]:
            anchor = int(anchors[k])
            offsets[k, :2] = tip[anchor, :2] - tip[k, :2]
            offsets[k, 2] = yaw[anchor] - yaw[k]
        ix = np.flatnonzero(mask)
        for i, h in zip(ix[:-1], ix[1:]):
            if h > i + 1:
                offsets[i:h] = (
                    offsets[i]
                    + (offsets[h] - offsets[i])
                    * step((dates[i:h] - i) / (h - i))[:, None]
                )
        corrected = R.from_euler("Z", offsets[:, 2:3]) * q
        tip[:, :2] += offsets[:, :2]
        put(b, j, tip - corrected.apply([0.136, 0, -0.029]), corrected)
        assert (
            np.max(
                np.linalg.norm(
                    np.diff(tip[:, :2], axis=0)[mask[1:] & mask[:-1]], axis=1
                )
            )
            < 1e-6
        )
    # Bank into the changing direction and look ahead. Keep the stance fixed.
    curve = smooth(np.gradient(yaw, 0.005), 10)
    roll = -np.arctan2(curve * a[:, 13], 9.81) * 0.74
    lean = (
        R.from_euler("Z", yaw[:, None])
        * R.from_euler("X", roll[:, None])
        * R.from_euler("Z", -yaw[:, None])
    )
    hip = b[:, 0, :3].copy()
    for j in range(7, 14):
        put(b, j, hip + lean.apply(b[:, j, :3] - hip), lean * quat(b[:, j, 3:]))
    b[:, 8, 3:] = np.roll(
        (R.from_euler("Z", curve[:, None] * 0.09) * quat(b[:, 8, 3:])).as_quat(),
        1,
        axis=1,
    )
    legs(b, yaw)
    if turn:
        assert (
            a[350:500, 13].mean() > 6
            and a[760:910, 13].min() < 0.2
            and a[1200:1500, 13].mean() > 6
        )
        assert center[-1, 0] < 1
    else:
        for n in range(6):
            x = 2.7 + n * 5.4
            px = np.interp(x, s, center[:, 0])
            print("poste", px)
            assert (-1) ** n * np.interp(px, center[:, 0], center[:, 1]) > 0.8
            assert np.linalg.norm(b[:, [3, 6], :2] - [px, 0], axis=2).min() > 0.32
    return b


def stationary(a, heading=False, side=0):
    t = a[:, 0]
    z = t * 0
    b = np.zeros((len(t), 14, 7))
    if heading:
        air = np.maximum(0, (t - 0.68) * (3.10 - 4.905 * (t - 0.68)))
        nod = step((t - 0.79) / 0.23) - step((t - 1.02) / 0.34)
        crouch = step((t - 0.30) / 0.18) - step((t - 0.48) / 0.20)
        land = step((t - 1.312) / 0.14) - step((t - 1.452) / 0.32)
        lean = -0.12 + 0.42 * nod + 0.23 * (land + crouch)
        hip = vec(
            0.04 * nod - 0.095 * (land + crouch),
            z,
            0.89 + air - 0.18 * crouch - 0.12 * land,
        )
        for j, s in ((3, 1), (6, -1)):
            tuck = (air / 0.49) ** 2
            foot = vec(
                0.085 * s - (0.13 - 0.06 * s) * tuck,
                0.16 * s,
                0.083 + air + (0.12 - 0.04 * s) * tuck,
            )
            put(b, j, foot, euler(z, 0.45 * tuck, z))
        chest = euler(z, lean, z)
        head = vec(a[:, 13], z, a[:, 14])
        neck = euler(z, 0.2 * nod, z)
        base = hip + chest.apply([0, 0, 0.105])
        center = base + chest.apply([0, 0, 0.455]) + neck.apply([0.01, 0, 0.124])
        assert np.max(np.linalg.norm(center - head, axis=1)) < 0.002
        arm = (
            -0.68 * (crouch + land)
            + 1.12 * step((t - 0.48) / 0.29)
            - 1.45 * step((t - 0.80) / 0.33)
            + 0.33 * step((t - 1.20) / 0.5)
        )
        width = 0.18 + 0.57 * step((t - 0.5) / 0.33) * (1 - step((t - 1.10) / 0.53))
    else:
        x = a[:, 11 + side]
        v = smooth(np.gradient(x, 0.005), 9)
        drive = smooth(x, 11)
        twist = -0.6 * drive
        lean = 0.13 - 0.32 * drive
        hip = vec(
            0.22 * drive,
            0.146 + 0.024 * np.sin(4 * t + side),
            0.884 - 0.06 * np.abs(v) / 5,
        )
        put(b, 3, vec(z, 0.27, 0.083), euler(z, z, z + 0.11))
        put(b, 6, vec(x, z, 0.083 + 0.056 * a[:, 15 + side]), euler(z, z, z))
        chest = euler(z - 0.06, lean, twist)
        neck = euler(z, z + 0.12, twist * 0.4)
        base = hip + chest.apply([0, 0, 0.11])
        arm = -0.12 + 0.08 * np.sin(5 * t)
        width = 0.22 + 0.11 * abs(v)
    put(b, 0, hip, euler(z, 0.1 + lean * 0.2, z if heading else -twist * 0.6))
    legs(b, z)
    put(b, 7, base, chest)
    put(b, 13, hip + (chest.apply([0, 0, 0.071]) if heading else [0, 0, 0.067]), chest)
    put(b, 8, base + chest.apply([0, 0, 0.455]), neck)
    for i, s in enumerate((1, -1)):
        angle = arm if heading else arm + s * (drive * 1.65 + 0.08 * v)
        shoulder = base + chest.apply([0, s * 0.215, 0.345])
        upper = unit(vec(np.sin(angle), s * width, -np.cos(angle)))
        lower = unit(vec(np.sin(angle + 0.84), s * 0.04, -np.cos(angle + 0.84)))
        put(b, 9 + i * 2, shoulder, down(upper))
        put(b, 10 + i * 2, shoulder + 0.294 * upper, down(lower))
    if side:
        rotate(b, z + np.pi, vec(z, z, z), vec(z + 6, z, z))
    return b


def save(folder, name, blue, red=None, ball=None):
    # 29 transforms per frame, continuous quaternion signs for interpolation.
    n = len(blue)
    if ball is None:
        ball = np.tile([0, 0, 0, 1, 0, 0, 0], (n, 1))
    if red is None:
        red = blue
    data = np.concatenate([ball[:, None], blue, red], 1)[::2].copy()
    q = data[:, :, 3:]
    assert np.isfinite(data).all() and np.max(abs(np.linalg.norm(q, axis=2) - 1)) < 1e-4
    q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(2) < 0, -1, 1), axis=0)[
        :, :, None
    ]
    data.astype("<f4").tofile(folder / (name + ".bin"))


def generate(exe, folder):
    with tempfile.TemporaryDirectory() as tmp:

        def run(args, file):
            subprocess.run([exe, *args], cwd=tmp, check=True)
            return np.loadtxt(Path(tmp) / file, delimiter=",")

        for name in ["postes", "vuelta"]:
            a = run(
                [
                    "--apoyo",
                    root / "Cadencia/pasos.txt",
                    root / "Captura",
                    "lane",
                    name,
                ],
                "live.csv",
            )
            save(folder, name, route(a, name == "vuelta"))
        for name in ["pases", "cabeza"]:
            a = run(["--" + name], "ejercicio.csv")
            free = run(["--" + name, "sin-contacto"], "ejercicio.csv")
            assert not free[:, 10].any()
            if name == "pases":
                assert np.ptp(free[:, 1]) < 1e-4
                assert [
                    int(a[np.argmin(abs(a[:, 0] - t)), 10])
                    for t in [0.70, 1.62, 2.365, 3.825, 4.575, 5.925]
                ] == [1, 2, 2, 1, 1, 2]
                assert np.max(abs(a[[370, 815, 1240], 8])) < 0.4
                save(folder, name, stationary(a), stationary(a, False, 1), a[:, 1:8])
            else:
                hit = np.flatnonzero(a[:, 10] == 8)[0]
                assert a[hit - 1, 8] < -5 and a[hit, 8] > 4 and free[hit, 8] < -5
                save(folder, name, stationary(a, True), None, a[:, 1:8])
    for name, source in [
        ("duelo", "Cadencia/recorte"),
        ("conos", "Ambidiestro/zig"),
        ("libre", "Ambidiestro/dos"),
    ]:
        p = np.loadtxt(root / (source + "_run.csv"), delimiter=",")
        if name == "conos":
            p = p[:2600]

        def player(i):
            return np.c_[
                p[:, 8 + i * 91 : 99 + i * 91], p[:, 235 + i * 7 : 242 + i * 7]
            ].reshape(-1, 14, 7)

        save(folder, name, player(0), player(1), p[:, 1:8])


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve(), Path.cwd())
