"""Minimise input-referred noise subject to gain/bandwidth floors, for every circuit, same rules.
usage: python3 opt_v2.py <variant> --seed N    variant: base | rgc | v2_<opts> (opts from b,c,l,p; v2_ = prop itself)"""
import os, sys, json, argparse, numpy as np
from scipy.optimize import differential_evolution
import lib, circuits as C, circuits_v2 as V
ap = argparse.ArgumentParser()
ap.add_argument('variant'); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--maxiter', type=int, default=50); ap.add_argument('--popsize', type=int, default=10)
ap.add_argument('--zmin', type=float, default=68.0); ap.add_argument('--fmin', type=float, default=2.7)
ap.add_argument('--pmax', type=float, default=1.5)
ap.add_argument('--seed-from', default='')
a = ap.parse_args()
VAR = a.variant
if VAR == 'base':
    B = C.BOUNDS['mdfrgc']; mk = lambda x: C.make('mdfrgc', x)
elif VAR == 'rgc':
    B = C.BOUNDS['rgc']; mk = lambda x: C.make('rgc', x)
else:
    opts = VAR.split('_', 1)[1]; B = V.bounds(opts); mk = lambda x: V.prop_v2(x, opts)
KEYS = list(B); LIN = {'vc', 'vgp'}
ZMIN, FMIN, PMAX = a.zmin, a.fmin * 1e9, a.pmax * 1e-3

def decode(v):
    return {k: (B[k][0] + u * (B[k][1] - B[k][0]) if k in LIN else B[k][0] * (B[k][1] / B[k][0]) ** u) for k, u in zip(KEYS, v)}

def noise_avg(d, f3, flo=1e6, n=3000):
    fn, i = d['fn'], d['inoise']
    g = np.logspace(np.log10(flo), np.log10(f3), n)
    ig = np.interp(np.log10(g), np.log10(fn), i)
    return float(np.sqrt(np.trapezoid(ig ** 2, g)) / np.sqrt(f3) * 1e12)

def dip_db(f, z, fref, f3):
    m = (f >= fref) & (f <= f3); z = z[m]
    if len(z) < 3: return 0.0
    suf = np.maximum.accumulate(z[::-1])[::-1]
    return float(max(0.0, (np.minimum(suf, z[0]) - z).max()))

def sat(el, d):
    w = 1.0
    for e in el:
        if e[0] != 'M' or e[1] in ('Mdn', 'Mdp'): continue
        n = e[1].lower(); vds, vs = d.get(f'@{n}[vds]'), d.get(f'@{n}[vdsat]')
        if vds is not None and vs is not None: w = min(w, abs(vds) - abs(vs))
    return w

def evaluate(x, corner='TT', temp=35, vdd=1.0):
    el = mk(x)
    el = [('V', 'Vdd', 'vdd', '0', vdd) if e[1] == 'Vdd' else e for e in el]
    d = lib.measure(el, vdd=vdd, temp=temp, corner=corner, noise=True, mos_ops=True, ppd=20, fstop=6e10)
    if not d.get('ok') or not np.isfinite(d.get('f3', np.nan)) or 'fn' not in d: return None
    f3 = d['f3']
    return dict(z0db=d['z0db'], f3=f3, pk=d['pk'], dip=dip_db(d['f'], d['zdb'], 1e7, f3), pwr=d['pwr'],
                noise=noise_avg(d, f3), irms25=noise_avg(d, 2.5e9) * np.sqrt(2.5e9) * 1e-3,  # nA
                in1g=float(np.interp(1e9, d['fn'], d['inoise'])) * 1e12, sat=sat(el, d))

def cost(v):
    try: s = evaluate(decode(v))
    except Exception: return 1e3
    if s is None or not np.isfinite(s['pwr']): return 1e3
    PKM, DIPM = float(os.environ.get('PKMAX', '1.0')), float(os.environ.get('DIPMAX', '1.0'))
    p = 20 * max(0, s['pwr'] / PMAX - 1) + 30 * max(0, s['pk'] - PKM) + 3 * max(0, s['dip'] - DIPM)
    p += 100 * max(0, 0.03 - s["sat"]) + 3 * max(0, ZMIN - s["z0db"]) + 40 * max(0, np.log(FMIN / s["f3"]))
    return np.log(s['noise']) + p

if __name__ == '__main__':
    from scipy.stats import qmc
    init = qmc.LatinHypercube(d=len(KEYS), seed=a.seed).random(a.popsize * len(KEYS))
    if a.seed_from:
        x0 = json.load(open(a.seed_from))['x']
        dflt = dict(rf=1e5, lb=200, rs=1.5, wp2=0.6, vgp=0.75, wpl=0.3, lp=0.1e-9)
        u0 = []
        for k in KEYS:
            v = x0.get(k, dflt.get(k, B[k][0])); lo, hi = B[k]
            u0.append((v - lo) / (hi - lo) if k in LIN else np.log(v / lo) / np.log(hi / lo))
        u0 = np.clip(u0, 0, 1)
        rng = np.random.default_rng(a.seed)
        init[:len(init) // 3] = np.clip(u0 + rng.normal(0, 0.05, (len(init) // 3, len(KEYS))), 0, 1)
        init[0] = u0
    import time; T0 = time.time(); MAXT = float(os.environ.get('MAXT', '1e9'))
    r = differential_evolution(cost, [(0, 1)] * len(KEYS), maxiter=a.maxiter, popsize=a.popsize, tol=1e-6,
                               mutation=(0.5, 1.0), recombination=0.8, seed=a.seed, workers=1,
                               updating='immediate', polish=False, init=init,
                               callback=lambda *aa, **kk: time.time() - T0 > MAXT)
    print("nit", r.nit, "nfev", r.nfev, "time", round(time.time() - T0), r.message, flush=True)
    x = decode(r.x); s = evaluate(x)
    os.makedirs('../results/v2', exist_ok=True)
    TAG = os.environ.get('TAG', '')
    json.dump(dict(variant=VAR, pkmax=os.environ.get('PKMAX', '1.0'), x=x, result=s, cost=r.fun, seed=a.seed, zmin=ZMIN, fmin=FMIN, pmax=PMAX),
              open(f'../results/v2/{VAR}_s{a.seed}{TAG}.json', 'w'), indent=1)
    print(VAR, a.seed, json.dumps({k: round(v, 4) for k, v in s.items()}))
