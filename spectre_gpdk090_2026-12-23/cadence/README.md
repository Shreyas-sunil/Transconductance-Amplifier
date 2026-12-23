# Cadence design files and raw layout results

Copied from the design machine on 2026-12-24. Tools: Virtuoso IC6.1.5, Assura 4.1, Spectre, gpdk090 v4.6. The PDK is not included.

## 1. Contents

| Folder | Contents |
|---|---|
| `libraries/IMCD_PROJ/TIA_NOISELESS_231226` | Schematic of the new TIA |
| `libraries/IMCD_PROJ/TIA_NOISELESS_LAY` | Layout of the new TIA |
| `libraries/TIA_REV/base_nom` | Schematic of the base circuit |
| `libraries/TIA_REV/rgc_nom` | Schematic of the conventional RGC |
| `libraries/TIA_REV/prop_opt` | Schematic of an earlier proposed version, not the final circuit |
| `gds/` | GDS export of the layout (0 errors, 1 warning) |
| `raw_layout_results/data/` | Simulation output |
| `raw_layout_results/verification/` | Assura run files and LVS result |
| `SHA256SUMS` | Checksums of every file |

## 2. Raw result files

Prefixes: `sch` = schematic, `dev` = PDK devices without wiring, `post` = post-layout with **estimated** parasitics (not extracted).

| File | Contents |
|---|---|
| `*_mc.csv` | 200 mismatch Monte Carlo samples, one per row: gain (dBΩ), bandwidth (GHz), peaking (dB), average input noise (pA/√Hz), rms input noise (nA), output DC voltage (V) |
| `*_mc.txt` | Monte Carlo statistics |
| `pvt.csv` | 45 PVT points each for `sch` and `post` |
| `*_nom.txt` | Node voltages, operating points and nominal results |
| `*_curves.csv` | Frequency curves |
| `*_tran.txt` | Step and eye results |
| `sweeps.txt` | Vc, load and input capacitance sweeps |

DRC (Assura, default switches): 0 errors. LVS: match, see `TIA.csm`. The full Assura logs are left out because they repeat the PDK rule deck. The netlists and layout scripts are in `../layout/`.

## 3. Opening the libraries

1. Copy `IMCD_PROJ` and `TIA_REV` into the Virtuoso work folder.
2. Add these lines to `cds.lib`. `gpdk090` must already be defined there.

```
DEFINE IMCD_PROJ ./IMCD_PROJ
DEFINE TIA_REV ./TIA_REV
```

3. Start Virtuoso from that folder.

Lock files, backup copies and empty views were removed. The copied libraries have not been reopened in Virtuoso.
