#!/usr/bin/env python3
"""Merge cp002_run.log (timed out in Option C, rows parsed) + resume/extra
JSONs into cp002_tables.csv + cp002_combined.json. No simulation rerun."""
import csv, json, re
rows = []
pat = re.compile(r'^\[(\w+)\] (.+?)\s+M=(\d+) low<75\s+([\d.]+)% spec>=85\s+([\d.]+)% '
                 r'med\s+(-?[\d.]+) p5\s+(-?[\d.]+) p95\s+(-?[\d.]+) DCsd ([\d.]+)mV '
                 r'ampErr ([+-][\d.]+)% maxX ([\d.]+)')
for line in open('cp002_run.log'):
    m = pat.match(line.strip())
    if m:
        sec, lab, M, low, spec, med, p5, p95, dc, ae, mx = m.groups()
        rows.append(dict(section=sec, label=lab.strip(), M=int(M), lock75_pct=float(low),
            spec85_pct=float(spec), med=float(med), p5=float(p5), p95=float(p95),
            dc_sd_mv=float(dc), amp_err_med_pct=float(ae), max_state_med=float(mx),
            source='cp002_run.log'))
combined = {'rows_from_run_log': rows}
for fn, key in [('cp002_resume_results.json', 'resume'),
                ('cp002_extra_results.json', 'extra'),
                ('cp002_extra2_results.json', 'extra2'),
                ('cp002_extra3_results.json', 'extra3')]:
    combined[key] = json.load(open(fn))
    for r in combined[key].get('rows_resume', []) + combined[key].get('rows_extra', []) \
             + combined[key].get('rows_extra2', []):
        r = dict(r); r['source'] = fn; rows.append(r)
# diagnostics JSON lines from run log
combined['diagnostics'] = [json.loads(l) for l in open('cp002_run.log')
                           if l.startswith('{"label"')]
with open('cp002_tables.csv', 'w', newline='') as f:
    fields = ['section', 'label', 'M', 'lock75_pct', 'spec85_pct', 'med', 'p5', 'p95',
              'dc_sd_mv', 'amp_err_med_pct', 'max_state_med', 'source']
    w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader()
    for r in rows: w.writerow(r)
with open('cp002_combined.json', 'w') as f:
    json.dump(combined, f, indent=1)
print(f"{len(rows)} rows -> cp002_tables.csv, cp002_combined.json")
