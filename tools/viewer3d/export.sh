#!/bin/sh
# Exports both boards to GLB with kicad-cli (KiCad 10). Use: export.sh OUTPUT_FOLDER
set -e
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:?output folder}
mkdir -p "$out"
python=$(command -v python3 || command -v python)
for board in SIRFA_RF SIRFA_MB; do
    "$python" "$root/tools/viewer3d/add_models.py" "$root/$board/$board.kicad_pcb" "$out/$board.kicad_pcb"
    kicad-cli pcb export glb --force --subst-models --no-dnp --user-origin 100x50mm \
        --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask \
        -o "$out/$board.glb" "$out/$board.kicad_pcb"
done
