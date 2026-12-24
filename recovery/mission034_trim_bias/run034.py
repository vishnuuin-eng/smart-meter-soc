"""Mission034 loop A OTA only.
1) Cl=3pF (was 1p) + per-die trim MC ff105/ff-40 seeds101-111, code from hot
   code0 only: code=clip(round((-568/2-D_hot)/37.1),-31,31) (mission033 method).
   Nominal ss/tt/ff code0 + trimmed (code from same-process 105C nominal).
2) Replace ideal nb_trim fixture (4.096u ideal + diode) with real
   trim_bias_gen028 transistor generator (+res corner lib, Vref=1.216 ideal
   source labelled - bandgap not in loop). Standalone OP current/temp/disabled,
   startup tran, then integrated nominal + MC subset seeds101-105 (code from
   hot code0 with generator in deck). Generator nodes .ic = standalone OP
   (POR-settled assumption, labelled).
Gate: |mean|+3sd<=500uV and max|D|<=500uV. D_of = mission032/033 convention.
Resumable: cached raw/log skipped.
"""
import pathlib, re, json, statistics, bisect, subprocess, concurrent.futures, os, time

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M = B / "mission034_trim_bias"
for d in ("decks", "logs", "raw"):
    (M / d).mkdir(parents=True, exist_ok=True)
SEEDS = list(range(101, 112)); SEEDS_B = list(range(101, 104))
SPAN, LSB = 568.0, 37.1
CORN = {  # lib, reslib, temp, vdd
 "ff105": ("ff", "res_ff", 105, 3.6), "ffm40": ("ff", "res_ff", -40, 3.6),
 "ss105": ("ss", "res_ss", 105, 3.0), "ssm40": ("ss", "res_ss", -40, 3.0),
 "tt105": ("typical", "res_typical", 105, 3.3), "tt27": ("typical", "res_typical", 27, 3.3),
 "ttm40": ("typical", "res_typical", -40, 3.3),
 "ff27": ("ff", "res_ff", 27, 3.6), "ss27": ("ss", "res_ss", 27, 3.0)}
BASE = (B / "mission032_fast/decks/trim_code0_ff105.spice").read_text()
_gen = (B / "mission028/bias/trim_bias_gen028.spice").read_text()
GEN_SUB = _gen[_gen.index(".subckt"):_gen.index(".ends trim_bias_gen028") + len(".ends trim_bias_gen028")]
_ref = BASE[BASE.index(".subckt trim_ref_shared"):BASE.index(".ends trim_ref_shared") + len(".ends trim_ref_shared")]
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"

def set_code(t, code, vl):
    def rep(pat, val, t):
        t2, n = re.subn(pat, val, t, flags=re.M); assert n == 1, (pat, n); return t2
    t = rep(r"^VclampL clampL 0 [\d.]+$", f"VclampL clampL 0 {0 if code > 0 else vl}", t)
    t = rep(r"^VclampR clampR 0 [\d.]+$", f"VclampR clampR 0 {0 if code < 0 else vl}", t)
    t = rep(r"^VclampD clampD 0 [\d.]+$", "VclampD clampD 0 0", t)
    for i in range(31):
        t = rep(rf"^VselL{i} selL{i} 0 [\d.]+$", f"VselL{i} selL{i} 0 {vl if i < code else 0}", t)
        t = rep(rf"^VselR{i} selR{i} 0 [\d.]+$", f"VselR{i} selR{i} 0 {vl if i < -code else 0}", t)
        t = rep(rf"^VselD{i} selD{i} 0 [\d.]+$", f"VselD{i} selD{i} 0 {0 if i < abs(code) else vl}", t)
    return t

def deck(name, corner, code, seed=None, gen=False, gen_ic=None, gen_sub=None):
    lib, reslib, temp, vdd = CORN[corner]
    t = BASE
    lines = t.splitlines(); lines[0] = name; t = "\n".join(lines) + "\n"
    t = t.replace(f".lib {PDK}/sm141064.ngspice ff", f".lib {PDK}/sm141064.ngspice {lib}")
    t = t.replace(".options temp=105", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 3.6", f"Vdd vdd 0 {vdd}")
    for ln in ("Vchop chop", "Vchopb chop_b"):
        t = re.sub(rf"^({ln} 0 PWL\(.*)$", lambda m: m.group(1).replace(" 3.6", f" {vdd}"), t, flags=re.M)
    t = t.replace("Vdis_trim_b dis_trim_b 0 3.6", f"Vdis_trim_b dis_trim_b 0 {vdd}")
    assert "Cl out 0 1p" in t; t = t.replace("Cl out 0 1p", "Cl out 0 3p")
    # tran max step 0.5n->1n: validated D delta -1.0uV on A_nom_code0_ff105 (step1n deck)
    t = t.replace(".tran 0.5n 1.46484e-05 0 0.5n uic", ".tran 1n 1.46484e-05 0 1n uic")
    if seed is not None:
        t = t.replace(f".include {PDK}/design.ngspice",
                      f".include {PDK}/design.ngspice\n.param sw_stat_mismatch=1\n.param sw_stat_global=0\n.options seed={seed}", 1)
    if gen:
        assert "Inb_trim_fixture vdd nb_trim_i 4.096u" in t
        t = t.replace(f".lib {PDK}/sm141064.ngspice {lib}",
                      f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {reslib}")
        fixture = ("Inb_trim_fixture vdd nb_trim_i 4.096u\n"
                   "Xnb_trim_fixture_diode nb_trim_i nb_trim_i 0 0 nfet_03v3 w=2.2u l=7.9u m=2 par=2")
        assert fixture in t
        repl = (f"* mission034: real trim_bias_gen028 replaces ideal fixture; Vref ideal 1.216 labelled\n"
                f"Vref_bg vref_bg 0 1.216\nXgen vdd 0 vref_bg nb_trim_i dis_trim_b trim_bias_gen028")
        t = t.replace(fixture, repl)
        # insert subckt before top-level Vdd
        t = t.replace("\nVdd vdd 0", f"\n{gen_sub or GEN_SUB}\nVdd vdd 0", 1)
        if gen_ic:
            ic = " ".join(f"v({k})={v:.6f}" for k, v in gen_ic.items())
            t = t.replace(".ic v(out)=1.65", f".ic {ic} v(out)=1.65")
    t = set_code(t, code, vdd)
    t = re.sub(r"write \S+\.raw.*", f"write {M}/raw/{name}.raw i(vdd) v(out) v(nb_trim_i) v(pb_trim_p)" +
               (" v(xgen.vx) v(xgen.pb_mir)" if gen else ""), t)
    (M / "decks" / f"{name}.spice").write_text(t)
    return name

def gen_op_deck(name, corner, dis=1, gen_sub=None):
    lib, reslib, temp, vdd = CORN[corner]
    t = f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {lib}
.lib {PDK}/sm141064.ngspice {reslib}
.options temp={temp}
{gen_sub or GEN_SUB}
{_ref}
Vdd vdd 0 {vdd}
Vref vref 0 1.216
Vdis dis_trim_b 0 {vdd if dis else 0}
Xgen vdd 0 vref nb_trim_i dis_trim_b trim_bias_gen028
Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared
.control
op
{"print i(vdd) v(nb_trim_i) v(pb_trim_p) v(xgen.vx) v(xgen.pb_mir) v(xgen.nbias) v(xgen.nt) v(xgen.nd_d)" if gen_sub and "034c" in gen_sub else "print i(vdd) v(nb_trim_i) v(pb_trim_p) v(xgen.vx) v(xgen.pb_mir) v(xgen.pb_tail) v(xgen.nt) v(xgen.nd_d) v(xgen.nd_out)"}
{"print @m.xgen.xmp_out.m0[id] @m.xgen.xmp_ref.m0[id] @m.xgen.xnb_diode.m0[id] @m.xgen.xmn_tail.m0[id] @m.xtrimref.xref_sink.m0[id] @m.xtrimref.xref_p.m0[id]" if gen_sub and "034c" in gen_sub else "print @m.xgen.xmp_out.m0[id] @m.xgen.xmp_ref.m0[id] @m.xgen.xnb_diode.m0[id] @m.xgen.xmp_tail.m0[id] @m.xgen.xmp_bias_diode.m0[id] @m.xgen.xmp_csload.m0[id] @m.xtrimref.xref_sink.m0[id] @m.xtrimref.xref_p.m0[id]"}
.endc
.end
"""
    (M / "decks" / f"{name}.spice").write_text(t); return name

def gen_start_deck(name, corner, early=False, gen_sub=None):
    lib, reslib, temp, vdd = CORN[corner]
    dis = f"PWL(0 0 10u {vdd} 200u {vdd})" if early else f"PWL(0 0 50u 0 51u {vdd} 200u {vdd})"
    t = f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {lib}
.lib {PDK}/sm141064.ngspice {reslib}
.options temp={temp}
{gen_sub or GEN_SUB}
{_ref}
Vdd vdd 0 PWL(0 0 10u {vdd} 200u {vdd})
Vref vref 0 PWL(0 0 20u 0 30u 1.216 200u 1.216)
Vdis dis_trim_b 0 {dis}
Xgen vdd 0 vref nb_trim_i dis_trim_b trim_bias_gen028
Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared
.tran 20n 200u 0 20n uic
.control
run
set filetype=ascii
write {M}/raw/{name}.raw i(vdd) v(vdd) v(vref) v(dis_trim_b) v(nb_trim_i) v(pb_trim_p) v(xgen.vx) v(xgen.pb_mir)
.endc
.end
"""
    (M / "decks" / f"{name}.spice").write_text(t); return name

def run_one(name):
    raw = M / "raw" / f"{name}.raw"; log = M / "logs" / f"{name}.log"
    if raw.exists() and raw.stat().st_size > 1000: return name, 0, "cached"
    if name.startswith("genop") and log.exists() and "xmp_out" in log.read_text(errors="ignore"):
        return name, 0, "cached"
    t0 = time.time()
    r = subprocess.run(["ngspice", "-b", str(M / "decks" / f"{name}.spice")],
                       capture_output=True, text=True, timeout=900)
    log.write_text(r.stdout + r.stderr)
    return name, r.returncode, f"{time.time()-t0:.0f}s"

def run_all(names, label):
    print(f"[{label}] {len(names)} decks", flush=True)
    with concurrent.futures.ThreadPoolExecutor(4) as e:
        out = list(e.map(run_one, names))
    bad = [(n, rc) for n, rc, _ in out if rc != 0]
    print(f"[{label}] done {[(n,s) for n,_,s in out]} bad={bad}", flush=True)
    assert not bad, bad

def parse_raw(p):
    txt = p.read_text(errors="ignore")
    nv = int(re.search(r"No\. Variables: (\d+)", txt).group(1))
    varsec = txt.split("\nVariables:")[1].split("Values:")[0]
    vars = [l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums = [float(x) for x in re.findall(r"[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+", txt.split("Values:")[1])]
    rows = [nums[i:i+nv] for i in range(0, len(nums)-nv+1, nv)]
    return {v: [r[i] for r in rows] for i, v in enumerate(vars)}

def D_of(name):
    d = parse_raw(M / "raw" / f"{name}.raw")
    t = [x*1e9 for x in d["time"]]; v = d["v(out)"]; T = 1220.7031
    def interp(x):
        i = bisect.bisect_left(t, x)
        return v[0] if i == 0 else v[-1] if i >= len(t) else v[i-1] + (v[i]-v[i-1])*(x-t[i-1])/(t[i]-t[i-1])
    vs = [interp(n*T+1140) for n in range(12)]
    diffs = [vs[i+1]-vs[i] for i in range(11)][3:]
    signs = [1,-1,1,-1,1,-1,1,-1]
    dx = [(dd-s*0.2)*1e6 for dd, s in zip(diffs, signs)]
    pair = [(dx[i]+dx[i+1])/2 for i in range(0, 8, 2)]
    cur = d["i(vdd)"][len(d["i(vdd)"])//2:]
    nb = d["v(nb_trim_i)"][len(d["v(nb_trim_i)"])//2:]
    out = dict(D_uv=round(sum(pair)/4, 1), idd_mA=round(-sum(cur)/len(cur)*1000, 4),
               nb_trim_i_V=round(sum(nb)/len(nb), 4))
    if "v(xgen.vx)" in d:
        vx = d["v(xgen.vx)"][len(d["v(xgen.vx)"])//2:]
        out["vx_V"] = round(sum(vx)/len(vx), 4)
    return out

def stats(vals):
    m, sd = statistics.mean(vals), statistics.stdev(vals); scr = abs(m)+3*sd; mx = max(abs(x) for x in vals)
    return dict(n=len(vals), vals=[round(v,1) for v in vals], mean=round(m,1), sd=round(sd,1),
                screen=round(scr,1), maxabs=round(mx,1), gate_pass=bool(scr <= 500 and mx <= 500))

def code_from(d_hot): return max(-31, min(31, round((-SPAN/2 - d_hot)/LSB)))

res = {"method": dict(cl_pf=3, span_uv=SPAN, lsb_uv=LSB,
       formula="code=clip(round((-568/2-D_hot_code0)/37.1),-31,31) hot only",
       gate="|mean|+3sd<=500 and max|D|<=500", seeds=SEEDS, seeds_B=SEEDS_B)}

# ---- generator OP + startup ----
op_names = [gen_op_deck(f"genop_{c}", c) for c in CORN] + [gen_op_deck("genop_ff105_dis", "ff105", dis=0)]
run_all(op_names, "genop")
genop = {}
for n in op_names:
    txt = (M / "logs" / f"{n}.log").read_text(errors="ignore")
    g = lambda pat: float(re.search(pat + r"\s*=\s*([-+0-9.eE]+)", txt).group(1))
    genop[n] = dict(idd_uA=round(-g(r"i\(vdd\)")*1e6, 3), nb_V=g(r"v\(nb_trim_i\)"),
        pb_trim_p_V=g(r"v\(pb_trim_p\)"), vx_V=g(r"v\(xgen\.vx\)"), pb_mir_V=g(r"v\(xgen\.pb_mir\)"),
        nt_V=g(r"v\(xgen\.nt\)"), nd_d_V=g(r"v\(xgen\.nd_d\)"),
        I_diode_uA=round(g(r"@m\.xgen\.xnb_diode\.m0\[id\]")*1e6, 3),
        I_ref_uA=round(g(r"@m\.xgen\.xmp_ref\.m0\[id\]")*1e6, 3),
        I_tail_uA=round(g(r"@m\.xgen\.xmp_tail\.m0\[id\]")*1e6, 3),
        I_biasdiode_uA=round(g(r"@m\.xgen\.xmp_bias_diode\.m0\[id\]")*1e6, 3),
        I_csload_uA=round(g(r"@m\.xgen\.xmp_csload\.m0\[id\]")*1e6, 3),
        I_ref_sink_uA=round(g(r"@m\.xtrimref\.xref_sink\.m0\[id\]")*1e6, 3))
    genop[n]["I_diode_err_pct"] = round((genop[n]["I_diode_uA"]/4.096-1)*100, 1)
res["gen_op"] = genop
print(json.dumps(genop, indent=1), flush=True)

st_names = [gen_start_deck("genstart_ff105", "ff105"), gen_start_deck("genstart_ss105", "ss105"),
            gen_start_deck("genstart_ssm40", "ssm40"), gen_start_deck("genstart_ff105_early", "ff105", early=True)]
run_all(st_names, "genstart")
startup = {}
for n in st_names:
    d = parse_raw(M / "raw" / f"{n}.raw"); t = d["time"]; nb = d["v(nb_trim_i)"]; vx = d["v(xgen.vx)"]
    final_nb, final_vx = nb[-1], vx[-1]
    t_en = 51e-6 if "early" not in n else 30e-6
    def settle(sig, fin, tol):
        bad = [tt for tt, s in zip(t, sig) if tt >= t_en and abs(s-fin) > tol]
        return round((max(bad)-t_en)*1e6, 2) if bad else 0.0
    startup[n] = dict(final_nb_V=round(final_nb,4), final_vx_V=round(final_vx,4),
        nb_max_V=round(max(nb),4), nb_min_after_en_V=round(min(s for tt,s in zip(t,nb) if tt>=t_en),4),
        settle_nb_1pct_us_after_ref=settle(nb, final_nb, 0.01*abs(final_nb)),
        settle_vx_12mV_us_after_ref=settle(vx, final_vx, 0.012),
        idd_max_uA=round(max(-x for x in d["i(vdd)"])*1e6,2), idd_final_uA=round(-d["i(vdd)"][-1]*1e6,3))
res["gen_startup"] = startup
print(json.dumps(startup, indent=1), flush=True)

GEN_IC = {}
for c in CORN:
    o = genop[f"genop_{c}"]
    _txt = (M / "logs" / f"genop_{c}.log").read_text(errors="ignore")
    _g = lambda pat: float(re.search(pat + r"\s*=\s*([-+0-9.eE]+)", _txt).group(1))
    GEN_IC[c] = {"nb_trim_i": o["nb_V"], "pb_trim_p": o["pb_trim_p_V"], "xgen.vx": o["vx_V"],
                 "xgen.pb_mir": o["pb_mir_V"], "xgen.pb_tail": _g(r"v\(xgen\.pb_tail\)"), "xgen.nt": o["nt_V"],
                 "xgen.nd_d": o["nd_d_V"], "xgen.nd_out": _g(r"v\(xgen\.nd_out\)"), "xgen.en_b": 0.0}

# ---- Phase A: Cl3 + ideal fixture ----
nom_corners = ["ff105","ffm40","ss105","ssm40","tt27"]
names = [deck(f"A_nom_code0_{c}", c, 0) for c in nom_corners]
names += [deck(f"A_code0_s{s}_ff105", "ff105", 0, seed=s) for s in SEEDS]
run_all(names, "A code0")
A = {n: D_of(n) for n in names}
codesA = {s: code_from(A[f"A_code0_s{s}_ff105"]["D_uv"]) for s in SEEDS}
nom_codeA = {p: code_from(A[f"A_nom_code0_{p}105"]["D_uv"]) for p in ("ff","ss")}
print("A codes", codesA, "nom", nom_codeA, flush=True)
names2 = [deck(f"A_trim_s{s}_{c}", c, codesA[s], seed=s) for s in SEEDS for c in ("ff105","ffm40")]
for p, cs in (("ff",("ff105","ffm40")),("ss",("ss105","ssm40"))):
    names2 += [deck(f"A_nom_trim_{c}", c, nom_codeA[p]) for c in cs]
run_all(names2, "A trim")
A.update({n: D_of(n) for n in names2})
res["A_cl3_idealfixture"] = dict(decks=A, codes={str(k):v for k,v in codesA.items()}, nom_codes=nom_codeA,
    stats=dict(code0_ff105=stats([A[f"A_code0_s{s}_ff105"]["D_uv"] for s in SEEDS]),
               trim_ff105=stats([A[f"A_trim_s{s}_ff105"]["D_uv"] for s in SEEDS]),
               trim_ffm40=stats([A[f"A_trim_s{s}_ffm40"]["D_uv"] for s in SEEDS])),
    per_seed=[dict(seed=s, code=codesA[s], code0_hot=A[f"A_code0_s{s}_ff105"]["D_uv"],
                   trim_hot=A[f"A_trim_s{s}_ff105"]["D_uv"], trim_cold=A[f"A_trim_s{s}_ffm40"]["D_uv"],
                   span=round(A[f"A_trim_s{s}_ffm40"]["D_uv"]-A[f"A_trim_s{s}_ff105"]["D_uv"],1)) for s in SEEDS])
print(json.dumps(res["A_cl3_idealfixture"]["stats"], indent=1), flush=True)
(M / "results034.json").write_text(json.dumps(res, indent=1))

# ---- Phase B: real generator ----
names = [deck(f"B_nom_code0_{c}", c, 0, gen=True, gen_ic=GEN_IC[c]) for c in ("ff105","ffm40","ss105","ssm40","tt27")]
names += [deck(f"B_code0_s{s}_ff105", "ff105", 0, seed=s, gen=True, gen_ic=GEN_IC["ff105"]) for s in SEEDS_B]
run_all(names, "B code0")
Bd = {n: D_of(n) for n in names}
codesB = {s: code_from(Bd[f"B_code0_s{s}_ff105"]["D_uv"]) for s in SEEDS_B}
nom_codeB = {p: code_from(Bd[f"B_nom_code0_{p}105"]["D_uv"]) for p in ("ff","ss")}
print("B codes", codesB, "nom", nom_codeB, flush=True)
names2 = [deck(f"B_trim_s{s}_{c}", c, codesB[s], seed=s, gen=True, gen_ic=GEN_IC[c]) for s in SEEDS_B for c in ("ff105","ffm40")]
for p, cs in (("ff",("ff105","ffm40")),("ss",("ss105","ssm40"))):
    names2 += [deck(f"B_nom_trim_{c}", c, nom_codeB[p], gen=True, gen_ic=GEN_IC[c]) for c in cs]
run_all(names2, "B trim")
Bd.update({n: D_of(n) for n in names2})
res["B_cl3_realgen"] = dict(decks=Bd, codes={str(k):v for k,v in codesB.items()}, nom_codes=nom_codeB,
    stats=dict(code0_ff105=stats([Bd[f"B_code0_s{s}_ff105"]["D_uv"] for s in SEEDS_B]),
               trim_ff105=stats([Bd[f"B_trim_s{s}_ff105"]["D_uv"] for s in SEEDS_B]),
               trim_ffm40=stats([Bd[f"B_trim_s{s}_ffm40"]["D_uv"] for s in SEEDS_B])),
    per_seed=[dict(seed=s, code=codesB[s], code0_hot=Bd[f"B_code0_s{s}_ff105"]["D_uv"],
                   trim_hot=Bd[f"B_trim_s{s}_ff105"]["D_uv"], trim_cold=Bd[f"B_trim_s{s}_ffm40"]["D_uv"],
                   span=round(Bd[f"B_trim_s{s}_ffm40"]["D_uv"]-Bd[f"B_trim_s{s}_ff105"]["D_uv"],1)) for s in SEEDS_B])
print(json.dumps(res["B_cl3_realgen"]["stats"], indent=1), flush=True)
(M / "results034.json").write_text(json.dumps(res, indent=1))

# ---- Phase C iteration: ppolyf_u Rset/Rbias (low TC) + Rset trim ----
# 028 gen FAILs I contract (corner rsh +-20% + ppolyf_u_1k TC). C: XRset/XRbias
# -> ppolyf_u (350ohm/sq, TC~-9e-5/K) same resistance; then per-process Rset
# trim scale from 27C OP (models per-die Rset trim at room-temp test; MC uses
# ff scale for all seeds, Rset mismatch not per-seed trimmed - labelled).
def gen_sub_c(scale=1.0):
    # gen034c: single-stage NMOS-pair servo (028 two-stage oscillates, see
    # comp_* decks; 50pF shunt needed). Diode mirror under vx, output pb_mir
    # under vref. XRset ppolyf_u (low TC) + trim scale. Ccomp MOS 20x20.
    return f""".subckt trim_bias_gen034c vdd vss vref nb_trim_i dis_trim_b
Xinv_p en_b dis_trim_b vdd vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xinv_n en_b dis_trim_b vss vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xmp_ref vx pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4
Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16
XRset vx vss vdd ppolyf_u r_length={6785.7*scale:.1f}u r_width=2u
Xnb_diode nb_trim_i nb_trim_i vss vss nfet_03v3 w=2.2u l=7.9u m=2 par=2
Xmp_mir_d nd_d nd_d vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4
Xmp_mir_o pb_mir nd_d vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4
Xmn_inp pb_mir vref nt vss nfet_03v3 w=2u l=5u m=1 par=1
Xmn_inn nd_d vx nt vss nfet_03v3 w=2u l=5u m=1 par=1
Xmn_tail nt nbias vss vss nfet_03v3 w=5u l=2u m=1 par=1
XRbias vdd nbias_r vss ppolyf_u_1k r_length=5600u r_width=2u
Xmn_bias_en nbias_r dis_trim_b nbias vss nfet_03v3 w=5u l=0.5u m=1 par=1
Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=2 par=2
Xccomp vdd pb_mir vdd vdd pfet_03v3 w=20u l=20u m=1 par=1
Xpd_nb nb_trim_i en_b vss vss nfet_03v3 w=2u l=0.5u m=2 par=2
Xpd_vx vx en_b vss vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xpd_nbias nbias en_b vss vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xpu_pb pb_mir dis_trim_b vdd vdd pfet_03v3 w=2u l=0.5u m=1 par=1
.ends trim_bias_gen034c"""

def parse_genop(n):
    txt = (M / "logs" / f"{n}.log").read_text(errors="ignore")
    g = lambda pat: float(re.search(pat + r"\s*=\s*([-+0-9.eE]+)", txt).group(1))
    d = dict(idd_uA=round(-g(r"i\(vdd\)")*1e6,3), nb_V=g(r"v\(nb_trim_i\)"),
        pb_trim_p_V=g(r"v\(pb_trim_p\)"), vx_V=g(r"v\(xgen\.vx\)"), pb_mir_V=g(r"v\(xgen\.pb_mir\)"),
        nt_V=g(r"v\(xgen\.nt\)"), nd_d_V=g(r"v\(xgen\.nd_d\)"),
        I_diode_uA=round(g(r"@m\.xgen\.xnb_diode\.m0\[id\]")*1e6,3),
        I_ref_sink_uA=round(g(r"@m\.xtrimref\.xref_sink\.m0\[id\]")*1e6,3))
    d["I_diode_err_pct"] = round((d["I_diode_uA"]/4.096-1)*100,1)
    return d

# deck()/gen_op_deck instance name: subckt renamed in C, fix instance line via gen_sub flag
orig_deck, orig_op, orig_start = deck, gen_op_deck, gen_start_deck
def deck_c(name, corner, code, seed=None, scale=1.0, gen_ic=None):
    n = orig_deck(name, corner, code, seed=seed, gen=True, gen_ic=gen_ic, gen_sub=gen_sub_c(scale))
    pth = M / "decks" / f"{n}.spice"; tx = pth.read_text()
    tx = tx.replace("Xgen vdd 0 vref_bg nb_trim_i dis_trim_b trim_bias_gen028",
                    "Xgen vdd 0 vref_bg nb_trim_i dis_trim_b trim_bias_gen034c")
    pth.write_text(tx); return n
def op_c(name, corner, scale=1.0):
    n = orig_op(name, corner, gen_sub=gen_sub_c(scale))
    pth = M / "decks" / f"{n}.spice"; tx = pth.read_text()
    tx = tx.replace("Xgen vdd 0 vref nb_trim_i dis_trim_b trim_bias_gen028",
                    "Xgen vdd 0 vref nb_trim_i dis_trim_b trim_bias_gen034c")
    pth.write_text(tx); return n

c_corners = ["ff105","ffm40","ff27","ss105","ssm40","ss27","tt105","tt27","ttm40"]
names = [op_c(f"genopc_{c}", c) for c in c_corners]
run_all(names, "genopC untrimmed")
opc = {n: parse_genop(n) for n in names}
print(json.dumps(opc, indent=1), flush=True)
scales = {p: opc[f"genopc_{p}27"]["I_diode_uA"]/4.096 for p in ("ff","ss","tt")}
print("Rset trim scales (from 27C)", scales, flush=True)
names = [op_c(f"genopct_{c}", c, scale=scales[c[:2]]) for c in c_corners]
run_all(names, "genopC trimmed")
opct = {n: parse_genop(n) for n in names}
print(json.dumps(opct, indent=1), flush=True)
def start_c(name, corner, early=False):
    n = orig_start(name, corner, early=early, gen_sub=gen_sub_c(scales[corner[:2]]))
    pth = M / "decks" / f"{n}.spice"; tx = pth.read_text()
    tx = tx.replace("Xgen vdd 0 vref nb_trim_i dis_trim_b trim_bias_gen028",
                    "Xgen vdd 0 vref nb_trim_i dis_trim_b trim_bias_gen034c")
    pth.write_text(tx); return n
stc = [start_c("genstartc_ff105","ff105"), start_c("genstartc_ss105","ss105"),
       start_c("genstartc_ssm40","ssm40"), start_c("genstartc_ff105_early","ff105",early=True)]
run_all(stc, "genstartC")
startup_c = {}
for n in stc:
    d = parse_raw(M / "raw" / f"{n}.raw"); tt = d["time"]; nb = d["v(nb_trim_i)"]; vx = d["v(xgen.vx)"]
    t_en = 51e-6 if "early" not in n else 30e-6
    def settle(sig, fin, tol):
        bad = [x for x, s in zip(tt, sig) if x >= t_en and abs(s-fin) > tol]
        return round((max(bad)-t_en)*1e6, 2) if bad else 0.0
    startup_c[n] = dict(final_nb_V=round(nb[-1],4), final_vx_V=round(vx[-1],4), nb_max_V=round(max(nb),4),
        settle_nb_1pct_us=settle(nb, nb[-1], 0.01*abs(nb[-1])),
        settle_vx_12mV_us=settle(vx, vx[-1], 0.012),
        idd_max_uA=round(max(-x for x in d["i(vdd)"])*1e6,2), idd_final_uA=round(-d["i(vdd)"][-1]*1e6,3))
print(json.dumps(startup_c, indent=1), flush=True)
GEN_IC_C = {}
for c in nom_corners:
    o = opct[f"genopct_{c}"]
    GEN_IC_C[c] = {"nb_trim_i": o["nb_V"], "pb_trim_p": o["pb_trim_p_V"], "xgen.vx": o["vx_V"],
                   "xgen.pb_mir": o["pb_mir_V"], "xgen.nt": o["nt_V"],
                   "xgen.nd_d": o["nd_d_V"], "xgen.en_b": 0.0}
names = [deck_c(f"C_nom_code0_{c}", c, 0, scale=scales[c[:2]], gen_ic=GEN_IC_C[c]) for c in nom_corners]
run_all(names, "C code0")
Cd = {n: D_of(n) for n in names}
codesC = {}
nom_codeC = {p: code_from(Cd[f"C_nom_code0_{p}105"]["D_uv"]) for p in ("ff","ss")}
print("C codes", codesC, "nom", nom_codeC, flush=True)
names2 = []
for p, cs in (("ff",("ff105","ffm40")),("ss",("ss105","ssm40"))):
    names2 += [deck_c(f"C_nom_trim_{c}", c, nom_codeC[p], scale=scales[p], gen_ic=GEN_IC_C[c]) for c in cs]
run_all(names2, "C trim")
Cd.update({n: D_of(n) for n in names2})
res["C_ppolyfu_rsettrim"] = dict(gen_op_untrimmed=opc, gen_op_trimmed=opct, rset_trim_scales=scales, gen_startup=startup_c,
    decks=Cd, codes={str(k):v for k,v in codesC.items()}, nom_codes=nom_codeC,
    stats={}, per_seed=[])
print(json.dumps(res["C_ppolyfu_rsettrim"]["stats"], indent=1), flush=True)
(M / "results034.json").write_text(json.dumps(res, indent=1))
print("DONE")
