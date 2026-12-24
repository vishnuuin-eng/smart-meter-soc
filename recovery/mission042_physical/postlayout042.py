"""Mission042 post-layout AC/settle: I_merge_GH decks verbatim + Magic-PEX wire
caps from I core GDS (per-net named sums, coupling both sides, all to vss =
conservative; junction/gate in device models; dummy cap NOT included; fill
cap NOT included). Variants: base, pex, pex_bulkvss (NCASC bulk=vss as laid),
pex_ndonly (nd*/na/no/out caps only, sensitivity). AC tt27/ss105/ffm40/ff105,
slew tt27/ss105. ngspice-42."""
import json, math, pathlib, re, subprocess
import numpy as np
M = pathlib.Path(__file__).parent
SRC = M.parent / 'mission041_schematic' / 'I_merge_GH' / 'decks'
CAPS = {'nt': 59.3, 'na': 53.2, 'nb': 43.7, 'pb_fold': 40.0, 'out': 38.6, 'nd1b': 34.5, 'nd2b': 33.7, 'pb_tail': 32.9, 'no': 31.2, 'nb_cascn': 27.5, 'nd1a': 22.9, 'nd2c': 22.8, 'nd1c': 22.5, 'g2': 21.4, 'g1': 20.6, 'nd2a': 18.8}  # fF, Magic named nets I core
def parse_raw(p):
    txt = p.read_text(errors='ignore')
    nv = int(re.search(r'No\. Variables: (\d+)', txt).group(1))
    cx = 'Flags: complex' in txt
    varsec = txt.split('\nVariables:')[1].split('Values:')[0]
    vars_ = [l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums = np.array([float(x) for x in re.findall(
        r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+', txt.split('Values:')[1])])
    per = nv * (2 if cx else 1); rows = nums[:len(nums)//per*per].reshape(-1, per)
    if cx: return {v: rows[:,2*i] + 1j*rows[:,2*i+1] for i,v in enumerate(vars_)}
    return {v: rows[:,i] for i,v in enumerate(vars_)}
def make(kind, corner, variant):
    txt = (SRC / f'{kind}_{corner}.spice').read_text()
    name = f'{kind}_{corner}_{variant}'
    txt = re.sub(r'write \S+\.raw', f'write {M}/raw/{name}.raw', txt)
    if variant != 'base':
        use = {k:v for k,v in CAPS.items() if k.startswith('nd') or k in ('na','no','out')} if variant=='pex_ndonly' else CAPS
        caps = '\n'.join(f'Cpex_{n} {n} vss {v}f' for n,v in use.items())
        txt = txt.replace('.ends ota_fcmid_chop', caps + '\n.ends ota_fcmid_chop', 1)
    if variant == 'pex_bulkvss':
        txt = txt.replace('Xmnc1 na nb_cascn nd1c nd1c', 'Xmnc1 na nb_cascn nd1c vss')
        txt = txt.replace('Xmnc2 out nb_cascn nd2c nd2c', 'Xmnc2 out nb_cascn nd2c vss')
    (M/'decks'/f'{name}.spice').write_text(txt)
    return name
def run(name):
    r = subprocess.run([str(pathlib.Path.home()/'workspace/tools/ngspice/bin/ngspice'),
                        '-b', str(M/'decks'/f'{name}.spice')],
                       capture_output=True, text=True, timeout=600)
    (M/'logs'/f'{name}.log').write_text(r.stdout + r.stderr)
    return r.returncode
def ac_metrics(name):
    d = parse_raw(M/'raw'/f'{name}.raw')
    f = d['frequency'].real; H = d['v(out)']/d['v(inp)']; A = H/(1-H)
    gain = 20*math.log10(abs(A[0])); ugb = pm = None
    for i in range(len(f)-1):
        if abs(A[i]) >= 1 >= abs(A[i+1]):
            lf = math.log10(f[i]) + (math.log10(f[i+1])-math.log10(f[i])) * \
                 math.log10(abs(A[i]))/(math.log10(abs(A[i]))-math.log10(abs(A[i+1])))
            ugb = 10**lf
            ph = np.angle(A[i], deg=True);  ph -= 360 if ph > 0 else 0
            ph2 = np.angle(A[i+1], deg=True); ph2 -= 360 if ph2 > 0 else 0
            frac = (lf-math.log10(f[i]))/(math.log10(f[i+1])-math.log10(f[i]))
            pm = 180 + ph + frac*(ph2-ph); break
    return dict(gain_dB=round(gain,2), ugb_MHz=round(ugb/1e6,3) if ugb else None,
                pm_deg=round(pm,1) if pm is not None else None)
def slew_metrics(name):
    d = parse_raw(M/'raw'/f'{name}.raw'); t, v = d['time'], d['v(out)']
    def settle(t0, target, tol):
        m = (t >= t0) & (t < t0+2.9e-6)
        bad = t[m][np.abs(v[m]-target) > tol]
        return round(float((bad.max()-t0)*1e9),1) if len(bad) else 0.0
    def tc(t0, level, rising=True):
        m = (t >= t0) & (t < t0+2.9e-6); tt, vv = t[m], v[m]
        idx = np.where(vv >= level)[0] if rising else np.where(vv <= level)[0]
        return float(tt[idx[0]]) if len(idx) else None
    t10,t90 = tc(1.002e-6,1.33), tc(1.002e-6,1.97)
    t10d,t90d = tc(4.002e-6,1.97,False), tc(4.002e-6,1.33,False)
    return dict(sr_up=round(0.64/(t90-t10)/1e6,2) if t10 and t90 else None,
                sr_dn=round(0.64/(t90d-t10d)/1e6,2) if t10d and t90d else None,
                settle_up_1pct_ns=settle(1.002e-6,2.05,0.008),
                settle_up_01pct_ns=settle(1.002e-6,2.05,0.0008),
                settle_dn_1pct_ns=settle(4.002e-6,1.25,0.008),
                settle_dn_01pct_ns=settle(4.002e-6,1.25,0.0008))
res = {'caps_fF': CAPS, 'ac': {}, 'slew': {}}
for variant in ('base','pex','pex_bulkvss','pex_ndonly'):
    for corner in ('tt27','ss105','ffm40','ff105'):
        n = make('ac', corner, variant); rc = run(n)
        res['ac'][f'{corner}_{variant}'] = ac_metrics(n); print(n, rc, res['ac'][f'{corner}_{variant}'], flush=True)
    json.dump(res, open(M/'postlayout_results.json','w'), indent=1)
import os
for variant in (() if os.environ.get('SKIP_SLEW') else ('base','pex','pex_bulkvss')):
    for corner in ('tt27','ss105'):
        n = make('slew', corner, variant); rc = run(n)
        res['slew'][f'{corner}_{variant}'] = slew_metrics(n); print(n, rc, res['slew'][f'{corner}_{variant}'], flush=True)
    json.dump(res, open(M/'postlayout_results.json','w'), indent=1)
print(json.dumps(res, indent=1))
