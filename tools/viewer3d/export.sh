#!/bin/sh
# Exports both boards to GLB with kicad-cli (KiCad 10). Use: export.sh OUTPUT_FOLDER
set -e
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${1:?output folder}
mkdir -p "$out"
for board in SIRFA_RF SIRFA_MB; do
    kicad-cli pcb export glb --force --subst-models --no-dnp --user-origin 100x50mm \
        --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask \
        -o "$out/$board.glb" "$root/$board/$board.kicad_pcb"
done
