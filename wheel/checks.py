"""Design checks run on every build.  Each returns (name, passed, detail)."""

from __future__ import annotations

import math

from . import rim, station
from .params import Geometry

Check = tuple[str, bool, str]


def geometry(g: Geometry, seg=None) -> list[Check]:
    p = g.p
    out: list[Check] = []
    seg = seg if seg is not None else rim.segment(g)
    out.append(("rim arc is a valid closed solid", bool(seg.is_valid), f"{seg.volume / 1000:.1f} cm3"))

    a = rim.placed(seg, g, 0.0, +1)
    b = rim.placed(seg, g, g.alpha, +1)
    ov = (a & b).volume
    out.append(("neighbouring arcs do not overlap (dovetails have clearance)", ov < 1e-3, f"overlap {ov:.4f} mm3"))
    out.append((f"{p.rim.segments} arcs close the ring", abs(p.rim.segments * g.alpha - 360.0) < 1e-9, f"{g.alpha:.2f} deg each"))

    th = math.degrees(g.theta)
    body, keep, wheel = station.body(g), station.keeper(g), station.wheel_solid(g)
    out.append(("station parts are valid solids", bool(body.is_valid and keep.is_valid and wheel.is_valid), ""))
    db = dk = 1e9
    hit = 0.0
    for k in range(9):
        ang = th - g.alpha + k * g.alpha / 4
        s = rim.placed(seg, g, ang, +1)
        hit = max(hit, (s & body).volume, (s & keep).volume)
        db = min(db, s.distance_to(body))
        dk = min(dk, s.distance_to(keep))
    out.append(("rim passes the station without touching it (two arc lengths swept)", hit < 1e-3, f"overlap {hit:.4f} mm3"))
    out.append((f"guard stays about {p.fit.hood_gap:g} mm from the rim", db >= p.fit.hood_gap - 0.6, f"closest {db:.2f} mm"))
    out.append(("keeper (finger and guide) clear of the rim", dk >= 0.9, f"closest {dk:.2f} mm"))

    s = rim.placed(seg, g, th - g.alpha / 2, +1)
    dw = s.distance_to(wheel)
    ow = (s & wheel).volume
    out.append(("wheel touches the rolling track", dw < 0.05 and ow < 1e-3, f"gap {dw:.3f} mm, overlap {ow:.4f} mm3"))
    ob = (wheel & body).volume + (wheel & keep).volume + (body & keep).volume
    out.append(("wheel, body and keeper do not overlap", ob < 1e-3, f"{ob:.4f} mm3"))

    # finger: lifting the hoop by the keeper gap must bring the track onto it
    finger_out = g.R_s + g.r_track_in - p.fit.keeper_gap
    gap = (g.R_s + g.r_track_in) - finger_out
    out.append(("hold-down finger engages after a small lift only", 0.5 <= gap <= 6.0, f"{gap:.1f} mm"))
    # sideways: the keeper plate is the rim's guide
    out.append(("rim side play at each keeper", 0.5 <= p.fit.side_play <= 4.0, f"{p.fit.side_play:.1f} mm"))
    # turf fits under the curb cap
    under_cap = g.cap_r1 - g.turf_r
    out.append(("turf edge tucks under the curb cap", -under_cap >= 0.3, f"{-under_cap:.1f} mm above the turf"))
    out.append(("rims clear the board", p.base.floor_gap >= 25.0, f"{p.base.floor_gap:.0f} mm"))
    nz = p.print.nozzle
    out.append((f"thin walls are two lines of the {nz:g} mm nozzle", 1.6 * nz <= p.rim.wall <= 2.6 * nz, f"{p.rim.wall:g} mm"))
    bolt = 45.0
    out.append((f"M8 x {bolt:.0f} (or 5/16 x 1-3/4 in) bolt is long enough", g.bolt_len_min <= bolt, f"needs {g.bolt_len_min:.1f} mm"))
    return out


def structure(res: dict, g: Geometry) -> list[Check]:
    p = g.p
    return [
        ("hoop barely moves under a standing cat", res["ring_defl_static_mm"] <= 3.0, f"{res['ring_defl_static_mm']:.1f} mm"),
        (
            f"hoop gives little at a {p.cat.dynamic_factor:g}x running peak",
            res["ring_defl_peak_mm"] <= 6.0,
            f"{res['ring_defl_peak_mm']:.1f} mm",
        ),
        ("rim bending stress well below PETG strength (about 45 MPa)", res["ring_stress_MPa"] <= 15.0, f"{res['ring_stress_MPa']:.1f} MPa"),
        (
            "dovetail necks lightly loaded",
            max(res["joint_stress_outer_MPa"], res["joint_stress_inner_MPa"]) <= 12.0,
            f"{res['joint_stress_outer_MPa']:.1f} / {res['joint_stress_inner_MPa']:.1f} MPa (outer / inner)",
        ),
        ("sheet dips little under a pair of paws", res["sheet_defl_peak_mm"] <= 4.0, f"{res['sheet_defl_peak_mm']:.1f} mm"),
        ("keeper finger load when the whole wheel tips", res["keeper_load_at_tip_N"] <= 200.0, f"{res['keeper_load_at_tip_N']:.0f} N each"),
    ]
