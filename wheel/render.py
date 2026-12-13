"""Preview pictures: the shared renderer (cad-render) and this project's colours."""

from cad_render import Mesh, contact_sheet, mesh_of, render, save, tessellate  # noqa: F401

PALETTE = {
    "rim": (0.93, 0.55, 0.20),
    "station": (0.20, 0.55, 0.80),
    "keeper": (0.30, 0.68, 0.40),
    "wheel": (0.25, 0.28, 0.33),
    "sheet": (0.90, 0.90, 0.86),
    "turf": (0.40, 0.70, 0.30),
    "board": (0.84, 0.70, 0.50),
    "splice": (0.80, 0.80, 0.76),
    "bolt": (0.55, 0.57, 0.60),
    "test": (0.93, 0.55, 0.20),
}
