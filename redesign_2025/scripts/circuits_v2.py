"""prop_v2: noise-reduction additions on top of the proposed trimmable negative-RC MDF-RGC (mdfrgc_t).

Options (letters in the variant name):
  b  bias-path noise: RC filter (Rf, Cf) between the bias diode and Mb, Mb length free, source degeneration Rs
  c  current-reuse booster: PMOS Mp2 added in parallel with M2 (CMOS inverter booster, gm = gmn + gmp); R2 kept, may grow
  l  PMOS bleed current source at the output (lets R1 grow without losing headroom)
  f  bias RC filter only (Rf, Cf), Mb unchanged
  p  shunt-peaking inductor in series with R1 (breaks the inductorless rule; reference only)
"""
import circuits as C
LMIN = 100

def prop_v2(x, opts, cpd=0.45e-12, cl=50e-15):
    el = C.common(x, cpd, cl) + C.nbias(x)
    lb = x.get('lb', 200) if 'b' in opts else 200
    if 'b' in opts:
        el += [('R', 'Rf', 'vbn', 'vbf', x['rf']), ('C', 'Cf', 'vbf', '0', 10e-12),
               ('M', 'Mb', 'in', 'vbf', 'sb', '0', 'n', x['wb'], lb), ('R', 'Rs', 'sb', '0', x['rs'])]
    elif 'f' in opts:   # bias RC filter only (the part that helps); Mb as in prop
        el += [('R', 'Rf', 'vbn', 'vbf', x['rf']), ('C', 'Cf', 'vbf', '0', 10e-12),
               ('M', 'Mb', 'in', 'vbf', '0', '0', 'n', x['wb'], 200)]
    else:
        el += [('M', 'Mb', 'in', 'vbn', '0', '0', 'n', x['wb'], 200)]
    el += [('M', 'M1', 'out', 'x', 'in', '0', 'n', x['w1'], LMIN),
           ('M', 'M2', 'x', 'in', '0', '0', 'n', x['w2'], LMIN),
           ('R', 'R2', 'vdd', 'x', x['r2'])]
    if 'p' in opts:
        el += [('R', 'R1', 'vdd', 'lx', x['r1']), ('L', 'Lp', 'lx', 'out', x['lp'])]
    else:
        el += [('R', 'R1', 'vdd', 'out', x['r1'])]
    if 'c' in opts:
        # AC-coupled so Mp2 can be biased in saturation despite the 0.2 V left between x and VDD
        el += [('M', 'Mp2', 'x', 'gp', 'vdd', 'vdd', 'p', x['wp2'], LMIN),
               ('C', 'Cc', 'in', 'gp', 2e-12), ('R', 'Rg', 'vgp', 'gp', 200e3), ('V', 'Vgp', 'vgp', '0', x['vgp'])]
    if 'l' in opts:
        el += C.pbias(x) + [('M', 'Mpl', 'out', 'vbp', 'vdd', 'vdd', 'p', x['wpl'], 400)]
    el += [('M', 'M3', 'x', 'out', 's3', '0', 'n', x['w3'], LMIN),
           ('R', 'R3', 's3', '0', x['r3']), ('C', 'C3', 's3', '0', x['c3']),
           ('M', 'Mr3', 's3', 'vc', '0', '0', 'n', x['wr3'], LMIN), ('V', 'Vc', 'vc', '0', x['vc'])]
    return el

BASE = dict(wb=(0.5, 40), w1=(1, 80), w2=(1, 80), r1=(200, 20e3), r2=(300, 50e3),
            w3=(0.3, 40), r3=(10, 20e3), c3=(5e-15, 5e-12), wr3=(0.3, 20), vc=(0.0, 1.0))
EXTRA = {'b': dict(rf=(1e3, 1e6), lb=(100, 2000), rs=(1, 5e3)), 'f': dict(rf=(1e3, 1e6)),
         'c': dict(wp2=(0.5, 120), vgp=(0.2, 0.8)),
         'l': dict(wpl=(0.3, 40)),
         'p': dict(lp=(0.1e-9, 20e-9))}

def bounds(opts):
    b = dict(BASE)
    for o in opts:
        b.update(EXTRA[o])
    return b
