"""Magic RC PEX for muxcgaota068_core (062 recipe: flatten already flat,
extresist threshold1/minresist1/skip wells/force nets/tolerance0/prune0).
Two passes: pass1 extresist all to enumerate nets, pass2 force every net."""
import pathlib, subprocess, re, json, collections, os
# libGLU/OpenGL system libs absent: locally extracted debs in /tmp/syslibs
# (apt-get download libglu1-mesa libopengl0 libglx0 libgl1; dpkg-deb -x .../root)
ENV = dict(os.environ, LD_LIBRARY_PATH='/tmp/syslibs/root/usr/lib/x86_64-linux-gnu:'
           + os.environ.get('LD_LIBRARY_PATH',''))
M = pathlib.Path(__file__).parent.parent
MAGIC = str(pathlib.Path.home()/"workspace/tools/magic/bin/magic")
TECH = str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech")
RC = M/"magic_rc"; RC.mkdir(exist_ok=True)
def run_magic(tcl, log):
    (RC/tcl).write_text(tcl_text)
    r = subprocess.run([MAGIC, "-dnull", "-noconsole", str(RC/tcl)],
                       capture_output=True, text=True, timeout=900, cwd=RC, env=ENV)
    (M/"logs"/log).write_text(r.stdout + r.stderr)
    print(tcl, "rc", r.returncode)
    return r
base = f"""tech load {TECH}
gds read {M}/muxcgaota068_core.gds
load MUXCGAOTA068
select top cell
extract do resistance
extract all
extresist threshold 1
extresist minresist 1
extresist skip nwell
extresist skip pwell
"""
tcl_text = base + """extresist tolerance 0
extresist mindelay 0
extresist prune 0
extresist all
ext2spice extresist on
ext2spice scale off
ext2spice subcircuits top on
ext2spice cthresh 0.1
ext2spice rthresh 1
ext2spice -o muxcgaota068_rc_pass1.spice
quit -noprompt
"""
run_magic("rc068_pass1.tcl", "magic_rc_pass1.log")
txt = (RC/"muxcgaota068_rc_pass1.spice").read_text()
# enumerate base net names (strip .tN terminal suffixes)
nets = set()
for ln in txt.splitlines():
    if ln.startswith(('*', '.', '+')): continue
    for tok in ln.split()[1:]:
        if '=' in tok: continue
        nets.add(re.sub(r'\.t\d+$', '', tok))
nets = sorted(n for n in nets if n and not n[0].isdigit())
print("nets pass1:", len(nets), nets)
force = "".join(f"extresist force {n}\n" for n in nets)
tcl_text = base + force + """extresist tolerance 0
extresist mindelay 0
extresist prune 0
extresist all
ext2spice extresist on
ext2spice scale off
ext2spice subcircuits top on
ext2spice cthresh 0.1
ext2spice rthresh 1
ext2spice -o muxcgaota068_rc.spice
quit -noprompt
"""
run_magic("rc068_pass2.tcl", "magic_rc_pass2.log")
txt = (RC/"muxcgaota068_rc.spice").read_text()
cnt = collections.Counter()
rvals, cvals = [], []
ports = []
for ln in txt.splitlines():
    if ln.lower().startswith('.subckt'):
        ports = ln.split()[2:]
    if ln.startswith('+') and cnt['X'] == 0 and ports:
        ports += ln.split()[1:]
    if ln and ln[0] in 'XRCM' and not ln.startswith('*'):
        cnt[ln[0]] += 1
        m = re.search(r'\s([\d.]+(?:e[+-]?\d+)?)(f?)\s*(?:\*\*FLOATING)?$', ln)
        if ln[0] == 'R' and m: rvals.append(float(m.group(1)))
        if ln[0] == 'C' and m: cvals.append(float(m.group(1))*(1e-15 if m.group(2)=='f' else 1))
    cnt['lines'] += 1
import statistics
res = dict(ports=ports, counts=dict(cnt), nets_forced=len(nets),
           R=dict(n=len(rvals), median_ohm=round(statistics.median(rvals),1) if rvals else None,
                  max_ohm=round(max(rvals),1) if rvals else None,
                  sum_ohm=round(sum(rvals),1)),
           C=dict(n=len(cvals), sum_pF=round(sum(cvals)*1e12,3),
                  max_fF=round(max(cvals)*1e15,1) if cvals else None))
# per-net parasitic cap to vss/vdd approx: caps with one terminal VSS/VDD base
pernet = collections.defaultdict(float)
for ln in txt.splitlines():
    if ln.startswith('C'):
        p = ln.split()
        if len(p) >= 4:
            try: v = float(p[3].rstrip('f'))*(1e-15 if p[3].endswith('f') else 1)
            except: continue
            a, b = re.sub(r'\.t\d+$','',p[1]), re.sub(r'\.t\d+$','',p[2])
            if b in ('VSS','VDD'): pernet[a] += v
            if a in ('VSS','VDD'): pernet[b] += v
res['cap_to_supply_fF'] = {k: round(v*1e15,1) for k, v in
                           sorted(pernet.items(), key=lambda kv: -kv[1])[:20]}
(M/"rc_pex_results.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
print("MAGIC_RC068_DONE")
