#!/usr/bin/env python3
"""Mission099 area estimate [E]: gate area sum from src netlists
(W*L*m, params at candidate defaults), MIM cap area (2fF/um2 ->
c_length*c_width), resistor drawn area (r_length*r_width).
Gate/drawn area is a lower bound only (methodology skill): layout
cell area with fingers/dummies/guards/routing typically 2-4x drawn
for analog; state range, no fit claim (layout gated)."""
import re, pathlib, json
M = pathlib.Path(__file__).resolve().parent.parent
PARAMS = dict(mirw=6, cascw=6, tailw=7, detw=20, diodw=10, clampw=0.5,
              seedw=0.5, seedl=8, supw=0.5, supl=20, seedsw=4,
              standw=10.5, outw=6, ainw=10, uw=2.05, standk=3.7, chopw=1,
              r1len=57, r2len=578, seed2len=345, seedrlen=125, rdetlen=10,
              cpglen=50, cnblen=100, cstlen=25, rfblen=1000,
              rreflen=4514, cgplen=160, rbiaslen=720, rgpdlen=1,
              cmillen=1, rzlen=33, hysw=2, hysrlen=2000, invpw=0.5,
              invpl=10, invnw=12)
def val(expr):
    expr = expr.strip().strip("{}")
    for k, v in PARAMS.items():
        expr = re.sub(rf"\b{k}\b", str(v), expr)
    expr = expr.replace("u", "")
    return eval(expr)  # numeric only after substitution
def area(fname):
    gate = cap = res = 0.0; ndev = 0
    for line in (M / "src" / fname).read_text().splitlines():
        line = line.strip()
        if not line.startswith("X") or line.startswith("*"):
            continue
        toks = line.split()
        if "cap_mim" in line:
            cl = re.search(r"c_length=(\S+)", line).group(1)
            cw = re.search(r"c_width=(\S+)", line).group(1)
            cap += val(cl) * val(cw); ndev += 1
        elif "ppoly" in line or "pplus" in line:
            rl = re.search(r"r_length=(\S+)", line).group(1)
            rw = re.search(r"r_width=(\S+)", line).group(1)
            res += val(rl) * val(rw); ndev += 1
        elif "fet_03v3" in line:
            w = re.search(r"\bw=(\S+)", line).group(1)
            l = re.search(r"\bl=(\S+)", line).group(1)
            m = re.search(r"\bm=(\S+)", line)
            gate += val(w) * val(l) * (val(m.group(1)) if m else 1); ndev += 1
        elif "pnp" in line:
            gate += 25.0; ndev += 1  # 5x5 emitter drawn [E]
    return dict(gate_um2=gate, cap_um2=cap, res_um2=res,
                drawn_total_um2=gate + cap + res, ndev=ndev)
if __name__ == "__main__":
    out = {f: area(f) for f in ("bg092_cand.spice", "bg094_dac_wide.spice",
                                "bg090_ptat_dac.spice", "bg099_hys.spice",
                                "bg099_chop.spice", "por091.spice")}
    core = out["bg092_cand.spice"]["drawn_total_um2"]
    tot = core + out["bg094_dac_wide.spice"]["drawn_total_um2"] + \
        out["bg090_ptat_dac.spice"]["drawn_total_um2"]
    out["candidate_drawn_total_um2"] = tot
    out["candidate_layout_est_um2_x2_x4"] = [2 * tot, 4 * tot]
    for k, v in out.items():
        print(k, v)
    json.dump(out, open(M / "results/area099.json", "w"), indent=1)
    print("AREA099_DONE")
