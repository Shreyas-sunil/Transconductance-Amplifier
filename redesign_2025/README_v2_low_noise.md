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
* Peaking sits at the 1 dB limit and gives ~10 % step overshoot (prop_opt: 1.4 %). `prop_v2_nopeak` below removes
  the peaking and the overshoot.
* At fixed Vc every design, base included, falls to 0.9–1.3 GHz worst-case f3 with 4–8 dB worst-case peaking over
  the 7 PVT conditions. Trimming results are in the `prop_v2_nopeak` section.
* Optimiser runs were short (minutes); seeds 1, 5 and 7 converged to ≈ 10.5 pA/√Hz, which looks like the floor for this
  topology under these constraints.

---

# prop_v2_nopeak: same circuit, sized for zero peaking

Same schematic as `prop_v2`, no new parts. The optimiser ran again from the `prop_v2` sizes with peaking held to
0.2 dB and the in-band dip measure to 0.5 dB (`PKMAX=0.2 DIPMAX=0.5`). Vc = 0.42 V.

![prop_v2_nopeak schematic](results/figures/v2/prop_v2_nopeak_schematic.png)

## Results (TT, 35 °C, 1 V)

| Metric | Base paper | prop_v2 | **prop_v2_nopeak** |
|---|---|---|---|
| Gain (dBΩ) | 67.80 | 68.05 | **68.03** |
| f3 (GHz) | 2.70 | 2.70 | **2.70** |
| Peaking above low-frequency gain (dB) | 0.00 | 1.00 | **0.00** |
| In-band droop below low-frequency gain (dB) | 2.32 | 1.00 | **2.00** |
| Step overshoot | 2.3 % | 9.9 % | **1.4 %** |
| Step undershoot after the first peak | 14.6 % | 11.9 % | **9.8 %** |
| Avg noise 1 MHz–f3 (pA/√Hz) | 12.12 | 10.56 (−12.9 %) | **10.98 (−9.4 %)** |
| Noise to 2.5 GHz (nA) | 576 | 504 | **524 (−9.0 %)** |
| Power (mW) | 0.48 | 0.90 | **0.77** |

![gain, noise and step](results/figures/v2/prop_v2_nopeak_gain_noise_step.png)

The gain has no peak but is not flat: it droops 2.0 dB near 1.45 GHz. Noise density is below the base only above
about 0.8 GHz; below that it is up to 4 % higher. The step still rings.

## PVT, with and without Vc trimming

Entries are f3 (GHz) / peaking (dB). Trim rule: highest f3 on a 50 mV Vc grid with peaking ≤ 1 dB and dip ≤ 1 dB.

| Condition | Base | nopeak, Vc 0.42 V | Trimmed Vc (V) | nopeak, trimmed | Noise, trimmed (pA/√Hz) | Power, trimmed (mW) |
|---|---|---|---|---|---|---|
| TT, 35 °C, 1.0 V | 2.70 / 0.00 | 2.70 / 0.00 | 0.45 | 2.76 / 0.00 | 11.25 | 0.78 |
| SS, 125 °C, 0.9 V | 1.54 / 0.00 | 0.89 / 0.00 | 0.65 | 1.33 / 0.66 | 9.01 | 0.42 |
| FF, -40 °C, 1.1 V | 1.13 / 2.01 | 1.29 / 4.28 | 0.65 | 2.03 / 0.66 | 11.01 | 1.42 |
| FS, 35 °C, 1.0 V | 2.84 / 0.00 | 2.96 / 0.00 | 0.40 | 2.83 / 0.00 | 10.96 | 0.91 |
| SF, 35 °C, 1.0 V | 2.50 / 0.75 | 2.44 / 0.00 | 0.45 | 2.50 / 0.00 | 10.94 | 0.64 |
| SS, -40 °C, 0.9 V | 2.51 / 4.12 | 2.42 / 0.11 | 0.40 | 2.34 / 0.00 | 11.27 | 0.39 |
| FF, 125 °C, 1.1 V | 2.34 / 0.00 | 1.70 / 0.00 | 0.55 | 2.38 / 0.00 | 10.63 | 1.29 |

* Trimming holds peaking to 0.66 dB or less at all 7 conditions (base: up to 4.12 dB).
* Worst-case f3 is 1.33 GHz trimmed against 1.13 GHz for the base, but at SS 125 °C 0.9 V the base is faster (1.54 GHz).
  Without trimming the worst case is 0.89 GHz, below the base.
* M1, M2, M3 and Mb stay saturated at all 7 conditions. The trim device Mr3 enters triode at three trimmed conditions.
* The same trim does not rescue the 1 dB-peaking `prop_v2`: several conditions fall to about 0.8–1.0 GHz, and one loses gain.

## Files

* `netlists/v2/prop_v2_nopeak.cir`: run with `ngspice -b prop_v2_nopeak.cir` from that folder.
* `results/v2/prop_v2_nopeak.json`: sizes. `prop_v2_nopeakB.json`: tighter variant (0.8 % overshoot, noise −6.8 %).
* `results/trim_prop_v2.json`: PVT and trim data, made by `scripts/trim_v2.py`.

## Limits

* ngspice/PTM 90 nm only. Not run in Spectre/gpdk090, no layout.
* Vc is an ideal source; an on-chip trim generator is not designed.
* Power is 62 % above the base.
