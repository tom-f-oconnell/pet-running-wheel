"""out/report.md: shopping list, cut list, plates and the design checks."""

from __future__ import annotations

import math
from pathlib import Path

from . import station
from .params import Geometry


def _fmt_h(s):
    if s is None:
        return "?"
    h = s / 3600
    return f"{h:.1f} h"


def _in(mm):
    return mm / 25.4


def screw_choice(g: Geometry) -> tuple[float, float] | None:
    """The shortest stock wood screw that reaches 3/4 of the way into the
    board without coming out of the bottom.

    Returns:
        (length in inches, length in mm), or None if no stock length fits.
    """
    need = g.foot_t + 0.75 * g.p.base.board_thickness
    max_len = g.foot_t + g.p.base.board_thickness - 1.5
    for inch, mm in ((0.5, 12.7), (0.625, 15.9), (0.75, 19.05), (0.875, 22.2), (1.0, 25.4), (1.25, 31.75)):
        if need <= mm <= max_len:
            return inch, mm
    return None


def screw_length(g: Geometry) -> str:
    c = screw_choice(g)
    if c is not None:
        return f'#8 x {c[0]:g}" (about {c[1]:.0f} mm) pan-head wood screws'
    need = g.foot_t + 0.75 * g.p.base.board_thickness
    max_len = g.foot_t + g.p.base.board_thickness - 1.5
    return f"#8 pan-head wood screws, {need:.0f} to {max_len:.0f} mm long"


def _plate_table(a, pls, sliced):
    hdr = "| Plate | " + " | ".join(f"{k} ({v.get('filament', '')})" for k, v in sliced.items() if "plates" in v) + " |"
    a(hdr)
    a("|---" * (1 + sum(1 for v in sliced.values() if "plates" in v)) + "|")
    tot = {k: [0.0, 0.0] for k in sliced}
    for pl in pls:
        row = f"| {pl.name} |"
        for k, v in sliced.items():
            if "plates" not in v:
                continue
            r = v["plates"].get(pl.name, {})
            row += f" {_fmt_h(r.get('time_s'))}, {r.get('filament_g') or 0:.0f} g |"
            tot[k][0] += r.get("time_s") or 0
            tot[k][1] += r.get("filament_g") or 0
        a(row)
    row = "| **total** |"
    for k, v in sliced.items():
        if "plates" in v:
            row += f" **{_fmt_h(tot[k][0])}, {tot[k][1]:.0f} g** |"
    a(row)
    a("")


def write(g: Geometry, items, pls, res, results, sliced, out: Path, flat=()) -> Path:
    """Write ``out/report.md``.  ``flat`` are the plates of the flat arcs,
    an alternative to the rim plates in ``pls``."""
    p = g.p
    h = p.hoop
    sp = res["section"]
    m = res["masses"]
    L = []
    a = L.append
    a("# Cat running wheel: build report\n")
    a("Generated from `params.toml` by `make`. Every number below follows from the parameters.\n")
    a("## Size\n")
    a("| | mm | in |\n|---|---|---|")
    rows = [
        ("Running surface diameter (top of turf)", g.running_diameter),
        ("Sheet inside diameter", 2 * g.R_s),
        ("Hoop outside diameter (rims)", g.hoop_outer_diameter),
        ("Track width (sheet strip width)", h.width),
        ("Overall height above the board", g.z_c + g.R_track),
        ("Hoop width over the rims", 2 * (g.x_in + g.z_ledge)),
        ("Base board", None),
    ]
    for name, v in rows:
        if v is None:
            a(f"| {name} | {p.base.board_width:.0f} x {p.base.board_length:.0f} | {_in(p.base.board_width):.0f} x {_in(p.base.board_length):.0f} |")
        else:
            a(f"| {name} | {v:.0f} | {_in(v):.1f} |")
    a("")
    a(f"Hoop mass about {m['hoop']:.1f} kg (sheet {m['sheet']:.1f}, turf {m['turf']:.1f}, rims {m['rims']:.1f}); "
      f"whole wheel with the board about {res['total_mass_kg']:.0f} kg.\n")

    a("## Shopping list\n")
    n_strips = h.strip_count
    a("| Qty | Item | Notes |\n|---|---|---|")
    a(f"| 1 | {p.sheet.name} sheet, 4 x 8 ft | Running surface. You need {n_strips} strips of {h.width:.0f} x {h.strip_length:.0f} mm plus {n_strips} splice plates; a 4 x 8 ft panel gives 8 strips. |")
    a(f"| 1 | Plywood, {p.base.board_width:.0f} x {p.base.board_length:.0f} mm (2 x 4 ft \"project panel\"), {p.base.board_thickness:.0f} mm or thicker | Base. Heavier is steadier. |")
    a(f"| 4 (+spares) | Inline skate wheels {p.roller.diameter:.0f} mm x {p.roller.width:.0f} mm with 608 bearings and spacers (the tube between a wheel's two bearings) | Sold in packs of 4 or 8. Any wheel {p.roller.diameter - 8:.0f} to {p.roller.diameter + 8:.0f} mm works: set `roller.diameter` and rebuild. |")
    a("| 4 | Hex bolt M8 x 45 or 50 (or 5/16 in x 2 in) | Wheel axles. The head sits in a hex pocket. Longer bolts may have too little thread for the nut to tighten. |")
    a("| 4 | Nyloc nut M8 (or 5/16 in) | |")
    a(f"| 8 | {screw_length(g)} | Two per station into the board. |")
    turf_len = 2 * math.pi * g.R_s  # its backing lies on the sheet
    a(f"| 1 | Low-pile artificial turf or needle-punch carpet, {p.surface.thickness:.0f} mm thick, {h.width:.0f} mm x {turf_len / 1000:.2f} m (in one to three pieces) | A 2 x 12 ft runner cut in half lengthwise only just covers the hoop in one piece. In pieces, cut the last one long and trim it to fit. |")
    a("| 1 | Adhesive for the turf: contact cement, or double-sided carpet tape | See the README. |")
    a(f"| 1 | 3M VHB tape 25 mm (or polyurethane construction adhesive) | {n_strips} splice plates at the sheet joints. |")
    a("")

    a("## Cut list (sheet)\n")
    splice_w = h.width - 2 * g.d - 4.0
    a(f"* {n_strips} strips {h.width:.0f} x {h.strip_length:.0f} mm (cut across a 4 x 8 ft panel, the 4 ft panel width is the strip length).")
    a(f"* {n_strips} splice plates {splice_w:.0f} x 120 mm from a spare strip.")
    a(f"* The sheet goes {g.d:.0f} mm into each rim, so keep the strip edges straight: ±1 mm over the length is fine.")
    if h.joint_gap > 0:
        a(f"* Joints: leave about {h.joint_gap:.0f} mm between strip ends; the splice plate covers it.\n")
    else:
        a("* Joints: butt the strip ends together; the splice plate covers the joint.\n")

    a("## Printed parts\n")
    counts = {}
    for pl in pls:
        for k, _, _ in pl.placements:
            counts[k] = counts.get(k, 0) + 1
    for pl in flat:
        for k, _, _ in pl.placements:
            if k.endswith("_flat"):
                counts[k] = counts.get(k, 0) + 1
    purpose = {
        "rim_segment": f"rim arcs, {p.rim.segments - 1 if p.fit.joint_taper > 0 else p.rim.segments} per rim",
        "rim_segment_closing": "the arc that closes each rim: its socket is straight, not tapered",
        "station_body_A": "right-front and left-rear station bodies",
        "station_body_B": "right-rear and left-front station bodies",
        "station_keeper_A": "keepers for the A bodies",
        "station_keeper_B": "keepers for the B bodies",
        "fit_test": "plate 0, print first: checks the dovetail and slot fit",
        "rim_segment_flat": "instead of `rim_segment`: the same arc, printed lying flat",
        "rim_segment_closing_flat": "instead of `rim_segment_closing`, printed lying flat",
        "fit_test_flat": "instead of `fit_test`, for the flat arcs",
    }
    a("| Part | Qty | What for | Volume (cm3, solid) |\n|---|---|---|---|")
    for k, it in items.items():
        a(f"| `{k}` | {counts.get(k, 0)} | {purpose.get(k, '')} | {it.part.volume / 1000:.1f} |")
    a("")
    a("STL and STEP files of each part, already turned the way it prints, are in `out/stl` and `out/step`.\n")

    a("## Print plates\n")
    if p.print.nozzle == 0.6:
        prof = "the *Original Prusa i3 MK3S & MK3S+ 0.6 nozzle* printer, *0.40mm DRAFT @0.6 nozzle MK3* and your PETG"
    else:
        prof = "the *Original Prusa i3 MK3S & MK3S+* printer, *0.30mm DRAFT @MK3* and your PETG"
    a("Open the `.3mf` files in `out/plates/` in PrusaSlicer; each part is already placed. Pick "
      f"{prof}, then slice. The plates set a 4 mm brim, a rear seam and 45 mm/s outer walls on the tall arcs; "
      "everything else is your profile.\n")
    for pl in pls:
        a(f"* `{pl.name}.3mf`: {pl.title}")
    a("")
    if sliced:
        a("Estimates from PrusaSlicer (Prusa's own profiles):\n")
        _plate_table(a, pls, sliced)
    else:
        a("(PrusaSlicer was not found, so there are no time estimates.)\n")
    if flat:
        a("### Flat arcs (stronger)\n")
        a("Instead of plates 0, 1 and 2, the arcs can print lying flat on their inboard face. The layers then run "
          "around the hoop, so bending of the ring and the dovetail necks pull along the printed lines rather than "
          "across the bonds between layers. The plates turn on supports from the bed for these objects (under the "
          "curb and the inner tongues), but not under the web's bridges. Plate 3 (stations) is the same either way. "
          "Flat and upright arcs fit together.\n")
        for pl in flat:
            a(f"* `{pl.name}.3mf`: {pl.title}")
        a("")
        if sliced:
            _plate_table(a, list(flat), sliced)

    a("## Where things go\n")
    out_l = station.outline(g)
    y0 = min(q[0] for q in out_l)
    y1 = max(q[0] for q in out_l)
    a(f"Coordinates from the centre of the board, x across the wheel, y along it (mm). Picture: `board_layout.png`.\n")
    a(f"* Wheel centres: x = ±{g.x_in + g.z_wheel:.0f}, y = ±{g.wheel_y:.0f}, {g.wheel_z:.0f} above the board "
      f"({p.base.roller_angle:g} degrees either side of the bottom of the hoop).")
    a(f"* Station feet: x = ±{g.x_in + g.z_cheek_in - g.cheek_t:.0f} to ±{g.x_in + g.z_cheek_out + g.plate_t + g.foot_out:.0f}, y = ±{y0:.0f} to ±{y1:.0f}.")
    sp_pts = station.screw_points(g)
    a("* Screw holes: " + ", ".join(f"(±{x:.0f}, ±{y:.0f})" for x, y in sp_pts) + ".")
    a(f"* Hoop axis {g.z_c:.0f} mm above the board; rims pass {p.base.floor_gap:.0f} mm above it.\n")

    a("## Rim section\n")
    a(f"Area {sp['area']:.0f} mm2, second moment {sp['I']:.0f} mm4 (ring bending), "
      f"slot {p.sheet.thickness + 2 * p.fit.slot_clearance:.2f} mm wide and {g.d:.0f} mm deep, "
      f"track {g.z_ledge:.1f} mm wide at {g.R_track:.0f} mm radius, curb {-g.curb_r:.1f} mm above the sheet "
      f"({p.rim.curb_above_surface:.1f} mm above the turf). Picture: `rim_section.png`.\n")

    a("## Loads and stiffness\n")
    a(f"Cat {p.cat.mass:g} kg; running peak {p.cat.dynamic_factor:g} x body weight with {p.cat.rim_share * 100:.0f} % on one rim; "
      f"printed plastic E = {p.print.modulus:.0f} MPa; sheet E = {p.sheet.modulus:.0f} MPa.\n")
    a("| | |\n|---|---|")
    rows = [
        ("Hoop dip under a standing cat", f"{res['ring_defl_static_mm']:.1f} mm"),
        ("Hoop dip at the running peak", f"{res['ring_defl_peak_mm']:.1f} mm"),
        ("Sheet dip under a pair of paws (peak / standing)", f"{res['sheet_defl_peak_mm']:.1f} / {res['sheet_defl_static_mm']:.1f} mm"),
        ("Hoop out of round from its own weight (top sags)", f"{res['ring_sag_top_mm']:.0f} mm, does not change as it turns"),
        ("Rim bending stress at the peak", f"{res['ring_stress_MPa']:.1f} MPa"),
        ("Dovetail neck stress at the peak (outer / inner)", f"{res['joint_stress_outer_MPa']:.1f} / {res['joint_stress_inner_MPa']:.1f} MPa"),
        ("Load per wheel (standing / peak)", f"{res['wheel_load_static_N']:.0f} / {res['wheel_load_peak_N']:.0f} N"),
        ("Wheel speed with the cat at 3 m/s", f"{res['wheel_rpm_3ms']:.0f} rpm (608 bearings are rated for over 10 000)"),
        ("Sideways push that would roll the hoop off its wheels without keepers", f"{res['roll_off_force_N']:.0f} N"),
        ("Sideways push at the top that tips the whole wheel over", f"{res['tip_side_force_N']:.0f} N (about {res['tip_side_force_N'] / 9.81:.1f} kg)"),
        ("Load on each keeper finger just before that", f"{res['keeper_load_at_tip_N']:.0f} N"),
    ]
    for k, v in rows:
        a(f"| {k} | {v} |")
    a("")
    a("## Design checks\n")
    a("| Check | Result | Detail |\n|---|---|---|")
    for name, ok, detail in results:
        a(f"| {name} | {'pass' if ok else '**FAIL**'} | {detail} |")
    a("")
    path = out / "report.md"
    path.write_text("\n".join(L))
    return path
