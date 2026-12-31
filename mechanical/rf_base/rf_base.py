#!/usr/bin/env python3
"""Aluminium base of the RF board, generated from the PCB files.

A tray: the RF board lies on the floor and the walls go up to the bottom face of the motherboard,
which is as large as the tray, rests on the walls and closes the box. The outline, the threaded holes, the pockets and the openings of the
connectors come from the PCB files, so the part is rebuilt by running this script again after a change to the board:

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
THICKNESS = 5.0        # thickness of the floor: leaves 1.5 mm under the deep pockets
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
WALL = 3.5             # thickness of the walls
GAP = 0.5              # between the edge of the boards and the walls
WALL_TOP = 11.70       # bottom face of the motherboard above the floor: RF board and 11 mm spacers
WALL_RADIUS = 2.0      # inner corners of the walls (4 mm cutter)
SMA_FLANGE = (9.52, 1.55)    # width and thickness of the flange, outside the board edge
SMA_BARREL = 6.35            # diameter of the thread
FIT = 0.6                    # around the connectors, in the walls
# Screws of the motherboard, in the middle of the walls: positions along each side of the board.
LID_SCREWS = {"left": (4, 27, 64, 94), "right": (4, 32, 94),
              "bottom": (5.5, 21.4, 34.5, 52, 64, 84, 97), "top": (4, 44, 62, 80, 96)}
LID_TAP = 1.6          # M2 x 0.4
LID_DEPTH = (6.0, 7.0) # thread and hole
LID_HEAD = 4.0         # diameter kept free on the motherboard
LEG_FIT = 0.3          # around the pads of the motherboard that fall on the wall
LEG_DEPTH = 2.5        # recess of the wall under the pins of the motherboard that fall on it
DISPLAY_SCREWS = [(-0.2, 36.0)]   # screw of the display that falls on the wall
DISPLAY_HEAD = (4.4, 3.0)         # diameter and depth of its recess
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
        self.barrels = []    # the same connectors outside the board, up to the cable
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
            barrel = next(r for r in every(fp, "fp_rect")
                          if first(r, "layer")[1] == "F.Fab" and numbers(first(r, "end"))[0] < 0)
            self.barrels.append(rectangle(*numbers(first(barrel, "start")), *numbers(first(barrel, "end"))))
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


def boxes(shapes, board, clearance=CLEARANCE, reach=None):
    """Rectangles around the shapes: joined when the wall between them would be too thin, and
    extended up to the wall when they are too near the edge of the board (or by reach)."""
    reach = GAP - clearance if reach is None else reach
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
        result.append(box(min(x0, -reach) if x0 < limit else x0, min(y0, -reach) if y0 < limit else y0,
                          max(x1, board.width + reach) if board.width - x1 < limit else x1,
                          max(y1, board.height + reach) if board.height - y1 < limit else y1))
    return result


def layout(board):
    """Plan of the three depths: through, deep and shallow."""
    bosses = unary_union([Point(p).buffer(BOSS / 2) for p in board.holes.values()])
    through = pocket(board.launch)
    legs = [leg for pads in board.sma for leg in (pads if SMA_TONGUE else [unary_union(pads)])]
    deep = pocket(boxes(board.headers, board) + boxes(legs, board, reach=5)).difference(bosses)
    at_edge = [b for b in boxes(board.bottom, board, SMALL_CLEARANCE) if b.distance(board.outline.exterior) < 1]
    shallow = pocket(board.bottom + at_edge, SMALL_CLEARANCE, SMALL_WALL).difference(bosses)
    # A thin wall between two depths is removed as well.
    joined = pocket([through, deep, shallow], 0).difference(bosses)
    shallow = joined.difference(unary_union([through, deep]))
    return tuple(area.intersection(board.outline.buffer(GAP, join_style=2)) for area in (through, deep, shallow))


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


def side_of(shape, board):
    """Edge of the board nearest to a shape, and the position of the shape along it."""
    x0, y0, x1, y1 = shape.bounds
    near = {"left": x0, "right": board.width - x1, "bottom": y0, "top": board.height - y1}
    side = min(near, key=near.get)
    return side, (y0 + y1) / 2 if side in ("left", "right") else (x0 + x1) / 2


def strip(board, side, centre, width, start, end):
    """Rectangle across an edge of the board, from start to end millimetres outside it."""
    a, b = centre - width / 2, centre + width / 2
    return {"left": lambda: box(-end, a, -start, b),
            "right": lambda: box(board.width + start, a, board.width + end, b),
            "bottom": lambda: box(a, -end, b, -start),
            "top": lambda: box(a, board.height + start, b, board.height + end)}[side]()


class Walls:
    """Plan of the walls: the cavity, the openings of each connector and what passes there."""

    def __init__(self, board, motherboard):
        out = GAP + WALL
        self.outer = board.outline.buffer(out, join_style=2)
        self.flanges, self.threads, slots = [], [], []
        for pads in board.sma:
            side, centre = side_of(unary_union(pads), board)
            self.flanges.append(strip(board, side, centre, SMA_FLANGE[0], 0, SMA_FLANGE[1]))
            self.threads.append(strip(board, side, centre, SMA_BARREL, 0, out))
            # The corners of the cutter stay clear of the corners of the flange.
            slots.append(strip(board, side, centre, SMA_FLANGE[0] + 2 * WALL_RADIUS, -4, SMA_FLANGE[1] + FIT / 2))
            slots.append(strip(board, side, centre, SMA_BARREL + 2 * FIT, 0, out + 5))
        launch = []
        for body, barrel in zip(board.launch, board.barrels):
            side, centre = side_of(body, board)
            launch += [body.envelope.buffer(CLEARANCE, join_style=2),
                       strip(board, side, centre, barrel.bounds[3] - barrel.bounds[1] + 2 * FIT, 0, out + 5)]
        cavity = board.outline.buffer(GAP, join_style=2)

        def cutter(area, radius):
            area = area.buffer(MIN_WALL / 2, join_style=2).buffer(-MIN_WALL / 2, join_style=2)
            return area.buffer(-radius).buffer(radius)

        # The corners of the boards are square, so the cutter goes a little into each corner.
        x0, y0, x1, y1 = cavity.bounds
        reliefs = [Point(x, y).buffer(WALL_RADIUS) for x in (x0 + 0.5, x1 - 0.5) for y in (y0 + 0.5, y1 - 0.5)]
        self.through = cutter(unary_union(launch), CORNER_RADIUS).intersection(self.outer)
        self.deep = cutter(unary_union(slots), WALL_RADIUS).intersection(self.outer).difference(board.outline)
        self.cavity = unary_union([cutter(unary_union([cavity, self.deep, self.through]), WALL_RADIUS), *reliefs,
                                   self.deep, self.through]).intersection(self.outer)
        # Recesses in the top of the walls for what comes out below the motherboard.
        legs = []
        for fp in every(motherboard, "footprint"):
            fx, fy, *rot = numbers(first(fp, "at"))
            angle = math.radians(rot[0] if rot else 0)
            for pad in every(fp, "pad"):
                if pad[2] == "smd" or fp[1].startswith("MountingHole"):
                    continue
                x, y = numbers(first(pad, "at"))[:2]
                size = max(numbers(first(pad, "size"))[:2])
                legs.append(Point(board.point(fx + x * math.cos(angle) + y * math.sin(angle),
                                              fy - x * math.sin(angle) + y * math.cos(angle))).buffer(size / 2))
        self.legs = [leg for leg in legs if leg.distance(self.outer.difference(self.cavity)) < LEG_FIT]
        near = unary_union([leg.envelope.buffer(LEG_FIT, join_style=2) for leg in self.legs])
        near = near.union(near.buffer(2, join_style=2).buffer(-2, join_style=2)) if self.legs else Polygon()
        half = GAP + WALL / 2
        self.screws = [{"left": (-half, at), "right": (board.width + half, at), "bottom": (at, -half),
                        "top": (at, board.height + half)}[side] for side, places in LID_SCREWS.items() for at in places]
        self.recesses = [(near, LEG_DEPTH),
                         (unary_union([Point(p).buffer(DISPLAY_HEAD[0] / 2) for p in DISPLAY_SCREWS]), DISPLAY_HEAD[1])]
        self.recesses = [(area.intersection(self.outer), depth) for area, depth in self.recesses]
        removed = unary_union([self.cavity] + [area for area, _ in self.recesses])
        self.rim = self.outer.buffer(-3).buffer(3).difference(removed)


def cut(solid, area, top, bottom):
    for poly in polygons(area):
        tool = outline_of(poly.exterior).extrude(bottom - top)
        for ring in poly.interiors:
            tool = tool.cut(outline_of(ring).extrude(bottom - top))
        solid = solid.cut(tool.translate((0, 0, top)))
    return solid


def build(board, plan, walls):
    through, deep, shallow = plan
    x0, y0, x1, y1 = walls.outer.bounds
    solid = cq.Workplane("XY").box(x1 - x0, y1 - y0, THICKNESS + WALL_TOP, centered=False)
    solid = solid.edges("|Z").fillet(3).translate((x0, y0, -THICKNESS))
    solid = cut(solid, walls.cavity, WALL_TOP + 1, 0)
    for area, depth in walls.recesses:
        solid = cut(solid, area, WALL_TOP + 1, WALL_TOP - depth)
    for x, y in walls.screws:
        solid = solid.cut(cq.Workplane("XY", origin=(x, y, WALL_TOP)).circle(LID_TAP / 2).extrude(-LID_DEPTH[1]))
    solid = cut(solid, shallow, 0, -SHALLOW)
    # The pockets that end at the edge of the board go on up to the wall or through its openings.
    solid = cut(solid, unary_union([deep, walls.deep]), 0, -DEEP)
    solid = cut(solid, unary_union([through, walls.through]), 0, -THICKNESS)
    for x, y in board.holes.values():
        solid = solid.cut(cq.Workplane("XY").center(x, y).circle(TAP_DRILL / 2).extrude(-THICKNESS))
    return solid


def check(board, plan, walls, solid):
    """Measures the finished plan against the board. Stops if something would touch the base."""
    through, deep, shallow = plan
    contact = board.outline.difference(unary_union([*plan, walls.deep, walls.through]))
    bosses = unary_union([Point(p).buffer(BOSS / 2) for p in board.holes.values()])
    floor = board.outline.difference(deep.union(through))
    around = walls.outer.difference(walls.cavity)
    groups = {
        "header pins": (board.pins, floor, 0.6),
        "SMA legs": ([p for c in board.sma for p in c], floor, 0.6),
        "2.92 mm connectors, floor": (board.launch, board.outline.difference(through), 0.6),
        "bottom parts, tracks and vias": (board.bottom, contact, 0.6),
        "edge of the boards to the walls": ([board.outline], around, 0.45),
        "SMA flanges to the walls": (walls.flanges, around, 0.25),
        "SMA threads to the walls": (walls.threads, around, 0.5),
        "2.92 mm connectors to the walls": (board.launch + [b.intersection(walls.outer) for b in board.barrels], around, 0.5),
    }
    screws = [Point(p) for p in walls.screws]
    lines, good = [], True
    for name, (shapes, metal, least) in groups.items():
        gap = min(s.distance(metal) for s in shapes)
        good &= gap >= least
        lines.append(f"{name}: {len(shapes)} items, smallest distance to the metal {gap:.2f} mm")
    good &= bosses.within(contact.buffer(0.01))
    wall = min(p.distance(walls.rim.boundary) for p in screws) - LID_TAP / 2
    good &= wall >= 0.8 and all(walls.rim.contains(p) for p in screws)
    lines.append(f"motherboard screws M2: {len(screws)} threads, thinnest metal around them {wall:.2f} mm")
    lines.append(f"motherboard on the walls: {walls.rim.area:.0f} mm2, {len(walls.legs)} pins over a recess")
    shape = solid.val()
    volume = shape.Volume()
    good &= shape.isValid() and len(solid.solids().vals()) == 1
    lines += [
        f"face in contact with the board: {contact.area:.0f} mm2 of {board.outline.area:.0f} mm2 "
        f"({100 * contact.area / board.outline.area:.0f} %)",
        f"volume {volume / 1000:.1f} cm3, about {volume * 2.7e-3:.0f} g in aluminium (2.70 g/cm3)",
        "motherboard screws: " + ", ".join(f"({x:g}, {y:g})" for x, y in walls.screws),
        f"threads {THREAD}: " + ", ".join(f"{r} ({x:.2f}, {y:.2f})" for r, (x, y) in sorted(board.holes.items())),
    ]
    return good, lines


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--pcb", default=ROOT / "SIRFA_RF/SIRFA_RF.kicad_pcb")
    args.add_argument("--mb", default=ROOT / "SIRFA_MB/SIRFA_MB.kicad_pcb")
    args.add_argument("--out", default=HERE, type=Path)
    args.add_argument("--stl", type=Path, help="write only this STL file, for the 3D viewer")
    args = args.parse_args()
    board = Board(args.pcb)
    plan = layout(board)
    walls = Walls(board, parse(Path(args.mb).read_text(encoding="utf-8")))
    solid = build(board, plan, walls)
    good, lines = check(board, plan, walls, solid)
    print(f"RF board rev. {board.revision}, base "
          f"{board.width + 2 * (GAP + WALL):g} x {board.height + 2 * (GAP + WALL):g} x {THICKNESS + WALL_TOP:.2f} mm")
    print("\n".join(lines))
    if not good:
        raise SystemExit("The base does not fit the board: nothing was exported")
    file = args.stl or args.out / "SIRFA_RF_base.step"
    file.unlink(missing_ok=True)
    if args.stl:
        cq.exporters.export(solid, str(file), tolerance=0.01, angularTolerance=0.15, opt={"ascii": False})
    else:
        cq.exporters.export(solid, str(file))
    if not file.exists():       # the exporter does not complain when it cannot write
        raise SystemExit(f"{file} could not be written")
    print(f"Exported {file.name}")


if __name__ == "__main__":
    main()
