# Layout preparation: TIA_NOISELESS_231226, Layout Suite L, gpdk090 (2026-12-23)

Research only. Layout not started. Not checked inside the VM.

## Blockers
1. Ideal analogLib R and C must be replaced with PDK devices in a copy cellview, then re-simulated.
2. VM root disk had 77 MB free.
3. Confirm installed tools: `which virtuoso assura pvs qrc`.
4. Choose sizing: current, re-sized mode A (recommended; MC and eye not yet run) or mode B. Lay out base and new.

## PDK (gpdk090 spec, v4.4 copy; VM has v4.6)
1. MOS `nmos1v`. Poly resistors `resnsppoly`, `resnsnpoly`, `ressppoly`, `ressnpoly` (about 400, 100, 11, 11 ohm/sq, derived from test figures). `mimcap`, `nmoscap1v`.
2. Assura DRC, LVS, RCX decks; PVS; Diva; QRC listed as TBD.
3. [Spec](https://www.princeton.edu/~nverma/cadenceSetup_5.10.41/gpdk090_v4.4/docs/gpdk090_spec.pdf), [design rules](https://www.princeton.edu/~nverma/cadenceSetup_5.10.41/gpdk090_v4.4/docs/gpdk090_DRM.pdf)

## Flow in Layout L
No schematic-driven generation (XL only). Place pcells (`i`), route paths (`p`) and vias (`o`), label pins, run DRC, LVS, RCX, post-layout simulation.

## Floorplan
1. Signal flow left to right.
2. Shortest wire on `in`; minimum capacitance on `out` (f3 1.06 GHz at 50 fF, 0.57 GHz at 100 fF).
3. Cf 10 pF and Cbn 2 pF away from the signal path. Cpd and CL are testbench only.
4. Vdd, Ibn, Vc, Iin become pins.
5. Fingers about 2 um, widths on the 5 nm grid; re-simulate.
6. Make Mb:Mdn a whole-number ratio (now 8.63).
7. Guard ring around the NMOS group; wide vdd and gnd metal.
