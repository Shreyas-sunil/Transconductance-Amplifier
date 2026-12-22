"""AC gain, input-noise spectrum and 20 uA step for base / prop_opt / prop_v2 / prop_v2_nopeak (TT 35C 1V). Writes ../results/v2_curves.npz"""
import json, sys, numpy as np, lib, circuits as C, circuits_v2 as V
BEST = sys.argv[1] if len(sys.argv) > 1 else '../results/v2/prop_v2_final.json'
D = [('Base paper', C.make('mdfrgc', json.load(open('../results/char_mdfrgc.json'))['x'])),
     ('prop_opt', C.make('mdfrgc_t', json.load(open('../results/opt/noise_mdfrgc_t_s2.json'))['x'])),
     ('prop_v2', V.prop_v2(json.load(open(BEST))['x'], 'f')),
     ('prop_v2_nopeak', V.prop_v2(json.load(open('../results/v2/prop_v2_nopeak.json'))['x'], 'f'))]
out = {}
for i, (n, el) in enumerate(D):
    d = lib.measure(el, ppd=50, fstop=2e10)
    out[f'f{i}'], out[f'z{i}'], out[f'fn{i}'], out[f'in{i}'] = d['f'], d['zdb'], d['fn'], d['inoise']
    # group delay
    ph = d['ph']
    out[f'gd{i}'] = -np.gradient(ph, 2 * np.pi * d['f'])
    # step: 20 uA, 20 ps edges
    el2 = [('I', 'Iin', '0', 'in', 'pulse(0 20u 100p 20p 20p 3n 6n)', None) if e[1] == 'Iin' else e for e in el]
    net = '\n'.join(['* step', f'.include {lib.MODEL}', '.temp 35'] + lib.spice(el2) +
                    ['.control', 'tran 1p 2.5n', f'wrdata {lib.TMP}/st{i}.txt v(out)', '.endc', '.end']) + '\n'
    lib.run(net.replace('dc pulse', 'pulse'))
    a = np.loadtxt(f'{lib.TMP}/st{i}.txt'); t, v = a[:, 0], a[:, 1]
    v0 = v[t < 90e-12].mean(); vf = v[(t > 2.0e-9)].mean(); y = (v0 - v)   # output falls for current into node
    dv = abs(vf - v0); os_ = (np.max(np.abs(v - v0)) - dv) / dv * 100
    out[f't{i}'], out[f'v{i}'] = t, (v - v0) * 1e3
    z0 = np.interp(1e7, d['f'], d['zdb']); m = d['f'] <= d['f3']
    gd = out[f'gd{i}'][m] * 1e12
    print(f"{n:10s} pk {d['pk']:.2f} dB  overshoot {os_:.1f} %  step {dv*1e3:.1f} mV  group-delay spread in band {gd.max()-gd.min():.1f} ps")
np.savez('../results/v2_curves.npz', names=[n for n, _ in D], **out)
