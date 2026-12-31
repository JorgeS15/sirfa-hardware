#!/usr/bin/env python3
"""Simple 3D models of the parts that have none in the KiCad libraries.

Drawn here from the dimensions in the datasheets, so they can be published with the project. They
show size and position; they are not the manufacturers' models. To write the STEP files again:

    pip install cadquery==2.8.0
    python libs/SIRFA.3dshapes/make_models.py

As in any KiCad model: mm, origin of the footprint, X to the right, Y up, Z = 0 on the board.
Values marked "measured" have no dimension in the drawing and were read off it.
"""
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
BLACK, GREY, DARK = (0.09, 0.09, 0.10), (0.30, 0.30, 0.31), (0.16, 0.16, 0.17)
STEEL, TIN, GOLD = (0.80, 0.79, 0.76), (0.78, 0.77, 0.74), (0.85, 0.68, 0.32)
WHITE, CERAMIC = (0.93, 0.93, 0.91), (0.34, 0.30, 0.26)


def block(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY", origin=((x0 + x1) / 2, (y0 + y1) / 2, z0)).box(
        x1 - x0, y1 - y0, z1 - z0, centered=(True, True, False))


def rod(plane, origin, diameter, length):
    return cq.Workplane(plane, origin=origin).circle(diameter / 2).extrude(length)


def save(name, *solids):
    model = cq.Assembly(name=name)
    for k, (shape, color) in enumerate(solids):
        model.add(shape, name=f"{name}_{k}", color=cq.Color(*color))
    model.export(str(HERE / f"{name}.step"))


def no_lead(name, width, depth, height, pin1, pads):
    """Leadless IC: body, mark of pin 1 and the metal of the pads (centre x, y, size x, y)."""
    body = block(-width / 2, width / 2, -depth / 2, depth / 2, 0.02, height)
    metal = cq.Workplane("XY")
    for x, y, w, h in pads:
        metal = metal.add(block(x - w / 2, x + w / 2, y - h / 2, y + h / 2, 0, 0.2).val())
    body = body.cut(cq.Compound.makeCompound(metal.vals()))
    save(name, (body, BLACK), (cq.Compound.makeCompound(metal.vals()), TIN),
         (rod("XY", (*pin1, height), 0.3, 0.01), WHITE))


def barrel_jack():
    """Wuerth 694106301002: 9 x 14.5 x 10.7 mm, opening of 6.4 mm, pin of 2 mm, axis at 6.5 mm.
    The depth of the opening (9 mm) and the terminals are approximate."""
    front, back, axis = -13.6, 0.9, 6.5
    body = block(-4.5, 4.5, front, back, 0, 10.7).edges("|Y and >Z").chamfer(0.4)
    body = body.cut(rod("XZ", (0, front, axis), 6.4, -9))
    pin = rod("XZ", (0, front + 1, axis), 2.0, -8.2)
    legs = [block(-1.4, 1.4, -0.15, 0.15, -3.5, 0), block(-1.2, 1.2, -5.95, -5.65, -3.5, 0),
            block(4.65, 4.95, -4.2, -1.8, -3.5, 2.0), block(4.4, 4.95, -4.2, -1.8, 2.0, 2.3)]
    save("BarrelJack_Wuerth_694106301002", (body, DARK), (pin, GOLD), *[(leg, TIN) for leg in legs])


def edge_launch():
    """Amphenol CDI TMB-E9F2-1L1-01, drawing rev. D: 17.77 mm long, body 6.35 mm wide, thread
    1/4-36, slot of 1.57 mm for the board, screws 4.06 mm apart. Heights are measured.
    Drawn with the slot as in the drawing; a thinner board leaves space under it."""
    edge = 11.42  # from the front face to the board edge: screws at 14.60, holes 3.18 from the edge

    def along(a, b, diameter):
        return rod("YZ", (a - edge, 0, 0.03), diameter, b - a)

    barrel = along(0, 9.4, 5.35)
    for k in range(6):
        barrel = barrel.union(along(0.75 + 0.7056 * k, 1.15 + 0.7056 * k, 6.35))
    barrel = barrel.cut(along(0, 2.4, 4.6)).cut(along(0, 4.5, 2.92))
    body = block(9.3 - edge, 17.77 - edge, -3.175, 3.175, 0, 2.0)
    body = body.union(block(9.3 - edge, 0, -3.175, 3.175, -1.3, 0)).union(block(10.4 - edge, 0, -3.175, 3.175, -2.4, 0))
    body = body.cut(block(0, 6.5, -0.89, 0.89, -0.1, 0.84)).cut(rod("XY", (12.82 - edge, 0, 0), 1.78, 3))
    clamp = block(9.39 - edge, 17.77 - edge, -3.175, 3.175, -3.9, -1.65)
    clamp = clamp.cut(block(10.4 - edge, 17.0 - edge, -3.175, 3.175, -2.64, 0))
    lock = block(11.67 - edge, 17.0 - edge, -3.0, 3.0, -2.64, -1.57)
    screws = cq.Workplane("XY")
    for y in (-2.03, 2.03):
        screw = rod("XY", (14.6 - edge, y, -4.3), 1.52, 6.35).union(
            rod("XY", (14.6 - edge, y, 2.0), 2.8, 0.85).faces(">Z").edges().fillet(0.35))
        slots = block(14.6 - edge - 0.8, 14.6 - edge + 0.8, y - 0.15, y + 0.15, 2.45, 3).union(
            block(14.6 - edge - 0.15, 14.6 - edge + 0.15, y - 0.8, y + 0.8, 2.45, 3))
        screws = screws.add(screw.cut(slots).val())
    screws = cq.Compound.makeCompound(screws.vals())
    contact = along(3.0, edge, 1.27).cut(along(3.0, 5.0, 0.9)).union(along(edge, edge + 0.71, 0.178))
    save("Amphenol_TMB-E9F2-1L1-01", (barrel.union(body).cut(screws), STEEL), (clamp.cut(screws), STEEL),
         (lock.cut(screws), TIN), (screws, STEEL), (contact, GOLD), (along(4.5, 4.9, 2.92).cut(along(4.5, 4.9, 1.27)), WHITE))


def inductor(name, length, width, height, terminal):
    """Moulded inductor with a flat terminal (length, width) at each end."""
    t, w = terminal
    body = block(-length / 2, length / 2, -width / 2, width / 2, 0.1, height).edges("|Z").chamfer(0.3)
    ends = [block(s * length / 2 - (t if s > 0 else 0), s * length / 2 + (0 if s > 0 else t), -w / 2, w / 2, 0, 0.1) for s in (-1, 1)]
    save(name, (body, GREY), *[(end, TIN) for end in ends])


def oscillator():
    """Abracon ATX-H11: 3.2 x 2.5 x 1.2 mm, ceramic base with a metal cap."""
    base = block(-1.6, 1.6, -1.25, 1.25, 0.02, 0.9)
    cap = block(-1.5, 1.5, -1.15, 1.15, 0.9, 1.2).edges("|Z").fillet(0.2)
    pads = [block(x - 0.45, x + 0.45, y - 0.325, y + 0.325, 0, 0.1) for x in (-1.15, 1.15) for y in (-0.925, 0.925)]
    save("Oscillator_Abracon_ATX-H11", (base.cut(pads[0]).cut(pads[1]).cut(pads[2]).cut(pads[3]), CERAMIC), (cap, STEEL),
         (rod("XY", (-1.1, -0.8, 1.2), 0.2, 0.01), BLACK), *[(p, GOLD) for p in pads])


barrel_jack()
edge_launch()
inductor("L_Coilcraft_XFL4020", 4.0, 4.0, 2.1, (0.98, 3.4))      # height: maximum
inductor("L_TDK_SPM6530", 7.1, 6.5, 3.0, (1.55, 3.2))            # height: maximum
oscillator()
# TI drawing 4208212 (DSJ): 3 x 4 mm, 0.8 to 1.0 mm high, 14 pads of 0.4 x 0.24 mm, 0.5 mm apart.
no_lead("VSON-14_TI_DSJ_3x4mm", 3.0, 4.0, 0.9, (-1.0, 1.5),
        [(x, 1.5 - 0.5 * k, 0.4, 0.24) for x in (-1.3, 1.3) for k in range(7)])
# TI drawing 4225183 (RPW0010A): 2 x 2 mm, 1.0 mm high at most.
no_lead("VQFN-HR-10_TI_RPW_2x2mm", 2.0, 2.0, 1.0, (-0.6, 0.7),
        [(x, y, 0.4, 0.25) for x in (-0.8, 0.8) for y in (-0.7, -0.225, 0.225, 0.7)] + [(-0.25, 0, 0.3, 2.0), (0.25, 0, 0.3, 2.0)])
# Analog Devices drawing 21-100385: 3 x 3 mm, 0.55 mm high. The pads are under the body.
no_lead("FC2QFN-24_Maxim_F243A3F_3x3mm", 3.0, 3.0, 0.55, (-1.1, 1.0),
        [(s * 1.3, y, 0.4, 0.2) for s in (-1, 1) for y in (-0.6, -0.2, 0.2, 0.6)] + [(x, s * 1.3, 0.2, 0.4) for s in (-1, 1) for x in (-0.6, -0.2, 0.2, 0.6)])
