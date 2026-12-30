#!/usr/bin/env python3
"""Images of the aluminium base, alone and with the RF board above it.

    pip install cadquery shapely pyvista
    python mechanical/rf_base/render.py        (on a computer without screen: xvfb-run -a python ...)

The board is drawn from the PCB file: outline, holes, header pins and connectors as plain blocks.
"""
import sys

import cadquery as cq
import pyvista as pv
from shapely.geometry import Point
from shapely.ops import unary_union

import rf_base as base

ALUMINIUM, BOARD, GOLD, STEEL, PART = "#c9ced4", "#2f7d4f", "#d9a932", "#b98b2f", "#5b4a3a"
BOARD_THICKNESS = 0.6
PIN_BELOW, SMA_BELOW = 2.4, 2.95     # below the board, from the KiCad 3D models


def mesh(shape):
    vertices, faces = shape.tessellate(0.01, 0.1)
    return pv.PolyData([v.toTuple() for v in vertices], [n for f in faces for n in (3, *f)])


def plate(area, z0, z1):
    solid = None
    for poly in base.polygons(area):
        part = cq.Workplane("XY").workplane(offset=z0).polyline(list(poly.exterior.coords)[:-1]).close().extrude(z1 - z0)
        for ring in poly.interiors:
            part = part.cut(cq.Workplane("XY").workplane(offset=z0).polyline(list(ring.coords)[:-1]).close().extrude(z1 - z0))
        solid = part if solid is None else solid.add(part)
    return solid


def add(plotter, workplane, color, lift=0.0):
    shapes = workplane.vals()
    plotter.add_mesh(pv.merge([mesh(s) for s in shapes]).translate((0, 0, lift)), color=color,
                     ambient=0.25, specular=0.2)
    points, lines = [], []
    for shape in shapes:
        for edge in shape.Edges():
            n = 2 if edge.geomType() == "LINE" else 12
            lines += [n, *range(len(points), len(points) + n)]
            points += [edge.positionAt(i / (n - 1)).toTuple() for i in range(n)]
    plotter.add_mesh(pv.PolyData(points, lines=lines).translate((0, 0, lift)), color="#3a3f45", line_width=1.5)


def picture(name, draw, camera, size=(1600, 1200)):
    plotter = pv.Plotter(off_screen=True, window_size=size)
    plotter.set_background("white")
    draw(plotter)
    plotter.camera_position = camera
    plotter.screenshot(str(base.HERE / "renders" / name))
    plotter.close()


def main():
    board = base.Board(sys.argv[1] if len(sys.argv) > 1 else base.ROOT / "SIRFA_RF/SIRFA_RF.kicad_pcb")
    solid = base.build(board, base.layout(board))
    (base.HERE / "renders").mkdir(exist_ok=True)
    w, h = board.width, board.height
    middle = (w / 2, h / 2, -2)
    holes = unary_union([Point(p).buffer(1.6) for p in board.holes.values()])

    def alone(p):
        add(p, solid, ALUMINIUM)

    def exploded(p):
        add(p, solid, ALUMINIUM)
        lift = 28
        add(p, plate(board.outline.difference(holes), 0, BOARD_THICKNESS), BOARD, lift)
        pins = unary_union([Point(s.centroid).buffer(0.32, cap_style=3) for s in board.pins])
        add(p, plate(pins, -PIN_BELOW, BOARD_THICKNESS + 8.5), GOLD, lift)
        legs = unary_union([s for c in board.sma for s in c])
        add(p, plate(legs, -SMA_BELOW, 0), STEEL, lift)
        add(p, plate(unary_union(board.launch), -4, 4), STEEL, lift)

    picture("base_top.png", alone, [(w / 2, h / 2, 240), middle, (0, 1, 0)], (1400, 1400))
    picture("base_perspective.png", alone, [(w * 1.35, -h * 0.98, 135), middle, (0, 0, 1)])
    picture("base_back_perspective.png", alone, [(-w * 0.35, h * 1.98, 135), middle, (0, 0, 1)])
    picture("base_with_board.png", exploded, [(w * 1.62, -h * 1.28, 115), (w / 2, h / 2, 12), (0, 0, 1)])


if __name__ == "__main__":
    main()
