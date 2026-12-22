# MISSION003 slice D — smart-meter continuation (offline only)

**0 live decks, no push, no edits outside this directory. C35/POR42 RESERVED —
not executed, not substituted by anything below. Adoption/freeze/Phase B147/
screen14/foundry HOLD unchanged.**
Labels: [M] recorded measurement · [D] derived in `analysis.py` · [E] estimate ·
[P] proposal · [U] unknown/abstain. Tests: `test_analysis.py` 5/5 pass.
Sources read-only: `mission/continuous-branch-chop-exec`,
`continuous-offline7-chop-policy`, `continuous-policy-c-exec`,
`continuous-autonomous-startup`, `continuous-autonomous002-physical-adc`,
`continuous-layout-ip`, `continuous-next-physical/AFE_AREA_REDUCTION.md`,
`continuous-reg-cold-exec`.

**Retained FAILs, unchanged by this slice:** fnoicor=1 SNDR **78.5–78.7 dB**
vs 85 @201 mVpk; 20 mV ceiling **72.77 dB** (zero-flicker bound, current
≈67.9 dB); flicker closure needs **k≤1.320** (min k_max 1.319582 ss/125 °C,
f1 is k≈3.38); branch-chop cold **3.9–5.4 mV** pair-avg vs 500 µV gate;
AFE keepout **0.330 mm²** vs nominal **0.3962 mm²** (+66.3 kµm², +99.3 vs
≤0.297 reserve target). No threshold moved anywhere below.

---

## 1. Chopping cold root cause — ranked hypotheses from existing evidence

Facts [M]: cold = ss/3.0 V/−40 °C. Pair-avg error 5,411/4,954/3,873 µV at
ron 20/100/300 Ω (7.7–10.8× gate [D]); tt/ss/ff/hot all pass ≤106 µV;
no-chop cold control 430 µV passes (tt 9.8 µV); fs/4, fs/8 cold 2,358/2,245 µV;
ripple ≤1.92 mVpk passes. Post-swap kick (500 ns, ron100) [D-raw, prior slice]:
cold out −46.6/+5.4 mV, n1 −37.4/+5.3 mV, nb_cascn −23.4/+36.7 mV; every other
corner ≤0.2 mV (out/n1), ≤0.4 mV (nb); no-chop cold exactly 0. nb OP [M]:
cold 1.791 V, ss 1.683, tt 1.458, ff 1.233, hot 1.074. Cov 0/2/5 fF cold:
4,954/4,949/4,663 µV. Ideal `sw` switches (vt=0.5, 2 ns complementary ramps,
swap in phi dead-time, 3.3 V chop clocks even at 3.0 V Vdd); nd nodes were
**not saved** in Phase-1a raw — the one evidence hole.

| # | Hypothesis | For / against (existing evidence only) | Falsifier |
|---|---|---|---|
| H1 | **Cold headroom loss → NMOS cascodes triode → nd1c≠nd2c asymmetry; swap redistributes that charge, recovery incomplete in-phase.** nb cold is +333 mV vs tt [D], the known diode-stack tempco/gain-collapse class; no-chop cold already consumes 86% of gate (430/500) quasi-statically. Saturated cascodes (other corners) isolate nd from na/out asymmetry ⇒ swap ≈ no-op (≤0.2 mV kick); triode cascodes expose it ⇒ ~100× kick. Threshold-like: ss (nb 1.683) kicks ≤0.4 mV, cold (1.791) ~60 mVpp on nb. | Strongest fit: cold-only, kick magnitude itself corner-dependent (not slow recovery of a fixed kick), fs-dilution arithmetic consistent with a per-swap event [D: fs/8 predicted from per-event model within ~6% of measured; fs/4 within 13% — dilution helps but sub-linearly, i.e. recovery spans >1 cycle cold]. Against: nd asymmetry inferred, never directly observed (raw omission). | Ideal-nb at 1.791 V still fails + nd1c−nd2c pre-swap ≫ tt value ⇒ H1 confirmed; nd symmetric pre-swap ⇒ H1 dead. |
| H2 | **nb bias-node interaction sustains/amplifies H1** (high-Z diode stack; nb kick −23/+37 mV cold modulates cascode gates during recovery). | Measured nb excursion, cold-only. Against as initiator: nb kick must be driven by cascode current/Cgd surge from the swap — consequence first, amplifier second. | nb decoupling 1/10 pF or ideal-nb fixes cold ⇒ H2 promoted; no change ⇒ demoted to symptom. |
| H3 | **Make-before-break overlap** (vt=0.5, complementary 2 ns ramps ⇒ both switch sets on most of the ramp): nd1a↔nd2a, nd1b↔nd2b shorted via nd_c; g1/g2 overlap shorts inp (vcm) to inn (n1). | n1 dips −37 mV cold; error *falls* 28% as ron rises 20→300 Ω [D] = current-limited redistribution, exactly overlap-short behaviour. Against as sole cause: identical overlap at tt kicks ≤0.2 mV — overlap is the coupling path, H1 asymmetry is the energy source. | Break-before-make 5/20/50 ns fixes cold ⇒ path dominates and is cheaply fixable; BBM no help ⇒ asymmetry persists through any swap (H1 intrinsic). |
| H4 | **Input-gate swap alone** dumps integrator charge (H3 subset, gate-cap sharing vcm↔n1). | n1 is the largest node kick. Against: cannot explain nb 60 mVpp or out −47 mV without nd-path involvement. | Gate-only vs nd-only ablation. |
| H5 | Switch ron / ron·C settling / IR drop. | **Inverted — rejected as cause:** cold error falls as ron rises; ron·Cnd ≈0.02–0.3 ns vs 610 ns half-cycle. At tt trend reverses (0.2→20→101 µV) = ron pole is the *tt* term. Consequence: D-27 contract is an ron **window** (upper bound from tt, lower bound helps cold); real MOS ron at ss/−40 °C/low Vgs will be higher than nominal — directionally helpful cold, harmful tt. Untested: ron 1–3 kΩ cold (does error keep falling toward gate?). | ron extension decks (below). |
| H6 | Clock feedthrough (Cov). | **Ruled out as decked:** Cov 0/2/5 fF inert-to-helpful cold. Caveats: decked Cov symmetric (differential cancellation by construction), gate nodes carry no Cov. Real ΔCov mismatch + gate feedthrough = unmeasured second-order risk, only after H1. | ΔCov/gate-Cov decks, contingent. |
| H7 | Charge injection. | **Cannot explain this FAIL:** ideal `sw` has no channel charge — identically zero in every Phase-1a deck. Additive unmeasured D-27 risk only (ΔQ/Cf bound 250 µV/fC [D]); needs ΔQ ceiling in D-27 contract. Phase-1a is not injection evidence either way. | Real-switch decks under D-27, not here. |

**Ranking: H1 > H2 > H3 > H4 ≫ H6/H7 (excluded as decked); H5 inverted
(ron = cold mitigation, tt cost).** CDS/ping-pong FAIL (0.20 V / 0.52–1.13 V,
integrator-state destruction) is a different class and is **not** evidence
on H1–H7; AZ IOS FAIL likewise retained, not re-proposed.
Payoff if fixed [E]: mirror-src share is firmly 11.4–11.8% of f1 PSD
(policy-C correction retired the 3.98% artifact and the 89.8 dB projection);
projected chop f1 SNDR ≈**87.0 dB** — passes 85 with only ~2 dB margin,
mirror-dominated. Chop is therefore worth one bounded discriminating
campaign, not an open-ended redesign.

### Proposal P-CHOP-32 [P, not approved, 0 spent]
Cap **32 ngspice decks** (vs prior 48-deck sketch; trimmed by dropping
ΔCov/ramp/vt rows until H1–H4 resolve), contingency 4 *inside* cap,
unspent expires. All decks save nd1a/b/c, nd2a/b/c, na, nb, g1, g2.

| Phase | Decks | Decision it buys |
|---|---:|---|
| Ablation gate-only / nd-only / both × cold+tt | 6 | H4 vs H1/H3 split |
| Break-before-make dead-time {5,20,50} ns + swap-at-phi1-mid, cold | 4 | H3 path dominance; cheap-fix test |
| Ideal-nb {1.458,1.791} V + nb decap {1,10} pF + ideal-nb@1.791 with BBM20, cold | 5 | H1 vs H2 (the decisive row) |
| Corner decomposition ss{−40,0,27 °C}×Vdd{3.0,3.3} subset + tt/−40 | 6 | Threshold location in T/Vdd/nb — is there a usable operating window? |
| ron {1000,3000} Ω cold+tt | 4 | H5 window upper edge; free mitigation check |
| Controls: no-chop cold, candB-hot gain-collapse (must FAIL), F5-hot | 3 | Extraction validity |
| Contingency (infra/extraction rerun only) | 4 | — |

**Early stop:** ablation+BBM+ideal-nb (15 decks) all fail cold ⇒ swap
disturbance is intrinsic to this OTA at cold headroom; stop, spend nothing
on MC/behavioural, chop closes only via bias/headroom redesign (owner
architecture decision) or not at all. **Acceptance unchanged:** pair-avg
≤500 µV all corners, ripple ≤5 mVpk, gain-collapse control must still FAIL,
fnoicor=1/20 mV dual-reported. Success here buys only the right to propose
real-switch (D-27) + MC qualification — not adoption.

---

## 2. Cpg staged proposal — decision-driven, cap 90 (vs prior 408)

Anchors [M, startup screen, **not POR42**]: base nb overshoot 403.3 mV typ;
Cpg 5 pF → 39.5/43.9 mV typ/ss (margin to 50 mV limit only 6.1 mV at ss,
**fails** a 40 mV/20%-margin target by 3.9 mV [D]; vref peak 1.359/1.386 V
still outside provisional 1.156–1.276 V band); Cpg 20 pF → 0.0/0.7 mV, vref
peak ≈ final 1.216 V, settle-to-±10 mV 4.71 µs ss. 10/15 pF unmeasured —
interpolation is ranking aid only, not a result. Area [E, MIM-2.0 low corner
×1.25 overhead]: 5/10/15/20 pF = 3.46/6.94/10.41/13.90 kµm². Plain MOS cap
is weakest exactly at startup start (Vsg≈0); MIM or `cap_nmos_03v3_b` only,
sized on charge-averaged density. bias_valid gating + 20 µs dwell remains
required regardless (brownout/slow-ramp); Cpg makes raw ≤50 mV *achievable*,
it does not replace gating. **C35/POR42 execution stays RESERVED** — this
proposal neither executes nor pre-spends it; owner fills (L3/L9/topology T/
acceptance a-vs-b) unchanged.

Why 408 → 90 (−77.9% [D]) without losing decisions: (i) ss is the measured
worst corner for nb overshoot (43.9 > 39.5; 0.7 > 0.0) — screen ss first,
expand only the winner; (ii) topology (AFE3 vs all-six-feed) is tested once
as a delta, not crossed with everything; (iii) corner *bundles* (the 6
binding PVT corners) replace the V×T×process factorial; (iv) one-step-up
value runs only on a winner failure; (v) brownout/AC/PSRR run winner-only.

| Stage | Max decks | Content / decision |
|---|---:|---|
| A value+topology | 12 | Cpg {7.5,10,15,20} pF × {AFE3, all-six} ss/1 µs (8) + base ss both topologies (2) + tt/ff winner AFE3 (2). **Decision: smallest value passing ss with nb≤40 mV and vref in band; topology delta ≤10 mV?** |
| B corner bundles | 16 | Winner + one-up × {ss/3.0/−40, ss/3.0/125, ff/3.6/125, ff/3.6/−40, tt/3.3/−40, tt/3.3/125} AFE3 (12) + all-six worst-2 × 2 values (4; only if A delta >10 mV, else 12 total) |
| C ramp+brownout | 20 | Winner: ramp {100 µs, 10 ms}×{ss,tt} (4) + dips {1.8 V/10 µs, 2.5 V/100 µs, 0 V/1 ms restart}×{ss,tt} (6); one-up repeat (10) **only if winner fails any** |
| D AC/PSRR/leak/cap-type | 18 | Servo-loop AC {tt,ss,ff}×{winner,one-up} (6) + pg PSRR DC–1 MHz (3) + leakage & in-deck C(V) {MIM-2.0, nmos_b}×{−40,27,125 °C} (6) + nb/pb noise (3) |
| E confirmation | 12 | Winner at cap low-corner (0.9×) × {ss-cold, ff-hot, tt} × {AFE3, all-six} (6) + cap high-corner settle (3) + controls base/Cpg20 (3) |
| Contingency inside cap | 12 | Infra/extraction rerun only, ledger-disclosed |
| **Hard cap** | **90** | Expected spend ≈**58** if 10 pF passes A and no one-up branch triggers [D] |

**Acceptance (unchanged thresholds):** nb overshoot ≤50 mV raw retained,
≤40 mV worst-case for value selection (≥20% margin); vref peak inside
provisional 1.156–1.276 V (startup check, not metering accuracy);
settle + 20 µs dwell ⇒ time-to-bias_valid reported, zero conversion/relay
before bias_valid; servo PM ≥45° with Cpg fitted; Cpg leakage <1% of pg
bias current at final Vsg over T; no OTA latch with pb_tail near vdd during
ramp (ibp voltage overshoot 620–744 mV under Cpg is the starved-sink node —
safe direction, but latch check is mandatory [U today]); finals/Idd shift ≈0.
**Stops:** A: 20 pF fails ss in all-six ⇒ Cpg-alone insufficient, stop,
return to feed-RC/nb-decap belt-and-braces decision (do not escalate value
blindly). B: winner fails a bundle and one-up also fails ⇒ stop, value
escalation is not the fix. C: brownout restart fails at both values ⇒
gating/POR disposition is the binding item, stop analog spend. D: PM <45°
or leakage ≥1% at both cap types ⇒ stop, cap-type/topology rethink.
Cap/wall ⇒ stop partial, unspent expires, no carry-over.
**Smallest-realizable rule:** smallest C passing A–E; physical area then
confirmed from drawn cap PEX, not density arithmetic. Prior expectation
[S]: 10 pF MIM-2.0 (6.94 kµm²) is the candidate to beat; 5 pF is already
disqualified by the margin+vref criteria above.

---

## 3. AFE area closure strategy, block by block (incl. Cpg/PGA)

Nominal ledger [M record, `analysis.py`]: subtotal 317.0 + routing/guard
79.3 (25%) = **396.25 kµm² = 0.3962 mm²**; gap **+66.3** vs keepout,
**+99.3** vs reserve. Low/high 0.3132/0.4849. Nominal subtotal alone
exceeds usable strip area (0.297 mm² at 180 µm usable height) — overflow
is arithmetic, not sketch artifact. **Accounting trap first:** if half the
routing/guard line is already inside the OTA 2.5–4× multiplier, nominal is
0.3566; if all of it is, 0.3170 [D]. The stated ~0.36 mid implicitly
assumes ~45% overlap. **No saving may be subtracted until the baseline is
restated in writing** (resistor type, bias-line contents, routing overlap)
— paperwork, zero decks, do first.

Adders that must now be carried explicitly [E]: Cpg10 MIM **+6.94**
(15 pF +10.41, 20 pF +13.90) ⇒ nominal+Cpg10 = **403.2 kµm², gap +73.2**
keepout / +106.2 reserve (18.1% saving required [D]); chop switches
Int1×3 +1–3; PGA×8+chop **+21** (ΔP +0.50 mW) ⇒ nominal+Cpg10+PGA/chop =
**424.2 kµm², gap +94.2/+127.2**. PGA alone (+18) closes 20 mV only under
f0/k≤1.32, **not f1** (≈76.6 dB [S]) — PGA without chop-or-silicon-k is
area spent without closing either FAIL. Cs/Cd ranging +24–27 still fails
20 mV in screening. AZ/CDS +9–15 and ping-pong +30–50 remain
evidence-FAIL, not area options.

| Block (nominal kµm²) | Label | Closure lever | Credible saving [E] | Evidence gate / kill criterion |
|---|---|---|---:|---|
| Bandgap+reference 75.0 | [U] single estimate, no layout | O6: lay out first (PNP CC 1:8, resistor folding, guard/decap share with bias_gen) | Unknown sign — could retire ±tens | Drawn DRC/LVS/PEX area replaces [U]; if ≥75 stands, keepout closure needs O7 (below) |
| Bias_gen+REG incr. 11.0 | [E] | O1: REG deletes Rnb/Rpb | +1.5–6.4 (1k baseline) or +22.5–48.4 (350 Ω/sq baseline) | Bookable only after resistor-type baseline is recorded + REG adoption (A1); do not book 22–48 on an unrecorded baseline |
| Decap 24.0 | [E] | O3: centre star decap + under-routing MOS decap | 5.4–15.0 (30–50%) | Cnb 2 pF is part of REG nb-noise result — not free to delete; extracted nb noise/PSRR at reduced decap must hold; overlaps O5, count once |
| Int1 cap arrays ×3 72.0 (24/ch) | [M] drawn 154×156 µm/ch | O2: dummy-perimeter sharing (dummy overhead ≈50.8 total) | 12.7 / 20.3 / 25.4 at 25/40/50% recovery | Highest matching risk in the stack: ratio PEX vs 1.99911 precedent + mismatch MC + gradient sensitivity, identical-condition; full dummy deletion rejected (destroys matching basis) |
| Int2 cap arrays ×3 27.0 | [E] scaled unit | O2(b): Int1+Int2 one CC array, shared ring | inside O2 figures | PCell regen required, no hand-scale; same PEX/MC gate |
| OTA ×6 73.0 | [E] gate×2.5–4 | O4: two-row folding to strip height, shared wells, abutted slices | 0–11.3 (avoid high multiplier; nothing if already 2.5×) | CC pairs/finger width preserved or offset-σ evidence void; extracted SC/PM/offset-MC vs acceptance |
| Comparators ×3 15.0 | [U] gate area unknown | O6: design+lay out early | Unknown sign | Delay/metastability/kickback contract before area is real |
| Switches+LS D-27 ×3 20.0 | [E] undesigned | O6 + ron-window contract (§1 H5) | Unknown sign; chop adds +1–3 if adopted | No area claim before D-27 design exists |
| Routing/guard 79.3 (25%) | [E] | O5: one strip guard ring, shared slice rings, trunk-over-array with shield | 8–11 / 13–19 / 21–30 at −3/5/8 pts | Void if PDK latch-up/well rules force per-block rings [U until rule extraction]; substrate-noise/crosstalk estimate required |
| **Cpg (new)** 6.94 @10 pF MIM | [E] | Value minimization via §2 (10 vs 20 pF saves 6.96); place in bandgap slice, share guard | −6.96 vs 20 pF default | §2 stage A/E value + drawn PEX; MOS-cap area saving rejected unless charge-averaged density + leakage pass (§2 D) |
| **PGA×8+chop (conditional)** +21.0 | [E], scope to re-verify before booking | Only if owner makes 20 mV/85 dB a hard spec **and** f1 must close by design | — (adder, not saving) | Behavioural + transistor feasibility budget first; input ND ≲0.3–0.5 µVrms in 500 Hz required [S] |

**Stack arithmetic vs the real (nominal+Cpg10) gap +73.2/+106.2:**
conservative 22–31 and moderate 35–48 close **neither**; aggressive 60–95
closes keepout only at its top end and never reserve — and rests on the
350 Ω/sq baseline + 50% dummy recovery + 8-pt routing cut simultaneously,
all unproven. With PGA/chop (+94.2 gap) even aggressive-top barely closes
keepout on paper. **Conclusion: overhead discipline alone cannot close
nominal.** Closure needs at least one of, in decision order:
(1) baseline restatement proving routing overlap (gap → ~+33.5 at 50%
overlap [D], then moderate stack closes keepout, still not reserve);
(2) O6 layout of bandgap/comparator/switches landing materially below
[U] estimates (bandgap 75 alone exceeds the nominal gap);
(3) **O7 keepout renegotiation** — nominal+Cpg10 needs strip height
244 µm at 1650 µm width (vs 200) [D], PGA variant 257 µm; owner +
freeze/A0 impact, decide with freeze, not after layout;
(4) architecture/spec disposition (policy C silicon-k ⇒ no chop/PGA
adders at all; amplitude freeze ⇒ no PGA).
Sequence: restate baseline (now, 0 decks) → PDK rule extraction (bounds
O3/O5) → primitives → O6 cells → OTA cell (O4) → REG cell (O1) → cap
sharing A/B (O2) → assembly PEX (O5); each DRC/LVS/PEX-gated, Magic DRC ≠
foundry signoff. Acceptance per lever: identical-condition extracted sim,
SC ≤500 µV, PM ≥28°, SNDR-est f0 ≥85 dB, offset/ratio MC, nb noise/PSRR.
**No fit is claimed from any estimate here.**

---

## 4. C05 hot feasibility — existing evidence only

**Verdict: deterministically feasible with large settling margin; NOT
qualified hot.** Hot is C05's *best* settling corner and its *worst*
flicker/PM corner — feasibility hinges on noise policy and MC, not SC error.

For [M]: SC error ff/3.6 V/125 °C **10.1 µV**, tt/125 9.9, ss/125 11.6,
ff/125 8.4, ss/3.0/125 6.6 µV — 43–76× margin vs 500 µV gate [D] (contrast
candB-hot 2,417 µV and F5-hot 690 µV FAIL: REG bias is what holds hot,
Q=25.5 µV, gain 999.35). Chop hot passes all ron (pair-avg 4.4–90.8 µV).
AFE3 worst saturation ff/125 = 237 mV >0. nb hot 1.074 V (chop deck),
tt/125 1.512 V — no cold-style headroom collapse; the §1 H1 mechanism is
absent hot, consistent with ≤0.2 mV swap kicks. Comparator decisions pass
tt/ss/ff. Int2 residual ff/3.6 −115.8 µV within gate.

Against / thin [M/D]: **PM hot 28.32° (tt/125), 28.44° (ff/125)** — only
0.3–0.4° above the 28° gate [D], the thinnest deterministic margin C05
has anywhere; PEX capacitance or Cpg-era bias shifts could consume it.
**Flicker worst at ss/125 °C**: f0 ND 5.53 µV, f1 ND 18.52 µV (ratio
3.347); this corner sets k_max=1.319582 — hot is where policy-A SNDR dies
first if silicon k >1.32, and fnoicor=1 FAIL (78.5–78.7 dB class) is
worst-case hot. Typical/3.6 V SC 103.5 µV and ss/3.6 93.2 µV show supply
sensitivity exists even though hot rows are clean.

Unknown [U] — no hot evidence exists for: mismatch MC hot (tt σ_offset
0.720 mV already FAILs ≤0.70; cold MC FAIL offset-dominated; hot σ
unmeasured and leakage-driven offset drift at 125 °C is a different
mechanism), switch leakage/droop at 125 °C (D-27 undesigned), startup/
brownout at hot (Cpg leakage worst hot — §2 stage D covers), SNDR
transistor-level hot (ND-estimated only), aging/HTOL. **Do not extrapolate
the 43–76× SC margin into a hot qualification claim.**

### Proposal P-HOT-28 [P, not approved, 0 spent]
Cap **28 ngspice decks** + contingency inside: PM/AC at {tt,ss,ff}/125 °C
× Vdd {3.0,3.6} subset (6) with Cp sensitivity ±20% (4) — PM-margin
robustness is the decision; noise f0/f1 {ss,tt}/125 (4, anchor k_max
corner); SC ff/3.6/125 with switch-leakage model variants (6); startup
hot ss/ff 1 µs with Cpg winner value once §2A lands (4, sequenced after
P-CPG stage A, not parallel); controls (2); contingency (2).
**Stop:** PM <28° at any hot bundle with +20% Cp ⇒ hot PM redesign
(compensation) decision before any MC spend. **Explicitly excluded:**
hot MC (n=60 = 60 decks) — separate owner decision, only worth buying
after the tt/cold MC offset-contract question (σ≤0.70 as written is
unpassable for this OTA offset class [M]) is dispositioned; buying hot MC
against a contract already failing at tt would waste the budget.
Acceptance unchanged: SC ≤500 µV, PM ≥28°, SNDR f0 ≥85 dB dual-reported
with f1 FAIL retained.

---

## 5. Consolidated owner decisions (recommended order)

1. **Baseline restatement** (§3, paperwork, 0 decks) — unlocks all area math.
2. **P-CPG cap 90** (§2) — smallest-realizable Cpg; C35/POR42 remain reserved.
3. **P-CHOP-32** (§1) — only if flicker policy may mandate f1-by-design;
   15-deck early stop protects the budget.
4. **P-HOT-28** (§4) — PM-margin robustness; hot MC excluded pending
   offset-contract disposition.
5. **O7 keepout vs aggressive-stack risk appetite** (§3) — decide with
   freeze; nominal cannot close by discipline alone.
6. PGA×8+chop budget only if 20 mV/85 dB is signed as hard spec (§3).

Files: `REPORT.md` · `analysis.py` · `test_analysis.py` (5/5) ·
`results.json` · `MANIFEST.sha256`. Replay: `python3 analysis.py &&
python3 -m unittest test_analysis -v` (offline, 0 decks).
