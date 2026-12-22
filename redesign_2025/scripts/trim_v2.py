"""7 PVT conditions at fixed Vc (base, prop_v2, prop_v2_nopeak), then Vc trimmed per condition for both prop_v2 sizings.
Trim rule: highest f3 on a 0..1 V, 50 mV grid with peaking <= 1 dB and in-band dip <= 1 dB.
Writes ../results/trim_prop_v2.json"""
import sys, json, numpy as np
sys.argv = [sys.argv[0], 'base']
import opt_v2 as O, circuits as C, circuits_v2 as V
CONDS = [('TT', 35, 1.0), ('SS', 125, 0.9), ('FF', -40, 1.1), ('FS', 35, 1.0), ('SF', 35, 1.0), ('SS', -40, 0.9), ('FF', 125, 1.1)]
KEEP = ('z0db', 'f3', 'pk', 'dip', 'noise', 'pwr', 'sat')
rd = lambda f: json.load(open(f))['x']
D = {'base': (lambda x: C.make('mdfrgc', x), rd('../results/char_mdfrgc.json')),
     'prop_v2': (lambda x: V.prop_v2(x, 'f'), rd('../results/v2/prop_v2_final.json')),
     'prop_v2_nopeak': (lambda x: V.prop_v2(x, 'f'), rd('../results/v2/prop_v2_nopeak.json'))}
out = {}
for n, (mk, x) in D.items():
    O.mk = mk
    out[n] = {'fixed': [dict(cond=c, **{k: r[k] for k in KEEP}) for c in CONDS for r in [O.evaluate(x, *c)]]}
    if 'vc' in x:
        out[n]['trimmed'] = []
        for c in CONDS:
            rs = [(vc, O.evaluate(dict(x, vc=float(vc)), *c)) for vc in np.linspace(0, 1, 21)]
            ok = [(vc, r) for vc, r in rs if r and r['pk'] <= 1 and r['dip'] <= 1]
            vc, r = max(ok, key=lambda q: q[1]['f3']) if ok else (None, None)
            out[n]['trimmed'].append(dict(cond=c, vc=vc and round(float(vc), 2), **({k: r[k] for k in KEEP} if r else {})))
    for m, rows in out[n].items():
        print(n, m)
        for r in rows:
            print('  ', r['cond'], 'no passing Vc' if 'f3' not in r else
                  f"Vc {r.get('vc', x.get('vc', float('nan'))):.2f}  gain {r['z0db']:.2f}  f3 {r['f3']/1e9:.2f}  pk {r['pk']:.2f}  dip {r['dip']:.2f}  noise {r['noise']:.2f}  P {r['pwr']*1e3:.2f}  sat {r['sat']*1e3:.0f} mV")
json.dump(out, open('../results/trim_prop_v2.json', 'w'), indent=1, default=float)
