# B split-MC contract (max151) + A2 AZ/CDS (max207) — execution report

**Owner approval 2026-12-22 00:20 IST, both arms. Verdict: B control gate
FAIL → B main STOPPED (10/151 spent). A2 Phase1 feasibility gate FAIL →
Phase2 STOPPED (60/207 spent, exactly Phase1 cap 40 ngspice + 20
behavioural). Adoption/architecture production HOLD. Limits 500/500/0.70
unchanged, dual reporting retained. fnoicor=1 FAIL and 20 mV FAIL
retained. F5 preferred research, candB fallback. No push; parent owns
CURRENT_STATE/TASK_QUEUE/NEXT_ACTION/APPROVAL_LEDGER (untouched here).**
Resume record smart003f770 / AEIC8173315 as instructed. Subject C05
(REG src_scale 0.5, area 5,337 µm², tt power 0.494 mW prior [M]).

Labels: [M] measured this campaign · [D] derived · [E] estimate ·
[P] provisional. Independent verification (`scripts/verify.py`, 0
ngspice): recompute dxmax/resid/offset-σ/stats from `decks/*.raw`,
ledger cap/entry audit — **ALL_PASS** (11/11 checks, in results.json).

## Ledger (never exceeded)

| pool | cap | spent | contingency inside |
|---|---:|---:|---|
| B | 151 | **10** | 6/8 (rst-retrigger reruns, infra) |
| A2 total | 207 | **60** | — |
| A2 Phase1 ngspice | 40 | **40** | 2 (corrected-topology probes) |
| A2 Phase1 behavioural | 20 | **20** | 2 (corrected injection model) |
| A2 Phase2 | 147 | **0** | not authorised (feasibility FAIL) |

Unspent B 141 / A2 147 expire with this execution; no carry-over assumed.

## B — split contract: control gate FAIL, main not spent

Long-settle extraction as proposed: phi2 extended 534→2,600 ns (period
3,286 ns), legacy sample phi2+530 ns, long sample phi2+2,500 ns,
`resid = out(sample) − out(long)` per sample, resid_absmax over samples
4–11. Controls F5/candB × cold (ss V3.0 T−40) / hot (ff V3.6 T125),
identical conditions [M]:

| control | legacy dxmax µV | prior µV | Δ µV | resid_absmax µV | long-step dx err µV | offset mV |
|---|---:|---:|---:|---:|---:|---:|
| F5 cold | 24.1 | 7.3 | +16.8 | 18.4 | 26.9 | −0.010 |
| F5 hot | 696.4 | 690.1 | +6.3 | 11.3 | 677.8 | +0.003 |
| candB cold | 276.9 | 289.9 | −12.9 | 24.5 | 279.2 | −0.452 |
| candB hot | 2,436.1 | 2,417.1 | +19.0 | **37.3** | **2,368.9** | +0.415 |

- Legacy reproduction ±20 µV: **PASS all 4** [M] (note: long phi2 hold
  drift shifts legacy dx by up to ~19 µV vs legacy-period decks).
- candB-hot residual >500 µV sanity: **FAIL — resid 37.3 µV ≤500**.
  Pre-registered stop rule fires; 19 det + 120 MC **not spent**.

**Mechanism (retracts proposal §1 fitted-k inference).** candB-hot is
not a dynamic settling failure: by phi2+530 ns the output has settled
to a wrong asymptote (long-step dx error still 2,368.9 µV at
phi2+2,500 ns), i.e. quasi-static finite-gain/gain-collapse level
error. Sample-vs-long resid cancels it identically, exactly as it
cancels offset. The fitted-k residual +2,138 µV prediction assumed
everything except k·|offset| was dynamic; direct long-settle
measurement disproves that. **An offset-removed long-settle extraction
therefore does not gate gain-collapse failures** — adopting B as
proposed would pass candB-hot-class failures at 37 µV. B needs a
different split (e.g. resid + asymptote/finite-gain row, or legacy
dxmax retained as a second gated row with its own justified limit) —
owner contract decision, not done here. Cold-offset 0.93 mV candidate
consistency reference: **not evaluated** (MC not spent); spec
confirmation still required from owner before any future B spend —
flagged, no weaker spec invented. tt σ≤0.70 gate unchanged, not
re-measured. PPA: zero circuit change (as proposed) [E].

Infra note: first 4 controls contaminated at cycle 9 by legacy rst
period 29.2969 µs retriggering inside the 39.4 µs long deck; fixed to
200 µs (first pulse identical), rerun as contingency. One aborted
rerun attempt spent 2 further contingency entries (ledger-disclosed).
Pre-rst steps of first attempt agree with rerun.

## A2 — AZ/CDS vs branch-chop feasibility: gate FAIL, Phase2 not spent

Pre-registered gate: smallest Caz∈{2,4} pF with det SC dxmax≤500 µV
(tt/ss/ff/cold/hot/ssV3), mismatch n=8 residual σ≤0.288 mV, behavioural
ND≤7.30 µVrms bare at ΔQ=5 fC, Cov=2 fF feedthrough dxmax≤500 µV.

**AZ as implemented FAILS decisively [M].** Input-offset-storage
(Caz series inn, AZ 80–500 ns inside phi1, Cf disconnected during AZ):
dxmax 415,186 µV tt / 427,722 cold / 416,139 hot at Caz=2 pF;
736,129 µV (1 pF), 312,021 µV (4 pF) tt. Integrator state is destroyed
each cycle by charge redistribution at Cf disconnect/reconnect
(n1 sample 1.326 V vs 1.65 virtual ground; Caz charge shifts
~0.65 pC, input-charge scale). Stored Vos itself is correct
(mismatch n=8: stored ≈ raw offset, raw σ=0.787 mV [M]); residual
offset extraction −0.531±0.011 mV is a topology artefact, not AZ
residual. Cov feedthrough and 200 ns AZ variants fail identically
(topology-dominated). Output-hold variant probe (contingency, tt):
dxmax 863,960 µV — also fails. **Neither IOS variant is feasible as
decked; CDS-embedded and ping-pong variants remain untested** and
would need a new bounded proposal (Phase1 cap exhausted: 40/40).

**Branch-chop: Phase1 decks invalid, corrected probe promising [M].**
First 10 chop decks had chop/chop_b as floating local subckt nodes
(not ports) — dxmax ~23,399 µV identical across ron/fchop/MC is an
artefact, **retained in results.json marked superseded, not evidence**.
Corrected probe (contingency, ron=20 Ω, fs/2, tt deterministic):
**dxmax 14.8 µV**, dx_err −3.3/−14.8 µV alternating — branch swap
settles cleanly deterministic. No valid mismatch/ripple, cold/hot, or
ron-sweep evidence exists within cap; demod extraction for MC
qualification is a contract decision. Chop is now the credible A2
direction, contingent on a new bounded feasibility+qualification
proposal (mismatch ripple σ, cold/hot, ron, CIC/demod contract).

**Noise/flicker contribution (fnoicor=1, tt) [M]:** C05 ew 13.70
nV/√Hz, flicker ND 15.91 µVrms, SNDR201 78.8 dB (f1 FAIL retained);
mirror×4 → 15.47, fold×2 → 15.25, input×2 → 11.00 µVrms (ew 10.97).
Input-pair scaling moves flicker most in this test (operating-point
confound noted; contradicts fold-dominant CP006 reading — flagged for
owner/auditor, not resolved here). No variant closes f1 or 20 mV.

**Behavioural (20 evals) [E]:** AZ ND grid as coded (ΔQ/Caz treated
white) fails bare budget at all Caz/ΔQ≥1 fC — model superseded:
injection is primarily static residual offset (ΔQ/Caz = 0.5 mV/fC at
2 pF, itself over the 0.288 mV σ target if σ_ΔQ~1 fC [D]) plus an
unbounded sampled component [U, D-27 switches undesigned]. Corrected
evals retained alongside originals; neither is measured evidence.
Chop ND: total 3.54–4.31 µVrms at rejection ≥50 dB, 8.54 at 40 dB/
1.1 mV ripple [E]; sinc3 CIC rejection at fs/8,fs/4,fs/2 =
151/180/176 dB analytic [D] (exact decimation ratio/notch [U]) —
ripple rejection via CIC looks ample if demod aligns with nulls.

**PPA [E]:** AZ Caz=2 pF ≈1,500 µm²/OTA (~9,000 µm² ×6, per-OTA
metric 5,337→~6,837 µm² if caps count in 5,400 cap — owner cap
definition) + Chold in hold variant; power ~unchanged clocking
+1–2% est. Chop switches est. 2–6 kµm² ×6 OTAs, clocking +1–3%.
Freeze impact: either technique changes adc_timing → invalidates RTL
freeze candidate; architecture production HOLD stands.

## Gates summary

| gate | result |
|---|---|
| B legacy reproduce ±20 µV | PASS (4/4) |
| B candB-hot resid >500 µV | **FAIL (37.3 µV) → B main STOP** |
| B det19 / MC120 / tt σ / cold σ vs 0.93 ref | not spent / not evaluated |
| A2 AZ feasibility (det/mismatch/beh/Cov) | **FAIL → Phase2 STOP** |
| A2 chop feasibility | invalid decks; corrected tt probe 14.8 µV, gate not met (no MC evidence) |
| A2 Phase2 det19/MC120 | not spent |
| fnoicor=1, 20 mV | FAIL retained |
| Independent verification | PASS 11/11 |

## Owner decisions requested

1. B redesign: split extraction that also gates quasi-static
   gain-collapse (asymptote row), or retain legacy row — plus cold
   offset spec value + calibration-path confirmation. Do not adopt
   long-settle resid alone.
2. A2 next bounded proposal: branch-chop mismatch/cold/hot/ron +
   demod contract, and/or CDS-embedded/ping-pong AZ topology study.
   Phase1/Phase2 caps here are exhausted/stopped; new approval needed.
3. Flicker source discrepancy (input×2 vs fold-dominant record) and
   fnoicor=1 corner policy — unchanged, still owner-gated.

Files: `results.json`, `ledger.json`, `scripts/ba2.py`,
`scripts/verify.py`, `decks/`, `logs/`, `MANIFEST.sha256`.
