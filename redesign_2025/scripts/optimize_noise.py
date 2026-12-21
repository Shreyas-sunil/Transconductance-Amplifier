"""Noise-aware re-optimisation of the base-paper topology (and the trimmable variant).

Drop this file into redesign_2025/scripts/ next to optimize.py (it imports lib.py and circuits.py).

Goal (what was asked): HIGHER gain, HIGHER bandwidth, NOT HIGHER noise than the base design,
under the same rules as optimize.py (1 V, Cpd 0.45 pF, CL 50 fF, peaking <= 1 dB, every signal MOSFET in
saturation, f3 >= FMIN).  Targets are measured on the base design by THIS script, with THIS script's noise
definition, so there is no mismatch between the base number and the candidate number.

Changes against optimize.py
  * noise is integrated from 1 MHz to EXACTLY f3 (the old lib.measure stops at the last grid point below f3,
    which under-reads noise; this is the fault listed in the project notes).
  * in-band dip (<= 1 dB) is a constraint, as in the project rules.
  * relative targets: gain >= base + DZ dB, f3 >= base*(1+DF), noise <= base*NM, all measured on the base design.
  * ROBUST=1 uses the same 7 conditions as optimize.py and compares worst-case gain, worst-case f3 and
    worst-case noise against the base design's worst case.
  * --equal-power caps power at the base design's power (the cleanest comparison for a paper).

Usage (from redesign_2025/scripts):
    python3 optimize_noise.py mdfrgc   --maxiter 60 --seed 1
    python3 optimize_noise.py mdfrgc_t --maxiter 60 --seed 1 --equal-power
    ROBUST=1 python3 optimize_noise.py mdfrgc --maxiter 60 --seed 2
Run 3 seeds with the same --maxiter for every circuit you compare.
"""
import os, sys, json, argparse
import numpy as np
from scipy.optimize import differential_evolution
import lib, circuits as C

ap = argparse.ArgumentParser()
ap.add_argument('circuit')
ap.add_argument('--maxiter', type=int, default=60)
ap.add_argument('--pmax', type=float, default=1.5, help='mW')
ap.add_argument('--fmin', type=float, default=2.5, help='GHz')
ap.add_argument('--dz', type=float, default=0.5, help='required gain increase over base, dB')
ap.add_argument('--df', type=float, default=0.03, help='required relative f3 gain over base')
ap.add_argument('--nm', type=float, default=0.98, help='noise must be <= base noise * nm')
ap.add_argument('--equal-power', action='store_true', help='cap power at the base design power')
ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--popsize', type=int, default=12)
ap.add_argument('--workers', type=int, default=4)
ap.add_argument('--ppd', type=int, default=20)
ap.add_argument('--base-circuit', default='mdfrgc')
ap.add_argument('--seed-from', default='', help='char_*.json of a known design: start the population around it')
ap.add_argument('--also-below', default='rgc', help='second reference circuit; noise must also be <= its noise * nm ("" to disable)')
args = ap.parse_args()

NAME = args.circuit
PMAX = args.pmax * 1e-3
FMIN = args.fmin * 1e9
ROBUST = os.environ.get('ROBUST') == '1'
B = C.BOUNDS[NAME]
KEYS = list(B)
CONDS = ([('TT', 35, 1.0), ('SS', 125, 0.9), ('FF', -40, 1.1), ('FS', 35, 1.0), ('SF', 35, 1.0),
          ('SS', -40, 0.9), ('FF', 125, 1.1)] if ROBUST else [('TT', 35, 1.0)])
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', 'results')
BASE_JSON = os.path.join(RES, 'char_%s%s.json' % (args.base_circuit, '_P1.5_F2.5_robust' if ROBUST else ''))
CACHE = os.path.join(RES, 'opt', '_noise_baseline_%s_%s%s.json' % (args.base_circuit, args.also_below or 'none', '_robust' if ROBUST else ''))
_T = {}


# ----------------------------------------------------------------------------- measurement helpers
def noise_avg(d, f3, flo=1e6, n=4000):
    """Input-referred noise, 1 MHz .. exactly f3, rms / sqrt(f3), in pA/rtHz. Also returns total rms (A)."""
    fn, i = np.asarray(d['fn']), np.asarray(d['inoise'])
    if not np.isfinite(f3) or f3 <= flo * 1.01 or f3 > fn.max() or fn.min() > flo * 1.001:
        return np.nan, np.nan
    g = np.logspace(np.log10(flo), np.log10(f3), n)
    ig = np.interp(np.log10(g), np.log10(fn), i)
    irms = float(np.sqrt(np.trapezoid(ig ** 2, g)))
    return irms / np.sqrt(f3) * 1e12, irms


def dip_db(f, zdb, fref, f3):
    """Depth below the reference gain of any point up to f3 from which the response later recovers."""
    m = (f >= fref) & (f <= f3)
    z = np.asarray(zdb)[m]
    if len(z) < 3:
        return 0.0
    suf = np.maximum.accumulate(z[::-1])[::-1]           # best later value (including itself)
    rec = np.minimum(suf, z[0])                          # recovery cannot count the rise above the reference
    return float(max(0.0, (rec - z).max()))


def sat_margin(el, d):
    worst = 1.0
    for e in el:
        if e[0] != 'M' or e[1] in ('Mdn', 'Mdp'):
            continue
        n = e[1].lower()
        vds, vdsat = d.get(f'@{n}[vds]'), d.get(f'@{n}[vdsat]')
        if vds is None or vdsat is None:
            continue
        worst = min(worst, abs(vds) - abs(vdsat))
    return worst


def measure_design(name, x):
    """Worst-case summary of one design over CONDS. Returns None if anything fails."""
    zs, fs, pks, dps, nz, pw, sm = [], [], [], [], [], 0.0, 1.0
    for cor, t, vd in CONDS:
        el = C.make(name, x)
        el = [('V', 'Vdd', 'vdd', '0', vd) if e[1] == 'Vdd' else e for e in el]
        d = lib.measure(el, vdd=vd, temp=t, corner=cor, noise=True, mos_ops=True, ppd=args.ppd, fstop=6e10)
        if not d.get('ok') or not np.isfinite(d.get('pwr', np.nan)) or not np.isfinite(d.get('f3', np.nan)):
            return None
        na, _ = noise_avg(d, d['f3'])
        if not np.isfinite(na):
            return None
        zs.append(d['z0db']); fs.append(d['f3']); pks.append(d['pk'])
        dps.append(dip_db(d['f'], d['zdb'], 1e7, d['f3'])); nz.append(na); pw = max(pw, d['pwr'])
        if cor == 'TT' and t == 35 and vd == 1.0:
            sm = sat_margin(el, d)
    return dict(z0db=min(zs), f3=min(fs), pk=max(pks), dip=max(dps), noise=max(nz), pwr=pw, sat=sm,
                gbw=10 ** (min(zs) / 20) * min(fs))


def decode(v):
    x = {}
    for k, u in zip(KEYS, v):
        lo, hi = B[k]
        x[k] = lo + u * (hi - lo) if k in C.LINEAR else lo * (hi / lo) ** u
    return x


def targets():
    """Base-design numbers measured with this script (cached on disk so worker processes reuse them)."""
    if _T:
        return _T
    if os.path.exists(CACHE):
        _T.update(json.load(open(CACHE)))
        return _T
    xb = json.load(open(BASE_JSON))['x']
    m = measure_design(args.base_circuit, xb)
    if m is None:
        raise RuntimeError('base design failed to simulate')
    _T.update(m)
    _T['noise_ref'] = m['noise']
    if args.also_below:
        r = args.also_below
        rj = os.path.join(RES, 'char_%s%s.json' % (r, '_P1.5_F2.5_robust' if ROBUST else ''))
        mr = measure_design(r, json.load(open(rj))['x'])
        if mr is None:
            raise RuntimeError('reference circuit %s failed to simulate' % r)
        _T['noise_ref'] = min(m['noise'], mr['noise'])
        _T['noise_other'] = mr['noise']
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(_T, open(CACHE, 'w'), indent=1)
    return _T


def limits():
    t = targets()
    pmax = t['pwr'] if args.equal_power else PMAX
    return dict(pmax=pmax, z=t['z0db'] + args.dz, f=t['f3'] * (1 + args.df), n=t.get('noise_ref', t['noise']) * args.nm)


def cost(v):
    x = decode(v)
    try:
        s = measure_design(NAME, x)
    except Exception:
        return 1e3
    if s is None:
        return 1e3
    L = limits()
    pen = 20 * max(0, s['pwr'] / L['pmax'] - 1)
    pen += 2 * max(0, s['pk'] - 1.0) + 2 * max(0, s['dip'] - 1.0)
    pen += 10 * max(0, 0.02 - s['sat'])
    pen += 5 * max(0, np.log(FMIN / s['f3']))
    pen += 1.0 * max(0, L['z'] - s['z0db'])                    # per dB of gain shortfall vs base + dz
    pen += 5 * max(0, np.log(L['f'] / s['f3']))                # bandwidth shortfall vs base*(1+df)
    pen += 30 * max(0, s['noise'] / L['n'] - 1)                # noise excess vs base*nm
    return -np.log10(s['gbw']) + pen


def feasible(s):
    L = limits()
    return (s['pwr'] <= L['pmax'] * 1.0001 and s['pk'] <= 1.0 and s['dip'] <= 1.0 and s['sat'] >= 0.02
            and s['f3'] >= max(FMIN, L['f']) and s['z0db'] >= L['z'] and s['noise'] <= L['n'])


if __name__ == '__main__':
    t = targets()
    L = limits()
    print('BASE   gain %.2f dB  f3 %.3f GHz  noise %.2f pA/rtHz  P %.3f mW  GBW %.2f THz-ohm' %
          (t['z0db'], t['f3'] / 1e9, t['noise'], t['pwr'] * 1e3, t['gbw'] / 1e12))
    print('TARGET gain >= %.2f dB  f3 >= %.3f GHz  noise <= %.2f  P <= %.3f mW' %
          (L['z'], L['f'] / 1e9, L['n'], L['pmax'] * 1e3))
    init = 'latinhypercube'
    if args.seed_from:
        import numpy as np
        x0 = json.load(open(args.seed_from))['x']
        u0 = np.array([(x0.get(k, B[k][0]) - B[k][0]) / (B[k][1] - B[k][0]) if k in C.LINEAR else
                       np.log(x0.get(k, B[k][0]) / B[k][0]) / np.log(B[k][1] / B[k][0]) for k in KEYS])
        rng = np.random.default_rng(args.seed)
        n = args.popsize * len(KEYS)
        init = np.clip(u0 + rng.normal(0, 0.06, (n, len(KEYS))), 0, 1)
        init[0] = np.clip(u0, 0, 1)
    r = differential_evolution(cost, [(0, 1)] * len(KEYS), init=init, maxiter=args.maxiter, popsize=args.popsize, tol=1e-4,
                               mutation=(0.5, 1.0), recombination=0.8, seed=args.seed, workers=args.workers,
                               updating='deferred', polish=False)
    x = decode(r.x)
    s = measure_design(NAME, x)
    out = dict(name=NAME, x=x, seed=args.seed, robust=ROBUST, equal_power=args.equal_power, cost=r.fun,
               base=t, limits=L, result=s, feasible=bool(s and feasible(s)))
    os.makedirs(os.path.join(RES, 'opt'), exist_ok=True)
    tag = 'noise_%s_s%d%s%s' % (NAME, args.seed, '_robust' if ROBUST else '', '_eqP' if args.equal_power else '')
    json.dump(out, open(os.path.join(RES, 'opt', tag + '.json'), 'w'), indent=1)
    if s:
        print('RESULT gain %.2f dB (%+.2f)  f3 %.3f GHz (%+.1f %%)  noise %.2f (%+.1f %%)  P %.3f mW  GBW %.2f (%+.1f %%)  feasible=%s' %
              (s['z0db'], s['z0db'] - t['z0db'], s['f3'] / 1e9, 100 * (s['f3'] / t['f3'] - 1), s['noise'],
               100 * (s['noise'] / t['noise'] - 1), s['pwr'] * 1e3, s['gbw'] / 1e12, 100 * (s['gbw'] / t['gbw'] - 1),
               out['feasible']))
    print(x)
