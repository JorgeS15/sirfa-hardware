# Shields of the RF board

Only the shield of the loop filter is on the PCB. For the others, these are the requirements and the calculations for their choice.

## Areas under study

1. The loop filter of the synthesizer.
2. The TX amplifier (U4), with a wall between the input and the output to avoid feedback.
3. The TX chain.
4. The RX chain.

Bought shields that can be soldered are preferred.

## Loop filter

SH1 is the Masach [MS087-10](https://www.masach.com/media/catalog/product/file/MS087-10.pdf): a soldered frame (MS087-10F, 8.7 x 6.3 x 3.0 mm) with a cover (MS087-10C, 9.3 x 6.9 mm).

- The ground strip follows the drawing, 1.5 mm wide. On the two short sides it has 1.4 mm, to keep 0.29 mm to the pads of the filter.
- CPOUT and VTUNE enter on the top layer, straight under one short side. The strip is open 0.8 mm at each track, and there the wall stands on the solder mask and the silkscreen.
- There are no vias in the strip.
- The cover is 0.76 mm from the body of the oscillator.

To check on the first assembly, before the board is powered: that CPOUT and VTUNE are not shorted to the frame.

## Resonances

A closed cover behaves as a cavity. For a low rectangular cover filled with air, f = (c/2)·√((m/a)² + (n/b)²), with m and n equal to 1 or more. The board and the components inside lower these values.

| Cover | Size | First resonance | Modes up to 8 GHz |
|---|---|---|---|
| Whole TX chain | 100 × 63 mm | 2.8 GHz | 11 |
| Whole RX chain | 100 × 37 mm | 4.3 GHz | 4 |
| TX amplifier | 10.3 × 12.3 mm | 19 GHz | 0 |
| Half of the TX amplifier | 12 × 6 mm | 28 GHz | 0 |

One cover over each whole chain would resonate inside the 4 to 8 GHz band. Ways to reduce this:

- several smaller covers;
- inner walls, the first one between the synthesizer and the TX chain;
- absorbing material on the lid.

## Points to respect

- The RF lines cross the walls, so the walls need openings there. The same applies to the loop filter lines (CPOUT and VTUNE) and to the edges with connectors.
- The wall over U4 cannot be soldered on the part. Its pins under the wall (4, 5, 6, 10, 11 and 12) are not connected, so no signal is cut.
- A cover inside another one has to be lower.
- A soldered frame with a removable lid keeps the access for measurements and repairs.

## Before the fabrication

- [ ] Choose the covers and confirm size, height and wall width
- [ ] Reserve the ground strips of the walls, without parts or tracks, and open the solder mask on them
- [ ] Create the footprints and confirm the openings over the RF lines
