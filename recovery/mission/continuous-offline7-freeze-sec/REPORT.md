# Offline7 — SEC-T / DFT-SCOPE / POR decision-ready prep

**Offline only. 0 live/ngspice/MC/synthesis/builds, no push, no adoption, no
RTL freeze signing, no routing.** Input: offline6 `REPORT.md` + `results.json`
(anchors carried, not re-derived). Labels: [M] file-verified · [E] estimate ·
[P] proposal/owner-to-freeze · [S] synthetic arithmetic · [U] unknown (=null
in `options.json`, never filled). Deliverables: this report · `options.json`
(generated) · `decision_calc.py` · `test_decision_calc.py` (**19/19 pass**).

**FAILs retained:** production security FAIL (CRC ≠ authentication),
fnoicor=1 FAIL, 20 mV FAIL, REG C05 MC FAIL, DRT not converged (259),
AFE fit unproven, CPA unknown, coverage null, die-slack null.

**Correction to offline6 (flagged, not silent):** offline6 §1 said C/B-128
break if trim >58 b at 32 rollback steps. That is wrong: 128+32+6+58 = 224 b
fits. 58 b was the *spare* at trim=32; the trim break-even is **90 b**
(hash160's break-even at 32 steps is 58 b). Test-locked in
`test_trim_break_even`.

## 0. New findings beyond offline6

1. **Hash256 in 32×8 eFuse is infeasible even with zero trim and zero
   rollback:** 256+6 (lifecycle/lock [P]) = 262 > 256 b. It is not a
   trim/rollback trade — the option does not exist in this macro class.
2. **Frontier (max unary rollback steps, trim=32 b [P]):** ROM-pinned/SE 218
   (=18.2 yr monthly), hash128/CMAC128 90 (7.5 yr monthly), hash160 58
   (4.8 yr), hash256 −38. Hash160 breaks monthly at just 5 yr (258 b, over
   by 2) and quarterly at 15 yr (258 b); ROM-pinned fits monthly×15 yr
   (218 b total). Full trim×secret frontier in `options.json:sec_frontier`.
3. **Key rotation is a slot purchase, and a hybrid buys it cheaply [P].**
   Two eFuse hash128 slots = 326 b (breaks 256 b, same total as the
   hash256 case). But slot-1 hash in ROM + slot-2 hash128 reserve in eFuse
   = 198 b, fits with 58 b spare — rotation capability without the
   128×8 class (~0.170 mm² [E]), at the price of ROM macro [U area] +
   mask-content freeze for slot 1. ROM-only = 1 slot/mask: key compromise
   or ROM bug = new mask, no field rotation. Owner must pick rotation
   policy (SEC-T5) *before* sizing; reserving later is impossible (OTP).
4. **DFT chain count is a pin purchase:** at scan-5% [E] (51.9 kµm²),
   5,000 patterns/10 MHz [S], shift time 1.85/0.46/0.23 s/die for 1/4/8
   chains (0.51/0.13/0.06 h per 1,000 dies) against 4/10/18 dedicated
   pins [P model: 2/chain + 2 shared]. Pad availability is [U] — an
   8-chain pick may be pin-infeasible regardless of area. Pattern×tester
   sensitivity spans 0.019–18.5 s/die [S], so DFT-2/DFT-3/DFT-4 must be
   stated together; coverage remains null (no ATPG).
5. **MBIST-interface [U] has a priced fallback:** CPU-driven March through
   the functional SRAM port needs no macro test mode. At 10 ops/bit [S]:
   MBIST 164 ms vs CPU-March 0.82 s (5 cyc/op) to 3.28 s (20 cyc/op) per
   die at 10 MHz. Whether that is acceptable is exactly the DFT-2 sort
   budget; code size and DFT-lock interaction are [U] (O7-CPU-MARCH-PAPER).
   SRAM is 28.6% of die [M] — functional-only screening of it is the
   waiver consequence, stated, not hidden.
6. **POR window budget [P form] shows warn-separation and hysteresis
   compete for the same volts:** usable window (Vnom−Vmin_op) must absorb
   ripple + 2·err + hysteresis + warn−fall separation. Synthetic [S]:
   Vmin 3.0 V, ripple/err 25 mV, hysteresis 75 mV, separation 100 mV ⇒
   slack +50 mV (feasible); separation 530 mV (470 µF-class save) ⇒ slack
   −380 mV; even Vmin 2.7 V with 50/50/150 mV terms ⇒ −230 mV. Under this
   conservative form, a big-separation D-24 save cannot coexist with a
   tight Vmin_op — owner moves a term (smaller save, bigger cap, lower
   Vmin_op, accept loss); this package moves none. `por_window_check`
   reruns on owner numbers in O7-POR-DECIDE.
7. **POR divider Iq floor is set by tap leakage [U], not power:** leakage
   error at synthetic Vth 2.7 V [S] for 100 nA tap leakage = 60/30/12/6 mV
   at Iq 1/2/5/10 µA. The 1 µA divider (3.3 MΩ) is fragile to leakage
   classes that are currently unmeasured; Iq pick (POR-5) needs a leakage
   bound or the err term in finding 6 is fiction.
8. **Board-cap derating [P scenarios] inflates the 833 µF headline:**
   50 mA×5 ms over ΔV 0.3 V needs 833 µF *effective*; at 0.7/0.5 effective
   fraction that is 1,191/1,667 µF nominal. Inverted matrix (cap×ΔV →
   charge, save ms at 10/50 mA) in `options.json:por.holdup` — e.g.
   470 µF/0.3 V = 141 µC = 2.82 ms at 50 mA, 14.1 ms at 10 mA.

## 1. SEC-T — ROM vs eFuse provisioning options

| Option | Secret location | eFuse @trim32/rb32 | Rotation | Per-device unique | Residual / [U] |
|---|---|---|---|---|---|
| A integrity-only | none | 0 | n/a | no | production claim BLOCKED; written waiver scope required |
| B ROM-pinned hash | mask ROM | 70 b | new mask only | no | ROM macro area [U]; verify code 3–6 KB [E] in ROM (imem reserve 1,666 B [M] cannot hold it); parser [U] |
| B-hybrid [P, new] | ROM slot1 + eFuse hash128 slot2 | 198 b | one field rotation | slot2 possible [P] | ROM [U] + truncation policy for slot2 [P/U] |
| B eFuse hash128/160 | eFuse | 198 / 230 b | only if 2nd slot reserved (326 b ✗ for 128×2) | possible [P] | truncation strength is policy, not arithmetic; 5 V program rail [U] |
| B eFuse hash256 | eFuse | 326 b ✗ (262 b even trim/rb=0) | — | — | infeasible in 32×8; forces 128×8 class ~0.170 mm² [E] |
| C CMAC key128 | eFuse, factory-injected | 198 b | 2nd slot 326 b ✗ | yes | verify key = sign key; injection site = cloning risk; key DB custody [U]; FW fits (0.3–0.6 KB [E]) but parser [U] eats margin |
| D external SE | SE | 70 b (or 0 [P]) | SE-dependent [U] | yes | BOM [U]; bus snooping w/o secure channel |

ROM sizing [E/S]: verify-code classes 3/4/6/8 KB = 24,576–65,536 ROM bits
(+256 b hash); macro area null [U] until O7-EFUSE-ROM-PAPER quotes it.
Provisioning ordering contract from offline6 stands (trim/cal → final test
→ key provisioning → one-way DFT/provisioning lock; lock-before-trim and
keys-before-final-test forbidden; FA path must not reopen fleet keys).

**Exact owner inputs SEC-T** (full form + if-missing rule in
`options.json:owner_inputs_exact`): **T1** threat scope (board-access,
invasive, side-channel each in/out) · **T2** option A/B/B-hybrid/C/D +
hash location/truncation · **T3** update cadence × service life (rollback
steps promised) · **T4** trim-bit ceiling shared with SEC budget ·
**T5** rotation policy (slots, per-batch vs fleet, compromise response) ·
**T6** provisioning site + key custody · **T7** boot-time budget (ms).
SEC-T leverage remains 14 descendants [M graph] — highest of any blocker.

## 2. DFT-SCOPE — scan / MBIST / BIST bundles

| Bundle | Adder | Shift/test time [S] | Pins [P] | Screening consequence |
|---|---|---|---|---|
| D0 functional-only (waiver) | 0 | 0 | 0 | logic + SRAM (28.6% die) functional-only; coverage [U]; no diagnosis |
| D1 scan 1-chain (5% [E]) | 51.9 kµm² (band 31–124 @3–12%) | 1.85 s/die | 4 | logic screened; SRAM functional-only |
| D2 scan 4-chain | same band | 0.46 s/die | 10 | as D1, sort time ÷4 |
| D3 scan 8-chain | same band | 0.23 s/die | 18 | pin feasibility [U] is the gate |
| + MBIST (if macro test mode exists) | controller [U] | 98–229 ms/die (6–14 ops/bit) | [U] | SRAM screened; interface existence is DFT-5 |
| + CPU-March fallback (no macro mode) | code [U], no controller | 0.49–4.59 s/die | 0 extra [P] | SRAM screened via functional port; lock interaction [U] |
| + LBIST | controller [U] — not estimated | [U] | [U] | no LBIST design exists; pricing it now would be invention |
| + analog mux | strip routing [U] | — | [U] | trim observables; leakage limit [U]; AFE-strip coupling |

**Exact owner inputs DFT:** **DFT-1** scope pick/waiver · **DFT-2** sort
budget s/die + tester MHz · **DFT-3** DFT pin budget · **DFT-4** coverage
target + setter (or waiver) · **DFT-5** SRAM macro test-interface document
(or written absence) · **DFT-6** analog observable list + leakage limit ·
**DFT-7** SRAM retention/pause requirement. Recommendation as preparation
only: decide DFT-1..3 + obtain DFT-5 before freeze; M2-class synth
(O7-DFT-FEAS) is the only step converting the 31–124 kµm² [E] band and
flop fraction [U] into measured deltas.

## 3. POR — thresholds, holdup, board cap

Contract/inequalities stand from offline4/6 (ΔV > ripple + 2·err;
`por_n` release needs LDO power_good AND bias_valid; RTC switchover must
not assert POR; brown-out lands in ASSERTED). New here: window-budget
checker (finding 6), holdup charge matrix + derating (finding 8),
divider leakage-error matrix (finding 7). Threshold *values* remain null
[U] — they are outputs of owner inputs, not inputs this package invents.
Programmability (POR-7) decides whether values may post-date freeze; its
register/trim bits are charged against the SEC-T4 bit budget, so POR and
SEC-T share one eFuse ledger.

**Exact owner inputs POR:** **POR-1** vmin_op (V) · **POR-2** ripple_pp at
sense point + D-31 bypass register · **POR-3** D-24 save current×time +
accept-loss yes/no · **POR-4** board cap ceiling (µF/size/cost) +
derating fraction · **POR-5** Iq budget (µA) · **POR-6** bias_valid V +
RTC supervision scope · **POR-7** fixed vs programmable threshold (+bits).

## 4. Bounded next proposals (all NOT APPROVED, unspent expires)

Caps are ceilings and **not additive** to the offline6 O6 caps they refine.

| ID | Kind / cap | Prereq | Stop / acceptance |
|---|---|---|---|
| O7-SEC-DECIDE | offline, 0 live; T1–T7 form + signed disposition | none | blank field stays [U], no default |
| O7-EFUSE-ROM-PAPER | offline, 0 live; 10 PDK/foundry checks | SEC-T2 shortlist | PDK silent → foundry-query list |
| O7-SEC-FIT | live-builds, max 6 builds + 3 host suites | T2 + T7 | no toolchain → BLOCKED, no install; parser+verify vs 1,666/212 B [M] |
| O7-DFT-DECIDE | offline, 0 live; DFT-1..7 form | none | DFT-5 absent → MBIST BLOCKED |
| O7-DFT-FEAS | live-synthesis, max 4 runs/120 min, no PnR/ATPG | DFT-1 shortlist | SRAM interface [U] → MBIST row BLOCKED, scan rows still reported; coverage stays null |
| O7-CPU-MARCH-PAPER | offline, 0 live; 1 design note | DFT-5 = no macro mode | lock conflict → requirement record only |
| O7-POR-DECIDE | offline, 0 live; POR-1..7 + window rerun | PSU/LDO + D-24 owners named | slack <0 → owner moves a term |
| O7-POR-SIM | live-ngspice, max 12 decks, 0 MC | POR-DECIDE complete + POR-7 | incomplete inputs → do not spend |
| O7-LIFECYCLE-DRILL | offline, 16 host/paper cases, test keys | T2/T6 + DFT-1 | needs RTL → requirement record only |

## 5. Decisions needed from owner (leverage order)

1. **SEC-T1–T7** — unblocks 14 graph nodes; T3+T4+T5 together size the
   eFuse macro class, T2 picks ROM/eFuse/hybrid/SE.
2. **DFT-1..DFT-7** (DFT-5 document request can go out today, 0 live) —
   or written functional-only waiver with SRAM consequence accepted.
3. **POR-1..POR-7** — POR-3/POR-4 (save budget vs board cap) first;
   thresholds then follow by inequality + window checker.
4. Approve/refuse each O7 proposal separately; none approved here.
Unchanged gates: adoption HOLD, freeze unsigned, flicker/B177/chop
separate, KLayout, RD-012 HOLD, 3-hourly job paused.
