"""Per-device integrated output-noise contributions (1 MHz..f3), input-referred share in %."""
import sys, json, re, lib, numpy as np, circuits as C, os
def breakdown(el, f3):
    net = '\n'.join(['* bd', f'.include {lib.MODEL}', '.temp 35'] + lib.spice(el) +
        ['.control', f'noise v(out) iin dec 50 1e6 {f3:g} 1', 'setplot noise2', 'print all', '.endc', '.end']) + '\n'
    out = lib.run(net)
    d = {}
    for m in re.finditer(r'^\s*(onoise_\S+)\s*=\s*([-+0-9.eE]+)', out, re.M):
        d[m.group(1)] = float(m.group(2))
    g = {}
    for k, v in d.items():
        r = k[len('onoise_'):]
        p = r.split('.')
        if len(p) == 2 and p[0] == 'total':
            g[p[1]] = v * v
        elif r.startswith('total_') and r.count('_') == 1:
            g[r[6:]] = v * v
    s = sum(g.values())
    return {k: 100 * v / s for k, v in sorted(g.items(), key=lambda a: -a[1])}
if __name__ == '__main__':
    name, f = sys.argv[1], sys.argv[2]
    x = json.load(open(f))['x']
    el = C.make(name, x)
    d = lib.measure(el, ppd=20, fstop=6e10)
    print(lib.summary(d))
    for k, v in breakdown(el, d['f3']).items():
        if v > 0.5: print(f'  {k:8s} {v:5.1f} %')
