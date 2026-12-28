"""Parse Magic .ext (extract completed; ext2spice segfaults on both
118/119 with this Magic build) -> per-net parasitic caps in fF.
Node line field3 = cap to substrate (aF); cap lines = coupling (aF).
MIM device caps are NOT in cap lines (device lines), so totals are
routing/fringe parasitics only. Internal nets are auto-named; only
labelled pin nets are reported by name."""
import collections, json, pathlib, re
M = pathlib.Path(__file__).parent
def parse(fn):
    sub = {}; coup = collections.defaultdict(float); ncap = 0
    for line in open(M/'magic_pex'/fn):
        m = re.match(r'node "([^"]+)" \S+ ([\d.]+) ', line)
        if m: sub[m.group(1)] = float(m.group(2))/1000.0  # aF->fF
        m = re.match(r'cap "([^"]+)" "([^"]+)" ([\d.]+)', line)
        if m:
            a,b,v = m.group(1),m.group(2),float(m.group(3))/1000.0
            coup[a]+=v; coup[b]+=v; ncap+=1
    pins = ['vdd','vss','vrefA','vrefB','vout','vnotch','vbuf','cks1','cks2','cks3',
            'cksb1','cksb2','cksb3','cksh','ckshb','bch','bchb','ckq1','ckq2',
            'ckqb1','ckqb2','ckqh','ckqhb']
    per = {p: dict(substrate_fF=round(sub.get(p,0),2),
                   coupling_fF=round(coup.get(p,0),2),
                   total_fF=round(sub.get(p,0)+coup.get(p,0),2)) for p in pins}
    return dict(n_coupling_caps=ncap, per_pin_net=per,
                total_substrate_fF=round(sum(sub.values()),1),
                total_coupling_fF=round(sum(coup.values())/2,1))
out = dict(method='Magic extract .ext parse (ext2spice segfaults both cells, retained)',
           mission119=parse('BG119_NOTCHBUF.ext'),
           mission118=parse('BG118_NOTCHBUF.ext'))
(M/'pex_caps119.json').write_text(json.dumps(out,indent=1))
for p in out['mission119']['per_pin_net']:
    a=out['mission118']['per_pin_net'][p]['total_fF']; b=out['mission119']['per_pin_net'][p]['total_fF']
    print(f"{p:8s} 118={a:9.2f} fF  119={b:9.2f} fF  delta={b-a:+.2f}")
print('totals sub/coup 118',out['mission118']['total_substrate_fF'],out['mission118']['total_coupling_fF'],
      '119',out['mission119']['total_substrate_fF'],out['mission119']['total_coupling_fF'])
