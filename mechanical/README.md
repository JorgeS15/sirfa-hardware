# Mechanical parts

3D models of the mechanical parts of the reader. They also appear in the [3D view of the boards](https://jorges15.github.io/sirfa-hardware/).

| Folder | Part |
|---|---|
| [`rf_base/`](rf_base/) | Machined aluminium base that supports the RF board |

## Base of the RF board

**Draft, not ready to be ordered.** The RF board is only 0.6 mm thick, so it lies directly on the floor of an aluminium tray. The walls go up to the bottom face of the motherboard, which rests on them and is the lid of the box. Outside it measures 108 x 108 x 18.2 mm, with a 6.5 mm floor and 3.5 mm walls.

![Both boards in the box](rf_base/renders/box_closed.png)

![Boards above the base](rf_base/renders/base_with_board.png)

![Base alone](rf_base/renders/base_perspective.png)

![Section through the spacers H2 and H3](rf_base/renders/box_section.png)

The base is generated from the PCB files by `rf_base.py`, so it follows the boards:

- **Threads:** one M3 through each mounting hole of the board. The model has the 2.5 mm hole; the thread goes in the 2D drawing of the order.
- **Pockets of the connectors (5 mm):** lower half of the JZW clamp connectors and the ends of their screws, about 4.5 mm below the board. This value is measured on the drawing, without a dimension, and is to be checked with a real part. 1.5 mm of floor stays under them, so the box is closed below.
- **Deep pockets (3.5 mm):** pins of the through-hole headers. In the KiCad 3D models they go 2.4 mm below the board.
- **Shallow pockets (2 mm):** capacitors, tracks and vias on the bottom layer that are not GND.
- **Openings in the walls:** the threads of the nine connectors, open at the top so that the RF board goes in from above. The gap above each connector stays open.
- **Motherboard:** 108 x 108 mm, as the outside of the tray. It lies on the walls with a strip of exposed GND copper and is held by 19 M2 screws. The walls have recesses for its pins that fall on them and for one screw of the display.
- **Ground:** the pads of the mounting holes are GND and touch the aluminium, so the base must be bare metal around the holes. The rest of the bottom face is GND under the solder mask.

### Limits of the manufacturer

From the JLCCNC [design guideline](https://jlccnc.com/help/article/cnc-machining-design-guideline) and [special deal guideline](https://jlccnc.com/help/article/special-deal-design-guidelines), read in December 2026:

| Rule | Limit | Base |
|---|---|---|
| Wall thickness, metal | 0.8 mm recommended, 0.5 mm minimum | 1.5 mm |
| Inner corner radius, R = H/10 + 0.5 | 0.85 mm at 3.5 mm deep, 1.0 mm at 5 mm, 1.7 mm in the walls | 1.5 mm, 2.0 mm in the walls |
| Hole for an M3 thread | 2.5 mm | 2.5 mm |
| Metal around the M2 threads of the walls | 0.8 mm recommended, as a wall | 0.95 mm |
| Thread length | up to 3 times the diameter (9 mm in M3, 6 mm in M2) | 6.5 mm in M3, 6 mm in M2 |

### Files

The dimensions are at the top of `rf_base.py`. The script measures the distances between the board and the metal, and exports nothing if something does not fit. To make `SIRFA_RF_base.step` again after a change to the boards:

```
pip install cadquery shapely
python mechanical/rf_base/rf_base.py
```

The images are taken from the 3D view.
