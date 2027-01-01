#!/usr/bin/env python3
"""Printed cover of the reader, with a window for the display, generated from the motherboard PCB.

It stands on the motherboard, held by four of its M2 screws, and its sides go around the edge
of the motherboard, flush with the aluminium base. The holes, the openings and the window come from the PCB file, so the part is
rebuilt by running this script again after a change to the motherboard:

    pip install cadquery shapely
    python mechanical/cover/cover.py

Coordinates of the part: X to the right and Y up, seen from above, with the same origin as the
aluminium base (bottom left corner of the RF board). Z = 0 is the top face of the motherboard.
"""
import argparse
import sys
from pathlib import Path

import cadquery as cq
from shapely.geometry import LineString
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent / "rf_base"))
from rf_base import every, first, numbers, outline_of, parse, polygons  # noqa: E402

# ---- Values to choose (mm) --------------------------------------------------------------
WALL = 2.4             # sides: six lines of a 0.4 mm nozzle
TOP = 2.4              # thickness of the top
FIT = 0.6              # between the edge of the motherboard and the sides
SKIRT = 1.3            # sides below the top face of the motherboard, 0.3 mm above the aluminium
GLASS_GAP = 0.8        # between the glass of the display and the top, which must not press it
WINDOW = 1.0           # from the active area of the display to the edge of the window
CORNER = 4.0           # outer corners
SCREWS = ("H10", "H14", "H24", "H28")   # M2 holes of the motherboard used by the cover
SCREW_HOLE = 2.4       # M2, through the foot of each column
HEAD = 4.6             # shaft for the head of the screw and the screwdriver
FOOT = 3.0             # thickness of the foot under the head
COLUMN = 7.2           # width of the columns
COLUMN_EDGE = 1.85     # from the screw to the inner side of the column, clear of the display
JACK = (13.0, 13.5)    # opening for the plug of J5: width, height above the motherboard
LOW = 6.2              # height of the opening for SW1 and the USB plug
USB_SIDE = 7.0         # from the centre of J1 to the end of the opening
PIN = 3.0              # holes over the RESET and BOOT buttons and over the LEDs
LETTERS = (12.0, 16.0, 3.0, 4.0)   # word of the top: width and height of a letter, line, space between letters
BRIDGE = 2.0           # plastic that holds the inside of the R and of the A
WORD_GAP = 6.0         # from the edge of the window to the word
SIDE_VENT = (2.4, 12.0, 6.0, 4.0)  # slots of the sides: width, height, pitch, start above the motherboard
# Display, from the Waveshare 3D drawing (tools/viewer3d/waveshare_4.3inch.stp) placed on J4 with
# its header fully inserted. Distances from the middle of J4: the two ends of each side.
GLASS_TOP = 19.94      # above the motherboard
GLASS = ((-102.10, 3.90), (-33.85, 33.85))
ACTIVE = ((-96.62, -1.58), (-29.46, 24.40))
# -----------------------------------------------------------------------------------------

HEIGHT = GLASS_TOP + GLASS_GAP + TOP      # top of the cover above the motherboard


class Motherboard:
    def __init__(self, path, rf_path):
        pcb = parse(Path(path).read_text(encoding="utf-8"))
        rf = self.edges(parse(Path(rf_path).read_text(encoding="utf-8")))
        self.revision = first(first(pcb, "title_block"), "rev")[1]
        self.x0, self.y0 = rf[0], rf[3]
        xa, ya, xb, yb = self.edges(pcb)
        ends = [numbers(first(arc, k))[:2] for arc in every(pcb, "gr_arc")
                if first(arc, "layer")[1] == "Edge.Cuts" for k in ("start", "end")]
        self.corner = min(abs(a[0] - b[0]) for a, b in zip(ends[::2], ends[1::2])) if ends else 0
        self.box = (xa - self.x0, self.y0 - yb, xb - self.x0, self.y0 - ya)
        self.at, turn = {}, {}
        for fp in every(pcb, "footprint"):
            ref = next(p[2] for p in every(fp, "property") if p[1] == "Reference")
            x, y, *rot = numbers(first(fp, "at"))
            self.at[ref], turn[ref] = (x - self.x0, self.y0 - y), rot[0] if rot else 0
            if ref in SCREWS and "2.2mm_M2" not in fp[1]:
                raise SystemExit(f"{ref} is not an M2 hole")
        if turn["J4"] != 180:
            raise SystemExit("J4 turned: check the position of the display")
        x, y = self.at["J4"]
        self.display = (x - 1.27, y + 9.5 * 2.54)      # middle of the 2x20 socket

    @staticmethod
    def edges(pcb):
        points = [numbers(first(line, end))[:2] for kind in ("gr_line", "gr_rect", "gr_arc")
                  for line in every(pcb, kind) if first(line, "layer")[1] == "Edge.Cuts"
                  for end in ("start", "end")]
        xs, ys = zip(*points)
        return min(xs), min(ys), max(xs), max(ys)

    def area(self, limits):
        """Rectangle given from the middle of J4: x0, y0, x1, y1."""
        (xa, xb), (ya, yb) = limits
        x, y = self.display
        return x + xa, y + ya, x + xb, y + yb


def block(x0, y0, x1, y1, z0, z1):
    return cq.Workplane("XY", origin=(x0, y0, z0)).box(x1 - x0, y1 - y0, z1 - z0, centered=False)


def cylinder(x, y, diameter, z0, z1):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(diameter / 2).extrude(z1 - z0)


def steps(start, end, pitch, width):
    """Centres of a row of slots, in the middle of the space between start and end."""
    count = int((end - start - width) // pitch) + 1
    first_one = (start + end - (count - 1) * pitch) / 2
    return [first_one + k * pitch for k in range(count)]


def word():
    """SIRFA as openings for the air, from (0, 0). Returns the area and its width."""
    width, high, line, space = LETTERS
    a, right, top, mid = line / 2, width - line / 2, high - line / 2, high / 2
    off = line + BRIDGE         # a line that starts here leaves the bridge next to the left one
    letters = [
        (width, [[(right, top), (a, top), (a, mid), (right, mid), (right, a), (a, a)]]),
        (line, [[(a, 0), (a, high)]]),
        (width, [[(a, 0), (a, top), (right, top), (right, mid), (off, mid)],
                 [(right - 2.5, mid), (right, 0)]]),
        (width, [[(width, top), (a, top), (a, 0)], [(a, mid), (width - 1.5, mid)]]),
        (width, [[(a, 0), (a, top), (right, top), (right, 0)], [(a, mid - 1), (width - off, mid - 1)]]),
    ]
    x, areas = 0, []
    for size, lines in letters:
        areas += [LineString([(x + px, py) for px, py in points]).buffer(line / 2, cap_style=2) for points in lines]
        x += size + space
    return unary_union(areas), x - space


def build(mb):
    x0, y0, x1, y1 = mb.box
    under = HEIGHT - TOP
    out = FIT + WALL
    outer = (x0 - out, y0 - out, x1 + out, y1 + out)
    solid = block(*outer, -SKIRT, HEIGHT).edges("|Z").fillet(CORNER).faces(">Z").edges().chamfer(0.8)
    solid = solid.cut(block(x0 - FIT, y0 - FIT, x1 + FIT, y1 + FIT, -SKIRT, under)
                      .edges("|Z").fillet(CORNER - WALL))
    # Columns: from the top to the motherboard, open to the inside where the display is.
    for ref in SCREWS:
        x, y = mb.at[ref]
        side = min(((x - x0, "left"), (x1 - x, "right"), (y - y0, "front"), (y1 - y, "back")))[1]
        half, e = COLUMN / 2, COLUMN_EDGE
        area = {"left": (x0 - out + 1, y - half, x + e, y + half), "right": (x - e, y - half, x1 + out - 1, y + half),
                "front": (x - half, y0 - out + 1, x + half, y + e), "back": (x - half, y - e, x + half, y1 + out - 1)}[side]
        solid = solid.union(block(*area, 0, under + 0.1))
    for ref in SCREWS:
        x, y = mb.at[ref]
        solid = solid.cut(cylinder(x, y, SCREW_HOLE, -1, HEIGHT)).cut(cylinder(x, y, HEAD, FOOT, HEIGHT + 1))
    # Window, wider at the top so that a finger reaches the edge of the display.
    wx0, wy0, wx1, wy1 = mb.area(ACTIVE)
    wx0, wy0, wx1, wy1 = wx0 - WINDOW, wy0 - WINDOW, wx1 + WINDOW, wy1 + WINDOW
    middle = ((wx0 + wx1) / 2, (wy0 + wy1) / 2)
    solid = solid.cut(block(wx0, wy0, wx1, wy1, under - 1, HEIGHT + 1).edges("|Z").fillet(1.5))
    slope = TOP - 0.8
    solid = solid.cut(cq.Workplane("XY", origin=(*middle, HEIGHT - slope)).rect(wx1 - wx0, wy1 - wy0)
                      .workplane(offset=slope).rect(wx1 - wx0 + 2 * slope, wy1 - wy0 + 2 * slope).loft())
    # Front: jack, switch and USB. Open below, because the cover goes in from above.
    front = (y0 - out - 1, y0 - FIT + 0.01)
    jack, usb = mb.at["J5"][0] + 0.2, mb.at["J1"][0]
    solid = solid.cut(block(jack - JACK[0] / 2, front[0], jack + JACK[0] / 2, front[1], -SKIRT - 1, JACK[1]))
    solid = solid.cut(block(jack, front[0], usb + USB_SIDE, front[1], -SKIRT - 1, LOW))
    # Top: buttons, LEDs and the word SIRFA, over the charger, as openings for the air.
    for ref in ("SW2", "SW3", "D1", "D2", "D3"):
        solid = solid.cut(cylinder(*mb.at[ref], PIN if ref[0] == "S" else 2.0, under - 1, HEIGHT + 1))
    area, width = word()
    for shape in polygons(area):
        solid = solid.cut(outline_of(shape.exterior).extrude(TOP + 2)
                          .translate((middle[0] - width / 2, wy0 - WORD_GAP - LETTERS[1], under - 1)))
    # Sides and back, between the columns.
    width, height, pitch, low = SIDE_VENT
    ends = {ref: mb.at[ref] for ref in SCREWS}
    ys = steps(max(ends["H10"][1], ends["H14"][1]) + 9, y1 - 7, pitch, width)
    xs = steps(ends["H24"][0] + 8, ends["H28"][0] - 8, pitch, width)
    for y in ys:
        for a, b in ((outer[0] - 1, x0 - FIT + 0.01), (x1 + FIT - 0.01, outer[2] + 1)):
            solid = solid.cut(block(a, y - width / 2, b, y + width / 2, low, low + height))
    for x in xs:
        solid = solid.cut(block(x - width / 2, y1 + FIT - 0.01, x + width / 2, outer[3] + 1, low, low + height))
    return solid


def check(mb, solid):
    """Stops if the cover would touch the display or the motherboard."""
    good, lines = True, []
    x0, y0, x1, y1 = mb.box
    gx0, gy0, gx1, gy1 = mb.area(GLASS)
    board = block(x0, y0, x1, y1, -1.6, -0.01)
    board = board.edges("|Z").fillet(mb.corner) if mb.corner else board
    items = {"display": block(gx0, gy0, gx1, gy1, 3, GLASS_TOP),
             "edge of the motherboard": board}
    for name, item in items.items():
        # The feet of the columns stand on the motherboard, so only the sides are measured there.
        other = solid.intersect(block(-20, -20, 120, 120, -SKIRT, -0.05)) if "edge" in name else solid
        gap = item.val().distance(other.val())
        good &= gap >= 0.4
        lines.append(f"{name}: {gap:.2f} mm to the cover")
    shape = solid.val()
    good &= shape.isValid() and len(solid.solids().vals()) == 1
    lines.append(f"volume {shape.Volume() / 1000:.1f} cm3")
    return good, lines


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--mb", default=ROOT / "SIRFA_MB/SIRFA_MB.kicad_pcb")
    args.add_argument("--rf", default=ROOT / "SIRFA_RF/SIRFA_RF.kicad_pcb", help="only for the origin")
    args.add_argument("--out", default=HERE, type=Path)
    args.add_argument("--stl", type=Path, help="write only this STL file, in place, for the 3D viewer")
    args = args.parse_args()
    mb = Motherboard(args.mb, args.rf)
    solid = build(mb)
    good, lines = check(mb, solid)
    size = solid.val().BoundingBox()
    print(f"Motherboard rev. {mb.revision}, cover {size.xlen:.1f} x {size.ylen:.1f} x {size.zlen:.1f} mm")
    print("\n".join(lines))
    if not good:
        raise SystemExit("The cover does not fit: nothing was exported")
    # For printing: the top on the bed, centred.
    middle = ((size.xmin + size.xmax) / 2, (size.ymin + size.ymax) / 2)
    flat = solid.translate((-middle[0], -middle[1], -HEIGHT)).rotate((0, 0, 0), (1, 0, 0), 180)
    files = ([(solid, args.stl)] if args.stl else
             [(solid, args.out / "SIRFA_cover.step"), (flat, args.out / "SIRFA_cover_print.stl")])
    for part, file in files:
        file.unlink(missing_ok=True)
        options = {} if file.suffix == ".step" else dict(tolerance=0.02, angularTolerance=0.15, opt={"ascii": False})
        cq.exporters.export(part, str(file), **options)
        if not file.exists():       # the exporter does not complain when it cannot write
            raise SystemExit(f"{file} could not be written")
        print(f"Exported {file.name}")


if __name__ == "__main__":
    main()
