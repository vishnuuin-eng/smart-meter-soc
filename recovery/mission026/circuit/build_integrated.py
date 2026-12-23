#!/usr/bin/env python3
"""Mission026 part1: build integrated trim-DAC candidate decks (offline, 0 sims).

Copies FF hot/cold nominal parents, exposes ota_chop nd1c/nd2c pins,
inserts mission025 trim subcircuits verbatim, instantiates them with
explicit control voltage sources (external-decoder stand-in) at code 0
and +14, and adds a clearly-labelled IDEAL nb_trim_i fixture that is
INELIGIBLE for qualification (real shared generator is missing).
Writes only under mission026/circuit/. No simulator invocation.
"""
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent          # mission026/circuit
RECOVERY = HERE.parents[1]                       # recovery/
CAND = RECOVERY / "mission025/circuit/candidate_A_trim_dac.spice"
PARENTS = {
    "ff125": RECOVERY / "autonomy015/circuit/decks/core125_ff125_nom.spice",
    "ffm40": RECOVERY / "autonomy015/circuit/decks/core125_ffm40_nom.spice",
}
INPUTS = {
    "parent_ff125": PARENTS["ff125"],
    "parent_ffm40": PARENTS["ffm40"],
    "candidate_A_trim_dac": CAND,
    "mission025_integration_wrapper_patch":
        RECOVERY / "mission025/circuit/integration_wrapper_patch.spice",
    "mission025_check_trim_static":
        RECOVERY / "mission025/circuit/check_trim_static.py",
    "mission025_candidate_A_design":
        RECOVERY / "mission025/circuit/candidate_A_design.md",
    "mission025_candidates025_json":
        RECOVERY / "mission025/circuit/candidates025.json",
    "uploaded_check_trim_paths":
        Path.home() / "workspace/user/files/"
        "470E92F2-2539-4470-8D5C-1D8BD32D33E0-check_trim_paths.py",
}
CODES = {"code0": 0, "codep14": 14}
VHI = "3.6"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def decode(c: int):
    """Legal code -> dict of control bits (1=3.6V). k=0..30 thermometer."""
    assert -31 <= c <= 31
    sel = {}
    for k in range(31):
        sel[f"selL{k}"] = 1 if (c > 0 and k < c) else 0
        sel[f"selR{k}"] = 1 if (c < 0 and k < -c) else 0
        sel[f"selD{k}"] = 1 if k >= abs(c) else 0
    nL, nR, nD = max(c, 0), max(-c, 0), 31 - abs(c)
    return {"code": c, "nL": nL, "nR": nR, "nD": nD,
            "clampL": int(nL == 0), "clampR": int(nR == 0),
            "clampD": int(nD == 0), "dis_trim_b": 1, "en_trim": 1,
            "sel": sel,
            "bus_uA_nominal_P": {"L": nL * 0.256, "R": nR * 0.256,
                                 "D": nD * 0.256},
            "sink_nA_nominal_P": {"nd1c": nL * 16, "nd2c": nR * 16},
            "supply_uA_per_OTA_nominal_P": 7.936}


def special_states():
    zero = decode(0)
    invalid = dict(zero, code="INVALID", state="invalid_forced_zero",
                   note="valid/parity fail or out-of-range register: decoder "
                        "forces code 0, trim enabled (mission025 A6). "
                        "Until a valid load completes, RESET_DISABLED applies.")
    dis_sel = {f"sel{b}{k}": int(b == "D") for b in "LRD" for k in range(31)}
    disabled = {"code": "DISABLED", "state": "disabled_en_trim_0",
                "nL": 0, "nR": 0, "nD": 31, "clampL": 1, "clampR": 1,
                "clampD": 1, "dis_trim_b": 0, "en_trim": 0, "sel": dis_sel,
                "bus_uA_nominal_P": {"L": 0, "R": 0, "D": 0},
                "sink_nA_nominal_P": {"nd1c": 0, "nd2c": 0},
                "supply_uA_per_OTA_nominal_P": 0,
                "note": "Xref_off pulls pb_trim_p to vdd, PFET units off, "
                        "all buses clamped. Requires generator to pull "
                        "nb_trim_i to vss simultaneously [MISSING - see "
                        "nb_trim_i_trace.md]; ideal fixture cannot do this."}
    reset = dict(disabled, code="RESET", state="reset_power_on_before_valid_load",
                 note="Power-on/reset before valid code load: same control "
                      "vector as DISABLED (dis_trim_b=0, all clamps on, "
                      "selD all on). Conversions/relay must stay halted "
                      "until valid load + settle [P]. nb_trim_i pull-down "
                      "by real generator required [MISSING].")
    return [invalid, reset, disabled]


def trim_subckt_lines():
    """Verbatim .subckt..ends blocks from candidate file (comments dropped
    only outside blocks; device lines byte-identical)."""
    out, inside = [], False
    for line in CAND.read_text().splitlines():
        if line.startswith(".subckt trim_"):
            inside = True
        if inside:
            out.append(line)
        if inside and line.startswith(".ends trim_"):
            inside = False
    assert out[0].startswith(".subckt trim_ref_shared")
    assert sum(l.startswith(".subckt") for l in out) == 2
    return out


def control_lines(c: int):
    d = decode(c)
    lines = [f"* --- Mission026 controls: external decoder stand-in "
             f"(ideal voltage sources, NOT a transistor decoder), code {c:+d} ---"]
    for name in ("clampL", "clampR", "clampD", "dis_trim_b"):
        lines.append(f"V{name} {name} 0 {VHI if d[name] else '0'}")
    for b in "LRD":
        for k in range(31):
            lines.append(f"Vsel{b}{k} sel{b}{k} 0 "
                         f"{VHI if d['sel'][f'sel{b}{k}'] else '0'}")
    return lines


def integration_lines(c: int):
    sel = [f"sel{b}{k}" for b in "LRD" for k in range(31)]
    lines = [
        "* --- Mission026 trim integration (candidate, NOT adopted, 0 sims) ---",
        "* Pin map: trim_ref_shared(vdd vss pb_trim_p nb_trim_i dis_trim_b)",
        "*          trim_dac_ota(vdd vss nd1c nd2c pb_trim_p clampL clampR clampD",
        "*                        selL0..30 selR0..30 selD0..30); vss pin -> node 0.",
        "Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared",
        "Xtrim vdd 0 nd1c nd2c pb_trim_p clampL clampR clampD",
    ]
    for i in range(0, len(sel), 10):
        lines.append("+ " + " ".join(sel[i:i + 10]))
    lines.append("+ trim_dac_ota")
    lines += [
        "* --- IDEAL FIXTURE ONLY / INELIGIBLE FOR QUALIFICATION ---",
        "* nb_trim_i has NO real generator in either parent deck (see",
        "* nb_trim_i_trace.md). The two lines below are a separate ideal",
        "* fixture: 4.096uA ideal source into a diode replica of Xref_sink",
        "* (same geometry) so a future bounded sim could exercise the",
        "* reference at nominal current. It is NOT the shared bandgap",
        "* generator, has no disable pull-down, no tempco/process claim,",
        "* and must be replaced before any qualification/adoption claim.",
        "Inb_trim_fixture vdd nb_trim_i 4.096u",
        "Xnb_trim_fixture_diode nb_trim_i nb_trim_i 0 0 nfet_03v3 "
        "w=2.2u l=7.9u m=2 par=2",
        "* --- END IDEAL FIXTURE ---",
    ]
    lines += control_lines(c)
    return lines


def build(parent_key: str, code_key: str) -> Path:
    parent = PARENTS[parent_key]
    c = CODES[code_key]
    name = f"integrated_{parent_key}_{code_key}"
    out = HERE / f"{name}.spice"
    lines = parent.read_text().splitlines()
    new = []
    for i, line in enumerate(lines):
        if i == 0:
            new.append(name)
            new.append(f"* Mission026 part1 integrated candidate input: copy of "
                       f"{parent.name} + mission025 Candidate A trim DAC, "
                       f"code {c:+d}. Offline, 0 sims, NOT adopted, "
                       f"production NOT approved.")
            new.append(f"* Parent sha256 {sha(parent)}")
            new.append(f"* Candidate sha256 {sha(CAND)}")
            continue
        if line.startswith(".subckt ota_chop "):
            assert line.endswith("chbr chbr_b")
            new.append(line + " nd1c nd2c")
            continue
        if line.startswith(".ends ota_static"):
            new.append(line)
            new.append("* --- Mission025 trim subcircuits, verbatim device lines ---")
            new += trim_subckt_lines()
            continue
        if line.startswith("Xota "):
            assert line.endswith("ota_chop")
            new.append(line[:-len("ota_chop")] + "nd1c nd2c ota_chop")
            new += integration_lines(c)
            continue
        if line.startswith("write "):
            parts = line.split()
            parts[1] = str(HERE / f"{name}.raw")
            extra = ("v(nd1c) v(nd2c) v(pb_trim_p) v(nb_trim_i) "
                     "v(dis_trim_b) v(clampL) v(clampR) v(clampD) "
                     "v(xtrim.tr_busL) v(xtrim.tr_busR) v(xtrim.tr_busD)")
            new.append(" ".join(parts) + " " + extra)
            continue
        new.append(line)
    out.write_text("\n".join(new) + "\n")
    return out


def bits(sel, b):
    return "".join(str(sel[f"sel{b}{k}"]) for k in range(31))


def main():
    inputs = {k: {"path": str(p), "sha256": sha(p),
                  "bytes": p.stat().st_size,
                  "lines": len(p.read_text().splitlines())}
              for k, p in INPUTS.items()}
    (HERE / "inputs.json").write_text(json.dumps(
        {"mission": "026-part1-circuit", "sims_run": 0, "inputs": inputs},
        indent=2) + "\n")

    diffs = {}
    for pk in PARENTS:
        for ck, c in CODES.items():
            deck = build(pk, ck)
            parent_lines = PARENTS[pk].read_text().splitlines()
            deck_lines = deck.read_text().splitlines()
            ud = list(difflib.unified_diff(
                parent_lines, deck_lines,
                fromfile=PARENTS[pk].name, tofile=deck.name, lineterm=""))
            diffs[deck.name] = {
                "parent": PARENTS[pk].name, "parent_sha256": sha(PARENTS[pk]),
                "deck_sha256": sha(deck), "code": c,
                "parent_lines": len(parent_lines),
                "deck_lines": len(deck_lines),
                "added_lines": sum(1 for l in ud
                                   if l.startswith("+") and not l.startswith("+++")),
                "removed_lines": sum(1 for l in ud
                                     if l.startswith("-") and not l.startswith("---")),
                "intentional_changes": [
                    "title + provenance comments (parent/candidate sha256)",
                    "ota_chop pin list += nd1c nd2c (no device change)",
                    "trim_ref_shared + trim_dac_ota subcircuits inserted verbatim",
                    "Xota call += nd1c nd2c pin mapping",
                    "Xtrimref/Xtrim actual subcircuit calls (101-pin trim map)",
                    "ideal nb_trim_i fixture (2 lines, INELIGIBLE, separate)",
                    f"97 control voltage sources for code {c:+d} "
                    "(clampL/R/D, dis_trim_b, selL/R/D0..30)",
                    "write path -> mission026/circuit/*.raw + trim signals",
                ],
                "unified_diff": ud,
            }
            print(deck.name, diffs[deck.name]["deck_sha256"])
    (HERE / "diffs.json").write_text(json.dumps(
        {"mission": "026-part1-circuit", "sims_run": 0, "decks": diffs},
        indent=2) + "\n")

    legal = [decode(c) for c in range(-31, 32)]
    special = special_states()
    (HERE / "controls_all_codes.json").write_text(json.dumps({
        "mission": "026-part1-circuit", "sims_run": 0,
        "encoding": "sign+5-bit magnitude, thermometer k=0..30; "
                    "bit=1 means 3.6V, bit=0 means 0V; sel bitstrings "
                    "are k0 first (leftmost) to k30 last",
        "legal_codes": legal, "special_states": special}, indent=2) + "\n")

    md = ["# Mission026 controls — all legal codes + invalid/reset/disabled",
          "",
          "Offline, 0 sims. Bit=1 ⇒ 3.6 V, bit=0 ⇒ 0 V. sel bitstrings are",
          "k0 (leftmost) … k30. Currents nominal [P] (256 nA/unit source,",
          "16 nA/unit output), not measured. Decoder is external digital;",
          "in the 4 decks it is an ideal-voltage-source stand-in.",
          "",
          "| code | nL | nR | nD | clampL/R/D | dis_trim_b | selL k0..30 | "
          "selR k0..30 | selD k0..30 | sink nd1c/nd2c nA [P] |",
          "|---:|---:|---:|---:|:---:|---:|---|---|---|---:|"]
    for d in legal:
        md.append(f"| {d['code']:+d} | {d['nL']} | {d['nR']} | {d['nD']} | "
                  f"{d['clampL']}/{d['clampR']}/{d['clampD']} | "
                  f"{d['dis_trim_b']} | `{bits(d['sel'],'L')}` | "
                  f"`{bits(d['sel'],'R')}` | `{bits(d['sel'],'D')}` | "
                  f"{d['sink_nA_nominal_P']['nd1c']}/"
                  f"{d['sink_nA_nominal_P']['nd2c']} |")
    md += ["", "## Special states", "",
           "| state | clampL/R/D | dis_trim_b | selL | selR | selD | note |",
           "|---|:---:|---:|---|---|---|---|"]
    for d in special:
        md.append(f"| {d['code']} ({d['state']}) | "
                  f"{d['clampL']}/{d['clampR']}/{d['clampD']} | "
                  f"{d['dis_trim_b']} | `{bits(d['sel'],'L')}` | "
                  f"`{bits(d['sel'],'R')}` | `{bits(d['sel'],'D')}` | "
                  f"{d['note']} |")
    md += ["",
           "Interlocks [P]: exactly one of selLk/selRk/selDk high per k in "
           "every legal/invalid/reset/disabled vector above; clampX high "
           "iff 0 units steered to bus X, except DISABLED/RESET where all "
           "clamps are high with units off (pb_trim_p pulled to vdd) and "
           "selD high — clampD then holds the dummy bus at vss against "
           "leakage only. Code changes only with conversions halted "
           "(cal_mode); make-before-break sequencing is a decoder "
           "requirement [P/U], not represented by static vectors — the "
           "transient intermediate state is undefined here and must not "
           "be simulated as a legal code. -0 (sign=1,mag=0) must "
           "normalise to code 0 vector."]
    (HERE / "controls_all_codes.md").write_text("\n".join(md) + "\n")
    print("wrote inputs.json diffs.json controls_all_codes.json/.md")


if __name__ == "__main__":
    main()
