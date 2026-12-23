#!/usr/bin/env python3
"""Direction-aware static checker for trim_bias_gen028.spice (offline, 0 sims).

Unlike mission027 check_power_bias_static.py (need() list only, no
current direction), this checker verifies, semantically:
  * every device present (allowlist) with exact terminal wiring;
  * KCL current direction at every internal node: PFET current
    s->d, NFET current d->s, resistor bidirectional, MOS caps and
    gates carry no DC. Each checked node needs >=1 current-in and
    >=1 current-out channel contributor. This rejects the 027
    nt node (PMOS pair sources + NMOS tail drain: current leaves
    nt through every device, nothing supplies it);
  * high-side PMOS tail source fed by an independent resistor-fed
    PMOS bias diode (missing bias feed rejected), no circular
    servo (nothing but the diode itself is gated by nb_trim_i;
    pb_mir gates only the mirror legs + comp cap);
  * NMOS mirror-load diode on the vref side, output on the vx
    side (wrong diode rejected), stage-2 NMOS CS driving pb_mir
    (single-stage pb_mir compliance error rejected);
  * feedback sign derived from wiring: vx->nd_out (-1) x
    nd_out->pb_mir (-1, NMOS CS) x pb_mir->vx (-1, PMOS legs)
    = -1 negative feedback (gate swap rejected);
  * no seed / extra current contributor into nb_trim_i;
  * mirror/bias ratios, diode geometry, Rset/Rbias squares,
    body ties (PFET body=vdd only, NFET body=vss), reset paths,
    no ideal sources, honesty labels.
Failure-first: all mutations are evaluated and printed before the
valid control. Writes checker028_output.txt.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "trim_bias_gen028.spice").read_text()

# name: (d, g, s, b, model)  -- resistor: (a, b, sub, -, model)
EXPECTED = {
    "Xinv_p": ("en_b", "dis_trim_b", "vdd", "vdd", "pfet_03v3"),
    "Xinv_n": ("en_b", "dis_trim_b", "vss", "vss", "nfet_03v3"),
    "Xmp_ref": ("vx", "pb_mir", "vdd", "vdd", "pfet_03v3"),
    "Xmp_out": ("nb_trim_i", "pb_mir", "vdd", "vdd", "pfet_03v3"),
    "XRset": ("vx", "vss", "vdd", "-", "ppolyf_u_1k"),
    "Xnb_diode": ("nb_trim_i", "nb_trim_i", "vss", "vss", "nfet_03v3"),
    "Xmp_bias_diode": ("pb_tail", "pb_tail", "vdd", "vdd", "pfet_03v3"),
    "XRbias": ("pb_tail", "nbias_r", "vdd", "-", "ppolyf_u_1k"),
    "Xmn_bias_en": ("nbias_r", "dis_trim_b", "vss", "vss", "nfet_03v3"),
    "Xmp_tail": ("nt", "pb_tail", "vdd", "vdd", "pfet_03v3"),
    "Xmp_inp": ("nd_d", "vref", "nt", "vdd", "pfet_03v3"),
    "Xmp_inn": ("nd_out", "vx", "nt", "vdd", "pfet_03v3"),
    "Xmn_mir_d": ("nd_d", "nd_d", "vss", "vss", "nfet_03v3"),
    "Xmn_mir_o": ("nd_out", "nd_d", "vss", "vss", "nfet_03v3"),
    "Xmp_csload": ("pb_mir", "pb_tail", "vdd", "vdd", "pfet_03v3"),
    "Xmn_cs": ("pb_mir", "nd_out", "vss", "vss", "nfet_03v3"),
    "Xccomp": ("vdd", "pb_mir", "vdd", "vdd", "pfet_03v3"),
    "Xccomp2": ("nd_out", "vss", "vss", "vss", "nfet_03v3"),
    "Xpd_nb": ("nb_trim_i", "en_b", "vss", "vss", "nfet_03v3"),
    "Xpd_vx": ("vx", "en_b", "vss", "vss", "nfet_03v3"),
    "Xpd_ndd": ("nd_d", "en_b", "vss", "vss", "nfet_03v3"),
    "Xpd_ndout": ("nd_out", "en_b", "vss", "vss", "nfet_03v3"),
    "Xpu_pb": ("pb_mir", "dis_trim_b", "vdd", "vdd", "pfet_03v3"),
    "Xpu_pbtail": ("pb_tail", "dis_trim_b", "vdd", "vdd", "pfet_03v3"),
}
KCL_NODES = ["nt", "nd_d", "nd_out", "pb_mir", "pb_tail", "vx",
             "nb_trim_i", "nbias_r", "en_b"]
CAPS = {"Xccomp", "Xccomp2"}          # MOS caps: no DC channel current


def parse(text):
    errs, devs = [], {}
    m = re.search(r"^\.subckt\s+trim_bias_gen028\s+(.+)$", text, re.M)
    if not m:
        return ["missing subckt trim_bias_gen028"], devs, []
    pins = m.group(1).split()
    if pins != ["vdd", "vss", "vref", "nb_trim_i", "dis_trim_b"]:
        errs.append(f"pin list {pins}")
    body = text.split(".subckt trim_bias_gen028", 1)[1].split(".ends", 1)[0]
    body = body.split("\n", 1)[1]
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("*"):
            continue
        if re.match(r"^[VI]\w*\s", line):
            errs.append(f"ideal source in subckt: {line}")
            continue
        mm = re.match(r"^(X\w+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+"
                      r"(pfet_03v3|nfet_03v3)\s*(.*)$", line)
        rm = re.match(r"^(X\w+)\s+(\S+)\s+(\S+)\s+(\S+)\s+"
                      r"(ppolyf_u_1k)\s*(.*)$", line)
        if rm and not mm:
            name, d, g, s, model, rest = rm.groups()
            b = "-"
        elif mm:
            name, d, g, s, b, model, rest = mm.groups()
        else:
            errs.append(f"unparsed line: {line}")
            continue
        if name in devs:
            errs.append(f"duplicate device {name}")
        devs[name] = dict(d=d, g=g, s=s, b=b, model=model, rest=rest)
    return errs, devs, pins


def wm(devs, name):
    r = devs[name]["rest"]
    return (float(re.search(r"w=([\d.]+)u", r).group(1)),
            float(re.search(r"l=([\d.]+)u", r).group(1)),
            int(re.search(r"m=(\d+)", r).group(1)))


def check(text):
    errs, devs, pins = parse(text)
    if not devs:
        return errs
    # --- allowlist / exact wiring / bodies / floating ---
    for name in devs:
        if name not in EXPECTED:
            errs.append(f"unknown/extra device {name} "
                        f"(seed or unreviewed contributor?)")
    for name, (d, g, s, b, model) in EXPECTED.items():
        v = devs.get(name)
        if not v:
            errs.append(f"missing {name}")
        elif (v["d"], v["g"], v["s"], v["b"], v["model"]) != (d, g, s, b, model):
            errs.append(f"{name} wiring d={v['d']} g={v['g']} s={v['s']} "
                        f"b={v['b']} {v['model']} != d={d} g={g} s={s} "
                        f"b={b} {model}")
    nodes = {}
    for v in devs.values():
        for n in (v["d"], v["g"], v["s"], v["b"]):
            if n != "-":
                nodes[n] = nodes.get(n, 0) + 1
        if v["model"] == "pfet_03v3" and v["b"] != "vdd":
            errs.append(f"pfet body {v['b']} != vdd (junction risk)")
        if v["model"] == "nfet_03v3" and v["b"] != "vss":
            errs.append(f"nfet body {v['b']} != vss (junction risk)")
    for n, c in nodes.items():
        if c < 2 and n not in pins:
            errs.append(f"floating node {n} (incidence {c})")

    # --- KCL current direction ---
    # contributor: (device, 'in'|'out') wrt node; resistor = both.
    contrib = {n: [] for n in KCL_NODES}
    for name, v in devs.items():
        if name in CAPS:
            continue
        if v["model"] == "ppolyf_u_1k":
            for n in (v["d"], v["g"]):       # a, b terminals
                if n in contrib:
                    contrib[n] += [(name, "in"), (name, "out")]
        elif v["model"] == "pfet_03v3":      # current s -> d
            if v["s"] in contrib:
                contrib[v["s"]].append((name, "out"))
            if v["d"] in contrib:
                contrib[v["d"]].append((name, "in"))
        elif v["model"] == "nfet_03v3":      # current d -> s
            if v["d"] in contrib:
                contrib[v["d"]].append((name, "out"))
            if v["s"] in contrib:
                contrib[v["s"]].append((name, "in"))
    for n in KCL_NODES:
        dirs = {d for _, d in contrib[n]}
        if dirs != {"in", "out"}:
            errs.append(f"KCL impossible at {n}: contributors "
                        f"{contrib[n]} (need current in AND out)")

    # --- nb_trim_i: exactly mirror-out in, diode+pulldown out ---
    nb = sorted(contrib["nb_trim_i"])
    if nb != [("Xmp_out", "in"), ("Xnb_diode", "out"), ("Xpd_nb", "out")]:
        errs.append(f"nb_trim_i contributors {nb} != mirror-out/diode/"
                    f"pulldown only (seed shutoff violated)")

    # --- no circular servo: gate dependency audit ---
    gated = {}
    for name, v in devs.items():
        gated.setdefault(v["g"], set()).add(name)
    if gated.get("nb_trim_i", set()) != {"Xnb_diode"}:
        errs.append(f"circular bias: gated by nb_trim_i = "
                    f"{sorted(gated.get('nb_trim_i', []))}")
    if gated.get("pb_mir", set()) != {"Xmp_ref", "Xmp_out", "Xccomp"}:
        errs.append(f"pb_mir gates {sorted(gated.get('pb_mir', []))} "
                    f"!= mirror legs + comp cap")
    if gated.get("pb_tail", set()) != {"Xmp_bias_diode", "Xmp_tail",
                                       "Xmp_csload"}:
        errs.append(f"pb_tail gates {sorted(gated.get('pb_tail', []))} "
                    f"!= bias diode + tail + csload")

    # --- bias feed path pb_tail -> XRbias -> enable switch -> vss ---
    for name, why in [("Xmp_bias_diode", "bias diode"),
                      ("XRbias", "bias resistor feed"),
                      ("Xmn_bias_en", "bias enable switch"),
                      ("Xmp_tail", "high-side PMOS tail source")]:
        if name not in devs:
            errs.append(f"missing bias feed: {why} ({name})")

    # --- mirror-load diode side + feedback sign from wiring ---
    pair = {devs[n]["g"]: devs[n]["d"] for n in ("Xmp_inp", "Xmp_inn")
            if n in devs}
    mir = [devs[n] for n in ("Xmn_mir_d", "Xmn_mir_o") if n in devs]
    diode_nodes = [v["d"] for v in mir if v["d"] == v["g"]]
    if len(mir) != 2 or len(diode_nodes) != 1:
        errs.append(f"mirror load diode wrong: {len(mir)} devices, "
                    f"diode nodes {diode_nodes}")
    elif set(pair) == {"vref", "vx"}:
        if diode_nodes[0] != pair["vref"]:
            errs.append(f"wrong mirror diode: diode under "
                        f"{diode_nodes[0]}, must be under vref input "
                        f"({pair['vref']}); output under vx ({pair['vx']})")
        # sign chain: vx->nd_out, nd_out->pb_mir, pb_mir->vx
        s1 = -1 if diode_nodes[0] == pair["vref"] else +1
        cs = devs.get("Xmn_cs")
        s2 = -1 if cs and cs["model"] == "nfet_03v3" and \
            cs["d"] == "pb_mir" and cs["g"] == pair["vx"] else 0
        s3 = -1     # PMOS legs: pb_mir down -> I_ref up -> vx up
        if s1 * s2 * s3 != -1:
            errs.append(f"feedback sign positive/undefined: "
                        f"vx->nd_out {s1:+d} x nd_out->pb_mir {s2:+d} x "
                        f"pb_mir->vx {s3:+d} = {s1*s2*s3:+d}, need -1")
    # stage-1 output must not be pb_mir (compliance)
    for n in ("Xmp_inp", "Xmp_inn"):
        if n in devs and devs[n]["d"] == "pb_mir":
            errs.append(f"compliance: {n} drain = pb_mir (single-stage "
                        f"output above pair source node)")

    # --- ratios / geometry / resistors ---
    try:
        if wm(devs, "Xmp_out")[2] / wm(devs, "Xmp_ref")[2] != 4:
            errs.append("mirror leg ratio m_out/m_ref != 4")
        if wm(devs, "Xmp_ref")[:2] != wm(devs, "Xmp_out")[:2]:
            errs.append("mirror leg unit geometry mismatch")
        bias_m = {n: wm(devs, n)[2] for n in
                  ("Xmp_bias_diode", "Xmp_tail", "Xmp_csload")}
        if bias_m != {"Xmp_bias_diode": 8, "Xmp_tail": 4, "Xmp_csload": 1}:
            errs.append(f"bias ratio diode:tail:csload m={bias_m} != 8:4:1")
        if len({wm(devs, n)[:2] for n in bias_m}) != 1:
            errs.append("bias unit geometry mismatch")
        if wm(devs, "Xmp_inp") != wm(devs, "Xmp_inn"):
            errs.append("pair geometry mismatch")
        if wm(devs, "Xmn_mir_d") != wm(devs, "Xmn_mir_o"):
            errs.append("mirror load geometry mismatch")
        if wm(devs, "Xnb_diode") != (2.2, 7.9, 2):
            errs.append(f"diode geometry {wm(devs, 'Xnb_diode')} != "
                        f"Xref_sink (2.2,7.9,2)")
        for name, sq_want in [("XRset", 1187.5), ("XRbias", 1269.5)]:
            r = devs[name]["rest"]
            sq = float(re.search(r"r_length=([\d.]+)u", r).group(1)) / \
                float(re.search(r"r_width=([\d.]+)u", r).group(1))
            if abs(sq - sq_want) > 1e-9:
                errs.append(f"{name} squares {sq} != {sq_want}")
        if abs(1.216 / (1187.5 * 1000) * 1e6 - 1.024) > 1e-6:
            errs.append("I_ref != 1.024uA nominal")
    except (KeyError, AttributeError) as e:
        errs.append(f"geometry/ratio check failed: {e!r}")

    for lab in ("[U]", "NOT adopted", "0 sims", "dis_trim_b=0",
                "+-10%", "<=5%"):
        if lab not in text:
            errs.append(f"missing label {lab}")
    return errs


def drop(name, text=SRC):
    mut, n = re.subn(rf"(?m)^{name} .*\n", "", text)
    assert n == 1, name
    return mut


MUTATIONS = {
    # the four 027 false passes
    "r1_remove_Xmp_inp": drop("Xmp_inp"),
    "r2_remove_Xmp_inn": drop("Xmp_inn"),
    "r3_remove_Xmn_mir_d": drop("Xmn_mir_d"),
    "r4_remove_Xmn_mir_o": drop("Xmn_mir_o"),
    # original 027 tail topology: PMOS pair nt + NMOS tail to vss
    "r5_original_tail_topology": SRC.replace(
        "Xmp_tail nt pb_tail vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4",
        "Xmtail nt nb_trim_i vss vss nfet_03v3 w=2.2u l=7.9u m=1 par=1"),
    # mirror diode moved to vx (output) side
    "r6_wrong_mirror_diode": SRC.replace(
        "Xmn_mir_d nd_d nd_d vss vss", "Xmn_mir_d nd_out nd_out vss vss"
    ).replace("Xmn_mir_o nd_out nd_d vss vss", "Xmn_mir_o nd_d nd_out vss vss"),
    # feedback sign reversal: swap pair gates
    "r7_feedback_sign_reversal": SRC.replace(
        "Xmp_inp nd_d vref nt vdd", "Xmp_inp nd_d vx nt vdd"
    ).replace("Xmp_inn nd_out vx nt vdd", "Xmp_inn nd_out vref nt vdd"),
    # missing bias feed
    "r8_missing_bias_feed_Rbias": drop("XRbias"),
    "r9_missing_bias_diode": drop("Xmp_bias_diode"),
    "r10_remove_tail": drop("Xmp_tail"),
    "r11_remove_stage2_cs": drop("Xmn_cs"),
    "r12_single_stage_pb_mir": SRC.replace(
        "Xmp_inp nd_d vref nt vdd", "Xmp_inp pb_mir vref nt vdd"),
    "r13_pair_body_nt": SRC.replace(
        "Xmp_inp nd_d vref nt vdd", "Xmp_inp nd_d vref nt nt"),
    # original five 027 mutations, mapped (m2: seed deleted by design,
    # so reintroducing a seed into nb_trim_i is the failing case)
    "m1_remove_pulldown_nb": drop("Xpd_nb"),
    "m2_seed_into_nb_reintroduced": SRC.replace(
        ".ends trim_bias_gen028",
        "Xseed nb_trim_i en_b vdd vdd pfet_03v3 w=0.6u l=60u m=1 par=1\n"
        ".ends trim_bias_gen028"),
    "m3_mirror_m16_to_m8": SRC.replace(
        "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16",
        "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=8"),
    "m4_diode_geometry": SRC.replace(
        "Xnb_diode nb_trim_i nb_trim_i vss vss nfet_03v3 w=2.2u",
        "Xnb_diode nb_trim_i nb_trim_i vss vss nfet_03v3 w=4.4u"),
    "m5_ideal_source": SRC.replace(
        ".ends trim_bias_gen028",
        "Ifix vdd nb_trim_i 4.096u\n.ends trim_bias_gen028"),
}


def main():
    lines = ["Mission028 direction-aware checker (failure-first, 0 sims)"]
    ok = True
    for name, mut in MUTATIONS.items():
        assert mut != SRC, f"mutation {name} did not change netlist"
        e = check(mut)
        lines.append(f"{name}: {'REJECTED' if e else 'NOT REJECTED (FAIL)'}"
                     f" {e[:3]}")
        ok = ok and bool(e)
    e = check(SRC)
    _, devs, _ = parse(SRC)
    gate = sum(wm(devs, n)[0] * wm(devs, n)[1] * wm(devs, n)[2]
               for n, v in devs.items()
               if v["model"] in ("pfet_03v3", "nfet_03v3"))
    lines.append(f"valid_control: {'PASS' if not e else 'FAIL ' + str(e)}"
                 f" devices={len(devs)} gate_area={gate:.2f}um2")
    ok = ok and not e
    lines.append("ALL PASS" if ok else "FAIL")
    out = "\n".join(lines) + "\n"
    (HERE / "checker028_output.txt").write_text(out)
    print(out, end="")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
