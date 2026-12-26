#!/usr/bin/env python3
"""EVO-001 Stage C real analog pilot: GF180 folded-cascode OTA (ota_fc_v3)
phase-margin closure at ss/105C, CL=1pF.  Frozen specs (no relaxation):
gain>=60dB, UGB>=10MHz, PM>=45deg at ss105.  Baseline PM~33deg FAIL
(OTA_V3_RESULTS.md: PM 33-35deg known item).

Arm A (current method): uniform Ccomp grid 0,0.25,0.50,... pF, stop at
first pass.  Arm B (sensitivity-guided): baseline + 3 finite-difference
probes (Ccomp, input-pair m, Ibias), then secant interpolation on the
dominant lever (Ccomp) toward PM=47deg.  Identical budget: 12 AC sims
per arm, same deck/specs/corner.  Every sim is a real ngspice run;
counts/times measured.  CPA per aeic.cpa/1.0: human+licence unknown
=> CPA unknown (never 0); measured sim count/time reported separately.
Scoping disclosure: ~10 exploratory probe sims preceded this script to
choose the family/specs; they are not counted in either arm and the
algorithms below were predeclared before the counted runs.
"""
import hashlib, json, math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from evidence_adapter import (Gate, Record, AcceptanceManifest,
                              register_manifest, verify, sha256_bytes)
ADC = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/adc"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NG = "/home/hatch/workspace/tools/ngspice42/usr/bin/ngspice"
OTA = open(f"{ADC}/ota_fc_v3.spice").read()
BIAS = open(f"{ADC}/bias_gen.spice").read()
SPECS = {"gain_db": (60.0, None), "ugb_hz": (10e6, None), "pm_deg": (45.0, None)}
BUDGET = 12
os.makedirs(f"{HERE}/decks", exist_ok=True)
os.makedirs(f"{HERE}/raw", exist_ok=True)
_counter = [0]

def simulate(ccomp_pf, minput=12, ib_ua=12.0, corner="ss", temp=105, tag="x"):
    _counter[0] += 1
    ota = OTA.replace("m=12 par=12", f"m={minput} par={minput}")
    raw = f"{HERE}/raw/{tag}.raw"
    deck = f"""evo001 pilot {tag}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
{BIAS}
{ota}
Vdd vdd 0 3.3
Ipb pb_tail 0 {ib_ua}u
Inb 0 pb_fold {ib_ua}u
Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
Ccomp out 0 {ccomp_pf}p
.temp {temp}
.ac dec 20 1k 10g
.control
run
set filetype=ascii
write {raw} v(out) i(vdd)
.endc
.end
"""
    dpath = f"{HERE}/decks/{tag}.spice"
    open(dpath, "w").write(deck)
    t0 = time.time()
    r = subprocess.run([NG, "-b", dpath], capture_output=True, text=True, timeout=300)
    wall = time.time() - t0
    idd = None
    txt = open(raw).read(); toks = []
    for t in txt[txt.index("Values:") + 7:].split():
        for p in t.split(","):
            try: toks.append(float(p))
            except ValueError: pass
    rows = []
    for k in range(0, len(toks) - 6, 7):  # index, freq, vout, i(vdd) complex
        v = toks[k:k + 7]
        rows.append((v[1], complex(v[3], v[4])))
        if idd is None: idd = abs(complex(v[5], v[6]))
    gain = abs(min(rows, key=lambda x: abs(math.log10(x[0] / 1e4)))[1])
    ugb = pm = None
    for a, b in zip(rows, rows[1:]):
        if a[0] > 1e5 and abs(a[1]) >= 1 > abs(b[1]):
            t = math.log10(abs(a[1])) / (math.log10(abs(a[1])) - math.log10(abs(b[1])))
            ugb = 10 ** (math.log10(a[0]) + t * (math.log10(b[0]) - math.log10(a[0])))
            ph = math.degrees(math.atan2(a[1].imag, a[1].real))
            pm = 180 + ph if ph < 0 else ph - 180
            break
    res = {"tag": tag, "ccomp_pf": ccomp_pf, "minput": minput, "ib_ua": ib_ua,
           "corner": corner, "temp_c": temp,
           "gain_db": round(20 * math.log10(gain), 3),
           "ugb_hz": ugb, "pm_deg": round(pm, 3) if pm else None,
           "idd_a": idd, "wall_s": round(wall, 3),
           "deck_sha256": sha256_bytes(deck.encode()),
           "raw_sha256": sha256_bytes(open(raw, "rb").read())}
    res["pass_ss105_specs"] = bool(
        res["gain_db"] >= 60 and ugb and ugb >= 10e6 and pm and pm >= 45)
    return res

def arm_a():
    runs, t0 = [], time.time()
    c = 0.0
    while len(runs) < BUDGET:
        r = simulate(round(c, 3), tag=f"A{len(runs)}_c{c:.2f}")
        runs.append(r)
        if r["pass_ss105_specs"]:
            break
        c += 0.25
    return runs, time.time() - t0

def arm_b():
    runs, t0 = [], time.time()
    base = simulate(0.0, tag="B0_base"); runs.append(base)
    pc = simulate(0.5, tag="B1_ccomp"); runs.append(pc)
    pm_ = simulate(0.0, minput=8, tag="B2_minput"); runs.append(pm_)
    pi = simulate(0.0, ib_ua=8.0, tag="B3_ibias"); runs.append(pi)
    sens = {"dPM_dccomp_deg_per_pf": (pc["pm_deg"] - base["pm_deg"]) / 0.5,
            "dPM_dminput_deg": pm_["pm_deg"] - base["pm_deg"],
            "dPM_dibias_deg": pi["pm_deg"] - base["pm_deg"],
            "dUGB_dccomp_hz_per_pf": (pc["ugb_hz"] - base["ugb_hz"]) / 0.5}
    pts = [(0.0, base["pm_deg"]), (0.5, pc["pm_deg"])]
    while len(runs) < BUDGET:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        c = x2 + (47.0 - y2) * (x2 - x1) / (y2 - y1) if y2 != y1 else x2 + 0.25
        c = round(max(0.0, min(c, 4.0)), 3)
        r = simulate(c, tag=f"B{len(runs)}_secant{c}")
        runs.append(r); pts.append((c, r["pm_deg"]))
        if r["pass_ss105_specs"]:
            break
    return runs, time.time() - t0, sens

def main():
    a_runs, a_wall = arm_a()
    b_runs, b_wall, sens = arm_b()
    out = {"pilot": "GF180 ota_fc_v3 PM closure ss105 CL1pF",
           "specs_frozen": {k: {"lo": v[0], "hi": v[1]} for k, v in SPECS.items()},
           "budget_sims_per_arm": BUDGET,
           "sensitivities_B": sens, "arms": {}}
    for name, runs, wall in (("A_grid", a_runs, a_wall),
                             ("B_sensitivity", b_runs, b_wall)):
        winner = next((r for r in runs if r["pass_ss105_specs"]), None)
        verify_runs = []
        if winner:
            for corner, temp in (("typical", 27), ("ss", -40), ("ff", 105)):
                verify_runs.append(simulate(
                    winner["ccomp_pf"], winner["minput"], winner["ib_ua"],
                    corner, temp, tag=f"{name}_verify_{corner}{temp}"))
        out["arms"][name] = {
            "search_sims_measured": {"value": len(runs), "kind": "measured",
                                     "provenance": "pilot run counter"},
            "search_wall_s_measured": {"value": round(wall, 2), "kind": "measured",
                                       "provenance": "time.time around arm"},
            "valid_designs": 1 if winner else 0,
            "sims_to_first_valid": (runs.index(winner) + 1) if winner else None,
            "winner": winner, "runs": runs,
            "winner_corner_verification": verify_runs,
            "cpa": {"value": None, "kind": "unknown",
                    "reason": "human+licence cost unknown; aeic.cpa/1.0 forbids 0",
                    "partial_measured": "search sims + wall time above"}}
    # independent verification of arm B winner through corrected adapter
    w = out["arms"]["B_sensitivity"]["winner"]
    if w:
        deck_b = open(f"{HERE}/decks/{w['tag']}.spice", "rb").read()
        raw_b = open(f"{HERE}/raw/{w['tag']}.raw", "rb").read()
        prov = {"pdk": "gf180mcuD", "deck": w["tag"], "model": "sm141064 ss",
                "simulator": "ngspice42", "seed": "deterministic"}
        man = AcceptanceManifest(
            manifest_id="evo001-ota-pilot-ss105-v1",
            gates=(Gate("gain_db", "dB", lo=60, corners=("ss105",)),
                   Gate("ugb_hz", "Hz", lo=10e6, corners=("ss105",)),
                   Gate("pm_deg", "deg", lo=45, corners=("ss105",))),
            expected_artifacts=(("deck", sha256_bytes(deck_b)),
                                ("raw", sha256_bytes(raw_b))),
            topology_hash=sha256_bytes(OTA.encode()),
            expected_provenance=tuple(sorted(prov.items())))
        register_manifest(man)
        rec = Record("ota-pilot-B-winner", {"deck": deck_b, "raw": raw_b},
                     {"gain_db": {"ss105": (w["gain_db"], "dB")},
                      "ugb_hz": {"ss105": (w["ugb_hz"], "Hz")},
                      "pm_deg": {"ss105": (w["pm_deg"], "deg")}},
                     man, topology_hash=sha256_bytes(OTA.encode()),
                     provenance=prov)
        out["independent_verification_B_winner"] = verify(rec)
        out["manifest_digest"] = man.digest
    out["total_sims_measured"] = _counter[0]
    json.dump(out, open(f"{HERE}/pilot_results.json", "w"), indent=1)
    for name, arm in out["arms"].items():
        print(name, "sims", arm["search_sims_measured"]["value"],
              "wall", arm["search_wall_s_measured"]["value"],
              "winner", arm["winner"]["ccomp_pf"] if arm["winner"] else None,
              "PM", arm["winner"]["pm_deg"] if arm["winner"] else None,
              "UGB_MHz", round(arm["winner"]["ugb_hz"] / 1e6, 2) if arm["winner"] else None)
    print("verifier", out.get("independent_verification_B_winner", {}).get("verdict"))
    print("total sims", _counter[0])

if __name__ == "__main__":
    main()
