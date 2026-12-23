#!/usr/bin/env python3
"""Mission028 power sensitivity (offline, stdlib, 0 sims). Base mission027/power_bias.
Screen: code0-vs-prior raw deck delta <=60 uW, fixture included, no retrospective
subtraction. Fixture is ineligible/not product; decoder power [U] excluded."""
import json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
VDD = 3.6
bank = 7.936 * VDD      # 28.5696 uW, 31x256nA code-independent [P]
ref = 4.096 * VDD       # 14.7456 uW shared ref branch
fixture = 4.096 * VDD   # 14.7456 uW ideal fixture, ineligible
screen = 60.0
rows = [
    ("nominal (bank+ref+fixture)", bank + ref + fixture),
    ("bank +5% only", bank * 1.05 + ref + fixture),
    ("bank+ref +5%, fixture fixed", (bank + ref) * 1.05 + fixture),
    ("all +5% (bank+ref+fixture)", (bank + ref + fixture) * 1.05),
]
expected = [(58.0608, 1.9392), (59.48928, 0.51072), (60.22656, -0.22656), (60.96384, -0.96384)]
out = []
for (name, total), (exp_total, exp_margin) in zip(rows, expected):
    margin = screen - total
    assert round(total, 5) == exp_total and round(margin, 5) == exp_margin, (name, total, margin)
    out.append(dict(case=name, total_uW=round(total, 5), margin_vs_60uW=round(margin, 5),
                    verdict="PASS screen" if margin >= 0 else "FAIL screen"))
# breakevens: rise that exactly consumes the 1.9392 uW nominal margin
be_bank_ref = (screen - fixture) / (bank + ref) - 1   # fixture fixed
be_all = screen / (bank + ref + fixture) - 1
be_bank = (screen - ref - fixture) / bank - 1
assert round(be_bank_ref * 100, 3) == 4.477
assert round(be_all * 100, 2) == 3.34 and round(be_bank * 100, 3) == 6.788
summary = dict(sims_run=0, vdd_V=VDD, screen_uW=screen,
    components_uW=dict(bank=bank, shared_ref=ref, ideal_fixture_ineligible=fixture),
    table=out,
    breakeven_pct=dict(bank_plus_ref_fixture_fixed=round(be_bank_ref * 100, 3),
                       all_currents=round(be_all * 100, 3), bank_only=round(be_bank * 100, 3)),
    rules=["raw deck delta incl. fixture is the observable; excl-fixture 43.3152 uW may not be substituted retrospectively",
           "fixture not product: real generator power must be added for product accounting (mission027 [E/U] 25.98-27.24 uW shared), not assumed zero",
           "+14-0 separate <=10 uW screen (sink 224nA = 0.8064 uW) cancels bank/ref/fixture and validates none of them",
           "decoder/register power absent from deck [U]; 0 sims, nothing qualified"])
(HERE / "power028_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
lines = ["Mission028 power sensitivity (offline, 0 sims) -- screen code0-vs-prior <=60 uW incl. fixture",
         f"bank {bank:.4f} + ref {ref:.4f} + fixture {fixture:.4f} uW at {VDD}V"]
lines += [f"{r['case']}: {r['total_uW']:.5f} uW margin {r['margin_vs_60uW']:+.5f} {r['verdict']}" for r in out]
lines += [f"breakeven rise consuming margin: bank+ref (fixture fixed) {be_bank_ref*100:.3f}%; all currents {be_all*100:.3f}%; bank only {be_bank*100:.3f}%",
          "ALL ASSERTIONS PASS"]
(HERE / "power028_output.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
