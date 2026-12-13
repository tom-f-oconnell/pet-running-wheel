"""User parameters, loaded from ``params.toml`` and validated.

Everything a user is expected to touch lives in :class:`Params`.  The
dimensions that follow from it (radii, positions of the rollers, bolt
lengths...) are worked out once in :class:`Geometry` so that every part is
built from the same numbers.  All lengths are millimetres, angles degrees,
masses kilograms, moduli MPa.
"""

from __future__ import annotations

import dataclasses
import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Hoop:
    #: Number of sheet strips that make up the running surface.
    strip_count: int = 3
    #: Length of each strip, measured along the strip (the hoop direction).
    #: 1219 = the 4 ft width of a 4 x 8 ft panel cut into cross strips.
    strip_length: float = 1219.0
    #: Gap left at each butt joint between strips (covered by a splice plate).
    joint_gap: float = 2.0
    #: Strip width = width of the running track between the rims.
    width: float = 300.0


@dataclass
class Sheet:
    #: Sheet thickness.  FRP wall panel is 0.090 in = 2.3 mm.
    thickness: float = 2.3
    #: Bending modulus, only used for the stiffness checks.
    #: FRP panel about 5000 to 7000, polycarbonate 2300.
    modulus: float = 5000.0
    #: Density, g/cm3 (FRP about 1.5, polycarbonate 1.2).
    density: float = 1.5
    #: Name used in the report.
    name: str = "FRP wall panel, 0.090 in (2.3 mm)"


@dataclass
class Surface:
    #: Thickness of the turf or carpet glued inside the hoop.
    thickness: float = 10.0
    #: Mass per square metre, only used for the load checks.
    areal_mass: float = 2.0


@dataclass
class Rim:
    #: Number of identical printed segments per rim.
    segments: int = 20
    #: How far the sheet edge goes into the rim.
    slot_depth: float = 8.0
    #: Radial distance from the outside of the sheet to the rolling track.
    #: Sets how stiff the rim ring is (and how much plastic it takes).
    depth: float = 16.0
    #: Height of the curb above the turf.
    curb_above_surface: float = 3.0
    #: Thin walls (slot lips, web): two printed lines.  1.2 for a 0.6 mm
    #: nozzle, 1.0 for a 0.4 mm nozzle.
    wall: float = 1.2
    #: Thickness of the curb cap the cat may step on.
    cap: float = 1.5
    #: Thickness of the rolling track (it also takes the hold-down finger).
    track: float = 1.8
    #: How far the curb cap reaches over the turf edge (and outboard).
    cap_overhang: float = 3.0
    #: Ribs under the track, every rib_pitch mm along it.  Off by default:
    #: they add print time and the track does not need them.
    ribs: bool = False
    rib_pitch: float = 24.0


@dataclass
class Roller:
    """The wheels the hoop rolls on: inline skate wheels by default."""

    #: Outside diameter of the wheel.
    diameter: float = 64.0
    #: Width of the wheel (and of its hub).
    width: float = 24.0
    #: Bearing bore = axle bolt diameter (608 bearings: 8 mm).
    bore: float = 8.0
    #: Radius of the tyre's rounded profile (inline wheels are rounded).
    profile_radius: float = 15.0


@dataclass
class Base:
    #: Angle of each roller from the bottom of the hoop.
    roller_angle: float = 20.0
    #: Gap between the lowest point of the rims and the board.
    floor_gap: float = 40.0
    #: Plywood board the stations are screwed to (only for drawings).
    board_width: float = 610.0
    board_length: float = 1219.0
    board_thickness: float = 12.0
    #: Wood screws (#8 = 4.2 mm) that hold each station down.
    screw_diameter: float = 4.2
    screw_head: float = 8.5


@dataclass
class Fit:
    #: Gap on each side of the sheet in the rim slot.
    slot_clearance: float = 0.25
    #: Gap on each flank of the dovetails that join the rim segments (0.25
    #: rattled slightly in a PETG fit test).
    joint_clearance: float = 0.20
    #: Gap between the hold-down finger and the rim when all is well.
    keeper_gap: float = 2.5
    #: Gap between the moving rim and the guard over each wheel.
    hood_gap: float = 4.0
    #: Sideways play of each rim between its two guards.
    side_play: float = 1.5
    #: Diameter clearance of the axle holes.
    axle_clearance: float = 0.4


@dataclass
class Cat:
    """Only used for the load checks; never changes a part."""

    mass: float = 6.0
    #: Peak paw force while running, as a multiple of body weight.
    dynamic_factor: float = 2.0
    #: Fraction of that force on the more loaded rim (cat off centre).
    rim_share: float = 0.6


@dataclass
class Print:
    #: Nozzle the parts are sized for (0.6 or 0.4); also picks the slicer
    #: profiles used for the time estimates.
    nozzle: float = 0.6
    bed_x: float = 250.0
    bed_y: float = 210.0
    bed_z: float = 210.0
    #: Printed-plastic modulus for the checks (PETG about 2000, PLA 3300).
    modulus: float = 2000.0
    density: float = 1.27


@dataclass
class Params:
    hoop: Hoop = field(default_factory=Hoop)
    sheet: Sheet = field(default_factory=Sheet)
    surface: Surface = field(default_factory=Surface)
    rim: Rim = field(default_factory=Rim)
    roller: Roller = field(default_factory=Roller)
    base: Base = field(default_factory=Base)
    fit: Fit = field(default_factory=Fit)
    cat: Cat = field(default_factory=Cat)
    print: Print = field(default_factory=Print)

    # ------------------------------------------------------------------
    def validate(self) -> "Params":
        def rng(name, v, lo, hi):
            if not (lo <= v <= hi):
                raise ValueError(f"{name} = {v} is outside the supported range {lo}..{hi}")

        rng("hoop.strip_count", self.hoop.strip_count, 1, 8)
        rng("hoop.strip_length", self.hoop.strip_length, 300.0, 4000.0)
        rng("hoop.joint_gap", self.hoop.joint_gap, 0.0, 10.0)
        rng("hoop.width", self.hoop.width, 200.0, 400.0)
        rng("sheet.thickness", self.sheet.thickness, 1.0, 4.0)
        rng("sheet.modulus", self.sheet.modulus, 500.0, 20000.0)
        rng("surface.thickness", self.surface.thickness, 0.0, 25.0)
        rng("rim.segments", self.rim.segments, 8, 60)
        rng("rim.slot_depth", self.rim.slot_depth, 6.0, 20.0)
        rng("rim.depth", self.rim.depth, 12.0, 40.0)
        rng("rim.curb_above_surface", self.rim.curb_above_surface, self.rim.cap + 0.3, 15.0)
        rng("rim.cap", self.rim.cap, 0.8, 4.0)
        rng("rim.wall", self.rim.wall, 0.8, 3.0)
        rng("rim.track", self.rim.track, 1.2, 4.0)
        rng("rim.cap_overhang", self.rim.cap_overhang, 0.0, self.rim.slot_depth - 2.0)
        rng("rim.rib_pitch", self.rim.rib_pitch, 12.0, 80.0)
        rng("roller.diameter", self.roller.diameter, 40.0, 110.0)
        rng("roller.width", self.roller.width, 14.0, 40.0)
        rng("roller.bore", self.roller.bore, 5.0, 12.0)
        rng("base.roller_angle", self.base.roller_angle, 12.0, 40.0)
        rng("base.floor_gap", self.base.floor_gap, 15.0, 120.0)
        rng("fit.slot_clearance", self.fit.slot_clearance, 0.05, 1.0)
        rng("fit.joint_clearance", self.fit.joint_clearance, 0.0, 0.5)
        rng("fit.keeper_gap", self.fit.keeper_gap, 1.0, 6.0)
        rng("fit.hood_gap", self.fit.hood_gap, 2.0, 8.0)
        rng("fit.side_play", self.fit.side_play, 0.5, 4.0)
        rng("cat.mass", self.cat.mass, 1.0, 15.0)
        if self.print.nozzle not in (0.4, 0.6):
            raise ValueError(f"print.nozzle = {self.print.nozzle} must be 0.4 or 0.6")
        rng("cat.rim_share", self.cat.rim_share, 0.5, 1.0)
        return self

    def set(self, dotted: str, value) -> None:
        """Apply one ``section.key=value`` override (as used by the CLI)."""
        section, _, key = dotted.partition(".")
        if not key or not hasattr(self, section):
            raise KeyError(f"unknown parameter '{dotted}' (expected section.key)")
        target = getattr(self, section)
        if not hasattr(target, key):
            raise KeyError(f"unknown parameter '{dotted}'")
        current = getattr(target, key)
        if isinstance(current, bool):
            parsed = str(value).strip().lower() in ("1", "true", "yes", "on")
        elif isinstance(current, int):
            parsed = int(float(value))
        elif isinstance(current, float):
            parsed = float(value)
        else:
            parsed = str(value)
        setattr(target, key, parsed)

    def as_dict(self) -> dict:
        return dataclasses.asdict(self)


def load(path: str | Path | None = None, overrides: list[str] | None = None) -> Params:
    """Read ``params.toml`` (if given), apply ``section.key=value`` overrides."""
    p = Params()
    if path is not None:
        data = tomllib.loads(Path(path).read_text())
        for section, values in data.items():
            if not isinstance(values, dict):
                raise KeyError(f"top-level key '{section}' must be a [section]")
            for key, value in values.items():
                p.set(f"{section}.{key}", value)
    for item in overrides or []:
        dotted, sep, value = item.partition("=")
        if not sep:
            raise ValueError(f"override '{item}' is not of the form section.key=value")
        p.set(dotted.strip(), value.strip())
    return p.validate()


# ----------------------------------------------------------------------
# Derived dimensions
# ----------------------------------------------------------------------

#: Hardware assumed by the station (M8 or 5/16 in hex bolt and nyloc nut).
BOLT_HEAD_AF = 13.0
BOLT_HEAD_H = 5.3
NUT_H = 8.0


@dataclass
class Geometry:
    """Every dimension the parts share, worked out from :class:`Params`.

    Rim cross-section coordinates are ``(z, r)``: ``z`` is axial, measured
    outward from the rim's inboard face (the face the sheet enters);
    ``r`` is radial, measured outward from the inside face of the sheet.
    """

    p: Params

    def __post_init__(self):
        p = self.p
        t, c, w = p.sheet.thickness, p.fit.slot_clearance, p.rim.wall
        h = p.hoop
        # --- hoop ---------------------------------------------------------
        self.sheet_mid_circumference = h.strip_count * (h.strip_length + h.joint_gap)
        self.R_mid = self.sheet_mid_circumference / (2 * math.pi)
        self.R_s = self.R_mid - t / 2  # inside face of the sheet
        # --- rim profile (z, r) -------------------------------------------
        self.d = p.rim.slot_depth
        self.ww = w  # web
        self.slot_r0 = -c
        self.slot_r1 = t + c
        self.lip_r0 = -c - w
        self.gow_r1 = t + c + w  # outer face of the outer slot wall
        self.r_track = self.gow_r1 + p.rim.depth
        self.r_track_in = self.r_track - p.rim.track
        # curb cap: its top stands curb_above_surface above the turf
        self.turf_r = -(c + w + p.surface.thickness)  # top of turf where it lies on the lip
        self.curb_r = self.turf_r - p.rim.curb_above_surface
        self.cap_r1 = self.curb_r + p.rim.cap  # underside of the curb cap
        self.cap_z0 = self.d - p.rim.cap_overhang
        self.web_z1 = self.d + self.ww
        # wheel sits centred under the web
        self.z_wheel = self.d + self.ww / 2
        self.boss = 1.0
        self.z_cheek_in = self.z_wheel - p.roller.width / 2 - self.boss  # inboard cheek face
        self.z_cheek_out = self.z_wheel + p.roller.width / 2 + self.boss  # outboard (keeper) face
        self.z_ledge = self.z_cheek_out - p.fit.side_play  # end of track (outboard)
        # inner dovetail sits outboard of the web under the cap
        self.cap_z1 = self.web_z1 + p.rim.cap_overhang
        # the inner dovetail sits in a block on the outboard side of the curb
        # wall, only at the ends of each arc
        self.inner_blk_z1 = min(self.web_z1 + 8.0, self.z_ledge - 3.0)
        self.R_track = self.R_s + self.r_track
        self.R_curb = self.R_s + self.curb_r
        self.alpha = 360.0 / p.rim.segments
        # --- dovetails ----------------------------------------------------
        self.dt_len = 6.0
        self.dt_outer = dict(  # radial centre, neck, tip, z range
            rc=(self.gow_r1 + self.r_track_in) / 2 + 1.0,
            neck=7.0,
            tip=10.0,
            z0=0.3,
            z1=self.web_z1 - 0.3,
        )
        inner_space = self.cap_r1 + 0.8, self.lip_r0 - 0.8  # radial room under the cap
        rc_in = (inner_space[0] + inner_space[1]) / 2
        room = inner_space[1] - inner_space[0]
        tip_in = min(8.0, room - 2 * p.fit.joint_clearance - 1.6)
        self.dt_inner = dict(
            rc=rc_in,
            neck=tip_in * 0.7,
            tip=tip_in,
            z0=self.web_z1 + 0.3,
            z1=self.inner_blk_z1 - 0.3,
        )
        self.end_block_len = self.dt_len + 3.0
        # --- base ---------------------------------------------------------
        b = p.base
        self.r_w = p.roller.diameter / 2
        self.z_c = b.floor_gap + self.R_track  # hoop axis height above board
        th = math.radians(b.roller_angle)
        self.theta = th
        self.R_wheel_c = self.R_track + self.r_w
        self.wheel_y = self.R_wheel_c * math.sin(th)
        self.wheel_z = self.z_c - self.R_wheel_c * math.cos(th)
        # global x of rim features (right rim; the left one is mirrored)
        self.x_in = h.width / 2 - self.d  # rim inboard face = sheet edge - slot depth
        # --- station ------------------------------------------------------
        self.foot_t = 6.0
        self.cheek_t = 6.0
        self.plate_t = 6.0
        self.foot_out = 16.0  # foot beyond the keeper plate (screw flange)
        self.station_half_len = p.roller.diameter / 2 + 1.5 + 5.0
        self.finger_len = 30.0  # along the track
        self.finger_t = 7.0  # radial
        self.finger_z0 = self.web_z1 + 1.2
        self.axle_d = p.roller.bore + p.fit.axle_clearance
        self.bolt_len_min = (
            (self.cheek_t - 4.0)  # under the recessed head
            + 2 * self.boss
            + p.roller.width
            + self.plate_t
            + NUT_H
            + 2.5
        )

    # convenience ------------------------------------------------------------
    @property
    def hoop_outer_diameter(self) -> float:
        return 2 * self.R_track

    @property
    def running_diameter(self) -> float:
        """Diameter of the running surface (top of the turf)."""
        return 2 * (self.R_s - self.p.surface.thickness)

    def gx(self, z: float, side: int = +1) -> float:
        """Global x of rim-local axial coordinate ``z`` on rim ``side`` (+1 right)."""
        return side * (self.x_in + z)
