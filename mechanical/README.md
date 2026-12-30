# Mechanical parts

3D models of the mechanical parts of the reader.

| Folder | Part |
|---|---|
| [`rf_base/`](rf_base/) | Machined aluminium base that supports the RF board |

## Base of the RF board

**Draft, not ready to be ordered.** The RF board is only 0.6 mm thick, so it rests on an aluminium base with the same 100 x 100 mm outline.

![Base with the RF board above it](rf_base/renders/base_with_board.png)

![Base seen from above](rf_base/renders/base_top.png)

The base is generated from the PCB file by `rf_base.py`, so it follows the board:

- **Threads:** one M3 through each mounting hole of the board. The model has the 2.5 mm hole; the thread is specified in the order.
- **Deep pockets (3.5 mm):** pins of the through-hole headers and legs of the SMA connectors. In the KiCad 3D models they go 2.4 mm and 2.95 mm below the board.
- **Shallow pockets (2 mm):** capacitors, tracks and vias on the bottom layer that are not GND.
- **Notches through the base:** bodies of the 2.92 mm connectors J11 and J12, which go around the edge of the board.
- **Support:** the base touches the rest of the bottom face, which is GND under the solder mask.

The dimensions are at the top of `rf_base.py`. The script measures the distances between the board and the metal, and exports nothing if something does not fit.

`SIRFA_RF_base.step` and the images were made from rev. 0.30 of the RF board. To make them again:

```
pip install cadquery shapely pyvista
python mechanical/rf_base/rf_base.py
python mechanical/rf_base/render.py
```
