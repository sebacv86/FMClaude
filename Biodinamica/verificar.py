"""Regression tests for the four short drills at 200 Hz."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from caida import mj, skeleton

reference = Path(__file__).resolve().parents[1] / "Retorno"


def sample(name):
    return np.loadtxt(str(name) + ".csv", delimiter=",")


def support(a, i):
    f = a[:, 18 + 24 * i : 32 + 24 * i].reshape(-1, 2, 7)
    q = R.from_quat(np.roll(f[:, :, 3:].reshape(-1, 4), -1, 1))
    tip = f[:, :, :3] + q.apply([0.136, 0, -0.029]).reshape(-1, 2, 3)
    yaw = q.as_euler("ZYX")[:, 0].reshape(-1, 2)
    keep = (
        (f[:, :, 2] < 0.084)
        & (a[:, 61 + i * 8, None] < 0)
        & (a[:, 13 + i * 24, None] > 1)
    )
    m = keep[1:] & keep[:-1]
    spin = abs(np.diff(np.unwrap(yaw, axis=0), axis=0)) * 200 * 180 / np.pi
    return np.column_stack(
        [
            spin[m],
            np.linalg.norm(np.diff(f[:, :, :2], axis=0), axis=2)[m] * 200,
            np.linalg.norm(np.diff(tip[:, :, :2], axis=0), axis=2)[m] * 200,
        ]
    )


def clearance(seg, ball):
    model = mj.MjModel.from_xml_string(
        "<mujoco><worldbody>" + skeleton(0) + "</worldbody></mujoco>"
    )
    margins = []
    for j in range(13):
        g = model.body_geomadr[model.body(f"p0_{j}").id]
        rot = R.from_quat(np.roll(seg[:, j, 3:], -1, axis=1))
        local = rot.inv().apply(ball - seg[:, j, :3]) - model.geom_pos[g]
        rel = R.from_quat(np.roll(model.geom_quat[g], -1)).inv().apply(local)
        radius, half = model.geom_size[g, :2]
        rel[:, 2] -= np.clip(rel[:, 2], -half, half)
        margins.append(np.linalg.norm(rel, axis=1) - radius - 0.11)
    return np.array(margins)


old, new = [], []
for name in ("uno", "dos", "tres", "cuatro"):
    a = sample(name)
    p = sample(name + "_run")
    assert a.shape == (1250, 82) and p.shape == (1250, 222)
    assert np.isfinite(a).all() and np.isfinite(p).all()
    np.testing.assert_allclose(a[:, :8], p[:, :8], atol=1e-6, rtol=1e-6)
    hits = np.loadtxt(name + ".log", ndmin=2)
    assert len(hits) >= 2
    for i in range(2):
        if name != "cuatro":
            old.append(support(sample(reference / name)[: len(a)], i))
            new.append(support(a, i))
        seg = p[:, 8 + 91 * i : 99 + 91 * i].reshape(-1, 13, 7)
        np.testing.assert_allclose(np.linalg.norm(seg[:, :, 3:], axis=-1), 1, atol=1e-6)
        for j in [1, 2, 4, 5, 9, 11]:
            length = np.linalg.norm(seg[:, j + 1, :3] - seg[:, j, :3], axis=1)
            np.testing.assert_allclose(length, 0.435 if j < 7 else 0.294, atol=3e-5)
        step = np.linalg.norm(np.diff(seg[:, 0, :3], axis=0), axis=1)
        assert step.max() < 0.04
        left, right, force = a[:, 76 + 3 * i : 79 + 3 * i].T
        assert np.all(force <= 0.92 * 9.81 * (left + right) + 1e-6)
        assert np.all(force[left + right == 0] == 0)
        assert left.max() > 1 and right.max() > 1
        fallen = np.where(a[:, 61 + 8 * i] >= 0)[0]
        print(name, i, "máximo de pelvis en 5 ms (mm)", round(step.max() * 1000, 2))
        if len(fallen):
            assert np.all(np.diff(fallen) == 1) and fallen[-1] + 1 < len(a)
            assert seg[fallen, 0, 2].min() < 0.28 and seg[fallen[-1] + 1, 0, 2] > 0.74
            assert not np.any(
                (hits[:, 0] >= a[fallen[0], 61 + 8 * i])
                & (hits[:, 0] < (fallen[-1] + 1) / 200)
                & (hits[:, 1] == i + 1)
            )
            gap = clearance(seg[fallen], p[fallen, 1:4])
            assert gap.min() > 0
            if name == "tres" and i == 1:
                pre = slice(fallen[0] - 48, fallen[0])
                shin = clearance(seg[pre], p[pre, 1:4])[5]
                assert shin[0] > 0 and -0.003 < shin.min() < 0.003
                print("Tibia en transición, margen mínimo (mm)", shin.min() * 1000)
            print(
                "  caída",
                fallen[0] / 200,
                "retorno",
                (fallen[-1] + 1) / 200,
                "distancia mínima (mm)",
                round(gap.min() * 1000, 2),
                "segmento",
                gap.min(1).argmin(),
            )
    if name == "tres":
        contact = np.loadtxt("tres.impact", ndmin=2)
        assert np.any((contact[:, 1] == 2) & (contact[:, 2] == 5))
        delta = np.linalg.norm(sample("tres_control")[:, 1:4] - p[:, 1:4], axis=1)
        assert delta[: int(contact[0, 0] * 200)].max() < 1e-5
        print("diferencia a los 4 s (cm)", delta[800] * 100)
        assert delta[800] > 0.001
    if name == "cuatro":
        back = int(Path("cuatro.plan").read_text().split()[0])
        assert a[back:, 13].max() * 3.6 > 15 and np.any(
            (hits[:, 0] > back / 200) & (hits[:, 1] == 1)
        )

before, after = np.vstack(old), np.vstack(new)
for x in (before, after):
    print(len(x), "intervalos planos. Giro (°/s), tobillo y puntera (m/s)", x.mean(0))
assert np.all(after.mean(0) < before.mean(0))
