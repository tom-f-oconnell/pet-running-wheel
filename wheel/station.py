"""Roller stations: where the hoop rests on the base board.

Four stations, two under each rim, hold one skate wheel each at
``roller_angle`` either side of the bottom of the hoop.  A station is two
printed parts held together by the wheel's axle bolt:

* the **body** is screwed to the board.  It carries the inboard cheek with
  the bolt-head pocket, the frame around the wheel and the foot.  Its top is a
  guard that follows the rim a few millimetres below it, so the only opening
  near the wheel is the window the rim itself covers;
* the **keeper** is the outboard cheek.  It also carries a finger that reaches
  over the rim's track flange (it does not touch it in normal use) so the
  hoop cannot be lifted, rolled or knocked off the wheels, and its inner face
  is the sideways guide for the rim.  It goes on after the hoop is in place.

All station geometry is built for the right-front station (+X, +Y) in the
assembly frame of :func:`wheel.rim.placed`; the right-rear one is its mirror
image, and the left ones are those two turned half a turn.
"""

from __future__ import annotations

import math

from build123d import Plane

from .geom import arc_pts, cached_part, cyl_x, hex_x, prism_yz
from .params import BOLT_HEAD_AF, Geometry

Pt = tuple[float, float]


def _x(g: Geometry, z: float) -> float:
    """Global x of a rim-local axial position (right rim)."""
    return g.x_in + z


def _hood_angle_span(g: Geometry) -> tuple[float, float]:
    """Angles (deg, from the bottom) over which the guard follows the rim."""
    th = math.degrees(g.theta)
    R_h = g.R_track + g.p.fit.hood_gap
    # half chord of the window the wheel pokes through, plus a margin
    D = g.R_wheel_c
    rc = g.r_w + 1.5
    cospsi = (D * D + rc * rc - R_h * R_h) / (2 * D * rc)
    half_win = rc * math.sqrt(max(0.0, 1 - cospsi * cospsi))
    span = math.degrees((half_win + 9.0) / R_h)
    return th - span, th + span


def _circle_pt(g: Geometry, R: float, phi_deg: float) -> Pt:
    ph = math.radians(phi_deg)
    return (R * math.sin(ph), g.z_c - R * math.cos(ph))


def outline(g: Geometry, z_bottom: float = 0.0) -> list[Pt]:
    """Side outline (y, z) of the station, right-front, guard on top."""
    R_h = g.R_track + g.p.fit.hood_gap
    a0, a1 = _hood_angle_span(g)
    p_in = _circle_pt(g, R_h, a0)
    p_out = _circle_pt(g, R_h, a1)
    rc = g.r_w + 1.5
    wall = 3.0
    y0 = min(p_in[0], g.wheel_y - rc - wall)
    y1 = g.wheel_y + rc + wall
    # outer end: lowest corner height that keeps a wall around the wheel
    za = None
    for zz in [x * 0.5 for x in range(int(g.wheel_z * 2), int(p_out[1] * 2) + 1)]:
        if _seg_dist((y1, zz), p_out, (g.wheel_y, g.wheel_z)) >= rc + wall and \
                math.hypot(y1 - g.wheel_y, zz - g.wheel_z) >= rc + wall:
            za = zz
            break
    if za is None:
        za = p_out[1]
    arc = arc_pts(0.0, g.z_c, R_h, -90 + a1, -90 + a0)  # from outer end to inner end
    pts = [(y0, z_bottom), (y1, z_bottom), (y1, za)] + arc
    if p_in[0] > y0 + 0.01:
        pts.append((y0, p_in[1]))
    return pts


def _seg_dist(a: Pt, b: Pt, p: Pt) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def _wheel_hole(g: Geometry, x0: float, x1: float, r: float):
    return cyl_x(r, x0, x1, g.wheel_y, g.wheel_z)


def _boss(g: Geometry, x0: float, x1: float):
    ring = cyl_x(5.75, x0, x1, g.wheel_y, g.wheel_z)
    return ring


def _pin_points(g: Geometry) -> list[Pt]:
    """Two dowels that locate the keeper on the body, in the solid part of the
    frame under the wheel, one each side of it."""
    rc = g.r_w + 1.5
    zp = (g.foot_t + (g.wheel_z - rc)) / 2
    return [(g.wheel_y - 0.62 * rc, zp), (g.wheel_y + 0.62 * rc, zp)]


def screw_points(g: Geometry) -> list[tuple[float, float]]:
    """(x, y) of the two screw holes of the right-front station."""
    pts = outline(g)
    y0 = min(p[0] for p in pts)
    y1 = max(p[0] for p in pts)
    x = _x(g, g.z_cheek_out + g.plate_t + g.foot_out / 2)
    return [(x, y0 + 10.0), (x, y1 - 10.0)]


@cached_part
def body(g: Geometry):
    """Station body (right-front), assembly coordinates."""
    p = g.p
    xc0 = _x(g, g.z_cheek_in - g.cheek_t)  # inboard face
    xc1 = _x(g, g.z_cheek_in)  # cheek inner face
    xf1 = _x(g, g.z_cheek_out - 0.3)  # frame top (keeper seats on the wheel stack)
    xp = _x(g, g.z_cheek_out)
    xfoot = _x(g, g.z_cheek_out + g.plate_t + g.foot_out)
    out = outline(g)
    ys = [q[0] for q in out]
    y0, y1 = min(ys), max(ys)

    cheek = prism_yz(out, xc0, xc1)
    frame = prism_yz(out, xc1 - 0.01, xf1) - _wheel_hole(g, xc1 - 1, xf1 + 1, g.r_w + 1.5)
    # hollow the frame round the wheel: 3 mm walls, open on the keeper side
    # (the keeper closes it), so it prints without bridges
    pocket = _pocket(g, out)
    if pocket is not None:
        frame = frame - prism_yz_face(pocket, xc1 + 0.01, xf1 + 1)
    foot = prism_yz([(y0, 0), (y1, 0), (y1, g.foot_t), (y0, g.foot_t)], xc0, xfoot)
    part = cheek + frame + foot
    # bearing boss on the cheek
    part = part + _boss(g, xc1 - 0.01, xc1 + g.boss)
    # axle hole and the pocket that stops the bolt head turning
    part = part - _wheel_hole(g, xc0 - 1, xf1 + 1, g.axle_d / 2)
    part = part - hex_x(BOLT_HEAD_AF + 0.35, xc0 - 1, xc0 + 4.0, g.wheel_y, g.wheel_z)
    # locating dowels for the keeper
    for (py, pz) in _pin_points(g):
        part = part + cyl_x(2.0, xf1 - 0.01, xf1 + 4.0, py, pz)
    # screw holes in the foot flange
    for (sx, sy) in screw_points(g):
        from .geom import cyl_z

        part = part - cyl_z(p.base.screw_diameter / 2 + 0.25, -1, g.foot_t + 1, sx, sy)
    return part


def _pocket(g: Geometry, out, wall: float = 3.0):
    """Face (in y, z) of the material that can go from the frame."""
    from build123d import Circle, Kind, Pos, offset

    from .geom import polygon

    face = offset(polygon(out), amount=-wall, kind=Kind.INTERSECTION)
    ys = [q[0] for q in out]
    keep_low = polygon([(min(ys) - 1, -1), (max(ys) + 1, -1), (max(ys) + 1, g.foot_t + wall), (min(ys) - 1, g.foot_t + wall)])
    face = face - keep_low
    face = face - Pos(g.wheel_y, g.wheel_z) * Circle(g.r_w + 1.5 + wall)
    for (py, pz) in _pin_points(g):
        face = face - Pos(py, pz) * Circle(5.0)
    return face if face.area > 1.0 else None


def prism_yz_face(face, x0: float, x1: float):
    """A sketch in (y, z) extruded along x from x0 to x1."""
    from .geom import _extrude, reframe

    return reframe(_extrude(face, x0, x1), (0, 1, 0), (1, 0, 0))


def finger_outline(g: Geometry) -> list[Pt]:
    """(y, z) outline of the hold-down finger: an arc band just inside the
    track flange, with sloped ends so anything lying in the rim's channel is
    lifted over it rather than trapped."""
    th = math.degrees(g.theta)
    r_out = g.R_s + g.r_track_in - g.p.fit.keeper_gap
    r_in = r_out - g.finger_t
    half_in = math.degrees(g.finger_len / 2 / r_in)
    half_out = math.degrees((g.finger_len / 2 - g.finger_t * 0.9) / r_out)
    outer = arc_pts(0.0, g.z_c, r_out, -90 + th - half_out, -90 + th + half_out, 9)
    inner = arc_pts(0.0, g.z_c, r_in, -90 + th + half_in, -90 + th - half_in, 9)
    return outer + inner


@cached_part
def keeper(g: Geometry):
    """Keeper / outboard cheek (right-front), assembly coordinates."""
    xp0 = _x(g, g.z_cheek_out)
    xp1 = _x(g, g.z_cheek_out + g.plate_t)
    out = outline(g, z_bottom=g.foot_t + 0.3)
    plate = prism_yz(out, xp0, xp1)
    # post: from the guard up to the top of the finger
    th = math.degrees(g.theta)
    r_top = g.R_s + g.r_track_in - g.p.fit.keeper_gap - g.finger_t
    half = math.degrees((g.finger_len / 2 + 4.0) / r_top)
    R_h = g.R_track + g.p.fit.hood_gap + 6.0
    post = arc_pts(0.0, g.z_c, r_top, -90 + th + half, -90 + th - half, 9) + \
        arc_pts(0.0, g.z_c, R_h, -90 + th - half, -90 + th + half, 9)
    plate = plate + prism_yz(post, xp0, xp1)
    finger = prism_yz(finger_outline(g), _x(g, g.finger_z0), xp0 + 0.01)
    part = plate + finger
    part = part + _boss(g, xp0 - g.boss, xp0 + 0.01)
    part = part - _wheel_hole(g, xp0 - g.boss - 1, xp1 + 1, g.axle_d / 2)
    for (py, pz) in _pin_points(g):
        part = part - cyl_x(2.0 + 0.2, xp0 - 1, xp0 + 4.6, py, pz)
    return part


@cached_part
def wheel_solid(g: Geometry):
    """The skate wheel (for pictures and clearance checks)."""
    from build123d import Axis, revolve

    from .geom import polygon

    p = g.p
    hw = p.roller.width / 2
    Rp = p.roller.profile_radius
    hub_r = 11.0
    # tyre profile in (axial u, radius v) with a round crown
    pts = [(-hw, hub_r)]
    n = 16
    for i in range(n + 1):
        u = -hw + 2 * hw * i / n
        v = (g.r_w - Rp) + math.sqrt(max(0.0, Rp * Rp - u * u)) if abs(u) < Rp else g.r_w - Rp
        pts.append((u, max(hub_r + 1.0, v)))
    pts.append((hw, hub_r))
    pts.append((hw, 4.0))
    pts.append((-hw, 4.0))
    face = Plane.XZ * polygon([(v, u) for u, v in pts])  # (radius, axial)
    solid = revolve(face, Axis.Z)
    # axis along X at the wheel centre
    frame = Plane(origin=(_x(g, g.z_wheel), g.wheel_y, g.wheel_z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return frame.location * solid


def mirrored_rear(part):
    """Right-rear version of a right-front part."""
    return part.mirror(Plane.XZ)
