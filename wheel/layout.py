"""Print orientation and bed layout.

Plates for an Original Prusa MK3S (250 x 210 x 210 mm):

0. two short test arcs (print first, under an hour);
1. 20 rim arcs (one rim, one of them its closing arc) standing on end, plus
   two station keepers;
2. the same for the other rim;
3. the four station bodies.

Rim arcs print standing on their socket end.  That is what lets a whole rim
fit on one plate (lying flat, an arc covers so much of the bed that the two
rims take about ten plates).  The arcs all lean the same way, so they nest
closer than their bounding boxes.

The flat set (``flat_plates``) prints the arcs lying on their inboard face
instead, nested one inside the next.  Its layers run around the hoop, so the
ring's bending and the dovetail necks no longer load the bonds between
layers, but it takes several plates, and supports under the inner tenons.  The
stations come from plate 3 either way.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Location, Rot

from . import rim, station
from .geom import to_print
from .params import Geometry

MARGIN = 4.0
#: Per-object settings for flat arcs: support from the bed under the inner
#: tenons, but none under the web's bridges.
SUPPORTS = {
    "support_material": "1",
    "support_material_auto": "1",
    "support_material_buildplate_only": "1",
    "dont_support_bridges": "1",
    "support_material_style": "snug",
    "raft_first_layer_expansion": "1",
}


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
        # flat: mid-arc toward +y, so the arcs nest along y
        "rim_segment_flat": Item("rim_segment_flat", to_print(rim.segment(g, flat=True), (0, 0, 1), 90 - g.alpha / 2), "rim", SUPPORTS),
        "fit_test_flat": Item("fit_test_flat", to_print(rim.fit_test(g, flat=True), (0, 0, 1), 90), "test", SUPPORTS),
    }
    if has_closing(g):
        items["rim_segment_closing"] = Item("rim_segment_closing", to_print(rim.segment(g, closing=True), (0, 1, 0)), "rim", tall)
        items["rim_segment_closing_flat"] = Item(
            "rim_segment_closing_flat", to_print(rim.segment(g, flat=True, closing=True), (0, 0, 1), 90 - g.alpha / 2), "rim", SUPPORTS
        )
    return items


def has_closing(g: Geometry) -> bool:
    """Whether each rim needs a closing arc (only with tapered dovetails)."""
    return g.p.fit.joint_taper > 0


def _arc_keys(g: Geometry, n: int, n_closing: int, flat: bool = False) -> list[str]:
    """Keys for ``n`` arcs, the last ``n_closing`` of them closing arcs."""
    sfx = "_flat" if flat else ""
    if not has_closing(g):
        n_closing = 0
    return [f"rim_segment{sfx}"] * (n - n_closing) + [f"rim_segment_closing{sfx}"] * n_closing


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
    keys = _arc_keys(g, n, 1)
    for r_i, keepers in enumerate((("station_keeper_A", "station_keeper_B"), ("station_keeper_A", "station_keeper_B"))):
        pl = Plate(f"plate_{r_i + 1}_rim_{'AB'[r_i]}", f"Plate {r_i + 1}: rim {'AB'[r_i]} ({n} arcs) and two keepers")
        k = 0
        for r in range(rows):
            for c in range(cols):
                if k >= n:
                    break
                pl.placements.append((keys[k], x0 + c * pitch_x, y0 + r * pitch_y))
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


def flat_plates(g: Geometry, items: dict[str, Item], bed=(250.0, 210.0)) -> list[Plate]:
    """Plates for the flat arcs: a flat fit test, the arcs of both rims
    nested along y, then the four keepers (plate 3 has the stations)."""
    bx, by = bed
    seg = items["rim_segment_flat"].part
    _, sy, _ = _size(seg)
    radial = g.r_track - g.curb_r
    # neighbours are only (pitch * cos) apart, across the arc, at its ends
    ends = math.radians(g.alpha / 2 + math.degrees(g.end_block_len / (g.R_s + g.r_track)))
    pitch = (radial + 3.0) / math.cos(ends)
    per = max(1, int((by - 2 * MARGIN - sy) // pitch) + 1)
    n = 2 * g.p.rim.segments
    n_pl = math.ceil(n / per)
    out = []
    fx, _, _ = _size(items["fit_test_flat"].part)
    pl = Plate("plate_flat_0_fit_test", "Flat plate 0 (print first, under an hour): two short flat test arcs")
    for j in range(2):
        pl.placements.append(("fit_test_flat", bx / 2 + (j - 0.5) * (fx + 12.0), by / 2))
    out.append(pl)
    keys = _arc_keys(g, n, 2, flat=True)
    left = n
    for i in range(n_pl):
        k = min(per, left)
        left -= k
        pl = Plate(f"plate_flat_{i + 1}_arcs", f"Flat plate {i + 1} of {n_pl}: {k} rim arcs, lying flat")
        y0 = (by - ((k - 1) * pitch + sy)) / 2 + sy / 2
        for j in range(k):
            pl.placements.append((keys[n - left - k + j], bx / 2, y0 + j * pitch))
        out.append(pl)
    kx, ky, _ = _size(items["station_keeper_A"].part)
    pl = Plate(f"plate_flat_{n_pl + 1}_keepers", f"Flat plate {n_pl + 1}: the four keepers")
    for j, key in enumerate(("station_keeper_A", "station_keeper_A", "station_keeper_B", "station_keeper_B")):
        pl.placements.append((key, bx / 2 + (j % 2 - 0.5) * (kx + 6.0), by / 2 + (j // 2 - 0.5) * (ky + 6.0)))
    out.append(pl)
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
