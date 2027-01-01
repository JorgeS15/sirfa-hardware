# 3D viewer of the boards

`docs/` is the page published at <https://jorges15.github.io/sirfa-hardware/>. It has no dependencies: `viewer.js` draws `scene.bin.gz` with WebGL2.

The model is not in the repository. When a board, a library or the page changes on `main`, the workflow `.github/workflows/pages.yml` exports both boards with KiCad 10, makes the aluminium base and the printed cover from the PCB files, builds the model and publishes the page. If a step fails, the page that is online stays as it was. On a pull request the same steps run without publishing.

`docs/site.css` is the common look of the SIRFA pages, copied by the simulator (`sirfa-firmware`).

To build it on the PC, with KiCad 10, Node.js 18 or later and Python with `cadquery` and `shapely` (in Git Bash on Windows):

```
tools/viewer3d/export.sh export
python mechanical/rf_base/rf_base.py --stl export/SIRFA_RF_base.stl
python mechanical/cover/cover.py --stl export/SIRFA_cover.stl
node tools/viewer3d/build.mjs export/SIRFA_RF.glb export/SIRFA_MB.glb tools/viewer3d/waveshare_4.3inch.stp export/SIRFA_RF_base.stl export/SIRFA_cover.stl
python -m http.server -d docs
```

`waveshare_4.3inch.stp` is `1.stp` of the Waveshare 3D drawing of the 4.3inch Capacitive Touch LCD.

Parts that have no model in KiCad get the ones in `libs/SIRFA.3dshapes`, drawn by `make_models.py` from the datasheet dimensions. The RF connectors (`make_clamp_launch.py`) are already in their footprint. `add_models.py` adds them to copies of the PCB files made for the export, so the PCB files do not change. A new part without a model needs a line in both scripts.

What the build does:

- Keeps only the outer copper faces, the ones that can be seen, and draws the via rings with 12 segments.
- Puts the motherboard where its sockets touch the plastic of the RF board headers, measured on the connector models, or on the walls of the aluminium base if they are higher. J10 and J14 (SMD) end up about 0.3 mm apart in this position.
- Puts the display on J4, with its header fully inserted.
- Puts the aluminium base against the bottom of the RF board and the printed cover on the motherboard.
- Puts a spacer (hexagon of 5.5 mm, as high as the space between the boards) at each mounting hole that both boards have at the same place.
- Puts a spacer (hexagon of 5 mm) between the motherboard and each spacer of the display module that has a hole under it: H5 to H8.
- Lists on the page the parts that have no 3D model. They are not drawn.

The build stops if J4 is turned, and the script assumes that the RF board has 100 x 100 mm. The motherboard may be larger: each board keeps its KiCad position, and the build prints the limits of each one.
