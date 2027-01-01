#!/usr/bin/env python3
"""Aluminium base of the RF board, generated from the PCB files.

A tray: the RF board lies on the floor and the walls go up to the bottom face of the motherboard,
which rests on the walls and closes the box. A rim outside the motherboard makes the base flush with
the printed cover. The outline, the threaded holes, the pockets and the openings of the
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
THICKNESS = 6.5        # thickness of the floor: leaves 1.5 mm under the pockets of the connectors
DEEP = 3.5             # pockets of the header pins
CLAMP_DEEP = 5.0       # pockets of the clamp connectors, with the ends of their screws
SHALLOW = 2.0          # pockets of the capacitors, tracks and vias on the bottom layer
CLEARANCE = 1.0        # from the edge of a pocket to the copper or part inside it
SMALL_CLEARANCE = 1.4  # the same for tracks and vias, so that the cutter fits around a track of 0.2 mm
CORNER_RADIUS = 1.5    # inner corners of the pockets (3 mm cutter)
MIN_WALL = 1.5         # thinner walls between pockets, or to the edge, are removed
SMALL_WALL = 3.0       # the same for the shallow pockets, for a simpler contour
TIP = 0.3              # radius given to the sharp tips where two pockets meet
THREAD = "M3"          # thread of the holes under the mounting holes of the board
TAP_DRILL = 2.5        # hole modelled for the thread (M3 x 0.5)
BOSS = 7.0             # diameter kept flat around each hole (the pad has 6.4 mm)
WALL = 3.5             # thickness of the walls under the motherboard
RIM = 3.0              # added outside them, flush with the printed cover that goes around the motherboard
NUT = 14.0             # width of the recess of the rim at each RF connector, for the nut of the cable
USB = ("J1", 14.0, 1.0)    # recess of the rim under the USB plug: connector, width and depth
GAP = 0.5              # between the edge of the boards and the walls
BOARD = (0.65, 0.1)    # finished thickness of the RF board and its tolerance, from JLCPCB
SPACER = 11.0          # spacers between the boards, at H1, H2 and H3
HEADERS = 11.11        # between the boards with the headers pushed to the end, in their KiCad 3D models
WALL_TOP = sum(BOARD) + SPACER    # bottom face of the motherboard above the floor: never lower than the spacers
WALL_RADIUS = 2.0      # inner corners of the walls (4 mm cutter)
# Clamp connector JZW, 2.92 mm or SMA. Only the width and the length of 14.5 mm have a dimension
# in its drawing; the others are measured on it, to be checked with a real part.
CLAMP_BODY = (14.0, 5.4)     # width and depth over the board, from its edge
CLAMP_BELOW = 4.5            # below the bottom face of the board
BARREL = 6.35                # diameter of the thread
FIT = 0.6                    # around the connectors, in the walls
# Screws of the motherboard: the M2 holes of its PCB, which stand in the middle of the walls.
LID_HOLE = "MountingHole_2.2mm_M2"
LID_TAP = 1.6          # M2 x 0.4
LID_DEPTH = (6.0, 7.0) # thread and hole
LEG_FIT = 0.3          # around the pads of the motherboard that fall on the wall
LEG_DEPTH = 2.5        # recess of the wall under the pins of the motherboard that fall on it
DISPLAY_HEAD = (4.4, 3.0)         # diameter and depth of the recess for a screw of the display
# -----------------------------------------------------------------------------------------

CLAMP = "JZW"      # in the name of the footprint, which has its origin on the edge of the board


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
        self.clamps = []     # connectors: edge of the board and position along it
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
        if CLAMP in fp[1]:
            x, y = place(0, 0)
            if abs(Point(x, y).distance(self.outline.exterior)) > 0.05:
                raise SystemExit(f"{ref}: its origin is not on the edge of the board")
            self.clamps.append(side_of(Point(x, y), self))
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
    """Plan of the three depths: pockets of the connectors, of the header pins and of the rest."""
    bosses = unary_union([Point(p).buffer(BOSS / 2) for p in board.holes.values()])
    width, depth = CLAMP_BODY
    clamps = pocket([strip(board, *clamp, width, -depth, 5) for clamp in board.clamps]).difference(bosses)
    deep = pocket(boxes(board.headers, board)).difference(unary_union([bosses, clamps]))
    at_edge = [b for b in boxes(board.bottom, board, SMALL_CLEARANCE) if b.distance(board.outline.exterior) < 1]
    shallow = pocket(board.bottom + at_edge, SMALL_CLEARANCE, SMALL_WALL).difference(bosses)
    # A thin wall between two depths is removed as well.
    joined = pocket([clamps, deep, shallow], 0).difference(bosses)
    shallow = joined.difference(unary_union([clamps, deep]))
    return tuple(area.intersection(board.outline.buffer(GAP, join_style=2)) for area in (clamps, deep, shallow))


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
        inner, out = GAP + WALL, GAP + WALL + RIM
        self.outer = board.outline.buffer(out, join_style=2)
        self.threads = [strip(board, *clamp, BARREL, 0, out) for clamp in board.clamps]
        slots = [strip(board, *clamp, BARREL + 2 * FIT, 0, out + 5) for clamp in board.clamps]
        # Joined where the metal between two connectors would be thin, with corners for the cutter.
        nuts = unary_union([strip(board, *clamp, NUT, inner, out + 9) for clamp in board.clamps])
        nuts = nuts.buffer(RIM, join_style=2).buffer(-RIM, join_style=2)
        slots.append(nuts.buffer(-WALL_RADIUS).buffer(WALL_RADIUS))
        cavity = board.outline.buffer(GAP, join_style=2)

        def cutter(area, radius):
            area = area.buffer(MIN_WALL / 2, join_style=2).buffer(-MIN_WALL / 2, join_style=2)
            return area.buffer(-radius).buffer(radius)

        # The corners of the boards are square, so the cutter goes a little into each corner.
        x0, y0, x1, y1 = cavity.bounds
        reliefs = [Point(x, y).buffer(WALL_RADIUS) for x in (x0 + 0.5, x1 - 0.5) for y in (y0 + 0.5, y1 - 0.5)]
        # They go on outside the part, up to a straight line.
        self.slots = unary_union(slots).intersection(self.outer.buffer(2, join_style=2))
        self.cavity = unary_union([cutter(cavity, WALL_RADIUS), *reliefs, self.slots]).intersection(self.outer)
        # Recesses in the top of the walls for what comes out below the motherboard.
        legs, self.screws, display = [], [], []
        for fp in every(motherboard, "footprint"):
            fx, fy, *rot = numbers(first(fp, "at"))
            angle = math.radians(rot[0] if rot else 0)
            if next(p[2] for p in every(fp, "property") if p[1] == "Reference") == USB[0]:
                usb = strip(board, "bottom", board.point(fx, fy)[0], USB[1], inner, out + 9)
                usb = usb.buffer(-WALL_RADIUS).buffer(WALL_RADIUS)
            if "MountingHole" in fp[1]:
                hole = Point(board.point(fx, fy))
                if LID_HOLE in fp[1]:
                    self.screws.append((hole.x, hole.y))
                elif hole.distance(self.outer.difference(self.cavity)) < DISPLAY_HEAD[0] / 2:
                    display.append(hole)
                continue
            for pad in every(fp, "pad"):
                if pad[2] == "smd":
                    continue
                x, y = numbers(first(pad, "at"))[:2]
                size = max(numbers(first(pad, "size"))[:2])
                legs.append(Point(board.point(fx + x * math.cos(angle) + y * math.sin(angle),
                                              fy - x * math.sin(angle) + y * math.cos(angle))).buffer(size / 2))
        self.legs = [leg for leg in legs if leg.distance(self.outer.difference(self.cavity)) < LEG_FIT]
        near = unary_union([leg.envelope.buffer(LEG_FIT, join_style=2) for leg in self.legs])
        near = near.union(near.buffer(2, join_style=2).buffer(-2, join_style=2)) if self.legs else Polygon()
        self.screws.sort()
        self.recesses = [(near, LEG_DEPTH),
                         (unary_union([p.buffer(DISPLAY_HEAD[0] / 2) for p in display]), DISPLAY_HEAD[1]),
                         (usb, USB[2])]
        self.recesses = [(area.intersection(self.outer), depth) for area, depth in self.recesses]
        removed = unary_union([self.cavity] + [area for area, _ in self.recesses])
        self.rim = self.outer.buffer(-3).buffer(3).difference(removed)


def cut(solid, area, top, bottom):
    for poly in polygons(area):
        tool = outline_of(poly.exterior).extrude(bottom - top)
        for ring in poly.interiors:
            tool = tool.cut(outline_of(ring).extrude(bottom - top))
        # A cut that fails gives no error, so its volume is compared with the common part of both.
        tool = tool.translate((0, 0, top))
        for tolerance in (None, 1e-4, 1e-3, 5e-3):
            result = solid.cut(tool, tol=tolerance)
            removed = solid.val().Volume() - result.val().Volume()
            if abs(removed - solid.intersect(tool, tol=tolerance).val().Volume()) < 0.01 * removed + 0.5:
                break
        else:
            raise SystemExit(f"The cut at {poly.representative_point().wkt} from {top} to {bottom} mm failed")
        solid = result
    return solid


def build(board, plan, walls):
    clamps, deep, shallow = plan
    x0, y0, x1, y1 = walls.outer.bounds
    solid = cq.Workplane("XY").box(x1 - x0, y1 - y0, THICKNESS + WALL_TOP, centered=False)
    solid = solid.edges("|Z").fillet(3).translate((x0, y0, -THICKNESS))
    solid = cut(solid, walls.cavity, WALL_TOP + 1, 0)
    for area, depth in walls.recesses:
        solid = cut(solid, area, WALL_TOP + 1, WALL_TOP - depth)
    for x, y in walls.screws:
        solid = solid.cut(cq.Workplane("XY", origin=(x, y, WALL_TOP)).circle(LID_TAP / 2).extrude(-LID_DEPTH[1]))
    # In layers, each with the whole area that is open at its depth: pockets that touch along an
    # arc give an invalid solid when they are cut one by one, or when a sharp tip is left there.
    def layer(*areas):
        return unary_union(areas).buffer(TIP).buffer(-2 * TIP).buffer(TIP)

    lowest = unary_union([clamps, walls.slots])
    solid = cut(solid, layer(lowest, deep, shallow), 0, -SHALLOW)
    solid = cut(solid, layer(lowest, deep), -SHALLOW, -DEEP)
    solid = cut(solid, layer(lowest), -DEEP, -CLAMP_DEEP)
    for x, y in board.holes.values():
        solid = solid.cut(cq.Workplane("XY").center(x, y).circle(TAP_DRILL / 2).extrude(-THICKNESS))
    return solid


def check(board, plan, walls, solid):
    """Measures the finished plan against the board. Stops if something would touch the base."""
    clamps, deep, shallow = plan
    contact = board.outline.difference(unary_union(plan))
    bosses = unary_union([Point(p).buffer(BOSS / 2) for p in board.holes.values()])
    floor = board.outline.difference(deep.union(clamps))
    around = walls.outer.difference(walls.cavity)
    groups = {
        "header pins": (board.pins, floor, 0.6),
        "connectors, floor": ([strip(board, *c, CLAMP_BODY[0], -CLAMP_BODY[1], 0) for c in board.clamps],
                              board.outline.difference(clamps), 0.6),
        "bottom parts, tracks and vias": (board.bottom, contact, 0.6),
        "edge of the boards to the walls": ([board.outline], around, 0.45),
        "connector threads to the walls": (walls.threads, around, 0.5),
    }
    screws = [Point(p) for p in walls.screws]
    lines, good = [], True
    for name, (shapes, metal, least) in groups.items():
        gap = min(s.distance(metal) for s in shapes)
        good &= gap >= least
        lines.append(f"{name}: {len(shapes)} items, smallest distance to the metal {gap:.2f} mm")
    good &= len(board.clamps) > 0 and CLAMP_DEEP - CLAMP_BELOW >= 0.4 and THICKNESS - CLAMP_DEEP >= 0.8
    good &= bosses.within(contact.buffer(0.01))
    if not screws:
        raise SystemExit(f"The motherboard has no {LID_HOLE} holes for the walls")
    wall = min(p.distance(walls.rim.boundary) for p in screws) - LID_TAP / 2
    good &= wall >= 0.8 and all(walls.rim.contains(p) for p in screws)
    lines.append(f"motherboard screws M2: {len(screws)} threads, thinnest metal around them {wall:.2f} mm")
    lines.append(f"motherboard on the walls: {walls.rim.area:.0f} mm2, {len(walls.legs)} pins over a recess")
    for name, height in (("spacers", SPACER), ("headers", HEADERS)):
        gap = WALL_TOP - BOARD[0] - height + 1e-9
        lines.append(f"top of the walls above the {name}: {gap:.2f} mm, from {gap - BOARD[1]:.2f} to {gap + BOARD[1]:.2f} mm "
                     "with the tolerance of the board")
    shape = solid.val()
    volume = shape.Volume()
    good &= shape.isValid() and len(solid.solids().vals()) == 1
    lines += [
        f"face in contact with the board: {contact.area:.0f} mm2 of {board.outline.area:.0f} mm2 "
        f"({100 * contact.area / board.outline.area:.0f} %)",
        f"volume {volume / 1000:.1f} cm3, about {volume * 2.7e-3:.0f} g in aluminium (2.70 g/cm3)",
        "motherboard screws: " + ", ".join(f"({x:.2f}, {y:.2f})" for x, y in walls.screws),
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
          f"{board.width + 2 * (GAP + WALL + RIM):g} x {board.height + 2 * (GAP + WALL + RIM):g} x {THICKNESS + WALL_TOP:.2f} mm")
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
