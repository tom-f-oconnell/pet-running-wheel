import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wheel import analysis, checks, layout, rim, station  # noqa: E402
from wheel.params import Geometry, Params, load  # noqa: E402


@pytest.fixture(scope="module")
def g():
    return Geometry(load(ROOT / "params.toml"))


# --- fast: parameters and numbers ---------------------------------------


def test_params_file_and_defaults_are_valid():
    """Every name in params.toml is a parameter and every value is in range.

    Its values may differ from the built-in defaults: they are yours to tune.
    """
    load(ROOT / "params.toml")
    Params().validate()


def test_override_and_range_check():
    p = load(None, ["roller.diameter=72", "hoop.strip_count=4"])
    assert p.roller.diameter == 72.0 and p.hoop.strip_count == 4
    with pytest.raises(ValueError):
        load(None, ["base.roller_angle=60"])
    with pytest.raises(KeyError):
        load(None, ["rim.nonsense=1"])


def test_hoop_size_follows_strips(g):
    p = g.p
    circ = p.hoop.strip_count * (p.hoop.strip_length + p.hoop.joint_gap)
    assert math.isclose(2 * math.pi * g.R_mid, circ)
    assert 1000 < g.running_diameter < 1300  # cat wheels want 1 m or more


def test_profile_is_simple_and_closed(g):
    pts = rim.profile_zr(g)
    assert len(pts) == len(set(pts))
    sp = rim.section_properties(g)
    assert 60 < sp["area"] < 160
    assert sp["I"] > 8000


def test_wheel_sits_under_the_web(g):
    assert g.d <= g.z_wheel <= g.web_z1
    # track covers the wheel's crown, keeper face is outboard of the track
    assert g.z_ledge < g.z_cheek_out
    assert g.z_cheek_out - g.z_ledge == pytest.approx(g.p.fit.side_play)


def test_ring_model_symmetric_and_balanced():
    ang, ur, M = analysis.ring_fe(600.0, 2000 * 20000, (25, -25), {0: 50.0})
    n = len(ang)
    assert ur[1] == pytest.approx(ur[n - 1], rel=1e-6)
    assert ur[0] > 0  # load point moves outward


def test_shell_model_curvature_helps():
    flat_like = analysis.shell_deflection(100, 300, 1e7, 2.3, 5000)
    curved = analysis.shell_deflection(100, 300, 580, 2.3, 5000)
    assert curved < flat_like / 5


def test_structure_checks_pass(g):
    res = analysis.run(g)
    for name, ok, detail in checks.structure(res, g):
        assert ok, f"{name}: {detail}"


# --- slow: CAD geometry ----------------------------------------------------


@pytest.mark.slow
def test_geometry_checks(g):
    for name, ok, detail in checks.geometry(g):
        assert ok, f"{name}: {detail}"


@pytest.mark.slow
def test_plates_fit_the_bed(g):
    items = layout.oriented_parts(g)
    pls = layout.plates(g, items)
    names = [pl.name for pl in pls]
    assert names[0] == "plate_0_fit_test" and len(names) == 4
    counts = {}
    for pl in pls:
        for k, _, _ in pl.placements:
            counts[k] = counts.get(k, 0) + 1
    assert counts["rim_segment"] + counts.get("rim_segment_closing", 0) == 2 * g.p.rim.segments
    assert counts.get("rim_segment_closing", 0) == (2 if g.p.fit.joint_taper > 0 else 0)
    for k in ("station_body_A", "station_body_B", "station_keeper_A", "station_keeper_B"):
        assert counts[k] == 2
    for name, ok, detail in layout.check(g, items, pls):
        assert ok, f"{name}: {detail}"


@pytest.mark.slow
def test_flat_plates_fit_the_bed(g):
    items = layout.oriented_parts(g)
    pls = layout.flat_plates(g, items)
    counts = {}
    for pl in pls:
        for k, _, _ in pl.placements:
            counts[k] = counts.get(k, 0) + 1
    assert counts["rim_segment_flat"] + counts.get("rim_segment_closing_flat", 0) == 2 * g.p.rim.segments
    assert counts.get("rim_segment_closing_flat", 0) == (2 if g.p.fit.joint_taper > 0 else 0)
    assert counts["fit_test_flat"] == 2
    assert counts["station_keeper_A"] == counts["station_keeper_B"] == 2
    assert items["rim_segment_flat"].settings["support_material"] == "1"
    for name, ok, detail in layout.check(g, items, pls):
        assert ok, f"{name}: {detail}"


def _sweep_hits(g, prev, mid, nxt, dzs):
    """Overlap of ``mid`` with its neighbours as it slides home along the
    axis, from each offset in ``dzs`` (rim-local z)."""
    from build123d import Location, Rot

    nxt = Rot(0, 0, 2 * g.alpha) * nxt
    hits = {}
    for dz in dzs:
        last = Location((0, 0, dz)) * (Rot(0, 0, g.alpha) * mid)
        hits[dz] = (last & prev).volume + (last & nxt).volume
    return hits


@pytest.mark.slow
@pytest.mark.parametrize("kinds", [(False, True, False), (True, False, True), (True, True, True)])
def test_flat_and_upright_arcs_fit_together(kinds):
    """Flat arcs differ from upright ones only in their socket gap and in a
    longer outer tenon, so a ring may mix them: the middle arc must slide in
    between its neighbours without touching them, here with the flat
    sockets' gap tighter than the upright ones'.  The next arc is a closing
    arc, as when the middle one is the last pushed on."""
    g2 = Geometry(load(None, ["fit.joint_clearance_flat=0.1"]))
    prev, mid = (rim.segment(g2, flat=f) for f in kinds[:2])
    nxt = rim.segment(g2, flat=kinds[2], closing=True)
    for dz, hit in _sweep_hits(g2, prev, mid, nxt, (12.0, 8.0, 4.0, 1.0, 0.0)).items():
        assert hit < 1e-3, f"collision at {dz} mm"


@pytest.mark.slow
def test_last_arc_slides_in_along_the_axis(g):
    """Every arc goes on with a straight push along the hoop axis, so the
    last one must slide past both neighbours' dovetails.  Pushed onto the top
    edge of the hoop (from outboard), the closing arc goes on first, so the
    last arc's tenon goes into its straight socket.  Built on the floor
    (the hoop lowered in from inboard), the closing arc goes on last."""
    seg, close = rim.segment(g), rim.segment(g, closing=True)
    for dz, hit in _sweep_hits(g, seg, seg, close, (12.0, 8.0, 4.0, 1.0, 0.0)).items():
        assert hit < 1e-3, f"pushed from outboard: collision at {dz} mm"
    for dz, hit in _sweep_hits(g, seg, close, seg, (-12.0, -8.0, -4.0, -1.0, 0.0)).items():
        assert hit < 1e-3, f"from inboard: collision at {dz} mm"


@pytest.mark.slow
def test_dovetails_taper(g):
    """With tapered dovetails an ordinary arc cannot close a ring: its tenon
    would meet the next socket the wrong way round and jam well before home.
    With straight ones it can."""
    seg = rim.segment(g)
    hits = _sweep_hits(g, seg, seg, seg, (8.0, 4.0, 0.0))
    assert hits[0.0] < 1e-3
    assert hits[8.0] > 1.0 and hits[4.0] > 1.0
    g0 = Geometry(load(None, ["fit.joint_taper=0"]))
    seg0 = rim.segment(g0)
    assert max(_sweep_hits(g0, seg0, seg0, seg0, (8.0, 4.0, 0.0)).values()) < 1e-3


@pytest.mark.slow
def test_parts_are_cached_per_params_and_copied(g):
    from wheel import render

    a, b = station.keeper(g), station.keeper(g)
    assert a is not b and not a.wrapped.IsSame(b.wrapped)
    assert a.volume == pytest.approx(b.volume)
    # meshing one copy finely must not leave that mesh on the next copy
    fine = len(render.tessellate(a, 0.02, 0.15)[1])
    coarse = len(render.tessellate(station.keeper(g), 0.6, 0.5)[1])
    assert coarse < fine / 2
    g2 = Geometry(load(None, ["roller.diameter=72"]))
    assert station.keeper(g2).volume != pytest.approx(a.volume)


@pytest.mark.slow
def test_other_wheel_sizes_still_clear():
    for d in (56.0, 72.0):
        g2 = Geometry(load(None, [f"roller.diameter={d}"]))
        seg = rim.segment(g2)
        th = math.degrees(g2.theta)
        s = rim.placed(seg, g2, th - g2.alpha / 2, +1)
        assert (s & station.body(g2)).volume < 1e-3
        assert (s & station.keeper(g2)).volume < 1e-3
        assert s.distance_to(station.wheel_solid(g2)) < 0.05
