#!/usr/bin/env python3
"""Mission027 part4 launch-risk checker. OFFLINE, 0 sims, no simulator,
no writes outside stdout. Reads ONLY params027.json for constants/hashes.

Checks: (1) baseline/parent/integrated/mutation/extractor/builder byte-
identical hashes on disk; (2) nd1c/nd2c hierarchical-vs-top alias facts in
decks + extractor source, strict resolver on SYNTHETIC traces (missing /
duplicate / divergent-alias / top-only / swapped), legacy idx hazard demo;
(3) code->emitted clamp/selection voltages, titles, provenance, write
paths re-derived from mission026 builder code, every changed line between
code0/codep14 and hot/cold classified, synthetic unrelated changes
REJECTED in memory; (4) corrected power arithmetic; (5) allowed-diff
templates (write-path remap, Option B token removal + would-be hashes)
change exactly the permitted tokens; (6) 5 retained negative tests:
hashes + in-memory rejection predicates (mission026 checker itself was
rerun separately, ALL PASS, tree unchanged - recorded in params);
(7) generated PREREGISTRATION027.md/gate_plan027.json consistent with
params. Exit 0 iff all PASS. Gate0 PENDING / Gate1-2 HOLD is the
expected state, not a checker failure."""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # mission027/experiment
RECOVERY = HERE.parents[1]                       # recovery/
P = json.loads((HERE / "params027.json").read_text())
fails = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        fails.append(name)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lines(rel):
    return (RECOVERY / rel).read_text().splitlines()


# ---------- 1. byte-identical hashes ----------
for b in P["gate1_baselines"]:
    check(f"baseline #{b['n']} byte-identical {b['deck']}",
          sha(RECOVERY / b["deck"]) == b["sha256"], b["sha256"][:16] + "...")
for d in P["gate2_parents"] + P["gate2_decks"]:
    check(f"deck byte-identical {d['deck']}",
          sha(RECOVERY / d["deck"]) == d["sha256"], d["sha256"][:16] + "...")
for key in ("builder", "checker026", "extractor", "mission026_params"):
    check(f"{key} byte-identical {P['base'][key]}",
          sha(RECOVERY / P["base"][key]) == P["base"][key + "_sha256"],
          P["base"][key + "_sha256"][:16] + "...")

# ---------- 2. alias facts in decks + extractor ----------
def write_signals(ls):
    w = [l for l in ls if l.startswith("write ")]
    assert len(w) == 1, w
    return w[0].split()[1], w[0].split()[2:]

for b in P["gate1_baselines"]:
    ls = lines(b["deck"])
    path, sig = write_signals(ls)
    check(f"baseline #{b['n']} alias: hierarchical only, no top nd, abs write path",
          "v(xota.nd1c)" in sig and "v(xota.nd2c)" in sig
          and "v(nd1c)" not in sig and "v(nd2c)" not in sig
          and not any("nd1c nd2c" in l for l in ls if l.startswith(".subckt ota_chop"))
          and path.startswith("/"), path.rsplit("/", 1)[-1])

for d in P["gate2_decks"]:
    ls = lines(d["deck"])
    path, sig = write_signals(ls)
    sub = [l for l in ls if l.startswith(".subckt ota_chop")][0]
    xota = [l for l in ls if l.startswith("Xota ")][0]
    xi = next(i for i, l in enumerate(ls) if l.startswith("Xtrim "))
    xtrim = ls[xi] + " " + " ".join(
        l[2:] for l in ls[xi + 1:] if l.startswith("+ "))
    check(f"gate2 #{d['n']} alias: pins+Xota+Xtrim map nd1c/nd2c, write has BOTH forms",
          sub.endswith("chbr chbr_b nd1c nd2c")
          and xota.endswith("chbr chbr_b nd1c nd2c ota_chop")
          and xtrim.startswith("Xtrim vdd 0 nd1c nd2c pb_trim_p")
          and all(s in sig for s in ("v(xota.nd1c)", "v(xota.nd2c)",
                                     "v(nd1c)", "v(nd2c)"))
          and path.startswith("/"), path.rsplit("/", 1)[-1])

ext = (RECOVERY / P["base"]["extractor"]).read_text()
check("extractor reads ONLY hierarchical nd1c/nd2c, idx last-wins construction",
      ext.count("v(xota.nd1c)") >= 3 and ext.count("v(xota.nd2c)") >= 3
      and "v(nd1c)" not in ext and "v(nd2c)" not in ext
      and "idx = {n:i for i,n in enumerate(names)}" in ext,
      f"xota.nd1c x{ext.count('v(xota.nd1c)')} xota.nd2c x{ext.count('v(xota.nd2c)')}")

# strict resolver on synthetic traces (no sim): names -> columns
CANON = P["alias_resolution"]["canonical"]      # v(xota.nd1c), v(xota.nd2c)
ALIAS = P["alias_resolution"]["top_alias"]      # v(nd1c), v(nd2c)

def strict_resolve(names, cols):
    """Return (ok, reason). Canonical exactly once; alias absent or
    value-identical; no fallback, no last-wins."""
    for c, a in zip(CANON, ALIAS):
        if names.count(c) == 0:
            return False, f"missing canonical {c} (no fallback to {a})"
        if names.count(c) > 1:
            return False, f"duplicate canonical {c} ambiguous (legacy idx last-wins)"
        if names.count(a) > 1:
            return False, f"duplicate alias {a} ambiguous"
        if a in names:
            cv, av = cols[names.index(c)], cols[names.index(a)]
            if len(cv) != len(av) or any(abs(x - y) > 1e-9 for x, y in zip(cv, av)):
                return False, f"divergent alias {a} != {c}"
    return True, "canonical resolved, alias absent/identical"

S1, S2 = [0.686, 0.687], [0.625, 0.626]   # distinct nd1/nd2 sentinels
synth = [
    ("canonical only", CANON, [S1, S2], True),
    ("both forms identical", CANON + ALIAS, [S1, S2, S1, S2], True),
    ("top alias only (missing canonical)", ALIAS, [S1, S2], False),
    ("neither form", ["v(out)"], [[1.65, 1.65]], False),
    ("duplicate canonical nd1c", CANON + [CANON[0]], [S1, S2, S1], False),
    ("divergent alias nd1c", CANON + ALIAS, [S1, S2, S2, S2], False),
    ("swapped alias nd1<->nd2", CANON + ALIAS, [S1, S2, S2, S1], False),
    ("missing nd2c canonical only", [CANON[0], ALIAS[1]], [S1, S2], False),
]
for name, names, cols, want in synth:
    ok, why = strict_resolve(names, cols)
    check(f"synthetic trace: {name} -> {'accept' if want else 'REJECT'}",
          ok == want, why)
# legacy hazard demo (replica of the one idx line, labelled as such)
legacy = {n: i for i, n in enumerate(CANON + [CANON[0]])}
check("legacy idx hazard demo: duplicate canonical silently last-wins (replica)",
      legacy[CANON[0]] == 2, f"idx[{CANON[0]}]={legacy[CANON[0]]} of 0,2")
try:
    _ = {n: i for i, n in enumerate(ALIAS)}[CANON[0]]
    check("legacy idx hazard demo: missing canonical KeyError (replica)", False)
except KeyError:
    check("legacy idx hazard demo: missing canonical KeyError (replica)", True,
          "invalid trace consumes launch, zero retries")

# ---------- 3. code -> controls / titles / write paths ----------
spec = importlib.util.spec_from_file_location(
    "build_integrated026", RECOVERY / P["base"]["builder"])
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)   # definitions only; main() not called
bsrc = (RECOVERY / P["base"]["builder"]).read_text()
check("builder templates: title/control/write generation present in code",
      'name = f"integrated_{parent_key}_{code_key}"' in bsrc
      and "def decode(c" in bsrc and "def control_lines(c" in bsrc
      and 'parts[1] = str(HERE / f"{name}.raw")' in bsrc)

DECK = {(d["corner"], d["code"]): d for d in P["gate2_decks"]}
for (corner, code), d in sorted(DECK.items()):
    ls = lines(d["deck"])
    title = d["deck"].rsplit("/", 1)[-1][:-len(".spice")]
    path, sig = write_signals(ls)
    emitted = [l for l in ls if re.match(r"V(clampL|clampR|clampD|dis_trim_b|sel[LRD]\d+) ", l)]
    generated = builder.control_lines(code)[1:]   # drop comment header
    check(f"{title}: 97 controls == builder.control_lines({code:+d}) exactly",
          len(emitted) == P["code_control_proof"]["controls_per_deck"] == 97
          and emitted == generated)
    check(f"{title}: no .param code; title/provenance/write-path generated forms",
          not any(l.startswith(".param") for l in ls)
          and ls[0] == title and f"code {code:+d}" in ls[1]
          and path.endswith(f"/mission026/circuit/{title}.raw"))

def classify_code_diff(ls0, ls14, corner):
    """Every differing line must be exact generated code0->codep14 change."""
    if len(ls0) != len(ls14):
        return False, "line count differs"
    gen0 = set(builder.control_lines(0)[1:])
    gen14 = set(builder.control_lines(14)[1:])
    changed = [(a, b) for a, b in zip(ls0, ls14) if a != b]
    for a, b in changed:
        if a in gen0 and b in gen14 and a.split()[0] == b.split()[0]:
            continue                                    # generated control
        if a == f"integrated_{corner}_code0" and b == f"integrated_{corner}_codep14":
            continue                                    # title
        if "code +0" in a and a.replace("code +0", "code +14") == b:
            continue                                    # provenance/controls comment
        if a.startswith("write ") and a.replace("_code0.raw", "_codep14.raw") == b:
            continue                                    # write filename token
        return False, f"unrelated change: {a!r} -> {b!r}"
    return True, f"{len(changed)} changed lines, all generated"

for corner in ("ff125", "ffm40"):
    ls0 = lines(DECK[(corner, 0)]["deck"])
    ls14 = lines(DECK[(corner, 14)]["deck"])
    ok, why = classify_code_diff(ls0, ls14, corner)
    # expected: title+provenance+controls-comment+clampL+selL0..13+selD0..13+write = 33
    check(f"{corner} code0->codep14 diff fully generated (33 lines)",
          ok and why.startswith("33 "), why)

def classify_corner_diff(lshot, lscold, codekey):
    if len(lshot) != len(lscold):
        return False, "line count differs"
    changed = [(a, b) for a, b in zip(lshot, lscold) if a != b]
    for a, b in changed:
        if a.replace("ff125", "ffm40") == b and any(
                k in a for k in ("integrated_", "core125_", "write ")):
            continue
        if a == f"* Parent sha256 {P['gate2_parents'][0]['sha256']}" and \
                b == f"* Parent sha256 {P['gate2_parents'][1]['sha256']}":
            continue
        if a == ".options temp=125" and b == ".options temp=-40":
            continue
        return False, f"unrelated corner change: {a!r} -> {b!r}"
    return True, f"{len(changed)} changed lines"

for code, codekey in ((0, "code0"), (14, "codep14")):
    ok, why = classify_corner_diff(lines(DECK[("ff125", code)]["deck"]),
                                   lines(DECK[("ffm40", code)]["deck"]), codekey)
    check(f"{codekey} hot->cold diff only title/provenance/temp/write", ok, why)

# synthetic unrelated changes must be REJECTED (in memory only)
base0 = lines(DECK[("ff125", 0)]["deck"])
base14 = lines(DECK[("ff125", 14)]["deck"])
def mutated(ls, old, new):
    out = [l.replace(old, new, 1) if old in l else l for l in ls]
    assert out != ls, old
    return out
negatives = [
    ("device width change", mutated(base14, "w=11.1803u l=4.4721u m=4",
                                    "w=12u l=4.4721u m=4")),
    ("selR0 flipped on", mutated(base14, "VselR0 selR0 0 0", "VselR0 selR0 0 3.6")),
    ("clampR flipped off", mutated(base14, "VclampR clampR 0 3.6", "VclampR clampR 0 0")),
    ("Vin level change", mutated(base14, "Vin vin 0 PWL(0 2.05", "Vin vin 0 PWL(0 2.15")),
    ("write signal dropped", mutated(base14, " v(xtrim.tr_busD)", "")),
    ("temp change", mutated(base14, ".options temp=125", ".options temp=100")),
]
for name, mut in negatives:
    ok, why = classify_code_diff(base0, mut, "ff125")
    check(f"synthetic unrelated change REJECTED: {name}", not ok, why[:90])

# ---------- 4. corrected power arithmetic ----------
pw = P["power_corrected"]
raw = (pw["bank_ua"] + pw["ref_branch_ua"] + pw["fixture_ua"]) * pw["vdd_v"]
check("power: (7.936+4.096+4.096)uA x 3.6V = 58.0608 uW raw",
      abs(raw - pw["raw_prediction_uw"]) < 1e-9
      and abs(pw["bank_ua"] - 31 * 0.256) < 1e-9, f"{raw:.4f} uW")
check("power: margin vs preserved 60 uW screen = 1.9392 uW (+3.34% breaches)",
      abs((pw["screen_uw_max"] - raw) - pw["margin_uw"]) < 1e-9
      and abs(pw["margin_uw"] / raw - pw["margin_frac_of_prediction"]) < 5e-5,
      f"margin {pw['margin_uw']} uW")
check("power: superseded 43.3152 = raw - fixture draw; code14 incr <=0.8064",
      abs((raw - pw["fixture_ua"] * pw["vdd_v"]) - pw["superseded_prediction_uw"]) < 1e-9
      and abs(14 * 0.016 * pw["vdd_v"] - pw["code14_minus_code0_expected_uw_max"]) < 1e-9)
# fixture + ref really in every Gate2 deck (rail draws exist as drawn)
for d in P["gate2_decks"]:
    ls = lines(d["deck"])
    check(f"#{d['n']} ref+fixture in-deck (Xtrimref + Inb_trim_fixture 4.096u)",
          any(l.startswith("Xtrimref vdd 0 pb_trim_p nb_trim_i") for l in ls)
          and "Inb_trim_fixture vdd nb_trim_i 4.096u" in ls)

# ---------- 5. allowed-diff templates ----------
for d in P["gate1_baselines"] + P["gate2_decks"]:
    ls = lines(d["deck"])
    path, sig = write_signals(ls)
    stem = d["deck"].rsplit("/", 1)[-1][:-len(".spice")]
    remapped = [l.replace(path, f"<attempt_dir>/{stem}.raw", 1)
                if l.startswith("write ") else l for l in ls]
    diff = [(a, b) for a, b in zip(ls, remapped) if a != b]
    check(f"write-path remap template #{d['n']}: exactly 1 line/1 token, signals same",
          len(diff) == 1 and diff[0][0].split()[2:] == diff[0][1].split()[2:])
for d in P["gate2_decks"]:
    text = (RECOVERY / d["deck"]).read_text()
    optb = text.replace(" v(nd1c) v(nd2c) v(pb_trim_p)", " v(pb_trim_p)")
    name = d["deck"].rsplit("/", 1)[-1]
    check(f"Option B would-be hash {name} (2 tokens, 1 line, deck NOT created)",
          hashlib.sha256(optb.encode()).hexdigest()
          == P["alias_resolution"]["optionB_would_be_sha256"][name]
          and sum(1 for a, b in zip(text.splitlines(), optb.splitlines()) if a != b) == 1)

# ---------- 6. retained negative tests ----------
base14_text = (RECOVERY / DECK[("ff125", 14)]["deck"]).read_text()
predicates = {
    "m1_swL0_busR": lambda t: "Xtr_swL0 tru0 selL0 tr_busR" in t,
    "m2_mirL_out_busR": lambda t: "Xtr_mirL_out nd1c tr_busR" in t,
    "m3_mirL_in_busR": lambda t: "Xtr_mirL_in tr_busL tr_busR" in t,
    "m4_swapped_nd1c_nd2c": lambda t: "Xtrim vdd 0 nd2c nd1c pb_trim_p" in t,
    "m5_missing_bias_driver": lambda t: "Inb_trim_fixture" not in t,
}
for m in P["negative_tests_retained"]:
    t = (RECOVERY / m["file"]).read_text()
    check(f"negative {m['id']}: hash frozen + defect present + differs from base",
          sha(RECOVERY / m["file"]) == m["sha256"] and predicates[m["id"]](t)
          and t != base14_text, m["verdict"])
print("INFO  mission026 checker rerun (separate, recorded in params): "
      + P["base"]["checker026_rerun_2026_12_23"])

# ---------- 7. generated docs consistent with params ----------
plan = json.loads((HERE / "gate_plan027.json").read_text())
md = (HERE / "PREREGISTRATION027.md").read_text()
check("gate_plan027.json: cap8, Gate0 pending, Gate1/2 HOLD, power raw/margin",
      plan["cap_launches_total"] == 8
      and "PENDING" in plan["gate0"]["status"]
      and "HOLD" in plan["gate1_gate2_status"]
      and plan["power_corrected"]["raw_prediction_uw"] == 58.0608
      and plan["power_corrected"]["margin_uw"] == 1.9392
      and len(plan["gate0"]["missing_evidence"]) == 9)
check("PREREGISTRATION027.md: key numbers/sign/stop present, no launch authorised",
      all(s in md for s in ("58.0608", "1.9392", "E_hot>0", "zero retries",
                            "no launch authorised", "Gate 0 — PENDING",
                            "-144.40", "487.78"))
      and all(b["sha256"] in md for b in P["gate1_baselines"]))
check("screens preserved vs mission026 params (no relaxation)",
      P["screens_gate2_preserved"]["power_code0_minus_notrim_prior_uw_max"] == 60.0
      and P["screens_gate2_preserved"]["abs_L0_uv_max"] == 20.0
      and P["screens_gate2_preserved"]["lsb_pass_uv"] == [14.0, 30.0]
      and P["cap_launches_total"] == 8)

print(f"RESULT: {'ALL PASS' if not fails else 'FAIL ' + str(fails)} "
      f"(static/synthetic, 0 sims, Gate0 PENDING, Gate1/2 HOLD cap8, "
      f"fixture INELIGIBLE, power raw 58.0608 margin 1.9392 uW)")
sys.exit(1 if fails else 0)
