"""Evaluate saved v2 designs at TT and over 7 PVT conditions, plus noise breakdown at TT."""
import sys, json, glob, numpy as np
sys.argv = [sys.argv[0], 'base']
import opt_v2 as O, circuits as C, circuits_v2 as V, breakdown as BD, lib
CONDS = [('TT', 35, 1.0), ('SS', 125, 0.9), ('FF', -40, 1.1), ('FS', 35, 1.0), ('SF', 35, 1.0), ('SS', -40, 0.9), ('FF', 125, 1.1)]
def maker(var):
    if var == 'base': return lambda x: C.make('mdfrgc', x)
    if var == 'rgc': return lambda x: C.make('rgc', x)
    o = var.split('_', 1)[1]; return lambda x: V.prop_v2(x, o)
rows = []
for f in sorted(glob.glob('../results/v2/*.json')):
    j = json.load(open(f)); var = j['variant']; O.mk = maker(var); x = j['x']
    res = [O.evaluate(x, c, t, v) for c, t, v in CONDS]
    ok = all(r is not None for r in res)
    tt = res[0]
    wc = dict(z=min(r['z0db'] for r in res), f3=min(r['f3'] for r in res), n=max(r['noise'] for r in res),
              pk=max(r['pk'] for r in res)) if ok else None
    bd = BD.breakdown(O.mk(x), tt['f3'])
    rows.append(dict(var=var, file=f, tt=tt, wc=wc, bd={k: round(v, 1) for k, v in bd.items() if v > 2}))
    print(f"{var:8s} TT: {tt['z0db']:.2f} dB  f3 {tt['f3']/1e9:.3f} GHz  noise {tt['noise']:.2f} pA/rtHz  irms2.5G {tt['irms25']:.0f} nA  "
          f"in@1G {tt['in1g']:.2f}  P {tt['pwr']*1e3:.3f} mW  pk {tt['pk']:.2f} dip {tt['dip']:.2f} sat {tt['sat']:.3f}")
    if wc: print(f"         PVT worst: gain {wc['z']:.2f} f3 {wc['f3']/1e9:.3f} noise {wc['n']:.2f} pk {wc['pk']:.2f}")
    print('         noise share:', rows[-1]['bd'])
json.dump(rows, open('../results/v2_summary.json', 'w'), indent=1, default=float)
