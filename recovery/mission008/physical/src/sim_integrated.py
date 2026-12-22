#!/usr/bin/env python3
"""MISSION008-B integrated qualification.

Bodies: mission007 ws_cascode_gensplit + pmirror_ratio (DRC0/LVS PASS)
+ mission008 servo_amp + comp_rc + trim_rset + clamp_valid, replacing
mission007 rset_snake + ideal servo. Vref ideal 1.2162V (bandgap not
laid out - stated limit). Servo tail bias VBTAIL tied to TOP node.
Trim: exhaustive 128-code search per corner at 27C (schematic body,
correlated MOS+resistor corners), best code verified extracted
cap/R-PEX, PVT subset -40/27/125, supply, Rout sweep, startup tran.
Diffpair standalone schem/cap/R-PEX OP+AC compare.
"""
import concurrent.futures, csv, hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "results"); DECKS = os.path.join(HERE, "decks")
LOGS = os.path.join(HERE, "logs")
M007 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "mission007", "physical", "results")
for d in (DECKS, LOGS): os.makedirs(d, exist_ok=True)
LIB = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice")
DES = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice")
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")

# cell -> (results dir, rename map, global nodes)
CELLS = {
    "ws_cascode_gensplit": (M007, {"TOP": "TOPC", "VB": "VBC"}),
    "pmirror_ratio": (M007, {"TOP": "TOPP", "VB": "VBP", "X": "XP"}),
    "servo_amp": (RES, {"VBTAIL": "TOPC"}),
    "comp_rc": (RES, {}),
    "trim_rset": (RES, {}),
    "clamp_valid": (RES, {}),
    "diffpair_nmos": (RES, {}),
}
GLOBAL = {"VDD", "VSS", "X", "PG", "OUT", "VREF", "VALID", "TOPC", "VBC",
          "TOPP", "VBP", "XP", "INP", "INN", "VBTAIL",
          "T32", "T16", "T8", "T4", "T2", "T1", "T05"}
PREFIX = {"ws_cascode_gensplit": "ws", "pmirror_ratio": "pm", "servo_amp": "se",
          "comp_rc": "co", "trim_rset": "tr", "clamp_valid": "cl",
          "diffpair_nmos": "dp"}

def xnode(cell, n):
    if n == "VSUBS": return "VSS"
    n = CELLS[cell][1].get(n, n)
    if n in GLOBAL: return n
    return f"{PREFIX[cell]}_{n.replace('.', '_').replace('#', '')}"

def parse_body(cell, kind):
    """kind schem|cap|rpex -> (lines, stats). Extracted order s g d b,
    scale=5n values converted to um (mission007 method)."""
    rdir = CELLS[cell][0]
    if kind == "schem":
        path = os.path.join(rdir, f"schematic_{cell}.spice")
    elif kind == "cap":
        path = os.path.join(rdir, f"{cell}_cap_pex.spice")
    else:
        path = os.path.join(rdir, f"{cell}_r_pex.spice")
    lines, caps, ress, devs = [], [], [], []
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*") or s.startswith(".subckt") or s.startswith(".ends"):
            continue
        if s.startswith(".option scale"):
            continue
        s = s.replace(" **FLOATING", "")
        m = re.match(r"(X\S+) (\S+) (\S+) (\S+) (\S+) ((?:nfet|pfet)_03v3 .*)$", s)
        if m:
            name, a, b, c, d, rest = m.groups()
            if kind == "schem": dn, gn, sn, bn = a, b, c, d
            else: sn, gn, dn, bn = a, b, c, d
            if kind != "schem":
                rest = re.sub(r"\bw=(\d+)", lambda m: f"w={int(m.group(1))*0.005:g}u", rest)
                rest = re.sub(r"\bl=(\d+)", lambda m: f"l={int(m.group(1))*0.005:g}u", rest)
                # ad/as/pd/ps also scale units: pd/ps x0.005, ad/as x0.005^2
                # (unconverted pd=4.176m inflates junction cap, fake ~250Hz pole)
                rest = re.sub(r"\b(ad|as)=([\d.]+)([a-z]?)",
                              lambda m: f"{m.group(1)}={float(m.group(2))*2.5e-5:g}{m.group(3)}", rest)
                rest = re.sub(r"\b(pd|ps)=([\d.]+)([a-z]?)",
                              lambda m: f"{m.group(1)}={float(m.group(2))*0.005:g}{m.group(3)}", rest)
            newname = f"X{PREFIX[cell]}{name[1:]}"
            lines.append(f"{newname} {xnode(cell,dn)} {xnode(cell,gn)} "
                         f"{xnode(cell,sn)} {xnode(cell,bn)} {rest}")
            devs.append((newname.lower(), dn, gn, sn, rest))
            continue
        m = re.match(r"(X\S+) (\S+) (\S+) (\S+) (ppolyf_u(?:_1k)? .*)$", s)
        if m:
            name, a, b, c, rest = m.groups()
            if kind != "schem":
                rest = re.sub(r"r_width=(\d+)", lambda m: f"r_width={int(m.group(1))*0.005:g}u", rest)
                rest = re.sub(r"r_length=(\d+)", lambda m: f"r_length={int(m.group(1))*0.005:g}u", rest)
            lines.append(f"X{PREFIX[cell]}{name[1:]} {xnode(cell,a)} {xnode(cell,b)} "
                         f"{xnode(cell,c)} {rest}")
            devs.append((f"x{PREFIX[cell]}{name[1:]}".lower(), a, b, c, rest))
            continue
        m = re.match(r"(X\S+) (\S+) (\S+) (cap_mim_\S+ .*)$", s)
        if m:
            name, a, b, rest = m.groups()
            if kind != "schem":
                rest = re.sub(r"c_width=(\d+)", lambda m: f"c_width={int(m.group(1))*0.005:g}u", rest)
                rest = re.sub(r"c_length=(\d+)", lambda m: f"c_length={int(m.group(1))*0.005:g}u", rest)
            lines.append(f"X{PREFIX[cell]}{name[1:]} {xnode(cell,a)} {xnode(cell,b)} {rest}")
            devs.append((f"x{PREFIX[cell]}{name[1:]}".lower(), a, b, "", rest))
            continue
        if s.startswith("C"):
            f = s.split()
            lines.append(f"C{PREFIX[cell]}{f[0][1:]} {xnode(cell,f[1])} {xnode(cell,f[2])} {f[3]}")
            caps.append(f[3]); continue
        if s.startswith("R"):
            f = s.split()
            lines.append(f"R{PREFIX[cell]}{f[0][1:]} {xnode(cell,f[1])} {xnode(cell,f[2])} {f[3]}")
            ress.append(float(f[3])); continue
        raise ValueError(f"unparsed {cell} {kind}: {s}")
    def cap_fF(v):
        mult = {"f": 1, "p": 1e3, "n": 1e6, "u": 1e9}
        return float(v[:-1]) * mult[v[-1]] if v[-1] in mult else float(v) * 1e15
    stats = dict(n_caps=len(caps), cap_total_fF=round(sum(cap_fF(c) for c in caps), 2),
                 n_res=len(ress), r_total_ohm=round(sum(ress), 1),
                 r_max_ohm=round(max(ress), 1) if ress else 0, n_dev=len(devs))
    return lines, stats, devs

INTEGRATED = ["ws_cascode_gensplit", "pmirror_ratio", "servo_amp",
              "comp_rc", "trim_rset", "clamp_valid"]
TRIM_BITS = ["T32", "T16", "T8", "T4", "T2", "T1", "T05"]  # 1=bypass
NOMINAL_CODE = 0b1010111  # bypass 32/8/2/1/0.5, active 16+4 => total 1.00x

def body_text(kind, cells=INTEGRATED):
    lines, stats = [], {}
    for cell in cells:
        l, st, _ = parse_body(cell, kind)
        lines += l; stats[cell] = st
    return "\n".join(lines), stats

def run_ng(name, deck, keep=True):
    p = os.path.join(DECKS, name + ".spice")
    if keep: open(p, "w").write(deck)
    else:
        p = os.path.join(DECKS, "_tmp_" + name + ".spice"); open(p, "w").write(deck)
    r = subprocess.run([NG, "-b", p], cwd=DECKS, capture_output=True, text=True, timeout=180)
    if keep: open(os.path.join(LOGS, name + ".log"), "w").write(r.stdout + r.stderr)
    return r.stdout

def op_val(out, key):
    m = re.search(key + r"\s*=?\s*([-+0-9.eE]+)", out)
    return float(m.group(1)) if m else None

def integrated_deck(name, kind, code, corner="typical", rescorner="res_typical",
                    temp=27, vdd=3.3, dc_sweep=False, tran_ramp_us=None):
    b, stats = body_text(kind)
    bits = [(code >> (6 - i)) & 1 for i in range(7)]
    trim_src = "\n".join(f"V{bn} {bn} 0 {3.3 if bit else 0}" for bn, bit in zip(TRIM_BITS, bits))
    if tran_ramp_us:
        vsrc = (f"Vdd VDD 0 PULSE(0 {vdd} 0 {tran_ramp_us}u {tran_ramp_us}u 300u 600u)\n"
                f"Vref VREF 0 PULSE(0 1.2162 0 {tran_ramp_us}u {tran_ramp_us}u 300u 600u)")
    else:
        vsrc = f"Vdd VDD 0 {vdd}\nVref VREF 0 1.2162"
    ctrl = ["op",
            "echo OP_X $&v(X)", "echo OP_PG $&v(PG)", "echo OP_TOP $&v(TOPC)",
            "echo OP_VB $&v(VBC)", "echo OP_VALID $&v(VALID)",
            "echo OP_IOUT $&i(Vout)", "echo OP_ITOP $&i(VsenseTOP)",
            "echo OP_IVB $&i(VsenseVB)", "echo OP_IX $&i(VsenseX)",
            "echo OP_IDD $&i(Vdd)"]
    if tran_ramp_us:
        ctrl += [f"tran 0.1u 120u", f"wrdata {name}_tran.txt v(X) v(PG) v(VALID) i(Vout) i(Vdd) v(VDD)"]
    elif dc_sweep:
        ctrl += ["dc Vout 0.3 2.5 0.05", f"wrdata {name}_dc.txt i(Vout)"]
    deck = f"""* {name} kind={kind} code={code:07b} corner={corner}/{rescorner} T={temp}
.include {DES}
.options numdgt=10 abstol=1e-12 gmin=1e-11 itl1=500
.nodeset v(PG)=1.93 v(X)=1.2162 v(TOPC)=0.89 v(VBC)=1.21 v(VALID)=3.3
.lib {LIB} {corner}
.lib {LIB} {rescorner}
.lib {LIB} mimcap_{"typical" if corner=="typical" else corner}
.options temp={temp}
{vsrc}
Vss VSS 0 0
Vout OUT 0 1.65
VsenseTOP TOPP TOPC 0
VsenseVB VBP VBC 0
VsenseX XP X 0
{trim_src}
{b}
.control
{chr(10).join(ctrl)}
.endc
.end
"""
    return deck, stats

def integrated_run(name, kind, code, keep=True, **kw):
    deck, stats = integrated_deck(name, kind, code, **kw)
    out = run_ng(name, deck, keep=keep)
    r = dict(name=name, kind=kind, code=code, code_bits=f"{code:07b}",
             corner=kw.get("corner", "typical"), rescorner=kw.get("rescorner", "res_typical"),
             temp=kw.get("temp", 27), vdd=kw.get("vdd", 3.3))
    for k in ("X", "PG", "TOP", "VB", "VALID"):
        r[k.lower() + "_V"] = op_val(out, "OP_" + k)
    for k in ("IOUT", "ITOP", "IVB", "IX", "IDD"):
        v = op_val(out, "OP_" + k)
        r[k.lower() + "_uA"] = round(abs(v) * 1e6, 3) if v is not None else None
    if r["iout_uA"]:
        r["err_pct"] = round((r["iout_uA"] / 400 - 1) * 100, 4)
    if r["itop_uA"] and r["ivb_uA"]:
        r["igen_ratio"] = round(r["ivb_uA"] / r["itop_uA"], 4)
    if r["x_V"] is not None:
        r["x_minus_vref_mV"] = round((r["x_V"] - 1.2162) * 1e3, 3)
    dcf = os.path.join(DECKS, name + "_dc.txt")
    if kw.get("dc_sweep") and os.path.exists(dcf):
        pts = {}
        for ln in open(dcf):
            f = ln.split()
            if len(f) >= 2: pts[round(float(f[0]), 4)] = abs(float(f[1]))
        if 1.4 in pts and 1.9 in pts and pts[1.9] != pts[1.4]:
            r["rout_secant_kohm"] = round(0.5 / (pts[1.9] - pts[1.4]) / 1e3, 1)
        vs = sorted(pts)
        r["comp_rout500_V"] = next((vs[i] for i in range(len(vs) - 1)
                                     if pts[vs[i+1]] > pts[vs[i]] and 0.05 / (pts[vs[i+1]] - pts[vs[i]]) >= 500e3), None)
        i165 = pts.get(1.65)
        if i165:
            r["comp98_V"] = next((v for v in vs if pts[v] >= 0.98 * i165), None)
    r["_stats"] = stats
    return r

def trim_search(corner, rescorner):
    """Exhaustive 128 codes, schematic body, 27C. Parallel ngspice."""
    def one(code):
        return integrated_run(f"sweep_{corner}_{code:03d}", "schem", code,
                              keep=False, corner=corner, rescorner=rescorner, temp=27)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(one, range(128)))
    rows.sort(key=lambda r: r["code"])
    for r in rows: r.pop("_stats", None)
    best = min(rows, key=lambda r: abs(r["err_pct"]))
    # coverage: sorted err gaps
    errs = sorted(r["err_pct"] for r in rows)
    gaps = [round(errs[i+1] - errs[i], 4) for i in range(len(errs) - 1)]
    # monotonic in active-segment sum? code value here is bypass bits;
    # effective R decreases as bypass sum increases (not code numeric)
    return rows, best, dict(max_gap_pct=max(gaps), err_min=errs[0], err_max=errs[-1])

def diffpair_run(kind):
    b, stats = body_text(kind, cells=["diffpair_nmos"])
    # representative input/load device names from parsed devs
    _, _, devs = parse_body("diffpair_nmos", kind)
    rep_in = next(d[0] for d in devs if d[2] == "INP")
    rep_load = next(d[0] for d in devs if d[1] == "OUT" and "pfet" in d[4])
    deck = f"""* diffpair {kind}
.include {DES}
.options numdgt=10 abstol=1e-12 gmin=1e-11
.lib {LIB} typical
.lib {LIB} res_typical
.options temp=27
Vdd VDD 0 3.3
Vss VSS 0 0
Vinp INP 0 1.65 ac 1
Vinn INN 0 1.65
Vbt VBTAIL 0 0.95
Cload OUT 0 1p
{b}
.control
op
echo OP_OUT $&v(OUT)
echo OP_TAIL $&v(dp_TAIL)
echo OP_D1 $&v(dp_D1)
echo OP_IDD $&i(Vdd)
show m.{rep_in}.m0 m.{rep_load}.m0 : id gm gds vdsat vgs vds
ac dec 5 1 100Meg
wrdata diffpair_{kind}_ac.txt v(OUT)
.endc
.end
"""
    out = run_ng(f"diffpair_{kind}", deck)
    r = dict(kind=kind, out_V=op_val(out, "OP_OUT"), tail_V=op_val(out, "OP_TAIL"),
             d1_V=op_val(out, "OP_D1"))
    idd = op_val(out, "OP_IDD")
    r["idd_uA"] = round(abs(idd) * 1e6, 3) if idd else None
    # show columns: rep_in, rep_load (values may double-count m in schem? fingers are m=1 lines)
    cols = {}
    header = None
    for ln in out.splitlines():
        toks = ln.split()
        if len(toks) >= 2 and toks[0] == "device":
            header = toks[1:]; cols = {h: {} for h in header}
        elif header and toks and toks[0] in ("id", "gm", "gds", "vdsat", "vgs", "vds") \
                and len(toks) == len(header) + 1:
            for h, v in zip(header, toks[1:]): cols[h][toks[0]] = float(v)
    r["show"] = cols
    # gm total = 2 fingers; gds total per side = 2 fingers each type
    try:
        in_key = next(k for k in cols if rep_in.lower() in k)
        load_key = next(k for k in cols if rep_load.lower() in k)
        gm_in = cols[in_key]["gm"]; gds_n = cols[in_key]["gds"]
        gds_p = cols[load_key]["gds"]
        r["gm_total_uS"] = round(2 * gm_in * 1e6, 2)
        r["rout_kohm"] = round(1 / (2 * (gds_n + gds_p)) / 1e3, 1)
        r["gain_dc_est"] = round(2 * gm_in / (2 * (gds_n + gds_p)), 2)
    except Exception as e:
        r["gain_error"] = str(e)
    acf = os.path.join(DECKS, f"diffpair_{kind}_ac.txt")
    if os.path.exists(acf):
        rows = [list(map(float, ln.split())) for ln in open(acf) if ln.strip()]
        # wrdata ac: freq, Re, Im (cols 0,1,2)
        if rows:
            import math
            gains = [(row[0], math.hypot(row[1], row[2])) for row in rows]
            r["ac_gain_1hz"] = round(gains[0][1], 3)
            r["ac_gain_db_1hz"] = round(20 * math.log10(gains[0][1]), 2)
            ugb = next((f for f, g in gains if g < 1), None)
            r["ugb_hz_approx"] = ugb
    r["_stats"] = stats
    return r

if __name__ == "__main__":
    results = {}
    # PEX stats all cells
    results["pex_stats"] = {}
    for cell in INTEGRATED + ["diffpair_nmos"]:
        results["pex_stats"][cell] = {}
        for kind in ("cap", "rpex"):
            _, st, devs = parse_body(cell, kind)
            results["pex_stats"][cell][kind] = st
            print(cell, kind, st)
    # nominal code, three bodies, tt27
    results["nominal_code_tt27"] = {}
    for kind in ("schem", "cap", "rpex"):
        r = integrated_run(f"nom_{kind}", kind, NOMINAL_CODE, dc_sweep=True)
        results["nominal_code_tt27"][kind] = r
        print("nom", kind, r["err_pct"], r.get("rout_secant_kohm"), r["x_minus_vref_mV"], r["idd_uA"])
    # trim exhaustive search per corner
    results["trim_search"] = {}
    best_codes = {}
    for corner, rc in [("typical", "res_typical"), ("ss", "res_ss"), ("ff", "res_ff")]:
        rows, best, cov = trim_search(corner, rc)
        best_codes[corner] = best["code"]
        with open(os.path.join(DECKS, f"trim_sweep_{corner}.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["code", "code_bits", "iout_uA", "err_pct", "x_V", "pg_V"])
            w.writeheader()
            for r in rows: w.writerow({k: r.get(k) for k in w.fieldnames})
        nom = next(r for r in rows if r["code"] == NOMINAL_CODE)
        results["trim_search"][corner] = dict(best=best, coverage=cov, nominal_code_row=nom)
        print("trim", corner, "best code", best["code_bits"], "err", best["err_pct"],
              "nominal err", nom["err_pct"], "range", cov)
    # PVT subset cap-PEX with per-corner best code + schem tt
    results["pvt_cap_bestcode"] = []
    for corner, rc in [("typical", "res_typical"), ("ss", "res_ss"), ("ff", "res_ff")]:
        for temp in (-40, 27, 125):
            r = integrated_run(f"pvt_cap_{corner}_{temp}", "cap", best_codes[corner],
                               corner=corner, rescorner=rc, temp=temp,
                               dc_sweep=(temp == 27))
            results["pvt_cap_bestcode"].append(r)
            print("pvt cap", corner, temp, r["err_pct"], r.get("rout_secant_kohm"))
    # R-PEX best code tt/ss/ff 27
    results["rpex_bestcode_27"] = []
    for corner, rc in [("typical", "res_typical"), ("ss", "res_ss"), ("ff", "res_ff")]:
        r = integrated_run(f"rpex_{corner}_27", "rpex", best_codes[corner],
                           corner=corner, rescorner=rc, temp=27, dc_sweep=True)
        results["rpex_bestcode_27"].append(r)
        print("rpex", corner, r["err_pct"], r.get("rout_secant_kohm"))
    # supply tt cap best code
    results["supply_cap_tt"] = []
    for vdd in (3.0, 3.6):
        r = integrated_run(f"supply_cap_{vdd}", "cap", best_codes["typical"], vdd=vdd)
        results["supply_cap_tt"].append(r)
        print("supply", vdd, r["err_pct"])
    # startup tran cap, tt best code, ramps 1/20/100 us
    results["startup_cap_tt"] = []
    for ramp in (1, 20, 100):
        name = f"start_cap_ramp{ramp}u"
        r = integrated_run(name, "cap", best_codes["typical"], tran_ramp_us=ramp)
        tf = os.path.join(DECKS, name + "_tran.txt")
        rows = [list(map(float, ln.split())) for ln in open(tf)]
        # wrdata: t v(X) t v(PG) t v(VALID) t i(Vout) t i(Vdd) t v(VDD)
        final_i = abs(rows[-1][7])
        peak_i = max(abs(row[7]) for row in rows)
        settle = next((row[0] * 1e6 for row in rows
                       if abs(abs(row[7]) - final_i) < 0.02 * final_i
                       and all(abs(abs(rr[7]) - final_i) < 0.02 * final_i
                               for rr in rows if rr[0] >= row[0])), None)
        valid_t = next((row[0] * 1e6 for row in rows if row[5] > 1.65), None)
        r.update(tran_final_iout_uA=round(final_i * 1e6, 2),
                 tran_peak_iout_uA=round(peak_i * 1e6, 2),
                 tran_peak_ratio=round(peak_i / final_i, 3) if final_i else None,
                 tran_settle_2pct_us=round(settle, 3) if settle else None,
                 tran_valid_assert_us=round(valid_t, 3) if valid_t else None,
                 tran_max_x_V=round(max(row[1] for row in rows), 4),
                 tran_min_pg_V=round(min(row[3] for row in rows), 4),
                 tran_max_idd_mA=round(max(abs(row[9]) for row in rows) * 1e3, 3))
        results["startup_cap_tt"].append(r)
        print("start", ramp, r["tran_peak_iout_uA"], r["tran_peak_ratio"],
              r["tran_settle_2pct_us"], r["tran_valid_assert_us"], r["tran_max_x_V"])
    # diffpair compare
    results["diffpair"] = {}
    for kind in ("schem", "cap", "rpex"):
        r = diffpair_run(kind)
        results["diffpair"][kind] = r
        print("diffpair", kind, r["out_V"], r.get("gm_total_uS"), r.get("rout_kohm"),
              r.get("ac_gain_1hz"), r["idd_uA"])
    # strip stats for json compactness keep pex_stats separate
    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if k != "_stats"}
        if isinstance(o, list): return [strip(v) for v in o]
        return o
    json.dump(strip(results), open(os.path.join(HERE, "sim_results.json"), "w"), indent=1)
    print("SIM_DONE best_codes", best_codes)
