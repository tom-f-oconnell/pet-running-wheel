"""Load and stiffness checks.

Simple, explicit models: good for comparing options and catching a bad
parameter, not a substitute for trying the real thing.

* The rim is a closed ring of frame elements resting on two frictionless
  rollers.  A cat standing off-centre exerts a torque that turns the hoop; it
  is balanced by the hoop's inertia (spread evenly round the ring), not by
  the rollers.
* The sheet between the rims is a shallow cylindrical shell, simply
  supported at the rims and continuous round the hoop (Donnell equations,
  Fourier series).
"""

from __future__ import annotations

import math

import numpy as np

from .params import Geometry
from .rim import section_properties

G = 9.81


def ring_fe(R, EI, supports_deg, point_loads=None, w=0.0, n=180, EA=1e8):
    """Ring on radial point supports.

    ``point_loads`` maps angle (deg, from the bottom, toward +y) to a
    downward force (N); ``w`` is a uniform downward load per unit length.
    Returns (angles_deg, radial displacement (outward +), bending moment).
    """
    point_loads = point_loads or {}
    phis = np.deg2rad(np.arange(n) * 360.0 / n)
    X = R * np.sin(phis)
    Y = -R * np.cos(phis)
    K = np.zeros((3 * n, 3 * n))
    F = np.zeros(3 * n)
    els = []
    for e in range(n):
        i, j = e, (e + 1) % n
        dx, dy = X[j] - X[i], Y[j] - Y[i]
        L = math.hypot(dx, dy)
        c, s = dx / L, dy / L
        k = np.array(
            [
                [EA / L, 0, 0, -EA / L, 0, 0],
                [0, 12 * EI / L**3, 6 * EI / L**2, 0, -12 * EI / L**3, 6 * EI / L**2],
                [0, 6 * EI / L**2, 4 * EI / L, 0, -6 * EI / L**2, 2 * EI / L],
                [-EA / L, 0, 0, EA / L, 0, 0],
                [0, -12 * EI / L**3, -6 * EI / L**2, 0, 12 * EI / L**3, -6 * EI / L**2],
                [0, 6 * EI / L**2, 2 * EI / L, 0, -6 * EI / L**2, 4 * EI / L],
            ]
        )
        T = np.zeros((6, 6))
        r = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        T[:3, :3] = r
        T[3:, 3:] = r
        idx = [3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]
        K[np.ix_(idx, idx)] += T.T @ k @ T
        els.append((idx, k, T))
        F[3 * i + 1] -= w * L / 2
        F[3 * j + 1] -= w * L / 2
    for a, P in point_loads.items():
        i = int(round(a * n / 360.0)) % n
        F[3 * i + 1] -= P
    # torque about the centre is taken by the hoop's inertia, spread evenly
    Tq = np.sum(X * F[1::3] - Y * F[0::3])
    ft = -Tq / (n * R)
    F[0::3] += ft * np.cos(phis)
    F[1::3] += ft * np.sin(phis)
    for a in supports_deg:
        i = int(round(a * n / 360.0)) % n
        ur = np.array([math.sin(phis[i]), -math.cos(phis[i])])
        K[3 * i : 3 * i + 2, 3 * i : 3 * i + 2] += 1e9 * np.outer(ur, ur)
    i = n // 2
    ut = np.array([math.cos(phis[i]), math.sin(phis[i])])
    K[3 * i : 3 * i + 2, 3 * i : 3 * i + 2] += 1e-3 * np.outer(ut, ut)
    u = np.linalg.solve(K, F)
    M = np.array([(k @ (T @ u[idx]))[2] for idx, k, T in els])
    urad = u[0::3] * np.sin(phis) - u[1::3] * np.cos(phis)
    return np.rad2deg(phis), urad, M


def shell_deflection(P, W, R, t, E, nu=0.3, patch=40.0, M=60):
    """Deflection under a load P spread on a square patch at mid-width of a
    cylindrical shell strip of width W (simply supported at both edges)."""
    D = E * t**3 / (12 * (1 - nu**2))
    k = np.linspace(1e-6, 2.0, 20001)
    dk = k[1] - k[0]
    x0 = W / 2
    w = 0.0
    for m in range(1, M + 1):
        al = m * math.pi / W
        Kmk = D * (al**2 + k**2) ** 2 + (E * t / R**2) * al**4 / (al**2 + k**2) ** 2
        fx = math.sin(al * x0) * np.sinc(al * patch / 2 / math.pi)
        fs = np.sinc(k * patch / 2 / math.pi)
        w += (2 / W) * math.sin(al * x0) * (1 / math.pi) * np.sum(P * fx * fs / Kmk) * dk
    return float(w)


def masses(g: Geometry, rim_segment_volume_mm3: float | None = None) -> dict:
    p = g.p
    circ = 2 * math.pi * g.R_mid
    sheet = circ * p.hoop.width * p.sheet.thickness * p.sheet.density * 1e-6  # kg
    turf_area = 2 * math.pi * (g.R_s - p.surface.thickness / 2) * p.hoop.width * 1e-6
    turf = turf_area * p.surface.areal_mass
    splice_w = p.hoop.width - 2 * g.d - 4.0
    splices = p.hoop.strip_count * splice_w * 120.0 * p.sheet.thickness * p.sheet.density * 1e-6
    if rim_segment_volume_mm3 is None:
        sp = section_properties(g)
        rim_segment_volume_mm3 = sp["area"] * math.radians(g.alpha) * sp["R_centroid"] * 1.2
    rims = 2 * p.rim.segments * rim_segment_volume_mm3 * p.print.density * 1e-6 * 0.85
    return {
        "sheet": sheet,
        "turf": turf,
        "splices": splices,
        "rims": rims,
        "hoop": sheet + turf + splices + rims,
    }


def run(g: Geometry, rim_segment_volume_mm3: float | None = None) -> dict:
    p = g.p
    sp = section_properties(g)
    E = p.print.modulus
    EI = E * sp["I"]
    R = sp["R_centroid"]
    th = p.base.roller_angle
    m = masses(g, rim_segment_volume_mm3)
    hoop_N = m["hoop"] * G
    w_self = hoop_N / 2 / (2 * math.pi * R)  # per rim, per mm
    cat_static = p.cat.mass * G
    cat_peak = cat_static * p.cat.dynamic_factor
    P_rim = cat_peak * p.cat.rim_share

    sup = (th, -th)
    worst_d = 0.0
    worst_M = 0.0
    worst_M_in = 0.0  # moment that opens the inner (curb) side of a joint
    for a in (0, 5, 10, 15, 20):
        ang, ur, M = ring_fe(R, EI, sup, {a: P_rim}, w=w_self)
        _, ur0, _ = ring_fe(R, EI, sup, {}, w=w_self)
        i = int(round(a / 2))
        worst_d = max(worst_d, ur[i] - ur0[i])
        worst_M = max(worst_M, float(np.max(np.abs(M))))
        worst_M_in = max(worst_M_in, float(np.max(M)))
    ang, ur_self, M_self = ring_fe(R, EI, sup, {}, w=w_self)
    sag_top = -float(ur_self[len(ur_self) // 2])
    ang, ur_static, _ = ring_fe(R, EI, sup, {0: cat_static * 0.5}, w=w_self)
    d_static = float(ur_static[0] - ur_self[0])
    stress = worst_M * sp["c"] / sp["I"]

    # joint forces: couple between the dovetails and the opposite flange
    o, i_ = g.dt_outer, g.dt_inner
    lever_out = o["rc"] - (g.curb_r + p.rim.wall / 2)
    lever_in = (g.r_track - p.rim.track / 2) - i_["rc"]
    F_out = worst_M / lever_out
    F_in = worst_M_in / lever_in
    neck_out = o["neck"] * (o["z1"] - o["z0"])
    neck_in = i_["neck"] * (i_["z1"] - i_["z0"])

    # sheet between the rims under one pair of paws (half the peak)
    paw = cat_peak / 2
    d_sheet = shell_deflection(paw, p.hoop.width, g.R_mid, p.sheet.thickness, p.sheet.modulus)
    d_sheet_static = shell_deflection(cat_static / 2, p.hoop.width, g.R_mid, p.sheet.thickness, p.sheet.modulus)

    # wheel loads
    cos = math.cos(math.radians(th))
    wheel_static = (hoop_N + cat_static) / 4 / cos
    wheel_peak = (hoop_N + cat_peak) * p.cat.rim_share / 2 / cos

    # tipping: a sideways push at the top of the hoop that lifts the whole base
    board_kg = p.base.board_width * p.base.board_length * p.base.board_thickness * 0.55e-6
    stations_kg = 0.35
    total_N = (m["hoop"] + board_kg + stations_kg) * G
    H = g.z_c + g.R_track + p.base.board_thickness
    F_tip_side = total_N * (p.base.board_width / 2) / H
    track_span = 2 * (g.x_in + g.z_wheel)
    keeper_at_tip = F_tip_side * H / track_span / 2  # two keepers on the lifted side
    # sideways push on the hoop alone before it would ride up a wheel (no keepers)
    F_roll = (hoop_N) * math.tan(math.radians(th))

    rpm = 3.0 / (math.pi * p.roller.diameter / 1000) * 60  # at a 3 m/s sprint

    return {
        "section": sp,
        "masses": m,
        "hoop_weight_N": hoop_N,
        "cat_static_N": cat_static,
        "cat_peak_N": cat_peak,
        "rim_peak_load_N": P_rim,
        "ring_defl_peak_mm": worst_d,
        "ring_defl_static_mm": d_static,
        "ring_sag_top_mm": sag_top,
        "ring_M_max_Nmm": worst_M,
        "ring_stress_MPa": stress,
        "joint_force_outer_N": F_out,
        "joint_force_inner_N": F_in,
        "joint_stress_outer_MPa": F_out / neck_out,
        "joint_stress_inner_MPa": F_in / neck_in,
        "sheet_defl_peak_mm": d_sheet,
        "sheet_defl_static_mm": d_sheet_static,
        "wheel_load_static_N": wheel_static,
        "wheel_load_peak_N": wheel_peak,
        "tip_side_force_N": F_tip_side,
        "keeper_load_at_tip_N": keeper_at_tip,
        "roll_off_force_N": F_roll,
        "total_mass_kg": total_N / G,
        "wheel_rpm_3ms": rpm,
    }
