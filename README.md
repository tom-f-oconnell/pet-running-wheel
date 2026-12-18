# Cat running wheel

A 1.14 m (45 in) cat wheel made mostly from things you can buy at a
hardware store. The running surface is a hoop of plastic wall panel. Its
edges sit in printed rims that slide together without tools. The hoop rolls
on four inline-skate wheels mounted on a plywood board.

There is no axle and there are no spokes, so both sides are open for the cat.
The moving hoop passes fixed parts only at the four guarded wheel stations
under the rims (see "Safety"). Everything is generated from code, so you can
change the size or the wheels and rebuild.

| Assembled | Side view |
|---|---|
| ![wheel](docs/preview_wheel.png) | ![side](docs/preview_wheel_side.png) |

> Print the 1-hour fit test (plate 0) before the long rim plates.

## What you need

**Hardware.** Everything except the skate wheels is at a typical US
home-improvement store, turf included.

| Qty | Item | Notes |
|---|---|---|
| 1 | FRP wall panel, 0.090 in, 4 x 8 ft (Sequentia, Crane, Marlite...; about $40) | The running surface. See "Sheet" below. |
| 1 | Plywood, 2 x 4 ft, 1/2 in or thicker ("project panel") | The base. Heavier is steadier. |
| 4 (+spares) | Inline skate wheels, 64 mm x 24 mm, with 608 bearings and spacers | Packs of 4 or 8 online or at sporting-goods stores. A spacer is the short tube between a wheel's two bearings; most packs sold with bearings include them. Wheels from 56 to 72 mm work: set `roller.diameter` and rebuild. |
| 4 | Hex bolts M8 x 45 or 50 (or 5/16 in x 2 in) | The wheel axles. Longer bolts may have too little thread for the nut to tighten. |
| 4 | Nyloc nuts M8 (or 5/16 in) | |
| 8 | #8 x 5/8 in pan-head wood screws (7/8 in for 3/4 in plywood) | Two per station. |
| 1 | Low-pile turf or needle-punch carpet, 300 mm x 3.66 m (12 ft) | A 2 x 12 ft runner cut in half lengthwise only just covers the hoop in one piece. In two pieces, cut the second one long and trim it to fit. |
| 1 | Turf adhesive: contact cement or double-sided carpet tape | See "Running surface and adhesives". |
| 1 | 3M VHB tape, 1 in (or polyurethane construction adhesive) | Holds the three splice plates. |

That is 16 fasteners in total: four axle bolts, their nuts, and eight wood
screws. All the printed parts go together without fasteners. The rim arcs
dovetail together, and each keeper is held by its wheel's axle nut.

**Printed parts.** About 1.4 kg of PETG in four print jobs, sized for a
0.6 mm nozzle:

| Plate | Contents | Time and filament |
|---|---|---|
| 0 | 2 short test arcs | 0.6 h, 13 g |
| 1 | 20 rim arcs (one rim) + 2 keepers | 24.5 h, 570 g |
| 2 | 20 rim arcs (other rim) + 2 keepers | 24.5 h, 570 g |
| 3 | 4 station bodies | 8.3 h, 250 g |
| | **Total** | **58 h, 1.4 kg** |

These times are PrusaSlicer's estimates for the MK3S 0.6 nozzle with
*0.40mm DRAFT* and PETG (see `out/report.md`). Each rim plate uses about
570 g, so have a second spool ready.

The rims are most of the printing. That is the cost of a stiff 1.2 m ring
of plastic, even with thin walls. The arcs print standing on end, so a whole
rim fits on one plate.

**Stronger arcs, printed flat.** Upright arcs bend across the bonds between
their layers, and PLA ones in particular can be fragile there. The
`plate_flat_*` files print the same arcs lying flat instead (see "Flat
arcs" under "Printing"): 8 plates of 5 arcs, plus one plate for the four
keepers, about 45 h and 1.25 kg in all with plate 3. Flat and upright arcs
fit together, so you can replace some arcs and keep the others.

**With a 0.4 mm nozzle instead,** set `print.nozzle = 0.4` and
`rim.wall = 1.0`, then rebuild. That gives about 79 h in total.

## How it works

![section](docs/rim_section.png)

* **Hoop.** Three 300 x 1219 mm strips of sheet are joined end to end with
  splice plates and bent into a hoop 1.16 m across. Their edges go into a
  slot in each rim. The slots only locate the sheet: once the loop is
  closed it has no outward spring, so adhesive in the slots is what keeps
  the rims on.
* **Rims.** Each rim is 20 printed arcs. An arc has the slot for the sheet,
  a curb that covers the edge of the turf, and a rolling track on the
  outside. Two dovetails join each arc to the next. They slide together
  along the hoop's axis, which is the same direction in which an arc is
  pushed onto the sheet edge, so every arc goes on with one straight push,
  the last one included. The dovetails taper, so a joint slides together
  loose and is tight, without play, only once pushed all the way in. That
  works only one way round, so one arc per rim, the **closing arc**, has a
  straight socket where the ring closes.
* **Stations.** Each rim rests on two skate wheels, 20 degrees either side of
  the bottom. A station has two printed parts. The **body** is screwed to the
  board. It holds the wheel, and its top is a guard that follows the rim 4 mm
  below it, so the only opening near the wheel is the window the rim itself
  covers. The **keeper** goes on the outboard side after the hoop is in
  place, held by the axle nut. Its finger reaches over the rim's track 2.5 mm
  clear of it. In normal use it never touches anything. If the cat jumps on
  the side or the top, it stops the hoop lifting, rolling or tipping off the
  wheels. The keeper's inner face also keeps the rim running straight, with
  1.5 mm of play each side.

| Station, rim passing over it | Station parts: body, wheel, keeper |
|---|---|
| ![station](docs/preview_station.png) | ![exploded](docs/preview_station_exploded.png) |

**Stiffness**, from `out/report.md`. The hoop sinks 1.3 mm under a standing
6 kg cat and 3.0 mm at a 2x running peak. The sheet dips about 1 mm under a
pair of paws. Rim stress at that peak is about 11 MPa, a quarter of PETG's
strength.

**Weight.** The hoop is about 7 kg and the whole wheel about 13 kg.

## Sheet: what to buy and how to cut it

**FRP wall panel (recommended).** This is the white fiberglass-reinforced
panel sold for bathroom and kitchen walls. It is cheap, tough and
waterproof, which matters if there are accidents. It bends easily to the
hoop's 0.58 m radius: the strain is 0.2 %, far below what it can take.
Adhesives stick to it well, and it cuts by scoring.

**Polycarbonate (Lexan, Tuffak), 3 mm.** This also works and is clear, but
costs about three times as much. Under a pair of paws it dips 1.4 mm instead
of 1.1 mm; thinner polycarbonate (2.4 mm) dips 2.3 mm. Set
`sheet.thickness = 3.0`, `modulus = 2300`, `density = 1.2` and rebuild. Bent
polycarbonate crazes if solvents touch it, so use only solvent-free
adhesives on it (see below).

**Acrylic ("plexiglass"): don't.** It cracks when bent cold below roughly
180 to 330 times its thickness. At this hoop's radius, that limits it to
about 1.8 to 3 mm, and acrylic that thin is too brittle to run on.

**Cutting.** The strips run across the 4 x 8 ft panel: the panel's 4 ft width
is the strip length. You need three strips, 300 x 1219 mm. You also need
three splice plates, 280 x 120 mm, which you can cut from a fourth strip.
The other strips are spares.

1. If it won't fit in your car, cut the panel into 2 x 4 ft pieces first.
   Each piece still gives two strips.
2. Wear gloves: the cut edges shed glass fibre.
3. Lay a straightedge along the line and score the back several times with
   a utility knife, until the groove is deep.
4. Snap the strip over a table edge.
5. Take the burr off the edges by drawing the knife along them at a shallow
   angle, or with sandpaper.

The edges hide inside the rims, so they only need to be straight, to within
about 1 mm over the length. If your panel is not exactly 1219 mm wide,
measure a strip and set `hoop.strip_length`. If your strips are not exactly
300 mm wide, set `hoop.width` to their width; that only moves the stations
on the board.

## Printing

* **Plate files.** Open `out/plates/*.3mf` in PrusaSlicer 2.6 or newer. The
  parts are already placed. Choose the *Original Prusa i3 MK3S & MK3S+
  0.6 nozzle* printer, *0.40mm DRAFT @0.6 nozzle MK3* (*0.35mm SPEED* takes
  about an hour longer per rim plate) and your PETG, then slice. No supports
  are needed.
* **Walls.** The thin walls are 1.2 mm, exactly two lines of a 0.6 mm
  nozzle, so they print as clean double walls with no gap fill.
* **Per-object settings.** The plates add a 4 mm brim, a rear seam and
  45 mm/s outer walls to the tall arcs. Everything else comes from your
  profile.
* **Plate 0 first.** Push the two test arcs together along the axis, as in
  the joint picture below: the tongues are narrower on the outboard side
  (away from the slot's mouth), so slide the slotted end on from that side.
  They should slide freely until nearly all the way in, then end flush and
  tight, without play, after a firm push. If they stop short of flush,
  raise `fit.joint_clearance` by 0.05; if they rattle when flush, lower it.
  A scrap of your sheet should slide into the slot snugly. If not, change
  `fit.slot_clearance`. Then rebuild.
* **PETG or PLA.** PETG is recommended for everything: it is tougher and
  takes a warm room or a sunny spot. PLA works for the arcs and prints in
  about the same time, but use PETG for the stations.
* **After printing.** Peel the brims off. The upright arcs have fine layer
  lines across the rolling track. If the wheels hum, rub the track with
  sandpaper.

### Flat arcs

`plate_flat_0_fit_test` to `plate_flat_9_keepers` replace plates 0, 1 and 2.
Plate 3 (stations) is the same either way.

* **Why.** Lying flat, the layers run around the hoop, so the ring's
  bending and the dovetail tongues pull along the printed lines. Upright,
  they pull the layers apart. The parts of a flat arc that now load the
  layer bonds are the track and slot walls, sideways, and those loads are
  smaller.
* **Supports.** The plates turn on supports from the bed for the arcs only.
  They come out as small towers at the arc ends, under the inner tongues
  and around the inner sockets; snap them off. Everything else bridges.
* **Fit test.** Print `plate_flat_0_fit_test` first and tune
  `fit.joint_clearance_flat` the same way as `fit.joint_clearance` above.
  The gap is all in the sockets, so a flat arc also fits an upright one.
  Try pushing a flat test arc into an upright one too. Pushed together,
  the tongue tips stop about 0.5 mm short of the socket ends, so that the
  arc ends, not the tips, meet.
* **Mixing.** All arcs, flat or upright, have the same shape where they
  join, so they fit together. A flat arc differs in two ways, both so that
  it starts on the bed: its outer tongue reaches 0.3 mm further, to its
  inboard face, and its curb cap reaches 8 mm over the turf instead of 3.
* **No brim.** The plates set none, and one would fill the sheet slot. If
  your print profile adds one, turn it off for these plates. If the arcs
  lift, add mouse ears in PrusaSlicer at their ends.

![flat plate](docs/plate_flat_1_arcs.png)

![joint](docs/preview_rim_joint.png)

*Two arc ends: the slots of one arc slide down over the tongues of the
next, along the hoop axis.*

| Plate 1 (and 2) | Plate 3 |
|---|---|
| ![p1](docs/plate_1_rim_A.png) | ![p3](docs/plate_3_stations.png) |

## Assembly

You need a 13 mm (or 1/2 in) wrench, a screwdriver, a drill with a 1/8 in
(3 mm) bit, a tape measure, a pencil, and a helper for steps 2, 3, 7 and 8.

1. **Join the strips into a loop.** Lay two strips end to end, smooth side
   up, with the ends butted tight (or `hoop.joint_gap` apart, if you set
   one). Put a splice plate across the joint, smooth side down, with VHB
   tape, and press hard: VHB holds best smooth to smooth. Centre the plate
   across the width: it stops about 10 mm short of each edge, where the rim
   covers the sheet. Do the same for the second joint.
2. **Close the loop.** Bend the three strips into a loop, smooth side out,
   and close the third joint the same way. The loop springs open, so have
   your helper hold the two free ends together, level and touching (or
   `hoop.joint_gap` apart), until the plate is pressed on. If you use
   construction adhesive instead of VHB, tape the joints and let them cure
   before you continue.
3. **Rims.** Until the rims are bonded on (step 4), nothing holds them on
   the sheet, and even a slight nudge to the hoop knocks one off. So build
   the first rim on the floor and bring the hoop to it, and don't lift or
   turn the hoop over until the adhesive has set. Find the two closing arcs
   (`rim_segment_closing` in the slicer) and mark them as they come off the
   bed. On a flat floor, lay the arcs of one rim out in a ring, slot up and
   curb toward the inside. Each arc drops in from above, with its tongues
   sliding down into the last one's slotted end, and the closing arc goes
   in last. Run a thin bead of adhesive (step 4) along the slot. With your
   helper, hold the loop upright over the ring and lower it in, then press
   the edge down all the way round until it bottoms in the slots. For the
   second rim, start with its closing arc. Put a bead in each arc's slot
   and push it straight down onto the top edge, curb toward the inside,
   with its slotted end sliding down over the last one's tongues. The last
   arc drops in between its two neighbours, its tongues going into the
   closing arc. If an arc stops before it is all the way down, with its end
   not flush with its neighbour's or the sheet not reaching the bottom of
   its slot, tap it down with a rubber mallet until it is: the tapered
   dovetails are meant to end tight.
4. **Bonding.** Use polyurethane construction adhesive (such as Loctite PL
   Premium) or silicone, run into the slots as in step 3. If the rims are
   already on dry, wick thin superglue (CA) into the slots instead, with
   the hoop lying flat: a few drops along each arc, where the sheet enters
   the slot on both sides, inside and out. Glue every arc: the dovetails
   slide along the axis too, so an unglued arc can slide off on its own.
   Let it set (a day for construction adhesive or silicone, an hour for
   CA) before you lift the hoop. The bond makes the hoop permanent, and the
   sheet then also stiffens the rims.
5. **Stations.** Mark the eight screw holes: draw the pencil lines in
   `docs/pilot_holes.png`, each measured from the board's edges, and the
   holes are where they cross. Drill a pilot hole at each with a 1/8 in
   (3 mm) bit, or 9/64 in (3.5 mm) in birch or other hardwood plywood,
   about 10 mm deep (16 mm in 3/4 in plywood), with tape on the bit as a
   depth mark so it doesn't come out of the bottom.

   ![pilot holes](docs/pilot_holes.png)

   Then screw the four station bodies down over the holes, as in
   `docs/board_layout.png`:
   * the two `station_body_A` prints go at diagonally opposite corners, the
     two `B` prints at the other two (they are mirror images);
   * the screw flanges point outward;
   * the taller end of each body points toward the nearer end of the board.

   If a body won't sit that way round, it is the other letter.

   ![board](docs/board_layout.png)
6. **Wheels.** From the inner side of each body, push a bolt through the
   cheek so that its head sits in the hex pocket. Slide a wheel onto the
   bolt.
7. **Set the hoop on.** With one of you on each side, lower the hoop onto
   the four wheels so the rims' rolling tracks sit on them. It weighs about
   5 kg but is awkward to hold square.
8. **Keepers.** Until the keepers are on, nothing stops the hoop sliding
   sideways off the wheels, so your helper holds it upright and still while
   you fit them. Slide each keeper over its bolt end. The finger passes over
   the rim's track and the two pins locate the keeper on the body. Fit the
   nyloc nut and tighten it until it is snug. The wheel must still spin
   freely: the bosses clamp only the bearings' inner rings.
9. **Check it runs.** Turn the hoop by hand several times. Each rim should
   run between its two keepers without rubbing. If one rubs, loosen that
   station's screws, nudge the station, and screw it down again.
10. **Running surface.** Glue the turf or carpet in (next section). Turn
    the hoop as you go so you always work at the bottom, and tuck the edges
    under the curb caps.

## Running surface and adhesives

**What to use.** Use low-pile artificial turf (10 to 15 mm) or needle-punch
indoor/outdoor carpet (5 to 7 mm). Avoid loop-pile carpet, such as berber:
claws snag in the loops. Set `surface.thickness` to what you buy, so the
curb is the right height, and rebuild. The surface goes the full 300 mm
width, over the slot lips, with its edges tucked under the curb caps.

**Adhesive on FRP**, which takes almost anything:

* **Contact cement**, such as DAP Weldwood Original or Gorilla Contact
  Adhesive. Use this for a permanent liner. Coat both the sheet and the
  backing, let them dry until tacky, then press together. The surfaces grab
  on contact, so lay the liner from the bottom of the hoop and turn the hoop
  as you go.
* **Double-sided carpet tape.** Use this for a liner you can pull out and
  replace, which is handy for hygiene. Put strips along both edges and
  across the width every 10 to 15 cm.
* **Polyurethane construction adhesive**, such as Loctite PL Premium,
  spread thin. Very strong. It cures in about a day.
* **Not hot glue** (it peels) **and not plain spray adhesive** (too weak
  under claws).

**Adhesive on polycarbonate.** Use only solvent-free products: water-based
contact cement, carpet tape or VHB. Solvent cements make bent
polycarbonate craze and crack.

**Splice plates.** VHB tape (3M 4910 or 5952) holds at once and works on
both sheets. On FRP you can use polyurethane construction adhesive instead.

**Before the cat uses it.** Let solvent-based adhesives air out for two or
three days.

## Bearings and lubrication

No lubricant is needed anywhere:

* **Bearings.** The skate bearings are sealed and greased for life.
* **Wheels on the track.** The polyurethane wheels roll on the printed track
  and must grip it to roll. Never put grease or oil on the track or the
  wheel treads.
* **Your lithium grease.** It would not harm PETG, PLA, FRP or the wheels,
  but don't use it here. It collects cat hair and dust, and it ends up on
  fur that gets licked. Keep petroleum grease off polycarbonate sheet in
  particular.
* **If a keeper squeaks.** That means a rim is rubbing it. First re-align
  the station (assembly step 9). If it still squeaks, use a dry PTFE spray or
  a little silicone grease on the keeper face.
* **If a bearing gets gritty.** Replace it: 608 bearings cost about a
  dollar.

## Safety

* **Pinch points.** The places where something fixed meets something
  moving are the wheel tops and the keeper fingers. Both are covered, with
  gaps of about 4 mm or less, and the rims pass 40 mm above the board. There are
  no spokes.
* **Tipping.** Like any tall, narrow wheel, it will tip if pushed hard
  sideways at the top. About 30 N (3 kg) does it on the 2 x 4 ft board.
  Stand it against a wall, or use a wider or heavier board.
* **Supervision.** Watch the first sessions. Check monthly that all arcs
  are fully seated and the keeper nuts are tight. Replace the liner when it
  wears or the edges lift.

## Changing the design

Edit [`params.toml`](params.toml) and run `make`, or override single values
on the command line:

```sh
make                                     # first run sets up venv, then builds into out/
make ARGS="--set roller.diameter=72"     # other skate wheels
make ARGS="--set hoop.strip_count=4 --set hoop.strip_length=1000"
make test                                # test suite (about a minute)
```

`make` only builds again when `params.toml`, the code or `ARGS` changed
since the last successful build; `make clean` makes the next one start over.

**Requirements.** Python 3.12 to 3.14, `make` and `git`. `./setup.sh`
installs [build123d](https://github.com/gumyr/build123d) (the CAD library),
[cad-render](https://github.com/tom-f-oconnell/cad-render) (the preview
renderer) and [cad-build](https://github.com/tom-f-oconnell/cad-build) (build
tools) into `venv`. On Debian or Ubuntu it also unpacks PrusaSlicer into
`.tools/`, so the build can check the plates and estimate print times. That
step is optional: without PrusaSlicer the build skips it.

**What a build writes to `out/`** (about 3 minutes):

* `stl/` and `step/`: each printed part, turned the way it prints;
* `plates/`: the four PrusaSlicer plates;
* `report.md`: shopping and cut lists, positions, print estimates, load
  figures and every design check;
* pictures, including the section and board layout above.

The build exits with an error if any check fails.

**Parameters you are most likely to change:**

| Parameter | Default | Meaning |
|---|---|---|
| `hoop.strip_count`, `hoop.strip_length` | 3, 1219 | Sets the hoop size. Three cross-cut strips from a 4 x 8 ft panel give a 1.14 m running diameter. |
| `hoop.width` | 300 | Track width. |
| `hoop.joint_gap` | 0 | Gap at each butt joint. The joined ends are the panel's factory edges, so they butt cleanly; a gap only makes the strips harder to line up. |
| `sheet.thickness`, `modulus` | 2.3, 5000 | FRP; polycarbonate is 3.0 and 2300. |
| `surface.thickness` | 10 | Turf or carpet thickness; the curb is sized from it. |
| `roller.diameter`, `width`, `bore` | 64, 24, 8 | Your skate wheels. |
| `base.roller_angle` | 20 | Wheel position either side of the bottom. Smaller is stiffer under the cat. |
| `base.floor_gap` | 40 | Clearance between the rims and the board. |
| `rim.depth` | 16 | Rim stiffness against plastic and print time. |
| `print.nozzle`, `rim.wall` | 0.6, 1.2 | Nozzle the parts are sized for; use 0.4 and 1.0 for a 0.4 mm nozzle. |
| `fit.joint_clearance`, `fit.slot_clearance` | 0.15, 0.25 | Tune these from the fit test. |
| `fit.joint_taper` | 0.05 | Dovetail taper, per flank per mm along the axis. 0 gives straight dovetails and no closing arc. |
| `cat.mass` | 6 | Only used in the load checks. |

**Replacement parts for the first wheel built.** It has straight dovetails
and 2 mm strip gaps, so rebuild with those before reprinting an arc:
`make ARGS="--set hoop.joint_gap=2 --set fit.joint_taper=0 --set fit.joint_clearance=0.2"`.

## Files

```
wheel/params.py     parameters and every derived dimension
wheel/rim.py        rim arc: cross-section, dovetails, fit-test piece
wheel/station.py    station body, keeper, wheel model
wheel/layout.py     print orientation and the plate layouts
wheel/analysis.py   ring and sheet stiffness models, masses, loads
wheel/checks.py     geometry and load checks
wheel/build.py      runs it all; report.py, drawings.py, render.py (colours): outputs
```
