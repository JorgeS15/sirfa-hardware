#!/usr/bin/env python3
"""3D model of the JZW clamp-on edge launch connector (2.92 mm and SMA versions), as VRML.

Drawn from the dimensions of the seller's drawing. The heights of the body and of the clamping block, the
depth of the body and the diameters of the barrel and of the screw heads have no dimension there and were
read off the drawing. The block is drawn closed on a board of 0.58 mm.

    python libs/SIRFA.3dshapes/make_clamp_launch.py
"""
import math
from pathlib import Path

BOARD = 0.58
GOLD, STEEL, WHITE = (0.85, 0.68, 0.32), (0.55, 0.55, 0.56), (0.93, 0.93, 0.91)
shapes = []


def prism(axis, outline, a, b, color):
    """Outline (convex, 2D) extruded from a to b along x or z."""
    put = (lambda p, t: (t, p[0], p[1])) if axis == "x" else (lambda p, t: (p[0], p[1], t))
    n = len(outline)
    points = [put(p, t) for t in (a, b) for p in outline]
    faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    centre = [sum(p[k] for p in points) / len(points) for k in range(3)]
    for face in faces:  # normals to the outside
        p, q, r = (points[i] for i in face[:3])
        u, v = [q[k] - p[k] for k in range(3)], [r[k] - q[k] for k in range(3)]
        normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(normal[k] * (p[k] - centre[k]) for k in range(3)) < 0:
            face.reverse()
    shapes.append((points, faces, color))


def circle(x, y, d, n=32):
    return [(x + d / 2 * math.cos(2 * math.pi * k / n), y + d / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


AXIS = 0.125  # centre of the 0.25 mm pin, which rests on the line
arc = [(math.sqrt(49 - z * z), z) for z in (0, 0.75, 1.5, 2.25, 3.0)]
for side in (-1, 1):
    prism("x", [(side * y, z) for y, z in [(1.0, 0)] + arc + [(1.0, 3.0)]], 0.3, 5.4, GOLD)
    prism("z", circle(2.5, side * 4.75, 3.8), 3.0, 5.2, STEEL)
    prism("z", circle(2.5, side * 4.75, 2.0), -5.0, 3.0, STEEL)
prism("x", rect(-7, 7, -BOARD - 3.36, -BOARD - 0.85), 0.3, 5.3, GOLD)
for side in (-1, 1):
    prism("x", rect(*sorted((side, 7 * side)), -BOARD - 0.85, -BOARD), 0.3, 5.3, GOLD)
prism("x", circle(0, AXIS, 5.35), -4.9, 0, GOLD)
prism("x", circle(0, AXIS, 6.35), -8.9, -4.9, GOLD)
prism("x", circle(0, AXIS, 5.35), -9.6, -8.9, GOLD)
prism("x", circle(0, AXIS, 4.4), -9.61, -9.6, WHITE)
prism("x", circle(0, AXIS, 0.25, 12), 0, 0.9, GOLD)

out = ["#VRML V2.0 utf8"]
for points, faces, color in shapes:
    c = " ".join(f"{v}" for v in color)
    out.append("Shape { appearance Appearance { material Material { diffuseColor %s specularColor 0.3 0.3 0.3 shininess 0.4 } }\n"
               "geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ %s ] }\ncoordIndex [ %s ] } }" % (
                   c, ", ".join("%.5f %.5f %.5f" % tuple(v / 2.54 for v in p) for p in points),
                   ", ".join(" ".join(map(str, f)) + " -1" for f in faces)))
(Path(__file__).resolve().parent / "JZW_Clamp_EdgeLaunch.wrl").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
