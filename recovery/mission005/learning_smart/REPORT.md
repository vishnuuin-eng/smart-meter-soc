# MISSION005 P4/P5 — reusable analog IP contract + unseen variation + smart-meter blockers

**Verdict: CONDITIONAL_PASS (contract + learning A/B) / chop cold nominal PASS at
BBM20+nb≤1.58 V ideal — cancellation-suspect, robustness unproven / retained
FAILs unchanged.** Work only in `mission005/learning_smart/`. No push/ZIP.
Reserved POR42/C35/PhaseB/screen14 **not run, not substituted**. Targets not
relaxed. Final protocol run 23 ngspice (cap 40); slice cumulative 46 incl.
run-1 (below) — disclosed. Tests 13/13 (`python3 -m unittest test_ip_contract`,
0 ngspice). Replay: `python3 run_all.py` (23 decks; chop raw regenerable, deleted).

## 1. Reusable analog IP generation contract (`ip_contract.py` + schema)

Typed request→result boundary, schema `analog-ip-contract/1.0`
(`ip_contract.schema.json`): family/polarity/Iref/ratio/rails, immutable
targets, hard `budget_evals`, declared knowledge domain + sunk
characterization charge, `action_id`.

- **Deny-by-default**: only `GENERATE_IP` executes; POR42/C35/PHASE_B/
  SCREEN14/FOUNDRY_SEND/RTL_FREEZE/A0/TAPEOUT/ADOPTION/RD012/G0 →
  `DENIED_RESERVED` (test-enforced).
- **Knowledge domain guard**: family/polarity mismatch →
  `NEEDS_CHARACTERIZATION`; silent transfer refused, characterization is
  spent from the same budget and charged to the arm.
- **Infeasibility is a result**: no grid candidate predicted to pass with
  margin → `ABSTAIN_INFEASIBLE` (targets never relaxed to force a pass).
- **Selection**: smallest gate area, Vov target 220 mV, Rout ≥ target×1.10
  (mission004 transfer rule). `BudgetLedger` hard-caps evals + wall time;
  equal-budget A/B = same cap both arms. Results carry provenance
  (knowledge source, sunk charge, evals, wall) for marginal/amortized audit.
- Providers: `LUTKnowledge` (per-L Id/W, λ interpolated in Vov) and
  `CharacterizedKnowledge` (in-budget char points, λ(L) power law, optional
  shape prior **only within 80 mV of char Vov** — guard added after run-1).

## 2. Unseen variation A/B — equal budget cap 8/arm/task

Tasks disjoint from mission003 (100µ 1:1, 50µ 1:1, 100µ 1:2/1:4) and
mission004 T1–T4. Targets: |err|≤2.5 % @|Vds|=1.65 V, Rout≥500 kΩ,
Vov≤300 mV, tt, simple mirror. Protocol/predictions frozen+hashed
(`predictions_frozen.json` sha256 `637c3386…`) before final-run ngspice.
A = mission004 blind loop verbatim (polarity-generalized deck only).
C = contract + NMOS LUT (11 sunk) / PMOS characterization.

| Task | A blind (evals, result) | C learning (evals, result) |
|---|---|---|
| U1 NMOS 75µ 1:2→150µ | **4** PASS (L2, err+1.26 %, Vov292, Rout566k, area141µm²) | **1** PASS (L3 W58.4/116.7, err+0.91 %, Vov223, Rout604k pred604, area525) |
| U2 NMOS 200µ 1:2→400µ | **8 FAIL at cap** (best Rout427k @L6/Vov359; loop oscillates L↑→Vov>300→W↑) | **1 ABSTAIN_INFEASIBLE**, L8 confirmation Rout346k (pred344) — infeasibility confirmed, cascode required |
| U3 PMOS 100µ 1:2→200µ | **4** PASS (L1.5, err+0.73 %, Vov245, Rout507k, area673) | **3** (2 char + 1 verify) PASS (L2 W246/493, err+0.58 %, Vov222, Rout665k pred662, area1478) |

**Accounting:** marginal evals **A16 vs C5**; mirror wall **1.33 s vs 0.39 s**
(decks are ~0.09 s OP decks — eval count, not wall, is the currency).
Amortized incl. 11 sunk LUT decks: C16 = A16 this slice. Cumulative
mission004+005 (7 tasks): **A29 vs C9 marginal / C20 amortized** — the
mission004 break-even (~4.9 tasks) is now passed in-sample; still n=7,
one family, tt only — no general learning claim. Prediction fidelity
when knowledge is in-domain: Rout pred error −0.0 % (U1), +0.4 % (U3),
−0.6 % (U2 confirmation). C area > A area is the 220 mV Vov target +
10 % Rout margin (A stops at Vov245–292, Rout507–566k — thin); not an
identical-condition area comparison, not claimed as one.

**Run-1 FAIL preserved (the contract lesson):** first PMOS attempt
characterized with 1:1 mirrors (char Vov 404/608 mV) and shape-rescaled
to 220 mV using the NMOS prior extrapolated far outside its measured
Vov range → selected L8 W274/549, measured **Vov468 mV FAIL** (Rout2556k,
err+0.11 %). Fix, now contract-enforced + tested: characterization must
bracket the sizing Vov (swept-Vsg char decks extracted at Vov=220 mV,
same style as mission003 LUT generation: PMOS id/W 0.559/0.259 µA/µm,
λ 0.00994/0.00512 /V at L1.5/3) and shape rescaling >80 mV from char
Vov is refused. Run-1 spent 23 decks; final run 23; cumulative 46.

## 3. Smart-meter blockers update

**Chop cold (2 decks, mission004 proposal executed):** BBM20 + ideal-nb
1.52 V → pair-avg **279.9 µV PASS** (asym −8.6 mV, ripple 0.012 mV);
1.58 V → **35.9 µV PASS** (asym −35.9 mV). With mission004 points
(BBM20+1.791 V: 852 µV FAIL; 1.458 V no-BBM: 54.9 µV PASS) the combined
threshold is nb ≲1.58 V with BBM20 — **but pair-avg is non-monotonic in
nb/asymmetry** (1.58 V passes *better* than 1.52 V despite 4× the nd
asymmetry), i.e. intrinsic offset and chop-redistribution error partially
cancel. A cancellation sweet spot is not robustness: real (non-stiff) nb
bias redesign + corner/MC qualification required before any adoption
claim; ideal-nb decks bound the mechanism, they are not the circuit.
Payoff if robust: projected f1 SNDR ≈87.0 dB. Adoption HOLD.

**Flicker (offline):** f1 78.5–78.7 dB vs 85 = 6.4 dB deficit =
4.37× PSD; silicon k must fall 3.38→≤1.320 (2.56×). Chop projection
87.0 dB (+2.0 margin) is the only in-hand closure path; policy-C
foundry-k is the alternative. FAIL retained until chop robustness or
silicon k is measured.

**20 mV (offline):** signal −20.04 dB vs 201 mV; current ≈67.9 dB
(deficit 17.1 dB = 51× PSD), zero-flicker ceiling 72.77 dB (deficit
12.23 dB = 16.7× PSD). PGA×8+f1 ≈76.6 dB. No sizing/gain tweak closes
20 mV/85 dB — needs input-ND redesign or amplitude-spec disposition
(owner). FAIL retained.

**AFE area (offline):** nominal 396.25 vs keepout 330 kµm² (gap 66.25).
Tornado ±20 %: bandgap[U] ±15.0, OTA[E] ±14.6, Int1[M] ±14.4 kµm²;
E/U blocks swing ±49.0 kµm² = 74 % of the gap. Highest-information next
step is laying out the [U] blocks (bandgap/comparators), not booking
saving stacks against estimates. No fit claimed.

**POR/startup (offline only; POR42/C35 untouched):** anchors [M] ss nb
overshoot base 332–407 mV, Cpg5 43.9, Cpg20 0.7 mV; exponential
interpolation [E] predicts Cpg10 ≈11.1 mV, Cpg15 ≈2.8 mV (areas
6.94/10.41 vs 13.90 kµm² @20 pF) — ranking aid, **not a measurement**;
10/15 pF remain unmeasured and vref-peak/settle at those values unknown.
bias_valid + 20 µs dwell required regardless. No startup deck run here.

## Files
`ip_contract.py` · `ip_contract.schema.json` · `test_ip_contract.py` (13/13) ·
`run_all.py` · `results.json` · `predictions_frozen.json` · `decks/*.spice` ·
`logs/*.log`. Sources read-only: mission003 sizing_pareto.csv, mission004
learning_smart chop deck.
