#!/usr/bin/env python3
"""Static checker for trim_bias_variant.spice (offline, 0 sims).
Parses subckt, checks pins/body ties/no ideal sources/pulldown+pullup+seed/
mirror ratio/diode geometry match/Rset squares/gate area/labels, plus
in-memory mutations that must be rejected. Writes checker_output.txt."""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "trim_bias_variant.spice").read_text()

def check(text):
    errs, devs = [], {}
    m = re.search(r"^\.subckt\s+trim_bias_gen027\s+(.+)$", text, re.M)
    if not m: return ["missing subckt trim_bias_gen027"], devs
    pins = m.group(1).split()
    if pins != ["vdd", "vss", "vref", "nb_trim_i", "dis_trim_b"]:
        errs.append(f"pin list {pins}")
    body = text.split(".subckt trim_bias_gen027", 1)[1].split(".ends", 1)[0]
    body = body.split("\n", 1)[1]          # drop pin-list remainder line
    nodes = {}
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("*"): continue
        if re.match(r"^[VI]\w*\s", line): errs.append(f"ideal source in subckt: {line}")
        mm = re.match(r"^(X\w+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+"
                      r"(pfet_03v3|nfet_03v3)\s*(.*)$", line)
        rm = re.match(r"^(X\w+)\s+(\S+)\s+(\S+)\s+(\S+)\s+"
                      r"(ppolyf_u_1k)\s*(.*)$", line)
        if rm and not mm:                  # resistor: a b sub model
            name, d, g, b, model, rest = rm.groups(); s = g
        elif mm:
            name, d, g, s, b, model, rest = mm.groups()
        else:
            errs.append(f"unparsed line: {line}"); continue
        devs[name] = dict(d=d, g=g, s=s, b=b, model=model, rest=rest)
        for n in (d, g, s, b): nodes[n] = nodes.get(n, 0) + 1
        if model == "pfet_03v3" and b not in ("vdd", "nt"):
            errs.append(f"{name} pfet body {b} not vdd/nt")
        if model == "nfet_03v3" and b != "vss":
            errs.append(f"{name} nfet body {b} not vss")
    for n, c in nodes.items():
        if c < 2 and n not in pins: errs.append(f"floating node {n} (incidence {c})")
    def need(name, d, g, s, model):
        v = devs.get(name)
        if not v: errs.append(f"missing {name}"); return
        if (v["d"], v["g"], v["s"], v["model"]) != (d, g, s, model):
            errs.append(f"{name} wiring {v} != d={d} g={g} s={s} {model}")
    need("Xpd_nb", "nb_trim_i", "en_b", "vss", "nfet_03v3")     # reset pulldown
    need("Xpd_vx", "vx", "en_b", "vss", "nfet_03v3")
    need("Xpu_pb", "pb_mir", "dis_trim_b", "vdd", "pfet_03v3")  # legs off
    need("Xseed", "nb_trim_i", "en_b", "vdd", "pfet_03v3")      # startup seed
    need("Xnb_diode", "nb_trim_i", "nb_trim_i", "vss", "nfet_03v3")
    need("Xmp_ref", "vx", "pb_mir", "vdd", "pfet_03v3")
    need("Xmp_out", "nb_trim_i", "pb_mir", "vdd", "pfet_03v3")
    need("Xmtail", "nt", "nb_trim_i", "vss", "nfet_03v3")
    # mirror ratio m16/m4 = 4; diode geometry == Xref_sink w2.2 l7.9 m2
    def wm(name):
        r = devs[name]["rest"]
        return (float(re.search(r"w=([\d.]+)u", r).group(1)),
                float(re.search(r"l=([\d.]+)u", r).group(1)),
                int(re.search(r"m=(\d+)", r).group(1)))
    if devs.get("Xmp_ref") and devs.get("Xmp_out"):
        if wm("Xmp_out")[2] / wm("Xmp_ref")[2] != 4: errs.append("mirror ratio != 4")
        if wm("Xmp_ref")[:2] != wm("Xmp_out")[:2]: errs.append("mirror unit geometry mismatch")
    if devs.get("Xnb_diode") and wm("Xnb_diode") != (2.2, 7.9, 2):
        errs.append(f"diode geometry {wm('Xnb_diode')} != Xref_sink (2.2,7.9,2)")
    # Rset squares: 2375/2 = 1187.5 sq x 1k = 1.1875M; Iref=1.216/R=1.024uA
    r = devs.get("XRset", {}).get("rest", "")
    rl = re.search(r"r_length=([\d.]+)u", r); rw = re.search(r"r_width=([\d.]+)u", r)
    if not (rl and rw): errs.append("XRset geometry missing")
    else:
        sq = float(rl.group(1)) / float(rw.group(1))
        if abs(sq - 1187.5) > 1e-9: errs.append(f"Rset squares {sq} != 1187.5")
        if abs(1.216 / (sq * 1000) * 1e6 - 1.024) > 1e-6: errs.append("Iref != 1.024uA")
    for lab in ("[U]", "NOT adopted", "0 sims", "dis_trim_b=0"):
        if lab not in text: errs.append(f"missing label {lab}")
    return errs, devs

errs, devs = check(SRC)
gate_area = 0.0
for n, v in devs.items():
    if v["model"] in ("pfet_03v3", "nfet_03v3"):
        w = float(re.search(r"w=([\d.]+)u", v["rest"]).group(1))
        l = float(re.search(r"l=([\d.]+)u", v["rest"]).group(1))
        mm = int(re.search(r"m=(\d+)", v["rest"]).group(1))
        gate_area += w * l * mm
lines = [f"devices={len(devs)} gate_area={gate_area:.2f}um2 "
         f"(excl Rset poly 2375x2=4750um2 strip [E])",
         f"base: {'PASS' if not errs else 'FAIL ' + str(errs)}"]
mutations = {
    "m1_remove_pulldown_nb": re.sub(r"(?m)^Xpd_nb .*\n", "", SRC),
    "m2_remove_seed": re.sub(r"(?m)^Xseed .*\n", "", SRC),
    "m3_mirror_m16_to_m8": SRC.replace("Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16",
                                       "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=8"),
    "m4_diode_geometry": SRC.replace("Xnb_diode nb_trim_i nb_trim_i vss vss nfet_03v3 w=2.2u",
                                     "Xnb_diode nb_trim_i nb_trim_i vss vss nfet_03v3 w=4.4u"),
    "m5_ideal_source": SRC.replace(".ends trim_bias_gen027",
                                   "Ifix vdd nb_trim_i 4.096u\n.ends trim_bias_gen027"),
}
ok = not errs
for name, mut in mutations.items():
    e, _ = check(mut)
    lines.append(f"{name}: {'REJECTED' if e else 'NOT REJECTED (FAIL)'} {e[:2]}")
    ok = ok and bool(e)
lines.append("ALL PASS" if ok else "FAIL")
out = "\n".join(lines) + "\n"
(HERE / "checker_output.txt").write_text(out)
print(out, end="")
raise SystemExit(0 if ok else 1)
