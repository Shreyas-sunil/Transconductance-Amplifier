# Layout and post-layout results: `IMCD_PROJ/TIA_NOISELESS_LAY`

Run date: 2026-12-24. Tools: Virtuoso IC6.1.5, Assura 4.1, Spectre, gpdk090 v4.6. The layout was drawn by script (`scripts/gen_layout.py` writes the SKILL file `scripts/tia_layout.il`).

**The post-layout figures use estimated parasitics, not a QRC or RCX extraction.** `qrc` was not found on the path. Do not call them "extracted".

![layout](fig/L1_layout.png)

## 1. Physical verification

| Check | Result |
|---|---|
| DRC (Assura, default switches) | 0 errors |
| LVS (Assura, against `netlists/lvs_source.cdl`) | Schematic and Layout Match, 13/13 devices, 9/9 nets |
| Size | about 175 µm × 158 µm, mostly the 12 pF of MIM capacitors |

The LVS source is a hand-written netlist with PDK devices. The original schematic uses ideal `analogLib` R and C and cannot be used for LVS directly.

## 2. Device choices

| Device | Schematic | Layout |
|---|---|---|
| M1 | 9.87 µ / 100 n | 5 × 1.975 µ |
| M2 | 27.7 µ / 100 n | 14 × 1.98 µ |
| M3 | 6.595 µ / 100 n | 4 × 1.65 µ |
| Mb | 8.629 µ / 200 n | 8 × 1.08 µ |
| Mdn | 1 µ / 200 n | 1 × 1 µ |
| Mr3 | 16.51 µ / 100 n | 8 × 2.065 µ |
| R1 | 2518.5 Ω | `resnsppoly` 0.8 µ × 5.035 µ |
| R2 | 302.9 Ω | `resnsnpoly` 1.5 µ × 4.545 µ |
| R3 | 425.16 Ω | `resnsnpoly` 2 µ × 8.5 µ |
| Rf | 100 kΩ | `resnsppoly` 25 × (1.5 µ × 15 µ) |
| Cf, Cbn, C3 | 10 p, 2 p, 238.81 f | `mimcap` × 80, × 16, × 2 |

Cpd (450 fF) and CL (50 fF) are testbench elements and are not in the layout.

## 3. Nominal results (NN, 35 °C, 1.0 V, Vc = 0.1 V)

| Metric | Schematic, ideal R and C | PDK devices, no wiring | Post-layout (estimated) |
|---|---|---|---|
| Gain (dBΩ) | 67.98 | 67.98 | 67.93 |
| -3 dB bandwidth (GHz) | 1.059 | 0.987 | **0.899** (-15 %) |
| Average input noise to f3 (pA/√Hz) | 7.05 | 6.98 | 6.99 |
| Integrated noise to 2.5 GHz (nA) | 467 | 465 | **482** (+3 %) |
| Power (mW) | 1.243 | 1.244 | 1.211 |
| Eye height at 2.5 Gb/s (% of swing) | 78 | not run | 72 |
| Eye height at 5 Gb/s (% of swing) | 40 | not run | 27 |

![frequency](fig/L2_frequency.png)

The lower sensitivity figure after layout (4.79 against 5.40 µA pp) comes from the narrower bandwidth. It is not a noise improvement.

## 4. PVT (45 points: 5 corners, 3 temperatures, 3 supplies, Vc = 0.1 V)

![pvt](fig/L3_pvt.png)

1. Post-layout bandwidth: 0.426 GHz (SS, 125 °C, 0.9 V) to 1.088 GHz (FF, -40 °C, 0.9 V).
2. Post-layout gain: 66.47 to 69.16 dBΩ. PDK resistors vary with corner; the ideal ones do not.
3. No AC peaking at any point.

## 5. Monte Carlo (200 mismatch samples, seed 12345)

| Metric | Schematic, mean ± sd | Post-layout, mean ± sd |
|---|---|---|
| Bandwidth (GHz) | 1.055 ± 0.014 | 0.896 ± 0.023 |
| Average noise (pA/√Hz) | 7.05 ± 0.05 | 6.99 ± 0.07 |
| Gain (dBΩ) | 67.98 ± 0.003 | 67.93 ± 0.12 |

## 6. Vc tuning after layout

![vc](fig/L4_vc.png)

Bandwidth reaches 1.59 GHz at Vc = 0.40 V with no AC peaking. Peaking is 3.1 dB at 0.45 V and 21 dB at 0.55 V. Only AC was run in this sweep; transient stability away from Vc = 0.1 V was not checked.

## 7. Parasitic estimate

`scripts/estimate_parasitics.py` uses the PDK's layer stack, sheet resistances and via resistances (RCX setup files). Fringe terms are approximate (Sakurai-type formula). Totals: `in` 7.8 fF, `x` 15.6 fF, `out` 8.9 fF, `s3` 15.6 fF. Values are in `data/parasitic_C.csv` and `data/parasitic_R.csv`.

## 8. Limits

1. Parasitics are estimated. An RCX or QRC extraction is still needed for a publication claim.
2. The base circuit has not been laid out, so there is no matched post-layout comparison with it.
3. The 2.5 GHz target is not met before or after layout.
4. R1 and R2 are narrower or shorter than the optional rules POLYR.W.1.2 (1.5 µm) and POLYR.L.1 (8 µm) in the rule file. DRC did not flag them in this run.
5. Density, antenna and electromigration checks were not run. No pads or ESD.
6. The schematic columns use ideal R and C with no corner or mismatch spread, so PVT and Monte Carlo spreads are not like for like.
7. Per-sample Monte Carlo data, Assura reports and the GDS are in the VM only (`~/Desktop/TIA_layout_results.tar.gz`).
