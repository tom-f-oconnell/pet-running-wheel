"""Rim segments.

Each rim is a ring of identical printed arcs.  An arc grips the edge of the
running sheet in a slot, carries the rolling track on its outside, and has a
curb on the inside that covers the edge of the turf.  Neighbouring arcs lock
together with two dovetails that slide together along the hoop axis, which
is also the direction in which an arc is pushed onto the sheet edge: every
arc, the last one included, goes on with one straight push.

The dovetails taper (``fit.joint_taper``): tenons and sockets narrow toward
the outboard side, so a joint slides together loose and is tight only once
fully home.  That only works for an arc whose socket moves outboard-to-
inboard over its neighbour's tenon.  The arc that closes a ring meets one
neighbour the other way, so one arc per rim (the closing arc) has a straight
socket, with the joint's clearance at the tenon's wide end.

Rim-local coordinates: the hoop axis is +Z, ``z`` is axial, measured outward
from the rim's inboard face; an arc spans the angles 0..alpha about +Z, with
its sockets at angle 0 (the "-" end) and its tenons beyond alpha.
"""

from __future__ import annotations

import math

from build123d import Rot

from .geom import box, cached_part, prism_xy, revolve_rz
from .params import Geometry

Pt = tuple[float, float]


def profile_zr(g: Geometry, flat: bool = False) -> list[Pt]:
    """Cross-section outline as (z, r) points, r measured from the sheet's
    inside face.  See ``docs/rim_section.png`` for the picture.

    Args:
        g: the geometry.
        flat: for an arc printed lying flat, the curb cap reaches over the
            turf all the way to the inboard face (z = 0), so that it stands on
            the bed and the web over the turf bridges to it, needing no
            support.
    """
    p = g.p
    d, w = g.d, p.rim.wall
    zw1 = g.web_z1
    cap_z0 = 0.0 if flat else g.cap_z0
    ch = min(0.6, w * 0.45)  # lead-in chamfer at the slot mouth
    cr = 0.6  # corner chamfer on the curb cap
    return [
        (cap_z0, g.curb_r + cr),
        (cap_z0 + cr, g.curb_r),
        (g.cap_z1 - cr, g.curb_r),
        (g.cap_z1, g.curb_r + cr),
        (g.cap_z1, g.cap_r1),
        (zw1, g.cap_r1),
        (zw1, g.r_track_in),  # web, outboard face
        (g.z_ledge, g.r_track_in),
        (g.z_ledge, g.r_track),
        (0.0, g.r_track),
        (0.0, g.r_track_in),
        (d, g.r_track_in),
        (d, g.gow_r1),  # web, inboard face (under the track)
        (0.0, g.gow_r1),
        (0.0, g.slot_r1 + ch),
        (ch, g.slot_r1),
        (d, g.slot_r1),  # slot bottom
        (d, g.slot_r0),
        (ch, g.slot_r0),
        (0.0, g.slot_r0 - ch),
        (0.0, g.lip_r0),
        (d, g.lip_r0),  # web, inboard face (curb wall above the turf)
        (d, g.cap_r1),
        (cap_z0, g.cap_r1),
    ]


def section_properties(g: Geometry) -> dict:
    """Area and second moment of the cross-section for bending of the ring
    in its own plane (about an axis parallel to the hoop axis)."""
    pts = [(r, z) for z, r in profile_zr(g)]  # (r, z): x=r, y=z
    n = len(pts)
    A = cx = Ixx = 0.0
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        A += cr
        cx += (x0 + x1) * cr
        Ixx += (x0 * x0 + x0 * x1 + x1 * x1) * cr  # second moment about the z axis (x = r)
    A /= 2
    cx /= 6 * A
    Ixx /= 12
    if A < 0:
        A, Ixx = -A, -Ixx
    I = Ixx - A * cx * cx
    rs = [x for x, _ in pts]
    c = max(max(rs) - cx, cx - min(rs))
    return {"area": A, "I": I, "r_centroid": cx, "c": c, "R_centroid": g.R_s + cx}


def _dovetail_pts(rc, neck, tip, length, grow=0.0, t0=0.0) -> list[Pt]:
    """Trapezoid in (radius, tangential) coordinates at an end face that lies
    on the plane y=0: neck on the face, tip ``length`` away along +y."""
    return [
        (rc - neck / 2 - grow, t0),
        (rc + neck / 2 + grow, t0),
        (rc + tip / 2 + grow, length + grow),
        (rc - tip / 2 - grow, length + grow),
    ]


def _tapered_prism(pts_at, z0: float, z1: float):
    """Ruled solid between the polygons ``pts_at(z0)`` and ``pts_at(z1)``."""
    from build123d import Solid, Vector, Wire

    wires = [Wire.make_polygon([Vector(x, y, z) for x, y in pts_at(z)], close=True) for z in (z0, z1)]
    return Solid.make_loft(wires, ruled=True)


def _dovetails(g: Geometry):
    o, i = g.dt_outer, g.dt_inner
    return [
        (g.R_s + o["rc"], o["neck"], o["tip"], o["z0"], o["z1"]),
        (g.R_s + i["rc"], i["neck"], i["tip"], i["z0"], i["z1"]),
    ]


@cached_part
def segment(g: Geometry, arc_deg: float | None = None, ribs: bool | None = None, flat: bool = False, closing: bool = False):
    """One rim arc in rim-local coordinates (see module docstring).

    Args:
        g: the geometry.
        arc_deg: angle the arc spans; default one rim segment.
        ribs: ribs under the track; default ``rim.ribs``.
        flat: the arc to print lying flat, inboard face down.  Its sockets use
            ``fit.joint_clearance_flat``, and its outer tenon and its curb cap
            reach down to the inboard face so that they start on the bed (see
            :func:`profile_zr`).  It fits arcs of either kind.
        closing: the arc that closes a ring, with a straight socket (see the
            module docstring).  The same as any other arc when
            ``fit.joint_taper`` is 0.
    """
    p = g.p
    a = g.alpha if arc_deg is None else arc_deg
    if ribs is None:
        ribs = p.rim.ribs
    prof = [(g.R_s + r, z) for z, r in profile_zr(g, flat)]
    body = revolve_rz(prof, a)

    # end blocks: solid where the dovetails are
    R_out_dt = g.R_s + g.dt_outer["rc"]
    blk = math.degrees(g.end_block_len / R_out_dt)
    outer_blk = [(g.R_s + g.gow_r1 - 0.01, 0.0), (g.R_s + g.r_track_in + 0.01, 0.0),
                 (g.R_s + g.r_track_in + 0.01, g.web_z1), (g.R_s + g.gow_r1 - 0.01, g.web_z1)]
    body = body + revolve_rz(outer_blk, blk) + revolve_rz(outer_blk, blk, a - blk)
    # inner block: hangs off the outboard side of the curb wall at each end.
    # At the "+" end (the top when printed on end) its underside is a 45
    # degree slope so it prints without support.
    r0, r1 = g.R_s + g.cap_r1 - 0.01, g.R_s + g.lip_r0
    zb0, zb1 = g.web_z1 - 0.01, g.inner_blk_z1
    inner_blk = [(r0, zb0), (r1, zb0), (r1, zb1), (r0, zb1)]
    body = body + revolve_rz(inner_blk, blk)
    L = g.end_block_len
    dz = zb1 - zb0
    wedge = prism_xy_tz(r0, r1, [(0.0, zb0), (-(L + dz), zb0), (-L, zb1), (0.0, zb1)])
    body = body + Rot(0, 0, a) * wedge

    # optional ribs under the track, on the inboard side only: the outboard
    # side must stay clear for the hold-down fingers
    if ribs:
        R_rib = g.R_s + g.r_track
        n = max(1, round(math.radians(a) * R_rib / p.rim.rib_pitch))
        for k in range(1, n):
            ang = a * k / n
            if ang < blk + 1.0 or ang > a - blk - 1.0:
                continue
            rib = box(g.R_s + g.gow_r1 - 0.01, g.R_s + g.r_track_in + 0.01, -p.rim.wall / 2, p.rim.wall / 2, 0.0, g.d + 0.01)
            body = body + Rot(0, 0, ang) * rib

    c = p.fit.joint_clearance_flat if flat else p.fit.joint_clearance
    tp = p.fit.joint_taper
    for k, (rc, neck, tip, z0, z1) in enumerate(_dovetails(g)):
        # the taper is measured from the upright tenon's inboard end, z_ref,
        # where every tenon has its nominal size
        z_ref = z0
        if flat and k == 0:
            z0 = 0.0
        # socket at the "-" end (angle 0), open right through the rim along z so
        # that the last arc of a ring can slide onto the first one
        z_top = (g.web_z1 if k == 0 else g.inner_blk_z1) + 1.0
        if tp == 0 or closing:
            # wide enough for a tenon's widest part, a flat arc's at z = 0
            sock = prism_xy(_dovetail_pts(rc, neck, tip, g.dt_len, grow=c + tp * z_ref, t0=-1.0), -1.0, z_top)
        else:
            sock = _tapered_prism(
                lambda z: _dovetail_pts(rc, neck, tip, g.dt_len, grow=c - tp * (z - z_ref), t0=-1.0), -1.0, z_top
            )
        body = body - sock
        # tenon at the "+" end
        if tp == 0:
            ten = prism_xy(_dovetail_pts(rc, neck, tip, g.dt_len - 0.3, t0=-0.6), z0, z1)
        else:
            ten = _tapered_prism(lambda z: _dovetail_pts(rc, neck, tip, g.dt_len - 0.3, grow=-tp * (z - z_ref), t0=-0.6), z0, z1)
        body = body + Rot(0, 0, a) * ten
    return body


def prism_xy_tz(r0: float, r1: float, pts_tz: list[Pt]):
    """Prism spanning radius r0..r1 (along x) whose cross-section is given in
    (tangential y, axial z) at an end face lying on y=0."""
    from .geom import prism_yz

    return prism_yz(pts_tz, r0, r1)


def fit_test(g: Geometry, arc_len: float = 8.0, flat: bool = False):
    """A short arc with the full profile, one socket end and one tenon end.
    Print two: they must slide together, and a scrap of the sheet must slide
    into the slot.  ``flat`` as for :func:`segment`."""
    R = g.R_s + g.dt_outer["rc"]
    a = math.degrees((arc_len + 2 * g.end_block_len) / R)
    return segment(g, arc_deg=a, ribs=False, flat=flat)


def placed(seg, g: Geometry, angle_deg: float, side: int = +1):
    """Put a rim-local part into the assembly.

    Assembly frame: hoop axis along X, hoop centre at (0, 0, z_c), board top
    at z=0, +Y forward.  Rim angle 0 is the bottom of the hoop and angles grow
    toward +Y.  ``side`` +1 is the right rim (+X); the left rim is the same
    part turned half a turn about the vertical axis.
    """
    from build123d import Location, Plane

    # rim-local: x = radial at angle 0, y = radial at +90 deg, z = axial
    # assembly: local x -> -Z (down), local y -> +Y, local z -> +X (outboard)
    frame = Plane(origin=(g.x_in, 0, g.z_c), x_dir=(0, 0, -1), z_dir=(1, 0, 0))
    # check: x_dir=(0,0,-1), z_dir=(1,0,0) -> y_dir = z cross x = (0,1,0)
    part = frame.location * (Rot(0, 0, angle_deg) * seg)
    if side < 0:
        part = Location((0, 0, 0), (0, 0, 1), 180) * part
    return part
