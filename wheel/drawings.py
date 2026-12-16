"""2D drawings: the rim section at a roller station, the board layout, and\nwhere to drill the pilot holes."""

from __future__ import annotations

import math
from pathlib import Path

from build123d import Plane, section
from PIL import Image, ImageDraw, ImageFont

from . import report, station
from .params import Geometry
from .rim import profile_zr

INK = (25, 25, 30)
COL = {
    "rim": (238, 140, 51),
    "station": (51, 140, 204),
    "keeper": (77, 173, 102),
    "wheel": (64, 71, 84),
    "sheet": (200, 200, 190),
    "turf": (102, 179, 77),
    "board": (214, 179, 128),
}


def _font(size):
    for name in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _section_polys(part, plane: Plane, to2d) -> list[list[tuple[float, float]]]:
    sk = section(part, section_by=plane)
    polys = []
    for f in sk.faces():
        for w in [f.outer_wire()] + list(f.inner_wires()):
            pts = []
            for e in w.edges():
                n = 2 if e.geom_type.name == "LINE" else 24
                pts += [to2d(v) for v in e.positions([i / n for i in range(n + 1)])]
            polys.append(pts)
    return polys


def rim_section(g: Geometry, path: Path, scale: float = 9.0) -> Path:
    """Cross-section through the right-front roller station, in the plane
    that contains the hoop axis direction and the wheel centre."""
    p = g.p
    th = g.theta
    u = (0.0, math.sin(th), -math.cos(th))  # radial, outward through the station
    t = (0.0, math.cos(th), math.sin(th))  # tangential
    plane = Plane(origin=(0, g.wheel_y, g.wheel_z), x_dir=(1, 0, 0), z_dir=t)

    def to2d(v):
        # (global x, radius from the hoop centre)
        return (v.X, (v.Y) * u[1] + (v.Z - g.z_c) * u[2])

    shapes = [
        ("station", station.body(g)),
        ("keeper", station.keeper(g)),
        ("wheel", station.wheel_solid(g)),
    ]
    xs0, xs1 = g.x_in - 40, g.x_in + 52
    rs0, rs1 = g.R_curb - 10, g.R_wheel_c + g.r_w + 8 + 30
    W = int((xs1 - xs0) * scale) + 420
    H = int((rs1 - rs0) * scale) + 40
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def px(x, r):
        # radius grows downward on the page (the bottom of the hoop is down)
        return (20 + (x - xs0) * scale, 20 + (r - rs0) * scale)

    def poly(pts, fill, outline=INK):
        d.polygon([px(*q) for q in pts], fill=fill, outline=outline)

    # sheet and turf (only up to the slot)
    tt = p.sheet.thickness
    poly([(xs0, g.R_s), (g.x_in + g.d, g.R_s), (g.x_in + g.d, g.R_s + tt), (xs0, g.R_s + tt)], COL["sheet"])
    if p.surface.thickness > 0:
        poly([(xs0, g.R_s - p.surface.thickness), (g.x_in + g.d, g.R_s - p.surface.thickness),
              (g.x_in + g.d, g.R_s + g.lip_r0), (g.x_in, g.R_s + g.lip_r0), (g.x_in, g.R_s), (xs0, g.R_s)], COL["turf"])
    poly([(g.x_in + z, g.R_s + r) for z, r in profile_zr(g)], COL["rim"])
    for name, part in shapes:
        for pts in _section_polys(part, plane, to2d):
            poly(pts, COL[name])
    # axle bolt and nut
    from .params import BOLT_HEAD_AF, BOLT_HEAD_H, NUT_H

    rw = g.R_wheel_c
    xc0 = g.x_in + g.z_cheek_in - g.cheek_t
    xp1 = g.x_in + g.z_cheek_out + g.plate_t
    grey = (150, 152, 158)
    hb = p.roller.bore / 2
    ha = BOLT_HEAD_AF / 2
    poly([(xc0 + 4 - BOLT_HEAD_H, rw - ha), (xc0 + 4, rw - ha), (xc0 + 4, rw + ha), (xc0 + 4 - BOLT_HEAD_H, rw + ha)], grey)
    poly([(xc0 + 4, rw - hb), (xp1 + NUT_H + 2.5, rw - hb), (xp1 + NUT_H + 2.5, rw + hb), (xc0 + 4, rw + hb)], grey)
    poly([(xp1, rw - ha), (xp1 + NUT_H, rw - ha), (xp1 + NUT_H, rw + ha), (xp1, rw + ha)], grey)

    f = _font(15)
    fb = _font(17)

    def label(x, r, text, ax, ar):
        X, Y = px(ax, ar)
        tx, ty = px(x, r)
        d.line([X, Y, tx, ty], fill=INK, width=1)
        d.text((tx + 4, ty - 9), text, fill=INK, font=f)

    right = xs1 + 2
    label(right, g.R_curb - 4, "curb cap (covers the turf edge)", g.x_in + g.cap_z1 - 1, g.R_curb + 0.5)
    label(right, g.R_s + 2, "rim arc (printed)", g.x_in + g.web_z1 - 0.5, g.R_s + 8)
    label(xs0 + 2, g.R_s - p.surface.thickness - 6, "turf or carpet", xs0 + 15, g.R_s - p.surface.thickness / 2)
    label(xs0 + 2, g.R_s + tt + 8, f"sheet ({p.sheet.thickness:g} mm) in the rim slot", xs0 + 20, g.R_s + tt / 2)
    label(right, g.R_track - 6, "hold-down finger (clear by %.1f mm)" % p.fit.keeper_gap, g.x_in + g.finger_z0 + 3, g.R_track - p.rim.track - p.fit.keeper_gap - 2)
    label(right, g.R_track + 4, "rolling track", g.x_in + g.z_ledge - 2, g.R_track - 0.5)
    label(right, g.R_wheel_c - 8, "keeper (outboard cheek)", g.x_in + g.z_cheek_out + 3, g.R_wheel_c - 15)
    label(xs0 + 2, g.R_wheel_c + 20, "station body", g.x_in + g.z_cheek_in - 3, g.R_wheel_c + 20)
    label(right, g.R_wheel_c + 6, "skate wheel on %g mm bolt" % p.roller.bore, g.x_in + g.z_wheel + 4, g.R_wheel_c + 14)
    label(right, g.R_wheel_c + 18, "nyloc nut", xp1 + NUT_H / 2, g.R_wheel_c + 5)
    label(xs0 + 2, g.R_wheel_c + 8, "bolt head in hex pocket", xc0 + 1, g.R_wheel_c + 5)
    d.text((20, H - 30), "Section through a roller station (outboard is to the right; the hoop centre is up)", fill=INK, font=fb)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def board_layout(g: Geometry, path: Path, scale: float = 0.75) -> Path:
    """Top view of the board with the station feet, rims and wheel positions."""
    p = g.p
    b = p.base
    W = int(b.board_width * scale) + 360
    H = int(b.board_length * scale) + 120
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    ox, oy = 60 + b.board_width * scale / 2, 50 + b.board_length * scale / 2

    def px(x, y):
        return (ox + x * scale, oy - y * scale)

    d.rectangle([px(-b.board_width / 2, b.board_length / 2), px(b.board_width / 2, -b.board_length / 2)], fill=COL["board"], outline=INK)
    # hoop footprint (rim outer edges, projected)
    xo = g.x_in + g.z_ledge
    d.rectangle([px(-xo, g.R_track), px(xo, -g.R_track)], outline=(120, 120, 120))
    d.line([px(0, b.board_length / 2), px(0, -b.board_length / 2)], fill=(150, 150, 150))
    d.line([px(-b.board_width / 2, 0), px(b.board_width / 2, 0)], fill=(150, 150, 150))
    f = _font(14)
    out = station.outline(g)
    y0 = min(q[0] for q in out)
    y1 = max(q[0] for q in out)
    xa = g.x_in + g.z_cheek_in - g.cheek_t
    xb = g.x_in + g.z_cheek_out + g.plate_t + g.foot_out
    for sx in (+1, -1):
        for sy in (+1, -1):
            xs = sorted([sx * xa, sx * xb])
            ys = sorted([sy * y0, sy * y1])
            d.rectangle([px(xs[0], ys[1]), px(xs[1], ys[0])], fill=COL["station"], outline=INK)
            cxl, cyl = px(sx * (xa + xb) / 2, sy * (y0 + y1) / 2)
            d.text((cxl - 5, cyl - 10), "A" if sx * sy > 0 else "B", fill="white", font=_font(18))
            tx, ty = px(sx * (xa + xb) / 2, sy * (y1 + 12))
            d.text((tx - 22, ty - 8), "tall end", fill=INK, font=_font(11))
            for (hx, hy) in station.screw_points(g):
                cx, cy = px(sx * hx, sy * hy)
                r = 3
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white", outline=INK)
    d.text((W - 290, 60), "Board, seen from above", fill=INK, font=_font(17))
    lines = [
        f"board {b.board_width:.0f} x {b.board_length:.0f} mm",
        "(the centre lines cross under the",
        " middle of the hoop)",
        "",
        "station feet (blue), A and B are",
        "mirror images; each:",
        f"  x {xa:.0f} to {xb:.0f} mm from centre",
        f"  y {y0:.0f} to {y1:.0f} mm from centre",
        "screw holes (white):",
    ] + [f"  x {hx:.0f}, y {hy:.0f} mm" for hx, hy in station.screw_points(g)] + [
        "(mirror these for the other three)",
        "",
        f"wheel centres: x {g.x_in + g.z_wheel:.0f}, y {g.wheel_y:.0f} mm",
        f"rims pass {b.floor_gap:.0f} mm above the board",
        "",
        "Grey box: footprint of the hoop.",
        "Screw the stations down here before",
        "the hoop goes on. If a rim then rubs",
        "a keeper, loosen that station,",
        "nudge it and screw it down again.",
    ]
    for i, s in enumerate(lines):
        d.text((W - 290, 95 + i * 20), s, fill=INK, font=f)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def _inch(mm: float) -> str:
    """``mm`` in inches, to the nearest 1/16, as a tape measure reads it."""
    n = round(mm / 25.4 * 16)
    whole, frac = divmod(n, 16)
    if not frac:
        return f'{whole}"'
    g = math.gcd(frac, 16)
    return f'{whole} {frac // g}/{16 // g}"'


def _dim(d, a, b, label, font, side=(0, 0), col=INK):
    """Dimension line from pixel ``a`` to ``b`` with arrowheads, and
    ``label`` centred beside it, nudged by ``side`` pixels."""
    d.line([a, b], fill=col, width=1)
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    for (px_, py_), s in ((a, 1), (b, -1)):
        tip = (px_, py_)
        back = (px_ + s * ux * 9, py_ + s * uy * 9)
        d.polygon([tip, (back[0] - uy * 4, back[1] + ux * 4), (back[0] + uy * 4, back[1] - ux * 4)], fill=col)
    mx, my = (ax + bx) / 2 + side[0], (ay + by) / 2 + side[1]
    w = d.textlength(label, font=font)
    d.rectangle([mx - w / 2 - 3, my - 9, mx + w / 2 + 3, my + 9], fill="white")
    d.text((mx - w / 2, my - 8), label, fill=col, font=font)


def _dashed(d, a, b, col, dash=8, gap=5):
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    s = 0.0
    while s < L:
        e = min(s + dash, L)
        d.line([(ax + (bx - ax) * s / L, ay + (by - ay) * s / L), (ax + (bx - ax) * e / L, ay + (by - ay) * e / L)], fill=col, width=2)
        s = e + gap


def pilot_holes(g: Geometry, path: Path, scale: float = 0.62) -> Path:
    """Top view of the board with every screw hole dimensioned from the
    nearest edges, so the holes can be marked with a tape measure alone."""
    b = g.p.base
    Wb, Lb = b.board_width, b.board_length
    pts = station.screw_points(g)
    hx = abs(pts[0][0])
    ys = sorted(abs(y) for _, y in pts)  # inner, outer row
    side = Wb / 2 - hx  # long edge to the hole lines
    ends = [Lb / 2 - y for y in reversed(ys)]  # end to the near row, then the far row

    left, top = 340, 110
    W = int(Wb * scale) + left + 500
    H = int(Lb * scale) + top + 70
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def px(x, y):  # board coordinates: x from the left edge, y from the top end
        return (left + x * scale, top + y * scale)

    f, fs, fb = _font(15), _font(13), _font(19)
    pencil = (110, 110, 120)
    d.rectangle([px(0, 0), px(Wb, Lb)], fill=COL["board"], outline=INK, width=2)

    # station feet, faint, for context
    out = station.outline(g)
    y0 = min(q[0] for q in out)
    y1 = max(q[0] for q in out)
    xa = g.x_in + g.z_cheek_in - g.cheek_t
    xb = g.x_in + g.z_cheek_out + g.plate_t + g.foot_out
    foot = (186, 208, 226)
    for sx in (+1, -1):
        for sy in (+1, -1):
            xs = sorted([Wb / 2 + sx * xa, Wb / 2 + sx * xb])
            yy = sorted([Lb / 2 - sy * y0, Lb / 2 - sy * y1])
            d.rectangle([px(xs[0], yy[0]), px(xs[1], yy[1])], fill=foot)

    # pencil lines: two along the board, four across it
    xl = [side, Wb - side]
    yl = [ends[0], ends[1], Lb - ends[1], Lb - ends[0]]
    for x in xl:
        _dashed(d, px(x, 0), px(x, Lb), pencil)
    for y in yl:
        _dashed(d, px(0, y), px(Wb, y), pencil)
    for x in xl:
        for y in yl:
            cx, cy = px(x, y)
            r = 5
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white", outline=INK, width=2)

    def lab(mm):
        return f"{mm:.0f} mm ({_inch(mm)})"

    # across the width, above the board: each side, and the check between
    yd = top - 30
    for x0, x1 in ((0, xl[0]), (xl[1], Wb)):
        _dim(d, (px(x0, 0)[0], yd), (px(x1, 0)[0], yd), lab(side), fs, side=(0, -16))
    _dim(d, (px(xl[0], 0)[0], yd), (px(xl[1], 0)[0], yd), f"check: {lab(xl[1] - xl[0])}", fs, side=(0, -16), col=pencil)
    for x in (0, xl[0], xl[1], Wb):
        d.line([(px(x, 0)[0], yd - 6), (px(x, 0)[0], px(x, 0)[1] - 2)], fill=INK)

    # along the length, left of the board: from each end to its two rows
    for k, e in enumerate(ends):
        xd = left - 85 - 165 * k
        for y_end, y_row in ((0, e), (Lb, Lb - e)):
            _dim(d, (xd, px(0, y_end)[1]), (xd, px(0, y_row)[1]), lab(e), fs)
            d.line([(xd - 6, px(0, y_row)[1]), (px(0, y_row)[0] - 2, px(0, y_row)[1])], fill=INK)
        d.line([(xd - 6, px(0, 0)[1]), (px(0, 0)[0], px(0, 0)[1])], fill=INK)
        d.line([(xd - 6, px(0, Lb)[1]), (px(0, Lb)[0], px(0, Lb)[1])], fill=INK)
    # check across the middle, right of the board
    xc = px(Wb, 0)[0] + 30
    _dim(d, (xc, px(0, yl[1])[1]), (xc, px(0, yl[2])[1]), f"check: {lab(yl[2] - yl[1])}", fs, side=(0, 0), col=pencil)
    for y in yl[1:3]:
        d.line([(px(Wb, y)[0] + 2, px(0, y)[1]), (xc + 6, px(0, y)[1])], fill=pencil)

    c = report.screw_choice(g)
    depth = round(c[1] - g.foot_t) if c else round(0.75 * b.board_thickness)
    tx = xc + 95
    d.text((20, 20), "Pilot holes, seen from above (either end of the board can be the top)", fill=INK, font=fb)
    lines = [
        "Measure every line from the edges:",
        "",
        f"1. Along the board, {lab(side)}",
        "   in from each long side.",
        f"2. Across the board, {lab(ends[0])}",
        f"   and {lab(ends[1])} in from",
        "   each end.",
        "",
        "The 8 crossings (white) are the",
        "screw holes, 2 per station. The",
        "blue patches show where the",
        "station feet will sit.",
        "",
        "The grey 'check' sizes should",
        "come out right by themselves;",
        "if they don't, measure again.",
        "",
        "Drill each hole with a 1/8\" (3 mm)",
        "bit, or 9/64\" (3.5 mm) in birch or",
        f"other hardwood ply, about {depth} mm",
        "deep: flag the bit with tape so it",
        "doesn't come out of the bottom.",
    ]
    for i, s in enumerate(lines):
        d.text((tx, top + 10 + i * 21), s, fill=INK, font=f)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path
