# SIRFA: reader hardware

[Versão portuguesa](README_pt.md)

**SIRFA** (*System of Interrogation via RF for Authentication*) is a portable reader that authenticates products by their spectral response. It sends one tone at a time between **4 and 8 GHz** through one antenna and measures the power received at a second antenna.

This repository holds the schematics and the PCBs of the reader, designed in KiCad.

**[See the boards in 3D](https://jorges15.github.io/sirfa-hardware/)**: RF board on its aluminium base, motherboard, display and printed cover, together or one at a time.

## About the project

SIRFA is an academic project, developed in the Project course unit of the Bachelor's degree in Electrical and Computer Engineering (Licenciatura em Engenharia Eletrotécnica e de Computadores) at the Escola de Tecnologia e Gestão (ESTG) of the Universidade de Leiria e Oeste (ULO), in the 2026/2027 academic year.

It is divided into four repositories:

| Repository | Contents | Online |
|---|---|---|
| **sirfa-hardware** | Schematics and printed circuit boards, in KiCad | [3D view of the boards](https://jorges15.github.io/sirfa-hardware/) |
| [sirfa-firmware](https://github.com/JorgeS15/sirfa-firmware) | Program of the microcontroller and simulated reader | [Simulator of the reader](https://jorges15.github.io/sirfa-firmware/) |
| [sirfa-software](https://github.com/JorgeS15/sirfa-software) | Windows program that controls the reader and exports the measurements |  |
| [sirfa-rf-budget](https://github.com/JorgeS15/sirfa-rf-budget) | Analysis tool used to dimension the TX and RX chains | [RF budget](https://jorges15.github.io/sirfa-rf-budget/) |

## Structure

| Folder | Contents |
|---|---|
| `SIRFA_RF/` | RF board: synthesizer, TX chain, RX chain and connectors to the motherboard |
| `SIRFA_MB/` | Motherboard: power supply, low-noise regulators, control (MCU), peripherals and connectors to the RF board |
| `libs/` | Libraries shared by the two boards: symbols (`SIRFA.kicad_sym`) and footprints (`SIRFA.pretty/`), and those of the motherboard (`SIRFA_MB.kicad_sym` and `SIRFA_MB.pretty/`) |
| `mechanical/` | Mechanical parts: aluminium base of the RF board and printed cover of the reader, generated from the PCB files |
| `docs/` | 3D viewer of the boards, published on GitHub Pages |
| `tools/viewer3d/` | Scripts that build the model of the 3D viewer |
| `tools/checks/` | Summary of the KiCad checks (ERC and DRC), which run on GitHub when a board changes |

The two boards connect through nine 2.54 mm connectors: J8, J9, J10, J13, J14, J15 and J18 carry supplies and signals, J17 carries 3V3_CTRL for the RX attenuators plus GND, and J16 (2x2) is a GND support. The LDOs and the switching converters are on the motherboard, with the LDOs in a separate low-noise zone.

### RF board (`SIRFA_RF`)

**Signal generation:** Crystek CCHD-575 reference oscillator (100 MHz) and Analog Devices ADF4371 synthesizer (4 to 8 GHz VCO, with outputs up to 32 GHz), with a Mini-Circuits NCR2-113+ balun on the auxiliary output. The RF8, RF16 and RF32 outputs have their own connectors.

**TX chain:** HMC425A attenuator → PMA3-14LN+ amplifier → LFCW-8000+ low-pass filter (8 GHz) → LFCN-6000D+ low-pass filter (6 GHz) or bypass, selected by two ADRF5019 switches → FPC06076 directional coupler → ESD protection → TX antenna. The coupled and isolated ports of the coupler each have an AD8318 detector.

**RX chain:** RX antenna → ESD protection → PMA3-14LN+ amplifier → divider (one output to the RX_OUT connector) → two HMC425A attenuators → 8 GHz filter → 6 GHz filter or bypass → AD8318 detector.

**Supplies (on the motherboard):** LT3041 (3.3 V for the synthesizer) and LT3045 (3.3 V for control, 5 V and 6 V) regulators, LT3093 for the negative voltage of the switches and LTC1983 (charge pump).

## Requirements

- **KiCad 10** (file format 20260306). Earlier versions do not open these files.
- The libraries are loaded from `libs/` through the `sym-lib-table` and `fp-lib-table` files of each project, so nothing has to be installed separately.

## RF board PCB

- **Rogers RO4350B** substrate: εr = 3.48, tan δ = 0.0037, 0.51 mm dielectric, 35 µm copper (values from the project stack-up).
- Net classes in the project:
  - `RF_50`: 50 Ω microstrip lines, nominal width 1.12 mm (1.17 mm on the 32 GHz pair, with a 0.58 mm grounded coplanar entry at J11 and J12). The track narrows next to the IC pads.
  - `RF_DIFF`: 100 Ω differential pairs of the synthesizer.

## Motherboard PCB

- 108 x 108 mm, 4 mm more than the RF board on each side, 6 layers: F.Cu parts and signals, In1 GND, In2 signals, In3 power, In4 signals, B.Cu GND (facing the RF board).
- Sockets J8, J9, J10 and J13 to J18 on the bottom side (J10 and J14 are SMD), at the same positions as the headers of the RF board. Display socket J4 on the top side; the display is fixed at H5 to H8.
- The board is the lid of the aluminium box: a 3.5 mm strip of bare GND copper along the edge of the bottom side lies on the walls, held by 19 M2 screws.
- The stack-up dielectric values are still the KiCad defaults, to be replaced by those of the manufacturer.

## Current status

State in December 2026:

- RF board: rev. 0.39 (schematic and PCB), with the signals routed on the top layer, except the supply links around the synthesizer and the 5V_DET links to C48 and C41. Each zone receives its supplies and control lines from its own connector, so 3V3_CTRL, 3V3_SYN, 5V_DET, -2V5, 6V_AMP and FILT_SEL are only joined on the motherboard, and the 17 connections missing on this board alone are recorded as DRC exclusions. The loop filter has a [shield](SIRFA_RF/Shielding.md); the others are not on the board yet.
- Under evaluation on the RF board: the divider of the RX chain (PDR06390 in the current schematic) and the clamp-on connectors (2.92 mm on J11 and J12, SMA on the others, same footprint), whose dimensions are still to be checked on a sample.
- Motherboard: schematic and first layout, rev. 0.16. Powered from a DC jack or USB-C, without battery for now. Some parts are still to be confirmed.
- Neither board has been fabricated yet.

## Author

Jorge Santos, ESTG, Universidade de Leiria e Oeste.

Supervisor: Professor Doutor Luís Miguel Moreira Mendes.
