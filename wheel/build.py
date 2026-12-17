"""Build everything: parts, print plates, pictures and the report.

    python -m wheel.build [--params params.toml] [--set section.key=value ...]
                          [--no-previews] [--no-slice] [--out out]
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
import time
from pathlib import Path

from build123d import Location, Rot, export_step, export_stl
from cad_build import threemf

from . import analysis, assembly, checks, drawings, layout, render, rim, slicer, station
from .params import Geometry, load

ROOT = Path(__file__).resolve().parent.parent

PRINT_PROFILES = {
    0.6: [
        ("0.40mm DRAFT @0.6 nozzle MK3", "Generic PETG", "Original Prusa i3 MK3S & MK3S+ 0.6 nozzle"),
        ("0.35mm SPEED @0.6 nozzle MK3", "Generic PETG", "Original Prusa i3 MK3S & MK3S+ 0.6 nozzle"),
    ],
    0.4: [
        ("0.30mm DRAFT @MK3", "Prusament PETG", "Original Prusa i3 MK3S & MK3S+"),
        ("0.20mm SPEED @MK3", "Prusament PETG", "Original Prusa i3 MK3S & MK3S+"),
    ],
}


def log(msg):
    print(msg, flush=True)


def export_parts(items, out: Path):
    (out / "stl").mkdir(parents=True, exist_ok=True)
    (out / "step").mkdir(parents=True, exist_ok=True)
    for key, it in items.items():
        export_stl(it.part, str(out / "stl" / f"{key}.stl"), tolerance=0.02, angular_tolerance=0.15)
        export_step(it.part, str(out / "step" / f"{key}.step"))


def write_plates(items, pls, out: Path):
    meshes = {k: render.tessellate(it.part, 0.02, 0.15) for k, it in items.items()}
    files = []
    for pl in pls:
        objs = []
        for key in dict.fromkeys(k for k, _, _ in pl.placements):
            v, t = meshes[key]
            pos = [(x, y) for k, x, y in pl.placements if k == key]
            objs.append(threemf.PlateObject(key, v, t, pos, items[key].settings))
        files.append(threemf.write(out / "plates" / f"{pl.name}.3mf", objs))
    return files


def slice_plates(files, out: Path, nozzle: float = 0.6):
    found = slicer.find()
    if not found:
        return None
    results = {}
    for prof, fil, printer in PRINT_PROFILES[nozzle]:
        try:
            cfg = slicer.config(found, printer, prof, fil)
        except KeyError as e:  # profile missing from this PrusaSlicer version
            results[prof] = {"error": f"profile not found: {e}"}
            continue
        ini = slicer.write_ini(cfg, out / ".slice.ini")
        per = {}
        for f in files:
            r = slicer.slice_3mf(found, ini, f, out / ".slice.gcode")
            per[f.stem] = {k: r.get(k) for k in ("ok", "time_s", "time_text", "filament_g")}
            if not r["ok"]:
                per[f.stem]["log"] = r["log"][-600:]
        results[prof] = {"printer": printer, "filament": fil, "plates": per}
    for tmp in (out / ".slice.ini", out / ".slice.gcode", out / ".slicer_defaults.ini"):
        tmp.unlink(missing_ok=True)
    return results


def previews(g, items, pls, out: Path):
    made = []
    pal = render.PALETTE
    ms = assembly.meshes(g)
    img = render.render(ms, view_dir=(-1.0, -1.35, -0.55), size=(1100, 950))
    made.append(render.save(img, out / "preview_wheel.png"))
    img = render.render(ms, view_dir=(0.0, -1.0, -0.05), size=(1100, 950))
    made.append(render.save(img, out / "preview_wheel_side.png"))

    th = math.degrees(g.theta)
    seg = rim.segment(g)
    near = [render.mesh_of(rim.placed(seg, g, a, +1), pal["rim"], 0.08, 0.25) for a in (th - g.alpha * 1.5, th - g.alpha * 0.5, th + g.alpha * 0.5)]
    p = g.p
    sheet = assembly.hoop_band(g, g.R_s, g.R_s + p.sheet.thickness, 30, p.hoop.width / 2, 56, th - 28)
    near.append(render.mesh_of(sheet, pal["sheet"], 0.2, 0.3))
    if p.surface.thickness > 0:
        turf = assembly.hoop_band(g, g.R_s - p.surface.thickness, g.R_s - 0.05, 30, p.hoop.width / 2 - 0.3, 56, th - 28)
        near.append(render.mesh_of(turf, pal["turf"], 0.2, 0.3))
    st = [(station.body(g), "station"), (station.keeper(g), "keeper"), (station.wheel_solid(g), "wheel")]
    stm = [render.mesh_of(prt, pal[c], 0.05, 0.2) for prt, c in st]
    img = render.render(near + stm, view_dir=(-1.0, -0.9, -0.55), size=(1000, 800))
    made.append(render.save(img, out / "preview_station.png"))
    # exploded station: body, wheel, keeper pulled outboard
    ex = []
    for prt, c, dx in ((station.body(g), "station", 0.0), (station.wheel_solid(g), "wheel", 30.0), (station.keeper(g), "keeper", 75.0)):
        ex.append(render.mesh_of(Location((dx, 0, 0)) * prt, pal[c], 0.05, 0.2))
    img = render.render(ex, view_dir=(-0.9, -1.0, -0.6), size=(1000, 700))
    made.append(render.save(img, out / "preview_station_exploded.png"))
    # joint: a short arc in place and the next one being pushed on along the
    # hoop axis (the way every arc goes on)
    import math as _m

    R = g.R_s + g.dt_outer["rc"]
    a_short = _m.degrees(4 * g.end_block_len / R)
    s1 = rim.segment(g, arc_deg=a_short)
    s2 = Location((0, 0, 16.0)) * (Rot(0, 0, a_short + 1.2) * s1)
    j = [render.mesh_of(s1, pal["rim"], 0.03, 0.15), render.mesh_of(s2, (0.97, 0.78, 0.52), 0.03, 0.15)]
    img = render.render(j, view_dir=(-0.6, 0.5, -0.9), size=(900, 720))
    made.append(render.save(img, out / "preview_rim_joint.png"))
    made.append(drawings.rim_section(g, out / "rim_section.png"))
    made.append(drawings.board_layout(g, out / "board_layout.png"))
    made.append(drawings.pilot_holes(g, out / "pilot_holes.png"))
    # plates
    bed = (p.print.bed_x, p.print.bed_y)
    from .geom import box

    for pl in pls:
        mm = [render.mesh_of(box(0, bed[0], 0, bed[1], -1.0, 0.0), (0.85, 0.85, 0.85), 1.0, 0.5)]
        cache = {}
        for key, x, y in pl.placements:
            if key not in cache:
                cache[key] = render.tessellate(items[key].part, 0.3, 0.4)
            v, t = cache[key]
            col = pal[items[key].color]
            mm.append(render.Mesh(v + [x, y, 0.0], t, col))
        img = render.render(mm, view_dir=(0.45, 1.0, -0.75), size=(1000, 760))
        made.append(render.save(img, out / f"{pl.name}.png"))
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--params", default=str(ROOT / "params.toml"))
    ap.add_argument("--set", action="append", default=[], metavar="section.key=value")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--no-previews", action="store_true")
    ap.add_argument("--no-slice", action="store_true")
    ap.add_argument("--docs", action="store_true", help="also copy the pictures to docs/")
    args = ap.parse_args(argv)

    t0 = time.time()
    p = load(args.params if Path(args.params).exists() else None, args.set)
    g = Geometry(p)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    log("building parts ...")
    items = layout.oriented_parts(g)
    pls = layout.plates(g, items, (p.print.bed_x, p.print.bed_y))
    flat = layout.flat_plates(g, items, (p.print.bed_x, p.print.bed_y))

    log("checking ...")
    seg = rim.segment(g)
    res = analysis.run(g, seg.volume)
    results = checks.geometry(g, seg) + checks.structure(res, g) + layout.check(g, items, pls + flat, (p.print.bed_x, p.print.bed_y, p.print.bed_z))

    log("exporting STL / STEP / 3MF ...")
    export_parts(items, out)
    files = write_plates(items, pls + flat, out)

    sliced = None
    if not args.no_slice:
        log("slicing plates with PrusaSlicer (if available) ...")
        sliced = slice_plates(files, out, p.print.nozzle)
        if sliced:
            for prof, r in sliced.items():
                for name, pr in r.get("plates", {}).items():
                    results.append((f"PrusaSlicer slices {name} ({prof})", bool(pr.get("ok")), pr.get("time_text") or pr.get("log", "")[-200:]))

    pics = []
    if not args.no_previews:
        log("drawing pictures ...")
        # the flat arc plates all look alike: draw the first
        pics = previews(g, items, pls + [pl for pl in flat if pl.name == "plate_flat_1_arcs"], out)
        if args.docs:
            (ROOT / "docs").mkdir(exist_ok=True)
            for f in pics:
                shutil.copy(f, ROOT / "docs" / f.name)

    from .report import write as write_report

    rep = write_report(g, items, pls, res, results, sliced, out, flat)
    (out / "build.json").write_text(json.dumps({"analysis": res, "slicing": sliced}, indent=1, default=float))
    failed = [r for r in results if not r[1]]
    log(f"wrote {rep} ({time.time() - t0:.0f} s)")
    for name, ok, detail in results:
        log(f"  [{'ok' if ok else 'FAIL'}] {name}: {detail}")
    if failed:
        log(f"{len(failed)} check(s) failed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
