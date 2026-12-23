#!/usr/bin/env python3
"""Mission027 part3 power+bias arithmetic (offline, 0 sims, no push/zip).

Reproduces mission025/026 nominal trim power accounting at Vdd=3.6V [M decks],
the Gate2 60uW screen margin, deviation/sensitivity budgets, extractor
supply sign/window trace (file-derived constants), +14-0 separate screen,
and product accounting with the trim_bias_variant.spice generator estimate.
Labels: [M] file/measured [E] estimate [P] proposal [U] unknown.
No simulator invoked. Writes power027_output.txt + power027_summary.json.
"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]                      # recovery/
METER = REC.parent                         # meter/
VDD = 3.6                                  # [M] integrated decks Vdd vdd 0 3.6
UNIT_UA = 0.256                            # [P] mission025 unit source
N_UNITS = 31
REF_UA = 4.096                             # [P] 16 x 256nA contract
SCREEN_UW = 60.0                           # [M] mission026 Gate2 screen5

def uw(ua): return ua * VDD

# --- verify deck facts from files [M] ---
decks = sorted((REC / "mission026/circuit").glob("integrated_*.spice"))
assert len(decks) == 4, decks
deck_facts = {}
for d in decks:
    t = d.read_text()
    assert "Vdd vdd 0 3.6" in t
    assert "Inb_trim_fixture vdd nb_trim_i 4.096u" in t
    assert "Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared" in t
    assert "i(vdd)" in t.split("write ")[-1]          # raw saves supply current
    assert ".tran 0.5n 1.46484e-05" in t
    deck_facts[d.name] = {"vdd_V": 3.6, "fixture_uA": 4.096,
                          "tran_stop_us": 14.6484, "saves_i_vdd": True}
gate = json.loads((REC / "mission026/experiment/gate_plan.json").read_text())
pe = gate["power_expectations_uw"]
assert gate["gate2_screens"]["power_code0_minus_notrim_prior_uw_max"] == 60.0
assert gate["gate2_screens"]["power_code14_minus_code0_uw_max"] == 10.0

# --- core reproduction [P nominal currents, exact arithmetic] ---
bank_ua = N_UNITS * UNIT_UA                       # 7.936
bank_uw = uw(bank_ua)                             # 28.5696
ref_uw = uw(REF_UA)                               # 14.7456 shared ref branch
fixture_ua, fixture_uw = REF_UA, uw(REF_UA)       # 4.096 / 14.7456 ideal fixture
raw_ua = bank_ua + REF_UA + fixture_ua            # 16.128 deck-as-built delta
raw_uw = uw(raw_ua)                               # 58.0608
excl_uw = uw(bank_ua + REF_UA)                    # 43.3152 excl fixture (NOT deck observable)
margin_uw = SCREEN_UW - raw_uw                    # 1.9392
assert abs(bank_ua - 7.936) < 1e-12 and abs(bank_uw - 28.5696) < 1e-9
assert abs(ref_uw - 14.7456) < 1e-9 and abs(fixture_uw - 14.7456) < 1e-9
assert abs(raw_ua - 16.128) < 1e-12 and abs(raw_uw - 58.0608) < 1e-9
assert abs(excl_uw - 43.3152) < 1e-9 and abs(margin_uw - 1.9392) < 1e-9
# cross-check vs mission026 gate_plan.json [M]
assert abs(pe["bank_uw_per_ota"] - bank_uw) < 1e-9
assert abs(pe["per_deck_code0_vs_notrim_prior_uw_if_ref_in_deck"] - excl_uw) < 1e-9

# --- deviation consuming margin ---
dev_ua = margin_uw / VDD                          # 0.538667 uA
dev = {
    "margin_uW": round(margin_uw, 4),
    "margin_uA_at_3p6V": round(dev_ua, 6),
    "margin_pct_of_screen": round(100 * margin_uw / SCREEN_UW, 3),
    "margin_pct_of_raw_nominal": round(100 * margin_uw / raw_uw, 3),
    "equiv_unit_current_rise_pct_if_bank_only": round(100 * dev_ua / bank_ua, 3),
    "equiv_pct_if_ref_plus_fixture_only": round(100 * dev_ua / (2 * REF_UA), 3),
    "equiv_nA_per_unit_if_31_units": round(1000 * dev_ua / N_UNITS, 2),
}
# lambda systematic [E mission025 A2: unit ~+5% high, lambda~0.03/V assumed U]
lam_bank_uw = uw(bank_ua * 1.05)
lam_raw_uw = lam_bank_uw + ref_uw + fixture_uw   # ref/fixture held nominal here
# +5% sensitivity on each boundary
sens = {
    "raw_plus5pct_uW": round(raw_uw * 1.05, 4),
    "raw_plus5pct_vs_screen_uW": round(raw_uw * 1.05 - SCREEN_UW, 4),
    "excl_fixture_plus5pct_uW": round(excl_uw * 1.05, 4),
    "bank_only_plus5pct_raw_uW": round(lam_raw_uw, 4),
    "bank_only_plus5pct_margin_left_uW": round(SCREEN_UW - lam_raw_uw, 4),
    "all_currents_plus3p34pct_consumes_margin": True,
}
assert sens["raw_plus5pct_uW"] > SCREEN_UW        # 60.9638 FAIL
assert 0 < sens["bank_only_plus5pct_margin_left_uW"] < margin_uw

# --- +14 minus 0: SEPARATE screen (<=10uW), bank delta zero by steering ---
sink14_na = 14 * 16.0                             # [P] 224nA output sink
p14_0 = {"bank_delta_uA": 0.0, "sink_nA": sink14_na,
         "sink_uW": round(uw(sink14_na / 1000), 4),   # 0.8064
         "screen_uW": 10.0, "note": "separate from code0-vs-prior 60uW screen; "
         "fixture/ref/bank cancel in +14-0, so it cannot validate them"}

# --- extractor supply sign/window trace [M files] ---
# mission016/chopper/scripts/run016.py chop_extract: m=(t>4T)&(t<11T),
# T=H_NS=1220.7031ns; idd_tran_mean_uA = -mean(i(vdd))*1e6 (ngspice i(vdd)
# is negative when sourcing); autonomy015 run015.py power_tran_mW =
# idd_uA*vdd/1000. Prior nominal ff125 271.49uA/0.9774mW, ffm40
# 271.60uA/0.9778mW [M autonomy015 results.json]. mission020 D extractor
# has NO power output [M extractor020.py] -- power definition must be
# frozen separately before Gate2, not assumed from D extractor.
extractor = {
    "source": "mission016/chopper/scripts/run016.py chop_extract + "
              "autonomy015/circuit/scripts/run015.py power_tran_mW",
    "sign": "idd_uA = -mean(i(vdd))*1e6 (source current positive)",
    "window": "t in (4T, 11T), T=1220.7031ns => 4.8828..13.4277us, "
              "7 cycles, sample-mean (not time-weighted integral) [M code]",
    "deck_tran": "0..14.6484us, 0.5n max step [M decks]; window inside tran",
    "prior_ff125_uA_mW": [271.49, 0.9774], "prior_ffm40_uA_mW": [271.60, 0.9778],
    "caveats": ["sample-mean weights dense-timestep regions; identical "
                "window/sign for prior and Gate2 rows is mandatory",
                "OP print i(vdd) in deck is not the tran power observable",
                "control sources (97 ideal Vs) draw no vdd current in deck; "
                "decoder/register power absent [U product]",
                "ideal bias sources Ipb/Inb/Ipb_t/Inb_f in parent deck: "
                "their vdd currents are inside i(vdd) [M deck]; delta vs "
                "prior cancels them only if unchanged"],
}

# --- bandgap trace + generator product accounting ---
# [M] meter/adc/bandgap.spice + BANDGAP_LP_RESULTS.md (see README/spice hdr)
ptat = {  # direct PTAT tap tempco [E T-absolute, ref 25C=298.15K]
    "minus40C_pct": round(100 * (233.15 / 298.15 - 1), 1),
    "plus125C_pct": round(100 * (398.15 / 298.15 - 1), 1),
    "measured_ibp_uA": {"minus40C_tt": 9.45, "plus85C_tt": 14.23,
                        "ss_25C": 9.96, "ff_25C": 14.98, "target": 12.0},
    "verdict": "direct PTAT tap FAILS <=5% temp contract [E from M]",
}
gen_ua_lo, gen_ua_hi = 1.024 + 4.096 + 2.048 + 0.05, 1.024 + 4.096 + 2.048 + 0.40
product = {  # [E/U] trim subsystem, shared ref+generator once
    "generator_uA_range": [round(gen_ua_lo, 3), round(gen_ua_hi, 3)],
    "generator_uW_range": [round(uw(gen_ua_lo), 2), round(uw(gen_ua_hi), 2)],
    "one_ota_total_uW_range": [round(excl_uw + uw(gen_ua_lo), 2),
                               round(excl_uw + uw(gen_ua_hi), 2)],
    "x3_ota_total_uW_range": [round(3 * bank_uw + ref_uw + uw(gen_ua_lo), 2),
                              round(3 * bank_uw + ref_uw + uw(gen_ua_hi), 2)],
    "x6_ota_total_uW_range": [round(6 * bank_uw + ref_uw + uw(gen_ua_lo), 2),
                              round(6 * bank_uw + ref_uw + uw(gen_ua_hi), 2)],
    "note": "fixture is NOT product: excl-fixture 43.3152 assumes generator "
            "free/external. Product replaces fixture (14.7456uW) with real "
            "generator (~26-27.2uW [E/U]); bandgap core itself already "
            "powered for ADC [M], not incremental here; decoder [U] excl.",
}
contract = {"ref_uA": 4.096, "abs_tol_pct": 10, "temp_max_pct": 5,
            "temp_range_C": [-40, 125], "verification": "[U] 0 sims",
            "abs_accuracy_risk": "Rset corner ~-17/+25% [E from M ibp] "
            "exceeds +-10% without trim/re-derivation [U]"}

summary = {
    "mission": "027 part3 power+bias, offline 0 sims, no push/zip",
    "vdd_V": VDD, "deck_facts": deck_facts,
    "bank_uA_per_ota": bank_ua, "bank_uW_per_ota": round(bank_uw, 4),
    "shared_ref_uA": REF_UA, "shared_ref_uW": round(ref_uw, 4),
    "fixture_uA": fixture_ua, "fixture_uW": round(fixture_uw, 4),
    "raw_deck_delta_uA": raw_ua, "raw_deck_delta_uW": round(raw_uw, 4),
    "excl_fixture_uW": round(excl_uw, 4),
    "screen_code0_vs_prior_uW": SCREEN_UW, "deviation_budget": dev,
    "sensitivity_plus5pct": sens, "code14_minus_code0": p14_0,
    "extractor_trace": extractor, "ptat_tap": ptat,
    "product_accounting_EU": product, "contract_preserved": contract,
    "rules": ["no retrospective subtraction: raw deck delta incl. fixture "
              "is the Gate2 observable; 43.3152 may not be substituted "
              "after seeing raw exceed/approach screen",
              "fixture not product; generator power must be added for "
              "product accounting, not assumed zero",
              "+14-0 is a separate <=10uW screen, cancels bank/ref/fixture"],
}
(HERE / "power027_summary.json").write_text(json.dumps(summary, indent=1) + "\n")

lines = [
 "Mission027 part3 power+bias -- power027.py output (offline, 0 sims)",
 f"Vdd={VDD}V [M decks x4 verified: fixture, Xtrimref, i(vdd) saved, tran 14.6484us]",
 f"bank/OTA        {bank_ua:.3f} uA  {bank_uw:.4f} uW  (31x256nA, code-independent [P])",
 f"shared ref      {REF_UA:.3f} uA  {ref_uw:.4f} uW  (Xref_p->Xref_sink branch)",
 f"ideal fixture   {fixture_ua:.3f} uA  {fixture_uw:.4f} uW  (INELIGIBLE, not product)",
 f"RAW deck delta  {raw_ua:.3f} uA  {raw_uw:.4f} uW  (bank+ref+fixture = Gate2 observable)",
 f"excl fixture    {bank_ua+REF_UA:.3f} uA  {excl_uw:.4f} uW  (bank+ref only; NOT deck observable,",
 "                 assumes generator free/external -- no retrospective subtraction)",
 f"screen code0-prior <= {SCREEN_UW:.0f} uW [M026]; margin = {margin_uw:.4f} uW "
 f"= {dev_ua:.6f} uA = {dev['margin_pct_of_raw_nominal']}% of raw nominal",
 f"deviation consuming margin: +{dev['equiv_nA_per_unit_if_31_units']}nA/unit (bank only, "
 f"+{dev['equiv_unit_current_rise_pct_if_bank_only']}%), or +{dev['margin_pct_of_raw_nominal']}% all currents",
 f"+5% sensitivity: raw {sens['raw_plus5pct_uW']} uW (FAIL screen by "
 f"{sens['raw_plus5pct_vs_screen_uW']} uW); excl-fixture {sens['excl_fixture_plus5pct_uW']} uW; "
 f"bank-only +5% (lambda [E/U]) raw {sens['bank_only_plus5pct_raw_uW']} uW, "
 f"margin left {sens['bank_only_plus5pct_margin_left_uW']} uW",
 f"+14-0 SEPARATE: bank delta 0, sink {sink14_na:.0f}nA = {p14_0['sink_uW']} uW vs <=10uW screen; "
 "cancels bank/ref/fixture, validates none of them",
 f"extractor [M]: {extractor['sign']}; window {extractor['window']}",
 f"prior ff125 {extractor['prior_ff125_uA_mW']} uA/mW, ffm40 {extractor['prior_ffm40_uA_mW']} [M015]",
 f"PTAT tap tempco [E]: {ptat['minus40C_pct']}% @-40C, {ptat['plus125C_pct']}% @125C vs 25C "
 "-- FAILS <=5% contract; measured ibp [M] in json",
 f"product [E/U]: generator {product['generator_uW_range']} uW shared; "
 f"1-OTA trim total {product['one_ota_total_uW_range']} uW; x3 {product['x3_ota_total_uW_range']}; "
 f"x6 {product['x6_ota_total_uW_range']} (decoder excl [U])",
 "contract preserved [P/U]: 4.096uA +-10% abs, |dI/I|<=5% -40..125C; "
 "Rset corner risk [E/U] in json; 0 sims, nothing qualified",
 "ALL ASSERTIONS PASS",
]
out = "\n".join(lines) + "\n"
(HERE / "power027_output.txt").write_text(out)
print(out, end="")
