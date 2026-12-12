"""The assembled wheel, for pictures and checks.

Assembly frame (see :func:`wheel.rim.placed`): hoop axis along X, board top
at z=0, +Y forward, right rim at +X.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from build123d import Location, Plane

from . import render, rim, station
from .geom import box, revolve_rz
from .params import Geometry


@dataclass
class Shown:
    name: str
    mesh: render.Mesh


def _transform(mesh: render.Mesh, loc: Location, color=None) -> render.Mesh:
    t = loc.wrapped.Transformation()
    R = np.array([[t.Value(i, j) for j in range(1, 4)] for i in range(1, 4)])
    T = np.array([t.Value(i, 4) for i in range(1, 4)])
    return render.Mesh(mesh.vertices @ R.T + T, mesh.triangles, color or mesh.color)


def _rim_location(g: Geometry, angle_deg: float, side: int) -> Location:
    frame = Plane(origin=(g.x_in, 0, g.z_c), x_dir=(0, 0, -1), z_dir=(1, 0, 0))
    from build123d import Rot

    loc = frame.location * Rot(0, 0, angle_deg)
    if side < 0:
        loc = Location((0, 0, 0), (0, 0, 1), 180) * loc
    return loc


def hoop_band(g: Geometry, r0: float, r1: float, x0: float, x1: float, arc: float = 360.0, start: float = 0.0):
    """A band of the hoop (sheet, turf...) between radii r0..r1 and global x0..x1."""
    prof = [(r0, x0), (r1, x0), (r1, x1), (r0, x1)]
    solid = revolve_rz(prof, arc, start)
    frame = Plane(origin=(0, 0, g.z_c), x_dir=(0, 0, -1), z_dir=(1, 0, 0))
    return frame.location * solid


def stations(g: Geometry):
    """(name, part, colour) for the four stations, wheels and bolts."""
    body = station.body(g)
    keep = station.keeper(g)
    wheel = station.wheel_solid(g)
    rear = station.mirrored_rear
    half = Location((0, 0, 0), (0, 0, 1), 180)
    out = []
    for label, b, k, w in (
        ("right front", body, keep, wheel),
        ("right rear", rear(body), rear(keep), rear(wheel)),
    ):
        out += [(f"{label} body", b, "station"), (f"{label} keeper", k, "keeper"), (f"{label} wheel", w, "wheel")]
    lefts = []
    for name, part, col in out:
        lefts.append((name.replace("right", "left").replace("front", "FRONT").replace("rear", "front").replace("FRONT", "rear"), half * part, col))
    return out + lefts


def meshes(g: Geometry, coarse: bool = True, with_turf: bool = True, with_board: bool = True, cutaway: float | None = None):
    """Meshes of the whole wheel.  ``cutaway`` (degrees) leaves out the
    sheet and turf over that arc at the front so the inside shows."""
    p = g.p
    tol = 0.6 if coarse else 0.15
    seg = rim.segment(g)
    sv, st = render.tessellate(seg, tol, 0.5)
    seg_mesh = render.Mesh(sv, st, render.PALETTE["rim"])
    out: list[render.Mesh] = []
    n = p.rim.segments
    # rotate the rim so a joint sits at the bottom
    for side in (+1, -1):
        for k in range(n):
            out.append(_transform(seg_mesh, _rim_location(g, k * g.alpha + g.alpha / 2, side)))
    xs = p.hoop.width / 2
    arc, start = (360.0, 0.0) if cutaway is None else (360.0 - cutaway, 90.0 + cutaway / 2)
    sheet = hoop_band(g, g.R_s, g.R_s + p.sheet.thickness, -xs, xs, arc, start)
    out.append(render.mesh_of(sheet, render.PALETTE["sheet"], tol, 0.5))
    if with_turf and p.surface.thickness > 0:
        turf = hoop_band(g, g.R_s - p.surface.thickness, g.R_s - 0.05, -xs + 0.5, xs - 0.5, arc, start)
        out.append(render.mesh_of(turf, render.PALETTE["turf"], tol, 0.5))
    for name, part, col in stations(g):
        out.append(render.mesh_of(part, render.PALETTE[col], 0.3 if coarse else 0.08, 0.4))
    if with_board:
        b = p.base
        board = box(-b.board_width / 2, b.board_width / 2, -b.board_length / 2, b.board_length / 2, -b.board_thickness, 0.0)
        out.append(render.mesh_of(board, render.PALETTE["board"], 1.0, 0.5))
    return out


def splice_positions_deg(g: Geometry) -> list[float]:
    n = g.p.hoop.strip_count
    return [360.0 * k / n for k in range(n)]
