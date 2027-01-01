# Mechanical parts

3D models of the mechanical parts of the reader. They also appear in the [3D view of the boards](https://jorges15.github.io/sirfa-hardware/).

| Folder | Part |
|---|---|
| [`rf_base/`](rf_base/) | Machined aluminium base that supports the RF board |
| [`cover/`](cover/) | Printed cover of the motherboard, with a window for the display |

## Base of the RF board

**Draft, not ready to be ordered.** The RF board is only about 0.65 mm thick, so it lies directly on the floor of an aluminium tray. The walls go up to the bottom face of the motherboard, which rests on them and is the lid of the box. Outside it measures 114 x 114 x 18.25 mm, with a 6.5 mm floor and 6.5 mm walls, and is flush with the [printed cover](#cover).

![Both boards in the box](rf_base/renders/box_closed.png)

![Boards above the base](rf_base/renders/base_with_board.png)

![Base alone](rf_base/renders/base_perspective.png)

![Section through the spacers H2 and H3](rf_base/renders/box_section.png)

The base is generated from the PCB files by `rf_base.py`, so it follows the boards:

- **Threads:** one M3 through each mounting hole of the board. The model has the 2.5 mm hole; the thread goes in the 2D drawing of the order.
- **Pockets of the connectors (5 mm):** lower half of the JZW clamp connectors and the ends of their screws, about 4.5 mm below the board. This value is measured on the drawing, without a dimension, and is to be checked with a real part. 1.5 mm of floor stays under them, so the box is closed below.
- **Deep pockets (3.5 mm):** pins of the through-hole headers. In the KiCad 3D models they go 2.4 mm below the board.
- **Shallow pockets (2 mm):** capacitors, tracks and vias on the bottom layer that are not GND.
- **Openings in the walls:** the threads of the nine connectors, open at the top so that the RF board goes in from above. The gap above each connector stays open. In the outer 3 mm of the walls they are 14 mm wide, for the nut of the cable: the connectors come out 2.6 mm from the outer face and 5.6 mm from the bottom of this recess.
- **Rim:** the outer 3 mm of the walls go around the motherboard and make a single outer face with the cover. Under the USB plug it is 1 mm lower.
- **Motherboard:** 108 x 108 mm. It lies on the inner 3.5 mm of the walls with a strip of exposed GND copper and is held by 19 M2 screws. The walls have recesses for its pins that fall on them and for one screw of the display.
- **Height of the walls:** 11.75 mm above the floor, the thickest RF board (0.65 mm ± 0.1 mm) and the 11 mm spacers of H1, H2 and H3. The motherboard then lies on the walls and not on the spacers, which end 0.1 mm below it (0 to 0.2 mm). In the KiCad 3D models the headers reach the end at 11.76 mm, so their real height is to be measured before the order.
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

## Cover

**Prototype, not printed yet.** The aluminium box and the motherboard already close the RF part, so the cover only protects the motherboard and the display. It is made to be printed in PLA and measures 114 x 114 x 24.4 mm; the closed reader is 43 mm high, without the RF connectors.

![Closed reader](cover/renders/assembly.png)

![Parts of the reader, one above the other](cover/renders/exploded.png)

![Cover from below](cover/renders/cover_below.png)

- **Fixing:** four columns stand on the motherboard at H10, H14, H24 and H28. There the M2 screw goes through the cover, the board and into the wall of the base: M2 x 10 mm, with a head of up to 4 mm, instead of the shorter one. The other 15 screws of the motherboard stay under the cover.
- **Window:** 1 mm larger than the active area of the display on each side. The top stays 0.8 mm above the glass, so it does not press on it.
- **Openings:** one at the front for the DC jack, the ON/OFF switch and USB-C, and small holes over the RESET and BOOT buttons and the three LEDs. The SWD connector J3 is reached without the cover.
- **Ventilation:** the word SIRFA, cut through the top above the charger, and slots at the back and both sides. Bridges of 2 mm hold the inside of the R and of the A.
- **Sides:** they go around the motherboard, with 0.6 mm to its edge, and end 0.3 mm above the aluminium base, with the same outer face. The cover stands on its columns, not on the aluminium.

To check on the first print: the height of the display on its spacers, the size of the plugs that go into the jack and USB openings, and the fit of the screw heads. PLA softens at about 60 °C, so the temperature inside must be measured before it is used for the final version.

### Printing

`SIRFA_cover_print.stl` is already turned with the top on the bed and is drawn to be printed without supports: the only bridges are the ends of the side slots and the feet of the columns. The walls have 2.4 mm, six lines of a 0.4 mm nozzle.

### Files

`cover.py` reads the positions from the motherboard PCB and stops if the cover would touch the display or the edge of the motherboard. The dimensions are at the top of the script. To make `SIRFA_cover.step` and `SIRFA_cover_print.stl` again:

```
pip install cadquery shapely
python mechanical/cover/cover.py
```
