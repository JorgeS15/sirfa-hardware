# 3D viewer of the boards

`docs/` is the page published at <https://jorges15.github.io/sirfa-hardware/>. It has no dependencies: `viewer.js` draws `scene.bin.gz` with WebGL2. The model does not follow the PCB files by itself, so build it again when a board changes.

1. Export both boards with KiCad 10 (run in the root of the repository):

   ```
   kicad-cli pcb export glb --subst-models --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask --no-dnp --user-origin 100x50mm -o SIRFA_RF.glb SIRFA_RF/SIRFA_RF.kicad_pcb
   kicad-cli pcb export glb --subst-models --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask --no-dnp --user-origin 100x50mm -o SIRFA_MB.glb SIRFA_MB/SIRFA_MB.kicad_pcb
   ```

2. Get `1.stp` from the Waveshare 3D drawing of the 4.3inch Capacitive Touch LCD.
3. With Node.js 18 or later: `node tools/viewer3d/build.mjs SIRFA_RF.glb SIRFA_MB.glb 1.stp`. It writes `docs/scene.bin.gz`.

To see the page on the PC, serve the folder (`python -m http.server -d docs`); opening `index.html` as a file does not work.

What the build does:

- Keeps only the outer copper faces, the ones that can be seen, and draws the via rings with 12 segments.
- Puts the motherboard where its sockets touch the plastic of the RF board headers, measured on the connector models. J10 and J14 (SMD) end up 0.27 mm apart in this position.
- Puts the display on J4, with its header fully inserted.
- Lists on the page the parts that have no 3D model. They are not drawn.

The build stops if J4 is turned, and the script assumes boards of 100 x 100 mm.
