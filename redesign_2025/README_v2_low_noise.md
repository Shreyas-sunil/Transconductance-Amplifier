# prop_v2: low-noise trimmable negative-RC RGC TIA (ngspice / PTM 90 nm)

Simulation only: ngspice 42 with PTM 90 nm models, TT corner, 35 °C, 1 V. Photodiode 0.45 pF, load 50 fF.
It has **not** been run in Spectre/gpdk090. An earlier ngspice noise result (prop_opt, −5 %) reversed in Spectre,
so treat these numbers as a direction to test, not as final.

![prop_v2 schematic](results/figures/v2/3_prop_v2.png)

## What changed against prop_opt

1. **Bias RC filter (new part).** `Rf = 100 kΩ` and `Cf = 10 pF` sit between the bias diode Mdn and the gate of the
   input sink Mb (corner ≈ 160 kHz). Mb's gate no longer carries Mdn's noise, which Mb otherwise copies straight
   into the input node. This alone cuts the average input noise by 2.7 % (10.85 → 10.56 pA/√Hz) with no change in gain or bandwidth.
2. **All devices re-sized for minimum noise.** The optimiser (`scripts/opt_v2.py`) now minimises input-referred noise
   with gain ≥ 68 dBΩ, f3 ≥ 2.7 GHz, peaking ≤ 1 dB, in-band dip ≤ 1 dB, power ≤ 1.5 mW and every signal transistor
   in saturation. Earlier runs maximised gain × bandwidth instead. The new sizes draw more current (0.90 mW).
3. **Vc = 0.10 V** on the trim device Mr3, which brings peaking to 1.00 dB (limit 1 dB).

Tried and dropped (ablation in `results/v2/`, same sizes):

* PMOS current-reuse booster (Mp2, AC-coupled): 0 % change; the optimiser shrank it to its minimum width.
* Source resistor Rs under Mb: shrank to 1.5 Ω, 0 % change (no headroom at 1 V).

## Results (TT, 35 °C, 1 V)

| Design | Gain (dBΩ) | f3 (GHz) | Peaking (dB) | Avg noise 1 MHz–f3 (pA/√Hz) | Noise to 2.5 GHz (nA) | In @ 1 GHz (pA/√Hz) | Step overshoot | Power (mW) |
|---|---|---|---|---|---|---|---|---|
| Base paper | 67.80 | 2.70 | 0.00 | 12.12 | 576 | 8.98 | 2.3 % | 0.48 |
| prop_opt | 68.02 | 2.72 | 0.00 | 11.51 (−5.0 %) | 548 | 8.71 | 1.4 % | 0.61 |
| **prop_v2** | **68.05** | **2.70** | **1.00** | **10.56 (−12.9 %)** | **504 (−12.5 %)** | **8.41** | **9.9 %** | **0.90** |

![gain, noise and step](results/figures/v2/tia_gain_noise_step.png)

Netlist: `netlists/v2/prop_v2.cir` (run with `ngspice -b prop_v2.cir` from that folder).

## Limits

* The noise cut comes mostly from the re-sizing at higher power (−10.5 %); the bias filter adds −2.7 %.
  Re-optimising the base paper's circuit the same way gave no better than its published 12.12 pA/√Hz in the runs made,
  but those base runs were shorter than the prop runs.
* Peaking sits at the 1 dB limit and gives ~10 % step overshoot (prop_opt: 1.4 %). Holding peaking to 0.3 dB in a short
  run did not yet meet f3 ≥ 2.7 GHz.
* Across PVT corners every design, base included, falls to 1.1–1.4 GHz worst-case f3 with 3–18 dB peaking at fixed Vc.
  Per-corner trimming of Vc is the next test.
* Optimiser runs were short (minutes); seeds 1, 5 and 7 converged to ≈ 10.5 pA/√Hz, which looks like the floor for this
  topology under these constraints.
