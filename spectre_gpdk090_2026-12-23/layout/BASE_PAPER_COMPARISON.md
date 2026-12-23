# Comparison with the base paper

Base paper: Abdollahi et al., IEEE Access 13:33521, 2025 ([PDF](https://repositum.tuwien.at/bitstream/20.500.12708/214116/1/Abdollahi-2025-IEEE%20Access-vor.pdf)). Paper figures were read from the PDF text by an automated reader; check them against the PDF before citing.

| Metric | Paper chip (measured, 0.35 µm, 3.3 V devices) | Base circuit rebuilt (90 nm, schematic) | New circuit (90 nm, schematic) | New circuit (90 nm, post-layout, estimated parasitics) |
|---|---|---|---|---|
| Gain (dBΩ) | about 69 | 67.69 | 67.98 | 67.93 |
| Bandwidth (GHz) | about 1.7 | 0.874 | 1.059 | 0.899 |
| Average input noise (pA/√Hz) | about 6 | 7.34 | 7.05 | 6.99 |
| Power (mW) | about 7.4 | 0.601 | 1.243 | 1.211 |
| Area (mm²) | about 0.01 | not laid out | - | 0.027 |
| Gain × bandwidth / power (Ω·GHz/mW) | 647 (calculated) | 3525 | 2135 | 1850 |

## Reading
1. Against the published chip: lower gain, 47 % lower bandwidth, higher noise, larger area, 6.1 times lower power. No claim of beating the chip is supported.
2. The better gain × bandwidth / power against the chip is largely a process and supply difference. The rebuilt base circuit has an even higher value.
3. Against the rebuilt base at schematic level: +21 % bandwidth, -4 % average noise, 2.07 times the power.
4. The base has not been laid out. Comparing its schematic with the new post-layout result is not a matched test.
5. With both circuits re-sized under equal limits (main report, section 10), the new topology keeps about 5 to 6 % lower integrated noise.
6. Average noise is taken up to each circuit's own bandwidth, so it favours narrower circuits.
7. The area is mostly the 12 pF of bias capacitors.
8. Vc = 0.40 V gives 1.59 GHz post-layout in AC. Noise and post-layout transient stability were not run at that setting.
