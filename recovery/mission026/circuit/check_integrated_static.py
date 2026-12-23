#!/usr/bin/env python3
"""Mission026 extended static checker -- OFFLINE, no simulator invocation.

Validates integrated hierarchy + controls in the 4 decks against the
autonomy015 FF parents and the mission025 candidate, validates
inputs.json / diffs.json / controls_all_codes.json, and reproduces
5 mutations (3 from uploaded check_trim_paths.py + swapped nd1c/nd2c
+ missing nb_trim_i bias driver), each of which must be rejected
individually. Mutated decks + mutation_results.json are preserved
under mutations/ and circuit/. Exit 0 iff all PASS.
"""
import difflib
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[1]
CAND = RECOVERY / "mission025/circuit/candidate_A_trim_dac.spice"
PARENTS = {"ff125": RECOVERY / "autonomy015/circuit/decks/core125_ff125_nom.spice",
           "ffm40": RECOVERY / "autonomy015/circuit/decks/core125_ffm40_nom.spice"}
DECKS = {(pk, ck): HERE / f"integrated_{pk}_{ck}.spice"
         for pk in PARENTS for ck in ("code0", "codep14")}
CODES = {"code0": 0, "codep14": 14}
TRIM_PINS = {
    "trim_ref_shared": "vdd vss pb_trim_p nb_trim_i dis_trim_b".split(),
    "trim_dac_ota": ("vdd vss nd1c nd2c pb_trim_p clampL clampR clampD".split()
                     + [f"sel{b}{k}" for b in "LRD" for k in range(31)]),
}
FIXTURE = ["Inb_trim_fixture vdd nb_trim_i 4.096u",
           "Xnb_trim_fixture_diode nb_trim_i nb_trim_i 0 0 nfet_03v3 "
           "w=2.2u l=7.9u m=2 par=2"]

fails = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        fails.append(name)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha(p):
    return sha_bytes(Path(p).read_bytes())


def logical_lines(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("*"):
            continue
        if line.startswith("+"):
            if not out:
                raise ValueError("orphan continuation")
            out[-1] += " " + line[1:].strip()
        else:
            out.append(line)
    return out


def parse(text):
    """Return (subckts{name:(pins,body_logical_lines)}, top_logical_lines)."""
    subs, top, cur = {}, [], None
    for line in logical_lines(text):
        w = line.split()
        if w[0] == ".subckt":
            if cur or w[1] in subs:
                raise ValueError(f"duplicate/nested subckt {w[1]}")
            cur = w[1]
            subs[cur] = (w[2:], [])
        elif w[0] == ".ends":
            if not cur or w[1:] != [cur]:
                raise ValueError(f"invalid .ends {line}")
            cur = None
        elif cur:
            subs[cur][1].append(line)
        else:
            top.append(line)
    if cur:
        raise ValueError(f"unclosed subckt {cur}")
    return subs, top


def decode(c):
    sel = {f"sel{b}{k}": int((b == "L" and c > 0 and k < c) or
                             (b == "R" and c < 0 and k < -c) or
                             (b == "D" and k >= abs(c)))
           for b in "LRD" for k in range(31)}
    n = {"L": max(c, 0), "R": max(-c, 0), "D": 31 - abs(c)}
    return sel, n


def expected_controls(c):
    sel, n = decode(c)
    exp = {f"Vclamp{b} clamp{b} 0 {'3.6' if n[b] == 0 else '0'}"
           for b in "LRD"}
    exp.add("Vdis_trim_b dis_trim_b 0 3.6")
    exp |= {f"V{name} {name} 0 {'3.6' if v else '0'}"
            for name, v in sel.items()}
    return exp


def validate_deck(text, parent_text, code, deck_name):
    """Raise ValueError with specific reason on any contract violation."""
    subs, top = parse(text)
    psubs, ptop = parse(parent_text)
    if set(subs) != {"bias_x", "ota_chop", "ota_static",
                     "trim_ref_shared", "trim_dac_ota"}:
        raise ValueError(f"subckt set mismatch {sorted(subs)}")
    # Parent subckts: bias_x/ota_static identical; ota_chop pins +nd1c nd2c,
    # body byte-identical logical lines (no device change).
    for name in ("bias_x", "ota_static"):
        if subs[name] != psubs[name]:
            raise ValueError(f"{name} changed vs parent")
    if subs["ota_chop"][0] != psubs["ota_chop"][0] + ["nd1c", "nd2c"]:
        raise ValueError(f"ota_chop pins mismatch {subs['ota_chop'][0]}")
    if subs["ota_chop"][1] != psubs["ota_chop"][1]:
        raise ValueError("ota_chop body changed vs parent")
    # Trim subckts: exact pins + verbatim candidate device lines.
    csubs, _ = parse(CAND.read_text())
    for name, pins in TRIM_PINS.items():
        if subs[name][0] != pins:
            raise ValueError(f"{name} pin mismatch {subs[name][0]}")
        exp = {l.split()[0]: l for l in csubs[name][1]}
        got = {l.split()[0]: l for l in subs[name][1]}
        if set(got) != set(exp):
            raise ValueError(f"{name} device set mismatch "
                             f"missing={sorted(set(exp)-set(got))} "
                             f"extra={sorted(set(got)-set(exp))}")
        for dev in exp:
            if got[dev] != exp[dev]:
                raise ValueError(f"{name} device {dev} mismatch: "
                                 f"expected '{exp[dev]}' got '{got[dev]}'")
    # Top level: parent lines preserved except title/Xota/write.
    kept = [l for l in ptop if not l.startswith("Xota ")
            and not l.startswith("write ") and l != ptop[0]]
    # ptop[0] is .include (title is not a logical line issue: parent title
    # is a bare word line); handle title explicitly below.
    title_parent = parent_text.splitlines()[0]
    kept = [l for l in ptop if l != title_parent
            and not l.startswith("Xota ") and not l.startswith("write ")]
    if text.splitlines()[0] != deck_name[:-len(".spice")]:
        raise ValueError(f"title mismatch {text.splitlines()[0]}")
    for needle in (f"Parent sha256 {sha_bytes(parent_text.encode())}",
                   f"Candidate sha256 {sha(CAND)}"):
        if needle not in text:
            raise ValueError(f"provenance hash missing: {needle}")
    sel_names = [f"sel{b}{k}" for b in "LRD" for k in range(31)]
    xtrim = ("Xtrim vdd 0 nd1c nd2c pb_trim_p clampL clampR clampD "
             + " ".join(sel_names) + " trim_dac_ota")
    xota = ("Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop "
            "chop_b chbr chbr_b nd1c nd2c ota_chop")
    xtrimref = "Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared"
    expected_added = {xota, xtrim, xtrimref, *FIXTURE,
                      *expected_controls(code)}
    counts = Counter(top)
    counts[deck_name[:-len(".spice")]] -= 1  # title line, checked above
    for line in kept:
        if counts[line] < 1:
            raise ValueError(f"parent top-level line missing: {line}")
        counts[line] -= 1
    # write line: mission026 raw path + original + trim signals
    writes = [l for l in top if l.startswith("write ")]
    if len(writes) != 1:
        raise ValueError(f"write line count {len(writes)}")
    w = writes[0]
    if f"mission026/circuit/{deck_name[:-6]}.raw" not in w:
        raise ValueError(f"write path not mission026: {w.split()[1]}")
    for sig in ("v(xota.nd1c)", "v(xota.nd2c)", "v(nd1c)", "v(nd2c)",
                "v(pb_trim_p)", "v(nb_trim_i)", "v(xtrim.tr_busL)",
                "v(xtrim.tr_busR)", "v(xtrim.tr_busD)"):
        if sig not in w:
            raise ValueError(f"write signal missing {sig}")
    counts[w] -= 1
    remaining = {l for l, n in counts.items() if n > 0}
    dupes = {l for l, n in counts.items() if n > 1}
    if dupes:
        raise ValueError(f"duplicate top-level lines {sorted(dupes)[:3]}")
    # Specific diagnostics before generic set compare.
    xtrim_lines = [l for l in top if l.startswith("Xtrim ")]
    if xtrim_lines != [xtrim]:
        raise ValueError(f"Xtrim pin mapping mismatch (nd1c/nd2c swapped "
                         f"or sel order wrong): expected '{xtrim}' "
                         f"got '{xtrim_lines}'")
    if [l for l in top if l.startswith("Xota ")] != [xota]:
        raise ValueError("Xota pin mapping mismatch")
    if [l for l in top if l.startswith("Xtrimref ")] != [xtrimref]:
        raise ValueError("Xtrimref pin mapping mismatch")
    for fx in FIXTURE:
        if fx not in top:
            raise ValueError(f"missing bias driver: ideal nb_trim_i fixture "
                             f"line absent '{fx}' (nb_trim_i undriven; real "
                             f"generator missing, fixture required+ineligible)")
    if "IDEAL FIXTURE ONLY / INELIGIBLE FOR QUALIFICATION" not in text:
        raise ValueError("ideal fixture ineligible label missing")
    if remaining != expected_added:
        raise ValueError(f"added top-level lines mismatch "
                         f"missing={sorted(expected_added-remaining)[:4]} "
                         f"extra={sorted(remaining-expected_added)[:4]}")
    # Controls semantics: one-hot + clamp interlock from actual sources.
    volts = {}
    for l in top:
        wds = l.split()
        if wds[0].startswith("Vsel") or wds[0].startswith("Vclamp") \
                or wds[0] == "Vdis_trim_b":
            volts[wds[1]] = wds[3]
    sel, n = decode(code)
    for k in range(31):
        hot = sum(volts[f"sel{b}{k}"] == "3.6" for b in "LRD")
        if hot != 1:
            raise ValueError(f"unit {k} not exactly-one-hot ({hot})")
    for b in "LRD":
        if (volts[f"clamp{b}"] == "3.6") != (n[b] == 0):
            raise ValueError(f"clamp{b} interlock violated at code {code}")
    # Bias-path node incidence (top level, excluding write line).
    body = [l for l in top if not l.startswith("write ")]
    for node, want in (("nd1c", 2), ("nd2c", 2), ("pb_trim_p", 2),
                       ("nb_trim_i", 3), ("dis_trim_b", 2)):
        got = sum(l.split().count(node) for l in body
                  if not l.startswith("Vsel"))
        # nb_trim_i: Xtrimref(1)+fixture I(1)+fixture diode d,g(2)=4 tokens
        want_tok = 4 if node == "nb_trim_i" else want
        if got != want_tok:
            raise ValueError(f"node {node} top-level token count {got} "
                             f"!= {want_tok}")
    return True


def main():
    # inputs.json hashes
    inputs = json.loads((HERE / "inputs.json").read_text())["inputs"]
    ok = all(sha(v["path"]) == v["sha256"] for v in inputs.values())
    check("inputs.json hashes match files", ok, f"{len(inputs)} inputs")

    # uploaded checker capture
    up = (HERE / "uploaded_checker_output.txt").read_text()
    check("uploaded checker capture PASS 3/3 + candidate sha",
          "PASS 3/3" in up and sha(CAND) in up)

    # 4 decks
    for (pk, ck), deck in sorted(DECKS.items()):
        try:
            validate_deck(deck.read_text(), PARENTS[pk].read_text(),
                          CODES[ck], deck.name)
            check(f"{deck.name} hierarchy+controls code {CODES[ck]:+d}",
                  True, f"sha256 {sha(deck)[:16]}...")
        except ValueError as e:
            check(f"{deck.name} hierarchy+controls", False, str(e))
    print("WARN  nb_trim_i driven only by labelled IDEAL FIXTURE in all "
          "4 decks: INELIGIBLE for qualification (real generator missing)")

    # diffs.json recompute
    diffs = json.loads((HERE / "diffs.json").read_text())["decks"]
    ok, detail = True, ""
    for (pk, ck), deck in sorted(DECKS.items()):
        d = diffs.get(deck.name, {})
        ud = list(difflib.unified_diff(
            PARENTS[pk].read_text().splitlines(),
            deck.read_text().splitlines(),
            fromfile=PARENTS[pk].name, tofile=deck.name, lineterm=""))
        if d.get("deck_sha256") != sha(deck) or d.get("unified_diff") != ud \
                or d.get("parent_sha256") != sha(PARENTS[pk]):
            ok, detail = False, deck.name
    check("diffs.json hashes + unified diffs recompute", ok, detail)

    # controls_all_codes.json: all 63 + special
    ctrl = json.loads((HERE / "controls_all_codes.json").read_text())
    ok = [d["code"] for d in ctrl["legal_codes"]] == list(range(-31, 32))
    for d in ctrl["legal_codes"]:
        sel, n = decode(d["code"])
        ok &= d["sel"] == sel and (d["nL"], d["nR"], d["nD"]) == \
            (n["L"], n["R"], n["D"])
        ok &= all(d[f"clamp{b}"] == int(n[b] == 0) for b in "LRD")
        ok &= d["dis_trim_b"] == 1
        ok &= all(sum(d["sel"][f"sel{b}{k}"] for b in "LRD") == 1
                  for k in range(31))
        ok &= d["sink_nA_nominal_P"] == {"nd1c": n["L"] * 16,
                                         "nd2c": n["R"] * 16}
    specials = {d["code"]: d for d in ctrl["special_states"]}
    ok &= set(specials) == {"INVALID", "RESET", "DISABLED"}
    if ok:
        inv = specials["INVALID"]
        ok &= inv["sel"] == decode(0)[0] and inv["dis_trim_b"] == 1
        for s in ("RESET", "DISABLED"):
            d = specials[s]
            ok &= d["dis_trim_b"] == 0 and d["clampL"] == d["clampR"] \
                == d["clampD"] == 1
            ok &= all(d["sel"][f"selD{k}"] == 1 and
                      d["sel"][f"selL{k}"] == d["sel"][f"selR{k}"] == 0
                      for k in range(31))
    check("controls_all_codes.json 63 legal + INVALID/RESET/DISABLED", ok)

    # Mutations, each individually on ff125 code+14 copy.
    base = DECKS[("ff125", "codep14")].read_text()
    parent = PARENTS["ff125"].read_text()
    muts = [
        ("m1_swL0_busR", "uploaded-1 steering switch to wrong bus",
         "Xtr_swL0 tru0 selL0 tr_busL vss",
         "Xtr_swL0 tru0 selL0 tr_busR vss"),
        ("m2_mirL_out_busR", "uploaded-2 mirror output gate wrong bus",
         "Xtr_mirL_out nd1c tr_busL vss",
         "Xtr_mirL_out nd1c tr_busR vss"),
        ("m3_mirL_in_busR", "uploaded-3 diode input gate wrong bus",
         "Xtr_mirL_in tr_busL tr_busL vss",
         "Xtr_mirL_in tr_busL tr_busR vss"),
        ("m4_swapped_nd1c_nd2c", "Xtrim nd1c/nd2c pins swapped",
         "Xtrim vdd 0 nd1c nd2c pb_trim_p",
         "Xtrim vdd 0 nd2c nd1c pb_trim_p"),
        ("m5_missing_bias_driver", "ideal nb_trim_i fixture removed",
         None, None),
    ]
    results = []
    print("INFO  mutation table (base integrated_ff125_codep14.spice):")
    for name, desc, before, after in muts:
        if before is None:
            text = base
            for fx in FIXTURE:
                assert text.count(fx) == 1, fx
                text = text.replace(fx + "\n", "")
            change = "removed: " + " ; ".join(FIXTURE)
        else:
            assert base.count(before) == 1, before
            text = base.replace(before, after)
            change = f"{before} -> {after}"
        lines = text.splitlines()
        lines.insert(1, f"* MUTATION {name}: {desc} (must be rejected)")
        text = "\n".join(lines) + "\n"
        mpath = HERE / "mutations" / f"mutation_{name}.spice"
        mpath.write_text(text)
        try:
            validate_deck(text, parent, 14, "integrated_ff125_codep14.spice")
            verdict, reason = "NOT_REJECTED", ""
        except ValueError as e:
            verdict, reason = "REJECTED", str(e)
        results.append({"mutation": name, "description": desc,
                        "change": change, "file": f"mutations/{mpath.name}",
                        "sha256": sha(mpath), "verdict": verdict,
                        "reason": reason})
        print(f"INFO  {name}: {verdict} -- {reason[:160]}")
        check(f"mutation {name} rejected individually",
              verdict == "REJECTED")
    (HERE / "mutation_results.json").write_text(json.dumps(
        {"mission": "026-part1-circuit", "sims_run": 0,
         "base_deck": "integrated_ff125_codep14.spice",
         "base_sha256": sha(DECKS[("ff125", "codep14")]),
         "mutations": results}, indent=2) + "\n")

    print("RESULT:", "FAIL " + str(fails) if fails
          else "ALL PASS (static, 0 sims, fixture INELIGIBLE)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
