# Calculations of the RF lines

Substrate: RO4350B, 0.51 mm, Dk 3.48 (process value), Df 0.0037, 35 µm copper.

| File | What it calculates |
|---|---|
| `microstrip.py` | Impedance, width and loss of a single microstrip line (Hammerstad and Jensen, with the dispersion of Kirschning and Jansen). `python microstrip.py rogers` uses the design Dk of 3.66 |
| `laplace2d.py` | Independent check of the single line, with a two-dimensional electrostatic model (needs scipy) |
| `../RF8_odd.py` | Differential impedance of the coupled pairs, with the same kind of model |
| `../phase_check.py` | Length and phase difference of the two lines of each pair, from the tracks of the PCB. The result is in `../SIRFA_RF.phase.csv` |

## Results

- A line of 1.12 mm has 50.0 Ω from 4 to 8 GHz.
- A pair with 0.87 mm lines, a gap of 0.60 mm and the ground at 0.80 mm has 99.9 Ω.
- The entry of the clamp-on connectors, a 0.58 mm line with a gap of 0.135 mm to the ground on both sides, has about 52 Ω (two-dimensional model, without the pin).
- Length and phase of the pairs on the current PCB:

| Pair | Connectors | Length | Phase difference |
|---|---|---|---|
| RF8 | J7, J6 | 84.03 mm | 0.45° at 8 GHz |
| RF16 | J1, J2 | 22.94 mm | 0.00° at 16 GHz |
| RF32 | J12, J11 | 50.45 mm | 0.12° at 32 GHz |

These are estimates of the bare lines. They do not include the coupling in the curves, the components, the connectors or the shields. The board has not been measured.
