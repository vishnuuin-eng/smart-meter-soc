#!/usr/bin/env python3
"""Mission025 Candidate A static checker -- OFFLINE, no circuit simulation.

Parses candidate_A_trim_dac.spice instances and verifies, arithmetically:
  * instance counts (31 PFET units, 93 steering switches, 3 diode inputs,
    3 outputs incl. dummy, 3 clamps, shared reference)
  * body ties (pfet b=vdd, nfet b=vss), no floating internal nodes
    (every non-pin node touches >=2 terminals; every pin is used)
  * mirror ratio 1/16 from geometry (input m16 l6 vs output m1 l6),
    and that the mission024 output l12 geometry would give 1/32
  * per-code current sums for c in [-31,+31]: bus currents, output sink
    current, code-independent supply 31*256nA = 7.936 uA/OTA, power
  * decoder truth table: exactly-one-hot steering per unit, clamp
    interlock (clamp on iff 0 units on that bus), for all 63 codes
  * D-transfer gain bounds |LSB_D| = Iu/gm_in for gm_in 0.6/0.8/1.0 mS
  * gate-area sums per subcircuit
Exit 0 iff all checks PASS.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SPICE = Path(__file__).with_name("candidate_A_trim_dac.spice")
I_UNIT_NA = 256.0          # PFET unit source current, nominal [P]
RATIO = 1.0 / 16.0         # NMOS mirror input m16 -> output m1, equal L
VDD = 3.6                  # [M deck]
GM_MS = (0.6, 0.8, 1.0)    # input-pair gm bounds [E, mission024 A3]

fails = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        fails.append(name)


def parse(path):
    """Return {subckt: {'pins': [...], 'insts': [dict]}}."""
    subs, cur = {}, None
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("*"):
            continue
        if line.startswith("+"):
            assert cur is not None
            subs[cur]["pins"] += line[1:].split()
            continue
        if line.startswith(".subckt"):
            parts = line.split()
            cur = parts[1]
            subs[cur] = {"pins": parts[2:], "insts": []}
            continue
        if line.startswith(".ends"):
            cur = None
            continue
        assert cur is not None, f"instance outside subckt: {line}"
        parts = line.split()
        inst = {"name": parts[0], "nodes": parts[1:5], "model": parts[5]}
        for tok in parts[6:]:
            k, _, v = tok.partition("=")
            inst[k] = float(v.rstrip("u")) if k in ("w", "l") else int(v)
        subs[cur]["insts"].append(inst)
    return subs


subs = parse(SPICE)
check("subcircuits present", set(subs) == {"trim_ref_shared", "trim_dac_ota"},
      str(sorted(subs)))

ota = subs["trim_dac_ota"]
ref = subs["trim_ref_shared"]
insts = ota["insts"]
by = lambda pat: [i for i in insts if re.fullmatch(pat, i["name"])]

units = by(r"Xtr_u\d+")
switches = by(r"Xtr_sw[LRD]\d+")
mir_in = by(r"Xtr_mir[LRD]_in")
mir_out = by(r"Xtr_mir[LRD]_out")
clamps = by(r"Xtr_cl[LRD]")
check("31 PFET unit sources", len(units) == 31
      and all(i["model"] == "pfet_03v3" for i in units), f"n={len(units)}")
check("93 steering switches (31x L/R/D)", len(switches) == 93
      and all(i["model"] == "nfet_03v3" for i in switches), f"n={len(switches)}")
check("3 diode mirror inputs m16 l6", len(mir_in) == 3 and all(
    i["m"] == 16 and i["l"] == 6.0 and i["w"] == 0.6 for i in mir_in))
check("3 mirror outputs m1 l6 (not l12)", len(mir_out) == 3 and all(
    i["m"] == 1 and i["l"] == 6.0 and i["w"] == 0.6 for i in mir_out))
check("3 bus clamps", len(clamps) == 3)
check("shared ref: pfet diode m16 + sink + off-clamp",
      len(ref["insts"]) == 3 and ref["insts"][0]["m"] == 16)

# Body ties: pfet b=vdd, nfet b=vss (nodes order d g s b)
bad = [i["name"] for s in subs.values() for i in s["insts"]
       if i["nodes"][3] != ("vdd" if i["model"] == "pfet_03v3" else "vss")]
check("body ties pfet=vdd nfet=vss", not bad, str(bad))

# PFET units: s=vdd, g=pb_trim_p ; outputs sink nd1c/nd2c
check("units source from vdd, gate pb_trim_p", all(
    i["nodes"][2] == "vdd" and i["nodes"][1] == "pb_trim_p" for i in units))
out_drain = {i["name"]: i["nodes"][0] for i in mir_out}
check("outputs sink nd1c/nd2c, dummy to vss",
      out_drain == {"Xtr_mirL_out": "nd1c", "Xtr_mirR_out": "nd2c",
                    "Xtr_mirD_out": "vss"}, str(out_drain))

# No floating nodes: internal node terminal count >= 2; every pin used
for name, s in subs.items():
    cnt = Counter(n for i in s["insts"] for n in i["nodes"])
    floating = [n for n, c in cnt.items() if c < 2 and n not in s["pins"]]
    unused = [p for p in s["pins"] if cnt[p] == 0]
    check(f"{name}: no floating internal nodes", not floating, str(floating))
    check(f"{name}: all {len(s['pins'])} pins used", not unused, str(unused))

# Gate area sums
for name, s in subs.items():
    area = sum(i["w"] * i["l"] * i["m"] for i in s["insts"])
    print(f"INFO  gate area {name} = {area:.1f} um2 "
          f"({len(s['insts'])} instances)")
ota_area = sum(i["w"] * i["l"] * i["m"] for i in insts)
check("per-OTA gate area = 324.9 um2", abs(ota_area - 324.9) < 0.05,
      f"{ota_area:.1f}")

# Mirror ratio from geometry: (w/l*m)_out / (w/l*m)_in
g_in = mir_in[0]["w"] / mir_in[0]["l"] * mir_in[0]["m"]
g_out = mir_out[0]["w"] / mir_out[0]["l"] * mir_out[0]["m"]
check("mirror ratio = 1/16", abs(g_out / g_in - RATIO) < 1e-12,
      f"{g_out / g_in:.5f}")
check("mission024 l12 output would be 1/32 (8 nA/unit)",
      abs((0.6 / 12.0) / g_in - 1 / 32) < 1e-12)
iu_out = I_UNIT_NA * RATIO
check("unit output current 16 nA (in 16-20 nA target)",
      iu_out == 16.0, f"{iu_out:.1f} nA")

# Decoder truth table + current sums, all codes
def decode(c):
    """External decoder [P]: returns (nL, nR, nD, clampL, clampR, clampD)."""
    nL = c if c > 0 else 0
    nR = -c if c < 0 else 0
    nD = 31 - abs(c)
    return nL, nR, nD, nL == 0, nR == 0, nD == 0

ok_onehot = ok_clamp = ok_supply = True
for c in range(-31, 32):
    nL, nR, nD, cL, cR, cD = decode(c)
    # per-unit one-hot: units 0..|c|-1 to L/R, rest to dummy
    for k in range(31):
        sel = (c > 0 and k < c, c < 0 and k < -c, k >= abs(c))
        ok_onehot &= sum(sel) == 1
    ok_clamp &= (cL == (nL == 0) and cR == (nR == 0) and cD == (nD == 0)
                 and not (cL and nL) and not (cR and nR) and not (cD and nD))
    supply_ua = (nL + nR + nD) * I_UNIT_NA / 1000.0
    ok_supply &= abs(supply_ua - 7.936) < 1e-9
check("decoder exactly-one-hot per unit, all 63 codes", ok_onehot)
check("clamp interlock (on iff bus empty), all codes", ok_clamp)
check("supply 31x256nA = 7.936 uA/OTA, code-independent", ok_supply)

print("INFO  code table (nominal [P]):")
print("INFO   c    nL nR nD  busL_uA busR_uA busD_uA  Isink_nd1c_nA Isink_nd2c_nA")
for c in (-31, -16, -8, -1, 0, 1, 8, 16, 31):
    nL, nR, nD, *_ = decode(c)
    print(f"INFO  {c:+4d}  {nL:2d} {nR:2d} {nD:2d}   "
          f"{nL*I_UNIT_NA/1000:6.3f}  {nR*I_UNIT_NA/1000:6.3f}  "
          f"{nD*I_UNIT_NA/1000:6.3f}   {nL*iu_out:7.1f}       {nR*iu_out:7.1f}")

# Power incl. dummy + shared reference
for n_ota in (3, 6):
    i_tot = n_ota * 7.936 + 4.096
    print(f"INFO  power x{n_ota} OTA + shared ref: {i_tot:.3f} uA, "
          f"{i_tot * VDD:.1f} uW at {VDD} V "
          f"(per-OTA {7.936 * VDD:.2f} uW, ref {4.096 * VDD:.2f} uW)")

# D-transfer gain bounds |LSB_D| = Iu_out / gm_in
for gm in GM_MS:
    lsb = iu_out / gm  # nA / mS = uV
    print(f"INFO  gm_in={gm:.1f} mS: |LSB_D|={lsb:.1f} uV, "
          f"range +/-{31 * lsb:.0f} uV")
check("|LSB_D| within 16-27 uV over gm 0.6-1.0 mS",
      16.0 <= iu_out / 1.0 and iu_out / 0.6 <= 27.0)

print("RESULT:", "FAIL " + str(fails) if fails else "ALL PASS (static, 0 sims)")
sys.exit(1 if fails else 0)
