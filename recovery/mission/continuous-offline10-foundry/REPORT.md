# Offline10 workstream A — foundry pack fixes F1–F6 (LOCAL ONLY)

**0 live/ngspice/MC/behavioural, NOT sent, no recipient invented, no
GitHub push, no state edit. Verdict: F1–F6 applied locally;
pack+annex are send-shaped but NOT send-ready until every OWNER_FILL
is completed and the owner signs the decision sheet. Private/NDA
only, `public_safe=False`. Policy A interim; adoption/freeze HOLD;
F5 preferred research, candB fallback; fnoicor=1 78.7 dB, 20 mV and
tt offset sigma 0.720 (REG C05 MC) FAIL retained.**
Checker `foundry_pack_check.py` 26/26 PASS; tests
`test_foundry_pack_check.py` 5/5 ALL_PASS. Sources read fully:
`CONTINUOUS_OFFLINE9_REPORT_2026-12-22.md`,
`continuous-offline9-foundry/` (all files), original
`continuous-policy-c-exec/FOUNDRY_QUERY_PACK.md` + REPORT/results,
`CURRENT_STATE.json`, flicker report, C05 deck/log (existing files
only; no simulation run).

## Fixes applied

- **F1 stale numbers:** 78.8→78.7 dB; ratio ×3.38→tt 3.374, PVT mean
  3.371, range 3.340–3.396; shares now both methods (tt f1 method1
  54.2/34.4/11.4, method2 51.9/33.5/11.8); "×5.3 PSD"→dominant-area
  ×4.92 at k=3.371 with basis (k/k*)², k*=1.520, lower-bound caveat.
  All verified against policy-C `results.json` by checker.
- **F2 bias/OP:** added finger multiplicity (input m13, fold m11,
  mirror_src m3, mirror_casc m12, ncasc m4, tail m8, all ×10 µm),
  bulk ties (Vsb=0 by construction where bulk=source), simulated
  Vdd 3.3 V / tt-ss-ff / −40..125 °C, recorded tt node voltages
  (out 1.650, nb_cascn 1.458, pb_fold 0.898, pb_tail 2.122 V) and
  Idd 149.8 µA from existing log. Input/fold Id ~48/~60 µA kept
  labelled [E] representative.
- **F3 provenance:** gf180mcuD, sm141064, BSIM4 L54, fnoimod=1,
  tnoimod=0, ef 0.95/1.12, ND=2× in-band 25–500 Hz e_n, nonflicker
  3.25 µV [E], 201 mVpk/85 dB explicitly provisional, not
  customer/regulatory. Internal verified PDK record:
  open_pdks 354ca965b3ea7bc881dc849e27f00d1e1d7a2376
  (CURRENT_STATE) — kept internal; external wording is OWNER_FILL.
  ngspice internal record "42 workspace" (CURRENT_STATE) — external
  version string OWNER_FILL.
- **F4 questions:** Q9 aging/BTI+RTS, Q10 variance split/spatial
  correlation, Q11 geometry binning/L/finger NOIA, Q12
  NOIB/NOIC/ef qualification, Q13 statistical-model
  cost/eligibility/NDA route, Q14 errata/escalation. NOIA/NOIB/NOIC
  values in Q3 verified against PDK model file lines 676–681
  (read-only): n 3.2e41→3.5e42, p 3.2e41→4.0e42, NOIB 1.2e20/1.8e20
  unchanged, NOIC 6.0e8 n unchanged, 3.0e9→6.0e9 p.
- **F5 branches:** intermediate 1.52<k<3.37 with guardband table,
  partial-answer rule, production-vs-open PDK rule, silence rule;
  disposition owner OWNER_FILL.
- **F6 send mechanics:** sender/recipient/NDA/confidentiality/
  deadline/volume header placeholders; clean `ANNEX_C1_C2_C4.md`
  extracted (C1/C2/C4 tables, retired ~4% mirror share noted);
  explicit do-not-attach internal reports/results/ledgers/decks.
  `SEND_DECISION_SHEET.md` carried forward, OWNER_FILL-normalised,
  F1–F6 checklist ticked with remaining OWNER_FILL gate.

## Unverifiable — flagged, not invented

Per-device Vgs−Vth and Vds, and mirror/cascode/tail branch currents,
are **not recorded** in any existing log/results (logs print only
node voltages + Idd). They stay OWNER_FILL in the pack; filling them
needs a fresh OP extraction under separate owner approval (live) or
owner-supplied values. Q2 is only partly answerable until then.
Also unverifiable for external disclosure without owner decision:
PDK revision wording, model file version/date, ngspice version
string, nonflicker 3.25 µV derivation basis, supply operating range
(flicker decks at 3.3 V only; 3.0/3.6 V stress context exists
internally in CURRENT_STATE but was not put in the pack).

## Remaining OWNER_FILL items

Pack (19 occurrences): sender; recipient org/contact; customer/NDA
status; confidentiality marking+NDA ref; reply deadline+escalation;
volume/timeline disclosure; PDK revision wording; model version/date;
ngspice version string; nonflicker basis disclosure; mirror_src /
mirror_casc / ncasc / tail Id; supply range; OP Vgs−Vth/Vds fill;
disposition owner; attachment confirmation. Annex: sender/recipient/
marking (inherits pack header). Decision sheet: S1–S5 pick,
intermediary (if S5), all sheet fields, signature+date.
No recipient exists in mission records — none invented.

## Files

`FOUNDRY_QUERY_PACK_CORRECTED.md` · `ANNEX_C1_C2_C4.md` ·
`SEND_DECISION_SHEET.md` · `REPORT.md` · `foundry_pack_check.py` ·
`test_foundry_pack_check.py` (5/5) · `results.json` (26/26 checks) ·
`proposal.json` · `MANIFEST.sha256`. Nothing sent, nothing pushed.
