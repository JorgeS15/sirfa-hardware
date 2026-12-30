#!/usr/bin/env python3
"""Aluminium base of the RF board, generated from SIRFA_RF.kicad_pcb.

The outline, the threaded holes and every pocket come from the PCB file, so the part is
rebuilt by running this script again after a change to the board:

    pip install cadquery shapely
    python mechanical/rf_base/rf_base.py

Coordinates of the part: X to the right and Y up, seen from the top (component side) of the
board, with the origin at the bottom left corner. Z = 0 is the face where the board rests.
"""
import argparse
import math
import re
from pathlib import Path

import cadquery as cq
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ---- Values to choose (mm) --------------------------------------------------------------
THICKNESS = 5.0        # total thickness of the base: leaves 1.5 mm under the deep pockets
DEEP = 3.5             # pockets of the header pins and SMA legs
SHALLOW = 2.0          # pockets of the capacitors, tracks and vias on the bottom layer
CLEARANCE = 1.0        # from the edge of a pocket to the copper or part inside it
SMALL_CLEARANCE = 1.4  # the same for tracks and vias, so that the cutter fits around a track of 0.2 mm
CORNER_RADIUS = 1.5    # inner corners of the pockets (3 mm cutter)
MIN_WALL = 1.5         # thinner walls between pockets, or to the edge, are removed
SMALL_WALL = 3.0       # the same for the shallow pockets, for a simpler contour
THREAD = "M3"          # thread of the holes under the mounting holes of the board
TAP_DRILL = 2.5        # hole modelled for the thread (M3 x 0.5)
BOSS = 7.0             # diameter kept flat around each hole (the pad has 6.4 mm)
SMA_TONGUE = True      # keep a support under the signal pin, between the two legs of the SMA
# -----------------------------------------------------------------------------------------

EDGE_LAUNCH = "TMB-E9F2"      # 2.92 mm connector: its body goes around the board edge
SMA = "SMA_Amphenol_132289"


def parse(text):
    """Reads a KiCad file into nested lists."""
    stack = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()]+)', text):
        if m[2] == "(":
            stack.append([])
        elif m[2] == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(m[1] if m[1] is not None else m[3])
    return stack[0][0]


def every(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def first(node, key):
    found = every(node, key)
    return found[0] if found else None


def numbers(node):
    return [float(v) for v in node[1:]]


class Board:
    """The features of the board that touch or cross its bottom face."""

    def __init__(self, path):
        pcb = parse(Path(path).read_text(encoding="utf-8"))
        self.revision = first(first(pcb, "title_block"), "rev")[1]
        xs, ys = [], []
        for kind in ("gr_line", "gr_rect"):
            for line in every(pcb, kind):
                if first(line, "layer")[1] == "Edge.Cuts":
                    for end in ("start", "end"):
                        x, y = numbers(first(line, end))[:2]
                        xs.append(x)
                        ys.append(y)
        self.x0, self.y0 = min(xs), max(ys)
        self.width, self.height = max(xs) - min(xs), max(ys) - min(ys)
        self.outline = box(0, 0, self.width, self.height)

        self.holes = {}      # mounting holes: reference -> (x, y)
        self.pins = []       # solder pads of the through-hole pins
        self.headers = []    # area of the pins of each header
        self.sma = []        # bottom pads of the SMA legs, by connector
        self.launch = []     # part of the 2.92 mm connectors inside the board
        self.bottom = []     # capacitors, tracks and vias that are not GND
        for fp in every(pcb, "footprint"):
            self.footprint(fp)
        for kind in ("segment", "arc"):
            for track in every(pcb, kind):
                if "B.Cu" in (first(track, "layer") or first(track, "layers")) and self.net(track) != "GND":
                    ends = [self.point(*numbers(first(track, k))[:2])
                            for k in ("start", "mid", "end") if first(track, k)]
                    self.bottom.append(LineString(ends).buffer(numbers(first(track, "width"))[0] / 2))
        for via in every(pcb, "via"):
            if self.net(via) != "GND":
                self.bottom.append(Point(self.point(*numbers(first(via, "at"))[:2]))
                                   .buffer(numbers(first(via, "size"))[0] / 2))

    @staticmethod
    def net(node):
        net = first(node, "net")
        return net[-1] if net else ""

    def point(self, x, y):
        return x - self.x0, self.y0 - y

    def footprint(self, fp):
        ref = next(p[2] for p in every(fp, "property") if p[1] == "Reference")
        fx, fy, *rot = numbers(first(fp, "at"))
        angle = math.radians(rot[0] if rot else 0)

        def place(x, y):
            return self.point(fx + x * math.cos(angle) + y * math.sin(angle),
                              fy - x * math.sin(angle) + y * math.cos(angle))

        def rectangle(xa, ya, xb, yb):
            return Polygon([place(xa, ya), place(xb, ya), place(xb, yb), place(xa, yb)])

        if fp[1].startswith("MountingHole"):
            drill = numbers(first(every(fp, "pad")[0], "drill"))[0]
            if abs(drill - 3.2) > 0.01:
                raise SystemExit(f"{ref}: hole of {drill} mm, but the base only has {THREAD} threads")
            self.holes[ref] = place(0, 0)
            return
        if EDGE_LAUNCH in fp[1]:
            body = next(r for r in every(fp, "fp_rect")
                        if first(r, "layer")[1] == "F.Fab" and numbers(first(r, "end"))[0] > 0)
            xa, ya = numbers(first(body, "start"))
            xb, yb = numbers(first(body, "end"))
            self.launch.append(rectangle(xa, ya, xb, yb))
            return
        bottom_pads, pins = [], []
        for pad in every(fp, "pad"):
            x, y, *pad_rot = numbers(first(pad, "at"))
            w, h = numbers(first(pad, "size"))[:2]
            turn = math.radians(pad_rot[0] if pad_rot else 0)
            px, py = place(x, y)
            corners = [(px + a * math.cos(turn) - b * math.sin(turn),
                        py + a * math.sin(turn) + b * math.cos(turn))
                       for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
            layers = first(pad, "layers")[1:]
            if pad[2] == "thru_hole":
                # The vias of a GND pad are flush with the board and may touch the base.
                if numbers(first(pad, "drill"))[0] > 0.5:
                    pins.append(Polygon(corners))
                elif self.net(pad) != "GND":
                    self.bottom.append(Polygon(corners))
            elif pad[2] == "np_thru_hole":
                raise SystemExit(f"{ref}: hole without plating, not foreseen in this script")
            elif "B.Cu" in layers:
                bottom_pads.append(Polygon(corners))
        if pins:
            self.pins += pins
            self.headers.append(unary_union(pins).envelope)
        if not bottom_pads:
            return
        if SMA in fp[1]:
            self.sma.append(bottom_pads)
        else:
            self.bottom.append(unary_union(bottom_pads).envelope)


def pocket(shapes, clearance=CLEARANCE, wall=MIN_WALL):
    """Joins the shapes with their clearance, without thin walls or sharp inner corners."""
    if not shapes:
        return Polygon()
    area = unary_union([s.buffer(clearance) for s in shapes])
    area = area.buffer(wall / 2).buffer(-wall / 2)
    area = area.buffer(-CORNER_RADIUS).buffer(CORNER_RADIUS)
    return area


def boxes(shapes, board, clearance=CLEARANCE):
    """Rectangles around the shapes: joined when the wall between them would be too thin, and
    open to the outside when they are too near the edge of the board."""
    todo = [s.envelope for s in shapes]
    joined = []
    while todo:
        shape = todo.pop()
        near = next((s for s in todo if s.distance(shape) < 2 * clearance + MIN_WALL), None)
        if near is None:
            joined.append(shape)
        else:
            todo.remove(near)
            todo.append(shape.union(near).envelope)
    limit = clearance + MIN_WALL
    result = []
    for shape in joined:
        x0, y0, x1, y1 = shape.bounds
        result.append(box(-5 if x0 < limit else x0, -5 if y0 < limit else y0,
                          board.width + 5 if board.width - x1 < limit else x1,
                          board.height + 5 if board.height - y1 < limit else y1))
    return result


def layout(board):
    """Plan of the three depths: through, deep and shallow."""
    bosses = unary_union([Point(p).buffer(BOSS / 2) for p in board.holes.values()])
    through = pocket(board.launch)
    legs = [leg for pads in board.sma for leg in (pads if SMA_TONGUE else [unary_union(pads)])]
    deep = pocket(boxes(board.headers + legs, board)).difference(bosses)
    at_edge = [b for b in boxes(board.bottom, board, SMALL_CLEARANCE) if not b.within(board.outline)]
    shallow = pocket(board.bottom + at_edge, SMALL_CLEARANCE, SMALL_WALL).difference(bosses)
    # A thin wall between two depths is removed as well.
    joined = pocket([through, deep, shallow], 0).difference(bosses)
    shallow = joined.difference(unary_union([through, deep]))
    return tuple(area.intersection(board.outline) for area in (through, deep, shallow))


def polygons(area):
    return [g for g in getattr(area, "geoms", [area]) if g.geom_type == "Polygon" and g.area > 0.01]


def outline_of(ring):
    """Contour with true arcs, instead of the short lines that shapely uses for them."""
    points = []
    for p in list(ring.coords)[:-1]:
        if not points or math.dist(p, points[-1]) > 0.005:
            points.append(p)
    if math.dist(points[0], points[-1]) <= 0.005:
        points.pop()
    count = len(points)
    start = max(range(count), key=lambda i: math.dist(points[i - 1], points[i]))
    points = points[start:] + points[:start + 1]

    def on_arc(i, j):
        """True if the points i to j are on one circle, at small steps."""
        run = points[i:j + 1]
        if any(math.dist(a, b) > 0.5 for a, b in zip(run, run[1:])):
            return False
        (ax, ay), (bx, by), (cx, cy) = run[0], run[len(run) // 2], run[-1]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-9:
            return False
        a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
        centre = ((a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d,
                  (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d)
        radius = math.dist(centre, run[0])
        return radius < 20 and all(abs(math.dist(centre, p) - radius) < 0.003 for p in run)

    path = cq.Workplane("XY").moveTo(*points[0])
    i = 0
    while i < count:
        j = i + 3
        while j <= count and on_arc(i, j):
            j += 1
        j -= 1
        if j >= i + 3:
            middle = (i + j) // 2
            path = path.threePointArc(points[middle], points[j])
            i = j
        else:
            path = path.lineTo(*points[i + 1])
            i += 1
    return path.close() if math.dist(points[0], points[count]) > 1e-9 else path.wire()


def cut(solid, area, depth):
    for poly in polygons(area):
        tool = outline_of(poly.exterior).extrude(-depth)
        for ring in poly.interiors:
            tool = tool.cut(outline_of(ring).extrude(-depth))
        solid = solid.cut(tool)
    return solid


def build(board, plan):
    through, deep, shallow = plan
    solid = cq.Workplane("XY").box(board.width, board.height, THICKNESS, centered=False)
    solid = solid.translate((0, 0, -THICKNESS))
    solid = cut(solid, shallow, SHALLOW)
    solid = cut(solid, deep, DEEP)
    solid = cut(solid, through, THICKNESS)
    for x, y in board.holes.values():
        solid = solid.cut(cq.Workplane("XY").center(x, y).circle(TAP_DRILL / 2).extrude(-THICKNESS))
    return solid


def check(board, plan, solid):
    """Measures the finished plan against the board. Stops if something would touch the base."""
    through, deep, shallow = plan
    pockets = unary_union(plan)
    contact = board.outline.difference(pockets)
    bosses = unary_union([Point(p).buffer(BOSS / 2) for p in board.holes.values()])
    groups = {
        "header pins": (board.pins, board.outline.difference(deep.union(through))),
        "SMA legs": ([p for c in board.sma for p in c], board.outline.difference(deep.union(through))),
        "2.92 mm connectors": (board.launch, board.outline.difference(through)),
        "bottom parts, tracks and vias": (board.bottom, contact),
    }
    lines, good = [], True
    for name, (shapes, metal) in groups.items():
        gap = min(s.distance(metal) for s in shapes)
        good &= gap >= 0.6
        lines.append(f"{name}: {len(shapes)} items, smallest distance to the metal {gap:.2f} mm")
    good &= bosses.within(contact.buffer(0.01))
    shape = solid.val()
    volume = shape.Volume()
    expected = (board.outline.area * THICKNESS - shallow.area * SHALLOW - deep.area * DEEP - through.area * THICKNESS
                - len(board.holes) * math.pi * (TAP_DRILL / 2) ** 2 * THICKNESS)
    good &= abs(volume - expected) < 5
    good &= shape.isValid() and len(solid.solids().vals()) == 1
    lines += [
        f"face in contact with the board: {contact.area:.0f} mm2 of {board.outline.area:.0f} mm2 "
        f"({100 * contact.area / board.outline.area:.0f} %)",
        f"volume {volume / 1000:.1f} cm3, about {volume * 2.7e-3:.0f} g in aluminium (2.70 g/cm3)",
        f"threads {THREAD}: " + ", ".join(f"{r} ({x:.2f}, {y:.2f})" for r, (x, y) in sorted(board.holes.items())),
    ]
    return good, lines


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--pcb", default=ROOT / "SIRFA_RF/SIRFA_RF.kicad_pcb")
    args.add_argument("--out", default=HERE, type=Path)
    args.add_argument("--stl", type=Path, help="write only this STL file, for the 3D viewer")
    args = args.parse_args()
    board = Board(args.pcb)
    plan = layout(board)
    solid = build(board, plan)
    good, lines = check(board, plan, solid)
    print(f"RF board rev. {board.revision}, base {board.width:g} x {board.height:g} x {THICKNESS:g} mm")
    print("\n".join(lines))
    if not good:
        raise SystemExit("The base does not fit the board: nothing was exported")
    if args.stl:
        cq.exporters.export(solid, str(args.stl), tolerance=0.01, angularTolerance=0.15, opt={"ascii": False})
        print(f"Exported {args.stl.name}")
    else:
        cq.exporters.export(solid, str(args.out / "SIRFA_RF_base.step"))
        print("Exported SIRFA_RF_base.step")


if __name__ == "__main__":
    main()
