"""Mission033 iteration A: per-die trim MC, FF -40/+105C, core125 + Candidate A trim DAC.

Method (pre-registered in task):
 1. code0 trim+MC decks (trim_code0 deck + .param sw_stat_mismatch=1,
    sw_stat_global=0, .options seed=N, mirroring mission030 MC decks),
    seeds 101-111, hot ff105 only. Hot code0 D = per-die trim
    measurement (die as-built, trim hardware present).
 2. code = clip(round((-span/2 - D_hot_code0)/37.1), -31, 31),
    span = 568 uV (nominal core125+A cold-hot span 568.6), 37.1 uV/code hot.
    Selection uses hot only.
 3. Trimmed decks same seed hot+cold. Code encoding verified against
    mission032 trim_codep14 deck (assert below): code>0 -> clampL=0,
    selL[0:code]=3.6, selD[0:code]=0, rest selD=3.6, selR=0, clampR=3.6;
    code<0 mirrored on R; code0 -> clampL=clampR=3.6, selL=selR=0, selD=3.6.
 4. Optional control (FIXED=1): fixed code+5, same seeds, hot+cold. NOT run in this checkpoint (time); analytic estimate in CHECKPOINT.md.
Gate: |mean|+3sd <= 500 uV AND max|D| <= 500 uV, per corner.
D extraction: mission032_fast/run032.py D_of() verbatim convention.
"""
import pathlib, re, json, statistics, bisect, subprocess, concurrent.futures, math, os

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M = B / "mission033_trim"
for d in ("decks", "logs", "raw"):
    (M / d).mkdir(parents=True, exist_ok=True)
SEEDS = list(range(101, 112))
SPAN, LSB_HOT = 568.0, 37.1


def set_code(t, code):
    def rep(pat, val, t):
        t2, n = re.subn(pat, val, t, flags=re.M)
        assert n == 1, (pat, n)
        return t2
    t = rep(r"^VclampL clampL 0 [\d.]+$", f"VclampL clampL 0 {0 if code > 0 else 3.6}", t)
    t = rep(r"^VclampR clampR 0 [\d.]+$", f"VclampR clampR 0 {0 if code < 0 else 3.6}", t)
    t = rep(r"^VclampD clampD 0 [\d.]+$", "VclampD clampD 0 0", t)
    for i in range(31):
        t = rep(rf"^VselL{i} selL{i} 0 [\d.]+$",
                f"VselL{i} selL{i} 0 {3.6 if i < code else 0}", t)
        t = rep(rf"^VselR{i} selR{i} 0 [\d.]+$",
                f"VselR{i} selR{i} 0 {3.6 if i < -code else 0}", t)
        t = rep(rf"^VselD{i} selD{i} 0 [\d.]+$",
                f"VselD{i} selD{i} 0 {0 if i < abs(code) else 3.6}", t)
    return t


# --- encoding self-check vs mission032 code+14 / code0 decks ---
for code, ref in [(0, "trim_code0_ff105"), (14, "trim_codep14_ff105")]:
    base = (B / "mission032_fast/decks/trim_code0_ff105.spice").read_text()
    got = set_code(base, code)
    want = (B / f"mission032_fast/decks/{ref}.spice").read_text()
    ctrl = lambda t: sorted(l for l in t.splitlines()
                            if re.match(r"V(clamp|sel|dis)", l))
    assert ctrl(got) == ctrl(want), f"encoding mismatch code={code}"
print("encoding check PASS vs code0/code+14 decks", flush=True)


def deck(corner, seed, code, tag):
    name = f"{tag}_s{seed}_{corner}"
    t = (B / f"mission032_fast/decks/trim_code0_{corner}.spice").read_text()
    lines = t.splitlines()
    lines[0] = name
    t = "\n".join(lines) + "\n"
    t = t.replace(".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice",
                  ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
                  ".param sw_stat_mismatch=1\n.param sw_stat_global=0\n"
                  f".options seed={seed}\n"
                  f"* mission033_trim {tag} seed={seed} code={code:+d} corner={corner}", 1)
    assert "sw_stat_mismatch=1" in t and f"seed={seed}" in t
    t = set_code(t, code)
    t = re.sub(r"write \S+\.raw", f"write {M}/raw/{name}.raw", t)
    (M / "decks" / f"{name}.spice").write_text(t)
    return name


def run(name):
    r = subprocess.run(["ngspice", "-b", str(M / "decks" / f"{name}.spice")],
                       capture_output=True, text=True, timeout=600)
    (M / "logs" / f"{name}.log").write_text(r.stdout + r.stderr)
    return name, r.returncode


def run_all(names):
    todo = [n for n in names if not (M / "raw" / f"{n}.raw").exists()]
    print(f"run_all {len(names)} decks, {len(todo)} to run, {len(names)-len(todo)} cached", flush=True)
    with concurrent.futures.ThreadPoolExecutor(4) as e:
        out = list(e.map(run, todo))
    bad = [n for n, rc in out if rc != 0]
    print(f"ran {len(names)} decks, rc!=0: {bad}", flush=True)
    assert not bad
    return out


def D_of(p):  # mission032_fast/run032.py convention, verbatim
    txt = p.read_text(errors="ignore")
    nv = int(re.search(r"No\. Variables: (\d+)", txt).group(1))
    varsec = txt.split("\nVariables:")[1].split("Values:")[0]
    vars = [l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums = [float(x) for x in re.findall(
        r"[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+", txt.split("Values:")[1])]
    rows = [nums[i:i + nv] for i in range(0, len(nums) - nv + 1, nv)]
    ti, oi, ii = vars.index("time"), vars.index("v(out)"), vars.index("i(vdd)")
    t = [r[ti] * 1e9 for r in rows]; v = [r[oi] for r in rows]; T = 1220.7031
    def interp(x):
        i = bisect.bisect_left(t, x)
        return v[0] if i == 0 else v[-1] if i >= len(t) else \
            v[i - 1] + (v[i] - v[i - 1]) * (x - t[i - 1]) / (t[i] - t[i - 1])
    vs = [interp(n * T + 1140) for n in range(12)]
    diffs = [vs[i + 1] - vs[i] for i in range(11)][3:]
    signs = [1, -1, 1, -1, 1, -1, 1, -1]
    dx = [(d - s * 0.2) * 1e6 for d, s in zip(diffs, signs)]
    pair = [(dx[i] + dx[i + 1]) / 2 for i in range(0, 8, 2)]
    cur = [r[ii] for r in rows[len(rows) // 2:]]
    return dict(D_uv=round(sum(pair) / 4, 1),
                idd_mA=round(-sum(cur) / len(cur) * 1000, 3))


def stats(vals):
    m, sd = statistics.mean(vals), statistics.stdev(vals)
    scr = abs(m) + 3 * sd
    mx = max(abs(x) for x in vals)
    return dict(n=len(vals), vals=[round(v, 1) for v in vals],
                mean=round(m, 1), sd=round(sd, 1), screen=round(scr, 1),
                maxabs=round(mx, 1), gate_pass=bool(scr <= 500 and mx <= 500))


res = {}
# Phase 1: code0 measurement
jobs = [deck("ff105", s, 0, "code0") for s in SEEDS]  # hot only: selection measurement
run_all(jobs)
for n in jobs:
    res[n] = D_of(M / "raw" / f"{n}.raw")
print("code0 hot ", [res[f"code0_s{s}_ff105"]["D_uv"] for s in SEEDS], flush=True)


# Phase 2: per-die code from hot only
codes = {}
for s in SEEDS:
    d_hot = res[f"code0_s{s}_ff105"]["D_uv"]
    codes[s] = max(-31, min(31, round((-SPAN / 2 - d_hot) / LSB_HOT)))
print("codes", codes, flush=True)

# Phase 3: trimmed + fixed+5 control
jobs = [deck(c, s, codes[s], "trim") for s in SEEDS for c in ("ff105", "ffm40")]
if os.environ.get("FIXED") == "1":
    jobs += [deck(c, s, 5, "fixedp5") for s in SEEDS for c in ("ff105", "ffm40")]
run_all(jobs)
for n in jobs:
    res[n] = D_of(M / "raw" / f"{n}.raw")

# mission030 core125 MC (no trim hardware) for code0 delta comparison
r30 = json.loads((B / "mission030_sim/results030.json").read_text())["mc"]
def D(tag,s,c):
    r=res.get(f"{tag}_s{s}_{c}"); return r["D_uv"] if r else None
per_seed = []
for s in SEEDS:
    c0h, c0c = D("code0",s,"ff105"), D("code0",s,"ffm40")
    th, tc = D("trim",s,"ff105"), D("trim",s,"ffm40")
    per_seed.append(dict(
        seed=s, code=codes[s],
        code0_hot=c0h, code0_cold=c0c,
        code0_span=round(c0c-c0h,1) if c0c is not None else None,
        trim_hot=th, trim_cold=tc, trim_span=round(tc-th,1),
        hot_shift_per_code=round((th-c0h)/codes[s],2) if codes[s] else None,
        cold_shift_per_code=round((tc-c0c)/codes[s],2) if (codes[s] and c0c is not None) else None,
        fixedp5_hot=D("fixedp5",s,"ff105"), fixedp5_cold=D("fixedp5",s,"ffm40"),
        m030_core125_hot=round(r30["core125_ff105"]["vals"][s-101],1),
        m030_core125_cold=round(r30["core125_ffm40"]["vals"][s-101],1),
        idd_trim_hot_mA=res[f"trim_s{s}_ff105"]["idd_mA"],
        idd_trim_cold_mA=res[f"trim_s{s}_ffm40"]["idd_mA"]))
def corner_stats(tag):
    out={}
    for c in ("ff105","ffm40"):
        vals=[D(tag,s,c) for s in SEEDS]
        out[c]=stats(vals) if all(v is not None for v in vals) else None
    return out
spans=[p["code0_span"] for p in per_seed if p["code0_span"] is not None]
out = dict(
    method=dict(span_uv=SPAN, lsb_hot_uv_per_code=LSB_HOT,
                formula="code=clip(round((-span/2-D_hot_code0)/37.1),-31,31), hot only",
                seeds=SEEDS, corners=["ff105","ffm40"],
                gate="|mean|+3sd<=500 and max|D|<=500 per corner",
                note="code0 cold not run (not needed for selection/gate); fixedp5 only if FIXED=1"),
    codes={str(s): codes[s] for s in SEEDS},
    per_seed=per_seed,
    stats=dict(code0=corner_stats("code0"), trim=corner_stats("trim"),
               fixedp5=corner_stats("fixedp5")),
    code0_span=(dict(n=len(spans),vals=spans,mean=round(statistics.mean(spans),1)) if spans else None),
    trim_span=dict(vals=[p["trim_span"] for p in per_seed],
                   mean=round(statistics.mean([p["trim_span"] for p in per_seed]),1),
                   sd=round(statistics.stdev([p["trim_span"] for p in per_seed]),1)),
    code0_hot_minus_m030_hot=[round(p["code0_hot"]-p["m030_core125_hot"],1) for p in per_seed],
    decks=res)
(M / "results033.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("codes","stats","trim_span","code0_hot_minus_m030_hot")}, indent=1))
for p in per_seed: print(p)
