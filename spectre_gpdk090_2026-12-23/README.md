# Spectre gpdk090 characterisation: negative-RC modified-RGC TIA (`TIA_NOISELESS_231226`)

Author: Shreyas S, M.Tech VLSI Design and Embedded Systems, RV College of Engineering. Run date: 2026-12-23.

## 1. Summary

At the same nodes, loads and 90 nm kit, the new circuit (`prop_v2`) compared with the reproduced base circuit (NN, 35 °C, 1.0 V, Vc = 0.1 V):

| Metric | Base | New | Result |
|---|---|---|---|
| Transimpedance gain (dBΩ) | 67.69 | 67.98 | New +0.29 dB |
| -3 dB bandwidth (GHz) | 0.874 | 1.059 | New +21 % |
| Average input noise, 1 MHz to f3 (pA/√Hz) | 7.34 | 7.05 | New -4 % |
| Integrated noise, 1 MHz to 2.5 GHz (nA) | 519 | 467 | New -10 % |
| Sensitivity, BER 1e-12 (µA pp) | 6.05 | 5.40 | New -11 % |
| Eye height at 2.5 Gb/s (% of swing) | 69 | 78 | New +9 points |
| Power (mW) | 0.601 | 1.243 | **New 2.07× higher** |
| Gain × bandwidth / power (Ω·GHz/mW) | 3525 | 2135 | **New 39 % lower** |

**Re-sizing both circuits under the same limits (section 10) removes most of this gap.** The re-sized base reaches 472 nA, close to the hand-sized new circuit (467 nA), at higher bandwidth and lower power. With both re-sized, the new circuit keeps about 5 to 6 % lower integrated noise. That 5 to 6 % is the defensible topology advantage.

Neither circuit reaches the 2.5 GHz target in gpdk090 at these sizes.

## 2. Circuit

![schematic](fig/00_schematic.png)

Virtuoso schematic `IMCD_PROJ/TIA_NOISELESS_231226` (connections without a drawn wire are by net label). Netlists: [`netlists/`](netlists).

| Element | Base | New |
|---|---|---|
| R1 / R2 / R3 | 2.458 k / 831 / 2.32 k | 2.5185 k / 302.9 / 425.16 |
| C3 | 90.27 fF | 238.81 fF |
| M1 W/L | 6.66 µ / 100 n | 9.87 µ / 100 n |
| M2 W/L | 15.175 µ / 100 n, m=2 | 27.7 µ / 100 n |
| M3 W/L | 4.74 µ / 100 n | 6.595 µ / 100 n |
| Mb W/L | 7.995 µ / 200 n | 8.629 µ / 200 n |
| Mr3 W/L | not present | 16.51 µ / 100 n |
| Rf | none | 100 k |

Common: Vdd 1 V, Cpd 450 fF, CL 50 fF, Ibn 20 µA.

## 3. Method

1. Simulator: Cadence Spectre, gpdk090 v4.6 `nmos1v`, schematic level.
2. AC, noise, transient (step, PRBS7 eye, transient noise), DC overload, THD.
3. PVT: corners NN, SS, FF; -40, 35, 125 °C; 0.9, 1.0, 1.1 V. The circuit is NMOS only, so SF duplicates SS and FS duplicates FF.
4. Monte Carlo: 200 samples, device mismatch only, seed 12345.
5. Ideal R and C get no statistical variation, so passives were swept by hand (R ±15 %, C ±10 %).
6. Sensitivity = 14.07 × input-referred rms noise current. A TIA has no logic noise margin; noise, sensitivity and eye opening are reported in its place.

## 4. Frequency response and noise

![gain](fig/01_transimpedance.png)
![noise](fig/02_noise_density.png)
![zin](fig/03_input_impedance.png)

Spot noise (pA/√Hz):

| | 10 MHz | 100 MHz | 500 MHz | 1 GHz | 2 GHz | 2.5 GHz |
|---|---|---|---|---|---|---|
| Base | 14.77 | 6.76 | 6.83 | 8.35 | 12.92 | 15.55 |
| New | 7.05 | 6.48 | 6.83 | 7.92 | 11.39 | 13.45 |

Impedance and supply coupling at 1 MHz / 1 GHz / 2.5 GHz:

| | Zin (Ω) | Zout (Ω) | Supply to output (dB) |
|---|---|---|---|
| Base | 120.6 / 67.5 / 87.0 | 2455 / 1711 / 1352 | -0.4 / -2.8 / -3.1 |
| New | 38.0 / 46.8 / 105.3 | 2544 / 1963 / 1496 | -0.5 / +0.4 / +1.8 |

The new circuit rejects supply noise less well at high frequency.

![contributions](fig/04_noise_contributions.png)

Mb is the largest noise source in both (59 % base, 69 % new). It is the first target for any further noise reduction.

## 5. DC operating point

| Device | Base: Id (µA) / gm (mS) / Vds (V) | New: Id (µA) / gm (mS) / Vds (V) |
|---|---|---|
| M1 | 140.9 / 2.147 / 0.385 | 157.3 / 2.579 / 0.293 |
| M2 | 322.3 / 5.878 / 0.634 | 653.0 / 9.754 / 0.677 |
| M3 | 117.8 / 1.697 / 0.361 | 412.7 / 3.969 / 0.502 |
| Mb | 140.9 / 1.592 / 0.269 | 157.3 / 1.762 / 0.311 |

M1, M2, M3 and Mb are saturated in both. Mr3 (new) is in subthreshold at 1 µA.

## 6. Time domain

| Metric | Base | New |
|---|---|---|
| Step overshoot (%) | 0 | 0 |
| 2 % settling (ps) | 834 | 708 |
| Rise time (ps) | 432 | 348 |
| 1 dB overload (µA) | 136 | 146 |
| Output DC at 0 / 100 / 300 µA (V) | 0.654 / 0.895 / 1.000 | 0.604 / 0.853 / 1.000 |

Eye, 20 µA pp PRBS7. Height in mV (% of swing), peak-to-peak jitter in ps:

| Rate | Base | New |
|---|---|---|
| 1 Gb/s | 47.3 (98) / 13.2 | 49.5 (99) / 10.2 |
| 2.5 Gb/s | 33.5 (69) / 32.2 | 39.1 (78) / 23.1 |
| 3 Gb/s | 29.8 (61) / 41.5 | 35.9 (72) / 29.6 |
| 5 Gb/s | 16.4 (34) / 64.2 | 20.2 (40) / 46.9 |
| 2.5 Gb/s with transient noise | 30.6 (63) / 52.0 | 35.4 (71) / 39.3 |
| 5 Gb/s with transient noise | 12.2 (25) / 97.4 | 17.5 (35) / 57.1 |

Transient-noise eyes use one noise seed.

![eye](fig/11_eye_height.png)
![thd](fig/12_thd.png)

## 7. PVT

![pvt bw](fig/06_pvt_bandwidth.png)
![pvt noise](fig/07_pvt_noise.png)

1. With Vc fixed at 0.1 V, the new circuit has higher gain, higher bandwidth and lower average noise than the base at all 27 points.
2. Trimming Vc per corner raises bandwidth but raises noise above the base at most points. All trimmed points are stable (section 9).
3. Full table: [`data/pvt.txt`](data/pvt.txt) (columns: corner, T, V, new fixed g/f3/peaking/noise, trim Vc, trimmed g/f3/peaking/noise, base g/f3/peaking/noise).

## 8. Monte Carlo (200 mismatch samples)

![mc](fig/05_monte_carlo.png)

| Metric | Base mean ± sd [min, max] | New mean ± sd [min, max] |
|---|---|---|
| Gain (dBΩ) | 67.684 ± 0.004 [67.668, 67.694] | 67.980 ± 0.003 [67.970, 67.985] |
| Bandwidth (GHz) | 0.873 ± 0.006 [0.845, 0.882] | 1.055 ± 0.014 [1.012, 1.083] |
| Noise (pA/√Hz) | 7.351 ± 0.118 [6.930, 7.695] | 7.050 ± 0.047 [6.876, 7.182] |
| Input rms noise (nA) | 430.1 ± 10.3 [389.7, 451.4] | 382.4 ± 4.3 [361.9, 390.0] |
| Output DC (V) | 0.650 ± 0.032 [0.552, 0.743] | 0.605 ± 0.031 [0.535, 0.704] |

Yield for bandwidth ≥ 2.5 GHz: 0 % (both). Yield for peaking ≤ 1.5 dB: 100 % (both).

## 9. Sensitivity sweeps and ablation

![vc](fig/08_vc_tuning.png)
![cpd](fig/09_input_capacitance.png)
![cl](fig/10_load_capacitance.png)

**Stability limit.** Step tests at NN, 35 °C, 1.0 V:

| Vc (V) | 0.40 | 0.42 | 0.45 | 0.50 | 0.60 |
|---|---|---|---|---|---|
| Overshoot (%) | 4.4 | 13.0 | 34.6 | 163 | 418 |
| Sustained oscillation (mV pp) | none | none | none | 186 | 587 |

AC results at Vc = 0.5 and 0.6 V are invalid at this point. Vc = 0.8 and 1.0 V were not tested in transient.

The stability limit moves with corner. Every trimmed PVT point, including 0.55 and 0.60 V at SS, 125 °C, was step-tested: no sustained oscillation, overshoot at most 15.5 % ([`data/stab.csv`](data/stab.csv)). Fixed Vc = 0.1 V shows 0 % overshoot at every point.

Ablation (new circuit):

| Change | f3 (GHz) | Group-delay variation (ps) | rms noise (nA) | Sensitivity (µA) |
|---|---|---|---|---|
| Nominal | 1.059 | 83.3 | 384 | 5.40 |
| No bias filter | 1.058 | 83.3 | 393 | 5.53 |
| No Mr3 | 1.056 | 81.9 | 380 | 5.35 |
| **No C3** | 1.071 | 45.7 | 332 | 4.67 |

C3 does not help in gpdk090 at these sizes: removing it improves noise, sensitivity and group delay. Mr3 has negligible effect. The paper must not claim a benefit from either without a re-design.

Passive spread: see [`data/sweeps.txt`](data/sweeps.txt). Gain moves with R (66.3 to 69.2 dBΩ); the new circuit keeps the lead in gain, bandwidth and noise in all nine R/C cases.

## 10. Equal-budget re-sizing of both circuits

Purpose: separate the effect of the topology from the effect of hand sizing.

1. Differential evolution in Spectre over R1, R2, R3, C3 and the widths of M1, M2, M3, Mb (population 24, 40 generations, 2 seeds per circuit and mode).
2. Same scale-factor bounds, same budget and same constraints for both circuits: gain ≥ 67.7 dBΩ, peaking ≤ 1 dB, M1, M2, M3, Mb saturated, step overshoot ≤ 15 %, no oscillation.
3. Mode A: f3 ≥ 1.06 GHz, power ≤ 1.25 mW. Mode B: f3 ≥ 2.5 GHz, power ≤ 1.5 mW.
4. Objective: integrated noise, 1 MHz to 2.5 GHz. NN, 35 °C, 1.0 V.

![resizing](fig/13_resizing.png)

Best result that meets every constraint:

| | Gain (dBΩ) | f3 (GHz) | Noise to 2.5 GHz (nA) | Input rms noise (nA) | Power (mW) |
|---|---|---|---|---|---|
| Base, current | 67.69 | 0.874 | 519 | 430 | 0.601 |
| New, current | 67.98 | 1.059 | 467 | 384 | 1.243 |
| Base, mode A | 67.80 | 1.629 | 472 | 371 | 0.838 |
| New, mode A | 68.23 | 1.244 | **448** | 330 | 0.965 |
| Base, mode B | 67.75 | 2.679 | 571 | 648 | 0.610 |
| New, mode B | 67.76 | 2.571 | **537** | 578 | 0.556 |

Results:

1. Mode A: new is 5 % lower in noise than base (448 vs 472 nA). Seed-to-seed spread is about 1 to 2 %. New uses 15 % more power than base, both inside the limit.
2. Mode B: new is 6 % lower in noise (537 vs 571 nA). Both reach 2.5 GHz, so the missed target in the current sizing is a sizing problem.
3. Reaching 2.5 GHz costs noise: 537 nA against 467 nA for the current new circuit.
4. Only two seeds; some variables stop at a bound (C3 at 5×, R3 at 4×). These are not proven optima.

PVT range of the re-sized circuits (27 points, sizes as listed as `SIZE` in [`data/opt.txt`](data/opt.txt)):

| | f3 (GHz) | Max peaking (dB) | Max overshoot (%) | Oscillation |
|---|---|---|---|---|
| Base, mode A | 0.80 to 2.15 | 0 | 0 | none |
| New, mode A | 0.70 to 1.60 | 0 | 0 | none |
| Base, mode B | 0.32 to 3.44 | 29.4 | 225 | **yes, 219 mV pp** |
| New, mode B | 0.82 to 2.99 | 4.8 | 10 | none |

PVT robustness was not part of the objective, so this table is an observation, not a proven property. Neither mode B design holds 2.5 GHz over PVT.

The mode B `SIZE` and PVT entries for the new circuit are from seed 2, which gives 506 nA and 67.64 dBΩ (0.06 dB below the gain floor). The table above uses seed 1, which meets all constraints. Its sizes are the seed 1 `x` factors in `data/opt.txt` applied to R1, R2, R3, C3, M1, M2, M3, Mb.

The re-sized circuits exist only as netlist variants. The saved Virtuoso schematics are unchanged. Monte Carlo, eye and THD were not run on them.

## 11. Comparison with the published base paper

Abdollahi et al., IEEE Access 13:33521, 2025 ([PDF](https://repositum.tuwien.at/bitstream/20.500.12708/214116/1/Abdollahi-2025-IEEE%20Access-vor.pdf)) reports **measured** 0.35 µm, 3.3 V silicon: about 69 dBΩ, 1.7 GHz, about 6 pA/√Hz. These figures were taken from project notes; check them against the PDF before citing. They are not like-for-like with 90 nm, 1 V schematic simulation. No claim of being better than the published chip is supported.

## 12. Limits

1. Schematic level only: no layout, no extracted parasitics, no pads or bond wire.
2. Monte Carlo covers mismatch only, not process spread.
3. Ideal passives, current sources and supply.
4. The starting sizes came from ngspice with PTM 90 nm, not from gpdk090.
5. An IEEE Transactions submission needs at least post-layout results; measured silicon is the usual expectation in this topic.

## 13. Files

1. `netlists/`: the two Spectre netlists.
2. `scripts/t.py`: test runner. `scripts/opt.py`: stability check and re-sizing (imports `t.py`). `scripts/figs.py`: figures.
3. `data/`: numeric results. Run `python3 scripts/figs.py` from this folder to redraw figures 01 to 13.
4. `fig/`: figures.
5. `layout/`: layout report, data, netlists and scripts.
6. `cadence/`: Virtuoso libraries, GDS and raw layout results.

Scripts run inside the VM next to the Virtuoso netlists (Python 2.6, `spectre` on PATH).
