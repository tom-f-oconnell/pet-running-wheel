"""Print orientation and bed layout.

Plates for an Original Prusa MK3S (250 x 210 x 210 mm):

0. two short test arcs (print first, under an hour);
1. 20 rim arcs (one rim) standing on end, plus two station keepers;
2. the same for the other rim;
3. the four station bodies.

Rim arcs print standing on their socket end.  That is what lets a whole rim
fit on one plate (lying flat, an arc covers so much of the bed that the two
rims take about ten plates).  The arcs all lean the same way, so they nest
closer than their bounding boxes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Location, Rot

from . import rim, station
from .geom import to_print
from .params import Geometry

MARGIN = 4.0


@dataclass
class Item:
    key: str  # unique part name (one STL each)
    part: object  # oriented for printing, base on z=0, centred on the origin
    color: str
    settings: dict = field(default_factory=dict)


@dataclass
class Plate:
    name: str
    title: str
    placements: list[tuple[str, float, float]] = field(default_factory=list)  # key, x, y


def oriented_parts(g: Geometry) -> dict[str, Item]:
    seg = rim.segment(g)
    body_a = station.body(g)
    keep_a = station.keeper(g)
    tall = {"brim_width": "4", "seam_position": "rear", "external_perimeter_speed": "45"}
    items = {
        "rim_segment": Item("rim_segment", to_print(seg, (0, 1, 0)), "rim", tall),
        "station_body_A": Item("station_body_A", to_print(body_a, (1, 0, 0), 90), "station"),
        "station_body_B": Item("station_body_B", to_print(station.mirrored_rear(body_a), (1, 0, 0), 90), "station"),
        "station_keeper_A": Item("station_keeper_A", to_print(keep_a, (-1, 0, 0), 90), "keeper"),
        "station_keeper_B": Item("station_keeper_B", to_print(station.mirrored_rear(keep_a), (-1, 0, 0), 90), "keeper"),
        "fit_test": Item("fit_test", to_print(rim.fit_test(g), (0, 1, 0)), "test", {"brim_width": "4"}),
    }
    return items


def _size(part):
    bb = part.bounding_box()
    return bb.size.X, bb.size.Y, bb.size.Z


def plates(g: Geometry, items: dict[str, Item], bed=(250.0, 210.0)) -> list[Plate]:
    bx, by = bed
    seg = items["rim_segment"].part
    sx, sy, _ = _size(seg)
    radial = g.r_track - g.curb_r  # footprint of an arc's foot, across the arc
    lean = sx - radial
    gap_x, gap_y = 5.0, 8.0
    n = g.p.rim.segments
    cols = max(1, int((bx - 2 * MARGIN - lean + gap_x) // (radial + gap_x)))
    rows = math.ceil(n / cols)
    pitch_x = radial + gap_x
    pitch_y = sy + gap_y
    width = (cols - 1) * pitch_x + sx
    height = (rows - 1) * pitch_y + sy
    x0 = (bx - width) / 2 + sx / 2
    y0 = MARGIN + sy / 2

    kx, ky, _ = _size(items["station_keeper_A"].part)
    out = []
    for r_i, keepers in enumerate((("station_keeper_A", "station_keeper_B"), ("station_keeper_A", "station_keeper_B"))):
        pl = Plate(f"plate_{r_i + 1}_rim_{'AB'[r_i]}", f"Plate {r_i + 1}: rim {'AB'[r_i]} ({n} arcs) and two keepers")
        k = 0
        for r in range(rows):
            for c in range(cols):
                if k >= n:
                    break
                pl.placements.append(("rim_segment", x0 + c * pitch_x, y0 + r * pitch_y))
                k += 1
        yk = y0 + height - sy / 2 + 6.0 + ky / 2
        for j, key in enumerate(keepers):
            pl.placements.append((key, bx / 2 + (j - 0.5) * (kx + 6.0), yk))
        out.append(pl)

    bxs, bys, _ = _size(items["station_body_A"].part)
    pl = Plate("plate_3_stations", "Plate 3: four station bodies")
    gx = (bx - 2 * bxs - 6.0) / 2 + bxs / 2
    gy = (by - 2 * bys - 6.0) / 2 + bys / 2
    for j, key in enumerate(("station_body_A", "station_body_A", "station_body_B", "station_body_B")):
        pl.placements.append((key, gx + (j % 2) * (bxs + 6.0), gy + (j // 2) * (bys + 6.0)))
    out.append(pl)
    fx, fy, _ = _size(items["fit_test"].part)
    pl = Plate("plate_0_fit_test", "Plate 0 (print first, under an hour): two short test arcs")
    for j in range(2):
        pl.placements.append(("fit_test", bx / 2 + (j - 0.5) * (fx + 12.0), by / 2))
    out.insert(0, pl)
    return out


def placed(items: dict[str, Item], key: str, x: float, y: float):
    return Location((x, y, 0)) * items[key].part


def check(g: Geometry, items: dict[str, Item], pls: list[Plate], bed=(250.0, 210.0, 210.0)) -> list[tuple[str, bool, str]]:
    """Every part inside the bed and no two parts closer than 2 mm."""
    res = []
    for pl in pls:
        parts = [placed(items, k, x, y) for k, x, y in pl.placements]
        ok_bed = True
        worst = ""
        for prt in parts:
            bb = prt.bounding_box()
            if bb.min.X < 0.5 or bb.min.Y < 0.5 or bb.max.X > bed[0] - 0.5 or bb.max.Y > bed[1] - 0.5 or bb.max.Z > bed[2] - 1.0:
                ok_bed = False
                worst = f"part reaches x {bb.min.X:.1f}..{bb.max.X:.1f}, y {bb.min.Y:.1f}..{bb.max.Y:.1f}, z {bb.max.Z:.1f}"
        res.append((f"{pl.name}: every part within the bed", ok_bed, worst or "ok"))
        dmin = 1e9
        for i in range(len(parts)):
            bi = parts[i].bounding_box()
            for j in range(i + 1, len(parts)):
                bj = parts[j].bounding_box()
                if bi.max.X + 3 < bj.min.X or bj.max.X + 3 < bi.min.X or bi.max.Y + 3 < bj.min.Y or bj.max.Y + 3 < bi.min.Y:
                    continue
                dmin = min(dmin, parts[i].distance_to(parts[j]))
        res.append((f"{pl.name}: parts at least 2 mm apart", dmin >= 2.0, f"closest {dmin:.1f} mm" if dmin < 1e8 else "well apart"))
    return res
