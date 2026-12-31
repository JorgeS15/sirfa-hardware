#!/usr/bin/env python3
"""Copies a PCB file and gives a 3D model to the parts that have none. The PCB in the project is
not changed. Use: add_models.py BOARD.kicad_pcb COPY.kicad_pcb"""
import re
import sys
from pathlib import Path

SHAPES = Path(__file__).resolve().parents[2] / "libs" / "SIRFA.3dshapes"
KICAD = "${KICAD10_3DMODEL_DIR}/"
MODELS = {  # footprint -> model made by libs/SIRFA.3dshapes/make_models.py, or one of KiCad
    "Connector_BarrelJack:BarrelJack_Wuerth_6941xx301002": "BarrelJack_Wuerth_694106301002",
    "Inductor_SMD:L_Coilcraft_XxL4020": "L_Coilcraft_XFL4020",
    "SIRFA:Amphenol_TMB-E9F2-1L1-01_EdgeLaunch": "Amphenol_TMB-E9F2-1L1-01",
    "SIRFA:Amphenol_TMB-E9F2-1L1_EdgeLaunch": "Amphenol_TMB-E9F2-1L1-01",
    "SIRFA_MB:L_TDK_SPM6530": "L_TDK_SPM6530",
    "SIRFA_MB:Maxim_FC2QFN-24_3x3mm_P0.4mm_F243A3F": "FC2QFN-24_Maxim_F243A3F_3x3mm",
    "SIRFA_MB:Oscillator_SMD_Abracon_ATX-H11-4Pin_3.2x2.5mm": "Oscillator_Abracon_ATX-H11",
    "SIRFA_MB:Texas_RPW0010A_VQFN-HR-10_2x2mm": "VQFN-HR-10_TI_RPW_2x2mm",
    # Changed copy of a KiCad footprint: the model keeps the name of the original.
    "SIRFA_MB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal_HoleClearance":
        KICAD + "Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
    "SIRFA_MB:VSON-14-1EP_3x4mm_P0.5mm_DSJ": "VSON-14_TI_DSJ_3x4mm",
}
START, END = "\n\t(footprint ", "\n\t)"

source, copy = map(Path, sys.argv[1:3])
head, *rest = source.read_text(encoding="utf-8").split(START)
out = [head]
for part in rest:
    name = MODELS.get(part.split('"')[1])
    if name:
        body, end, after = part.partition(END)
        body = re.sub(r"\n\t\t\(model .*?\n\t\t\)", "", body, flags=re.S)
        file = name if name.startswith(KICAD) else (SHAPES / name).as_posix()
        zero, one = "(xyz 0 0 0)", "(xyz 1 1 1)"
        part = (f'{body}\n\t\t(model "{file}.step"\n\t\t\t(offset {zero})'
                f'\n\t\t\t(scale {one})\n\t\t\t(rotate {zero})\n\t\t){end}{after}')
        print("model added:", re.search(r'"Reference" "([^"]*)"', body)[1], name)
    out.append(part)
copy.write_text(START.join(out), encoding="utf-8", newline="\n")
