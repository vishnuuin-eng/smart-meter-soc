#!/usr/bin/env python3
"""CP003 RTL equivalence: exact bitstreams -> actual rtl/cic_decimator.v
and rtl/droop_comp.v via Icarus Verilog, every output sample compared
against the integer reference in cp003_adc.py (expected.json).
Also cascade cic->droop (chip_top mclk wiring/timing) + metrology_engine.
Writes rtl_check_results.json. Run after cp003_adc.py."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
METER = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
VEC = os.path.join(HERE, 'rtl_vectors')
IVERILOG = '/usr/bin/iverilog'; VVP = '/usr/bin/vvp'
exp = json.load(open(os.path.join(VEC, 'expected.json')))
RES = {'iverilog': subprocess.run([IVERILOG, '-V'], capture_output=True,
        text=True).stdout.splitlines()[0], 'checks': {}}

def run(cmd):
    print('+', ' '.join(cmd)); t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    print(p.stdout.strip()); 
    if p.stderr.strip(): print('STDERR:', p.stderr.strip()[:2000])
    assert p.returncode == 0, cmd
    return p.stdout, round(time.time()-t0, 2)

def read_ints(path):
    return [int(v) for v in open(path).read().split()]

def compare(name, got, want):
    mism = [(i, g, w) for i, (g, w) in enumerate(zip(got, want)) if g != w]
    ok = len(got) == len(want) and not mism
    RES['checks'][name] = dict(n_got=len(got), n_expected=len(want),
        mismatches=len(mism), first_mismatch=mism[0] if mism else None,
        exact=bool(ok))
    print(f"{name}: got {len(got)} expected {len(want)} mismatches {len(mism)} "
          f"exact={ok}" + (f" first={mism[0]}" if mism else ''))
    return ok

all_ok = True
# ---- CIC: 3 representative trials + 3 edge streams ----
run([IVERILOG, '-o', os.path.join(VEC, 'tb_cic.vvp'),
     os.path.join(HERE, 'tb_cic_cp003.v'),
     os.path.join(METER, 'rtl', 'cic_decimator.v')])
for name in ['min', 'median', 'max', 'all1', 'all0', 'alt']:
    out = os.path.join(VEC, f'cic_rtl_{name}.txt')
    run([VVP, os.path.join(VEC, 'tb_cic.vvp'),
         f"+BITS={os.path.join(VEC, f'bits_{name}.txt')}", f'+OUT={out}'])
    all_ok &= compare(f'cic_{name}', read_ints(out), exp[f'cic_{name}'])

# ---- droop: 3 trials as 3 channels; edges as 3 channels ----
run([IVERILOG, '-o', os.path.join(VEC, 'tb_droop.vvp'),
     os.path.join(HERE, 'tb_droop_cp003.v'),
     os.path.join(METER, 'rtl', 'droop_comp.v')])
for tag, chans in [('trials', ['min', 'median', 'max']),
                   ('edges', ['all1', 'all0', 'alt'])]:
    ins = []
    for ch in chans:  # droop input = reference CIC output (== RTL, checked above)
        p = os.path.join(VEC, f'droop_in_{ch}.txt')
        open(p, 'w').write('\n'.join(map(str, exp[f'cic_{ch}'])) + '\n')
        ins.append(p)
    out = os.path.join(VEC, f'droop_rtl_{tag}.txt')
    run([VVP, os.path.join(VEC, 'tb_droop.vvp'), f'+VIN={ins[0]}',
         f'+IIN={ins[1]}', f'+NIN={ins[2]}', f'+OUT={out}'])
    rows = [[int(v) for v in line.split()] for line in open(out)]
    for ci, ch in enumerate(chans):
        all_ok &= compare(f'droop_{ch}', [r[ci] for r in rows], exp[f'droop_{ch}'])
    # sat output is OR over the 3 channels; compare once per run
    sat_or = [a | b | c for a, b, c in zip(exp[f'droop_sat_{chans[0]}'],
              exp[f'droop_sat_{chans[1]}'], exp[f'droop_sat_{chans[2]}'])]
    all_ok &= compare(f'droop_sat_or_{tag}', [r[3] for r in rows], sat_or)

# ---- cascade cic->droop + metrology (median trial, chip_top timing) ----
run([IVERILOG, '-o', os.path.join(VEC, 'tb_cascade.vvp'),
     os.path.join(HERE, 'tb_cascade_cp003.v'),
     os.path.join(METER, 'rtl', 'cic_decimator.v'),
     os.path.join(METER, 'rtl', 'droop_comp.v'),
     os.path.join(METER, 'rtl', 'metrology_engine.v')])
out = os.path.join(VEC, 'cascade_rtl_median.txt')
stdout, dt = run([VVP, os.path.join(VEC, 'tb_cascade.vvp'),
                  f"+BITS={os.path.join(VEC, 'bits_median.txt')}", f'+OUT={out}'])
rows = [[int(v) for v in line.split()] for line in open(out)]
all_ok &= compare('cascade_droop_median', [r[0] for r in rows], exp['droop_median'])
all_ok &= compare('cascade_sat_median', [r[1] for r in rows], exp['droop_sat_median'])
met = [l for l in stdout.splitlines() if l.startswith('METROLOGY')]
RES['checks']['metrology'] = dict(lines=met,
    expected_p_sum_first256=exp['metrology_p_sum_first256'],
    exact=bool(met) and f"p_sum={exp['metrology_p_sum_first256']}" in met[0])
print('metrology:', met, 'expected p_sum', exp['metrology_p_sum_first256'],
      'exact', RES['checks']['metrology']['exact'])
all_ok &= RES['checks']['metrology']['exact']
RES['all_exact'] = bool(all_ok)
json.dump(RES, open(os.path.join(HERE, 'rtl_check_results.json'), 'w'), indent=1)
print('ALL_EXACT', bool(all_ok))
sys.exit(0 if all_ok else 1)
