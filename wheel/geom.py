"""Geometry helpers: the shared ones (cad-build), and caching of this project's parts."""

import dataclasses

from cad_build.geom import (  # noqa: F401
    arc_pts,
    box,
    cyl_x,
    cyl_z,
    hex_x,
    polygon,
    prism_xy,
    prism_yz,
    revolve_rz,
    sketch_yz,
    to_print,
)
from cad_build.geom import cached_part as _cached_part

#: For part functions that take a :class:`~wheel.params.Geometry` first.
cached_part = _cached_part(key=lambda g: dataclasses.astuple(g.p))
