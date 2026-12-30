# Mechanical parts

3D models of the mechanical parts of the reader. They also appear in the [3D view of the boards](https://jorges15.github.io/sirfa-hardware/).

| Folder | Part |
|---|---|
| [`rf_base/`](rf_base/) | Machined aluminium base that supports the RF board |

## Base of the RF board

**Draft, not ready to be ordered.** The RF board is only 0.6 mm thick, so it lies directly on an aluminium base with the same 100 x 100 mm outline, 5 mm thick.

![RF board above its base](rf_base/renders/base_with_board.png)

![Base alone](rf_base/renders/base_perspective.png)

The base is generated from the PCB file by `rf_base.py`, so it follows the board:

- **Threads:** one M3 through each mounting hole of the board. The model has the 2.5 mm hole; the thread goes in the 2D drawing of the order.
- **Deep pockets (3.5 mm):** pins of the through-hole headers and legs of the SMA connectors. In the KiCad 3D models they go 2.4 mm and 2.95 mm below the board.
- **Shallow pockets (2 mm):** capacitors, tracks and vias on the bottom layer that are not GND.
- **Notches through the base:** bodies of the 2.92 mm connectors J11 and J12, which go around the edge of the board.
- **Ground:** the pads of the mounting holes are GND and touch the aluminium, so the base must be bare metal around the holes. The rest of the bottom face is GND under the solder mask.

### Limits of the manufacturer

From the JLCCNC [design guideline](https://jlccnc.com/help/article/cnc-machining-design-guideline) and [special deal guideline](https://jlccnc.com/help/article/special-deal-design-guidelines), read in December 2026:

| Rule | Limit | Base |
|---|---|---|
| Wall thickness, metal | 0.8 mm recommended, 0.5 mm minimum | 1.5 mm |
| Inner corner radius, R = H/10 + 0.5 | 0.85 mm at 3.5 mm deep, 1.0 mm through the base | 1.5 mm |
| Hole for an M3 thread | 2.5 mm | 2.5 mm |
| Thread length | up to 3 times the diameter (9 mm) | 5 mm |

### Files

The dimensions are at the top of `rf_base.py`. The script measures the distances between the board and the metal, and exports nothing if something does not fit. To make `SIRFA_RF_base.step` again after a change to the RF board:

```
pip install cadquery shapely
python mechanical/rf_base/rf_base.py
```

The images are taken from the 3D view.
