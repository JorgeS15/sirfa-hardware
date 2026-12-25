# SIRFA: reader hardware

[Versão portuguesa](README_pt.md)

**SIRFA** (*System of Interrogation via RF for Authentication*) is a portable authentication reader.

The reader sends one tone at a time between **4 and 8 GHz** through the TX antenna and measures the power received at the RX antenna with a power detector. This repository holds the schematics and the PCB of the reader, designed in KiCad.

**[See the boards in 3D](https://jorges15.github.io/sirfa-hardware/)**: RF board, motherboard and display, together or one at a time.

## Structure

| Folder | Contents |
|---|---|
| `SIRFA_RF/` | RF board: synthesizer, TX chain, RX chain and connectors to the motherboard |
| `SIRFA_MB/` | Motherboard: power supply, low-noise regulators, control (MCU), peripherals and connectors to the RF board (in development) |
| `libs/` | Libraries shared by the two boards: symbols (`SIRFA.kicad_sym`) and footprints (`SIRFA.pretty/`), and those of the motherboard (`SIRFA_MB.kicad_sym` and `SIRFA_MB.pretty/`) |
| `docs/` | 3D viewer of the boards, published on GitHub Pages |
| `tools/viewer3d/` | Scripts that build the model of the 3D viewer |

The two boards connect through nine 2.54 mm connectors: J8, J9, J10, J13, J14, J15 and J18 carry supplies and signals, J16 and J17 are GND supports. The LDOs and the switching converters are on the motherboard, with the LDOs in a separate low-noise zone.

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
  - `RF_50`: 50 Ω microstrip lines, nominal width 1.12 mm (1.17 mm on the 32 GHz outputs). The track narrows next to the IC pads.
  - `RF_DIFF`: 100 Ω differential pairs of the synthesizer.

## Motherboard PCB

- 100 x 100 mm, same outline as the RF board, 6 layers: F.Cu parts and signals, In1 GND, In2 signals, In3 power, In4 signals, B.Cu GND (facing the RF board).
- Sockets J8, J9, J10 and J13 to J18 on the bottom side (J10 and J14 are SMD), at the same positions as the headers of the RF board. Display socket J4 on the top side; the display is fixed at H6 and H8 and its left side needs support from the case.
- The stack-up dielectric values are still the KiCad defaults, to be replaced by those of the manufacturer.

## Current status (December 2026)

- RF board schematic (rev. 0.9) with the corrections from the review of 10 December 2026 and labels on the RF lines.
- Pending in the schematic: resistive divider instead of the PDR06390, choice of the SMA connectors.
- RF board PCB in progress.
- Motherboard schematic: complete version (rev. 0.7). Powered from a DC jack or USB-C, without battery for now.

## Author

Jorge Santos, BSc in Electrical and Computer Engineering, School of Technology and Management, University of Leiria e Oeste. Project course (UC de Projeto), 2026/2027.
