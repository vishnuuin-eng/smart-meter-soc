# Layout/IP next — offset-reduction layout, POR>LDO>RTC contracts, AFE floorplan levers

**Offline only. No live sim, no layout drawn, no DRC/LVS/PEX, no push,
NO FIT CLAIM, no adoption/signoff claim.**
Labels: [M] measured/file-verified · [E] estimate · [P] proposal/
sensitivity · [U] unknown. Units kµm² unless stated.
Inputs: `../continuous-offline2-layout/REPORT.md` (R0 baseline),
`../continuous-layout-ip/` (REPORT, PRIMITIVE_QUAL_MATRIX),
`../continuous-next-physical/AFE_AREA_REDUCTION.md` (O1–O7),
`../day2-prep/PHYSICAL_PLAN.md` (device inventory),
`../continuous-reg-cold-exec/REPORT.md` (C05 + MC FAIL),
`../continuous-c7c8/IP_BACKLOG.md` + `P5_REUSABLE_IP_CONTRACTS.md`.
Arithmetic: `offset_scaling.py` + `test_offset_scaling.py` (all pass,
plain python3).

**FAILs retained, unchanged:** REG C05 MC FAIL (below); fnoicor=1
SNDR ≈78.8 dB; 20 mV ≈67.9 dB; DRT not converged; AFE fit unproven;
adoption HOLD (F5 preferred research, candB fallback); flicker,
RTL freeze, KLayout, RD-012, 3-hourly job gates untouched.

## 0. Baseline restated (the frame every number below hangs on)

- Keepout [380,380]–[2030,580] µm = **330.0** [M]; usable strip
  (180 µm height [E]) = **297.0**, also the ≤10%-reserve target [P].
- R0 nominal total **396.9** ⇒ gap **+66.9 vs keepout, +99.9 vs
  usable/reserve** [M arithmetic, offline2 §1]. R0 low 313.9 still
  exceeds usable by 16.9. Only the Int1 cap row (72.07) is [M];
  bandgap 75.0 is a point [U] with no range — the largest single
  uncertainty in the ledger.
- **C05 area accounting correction:** 5,337 µm² is gate area
  **OTA+bias complete**, and bias_gen is **shared ×1** across the
  six OTAs [M, AFE_AREA_REDUCTION O1] — it is *not* 5,337 × 6.
  Physical delta vs F5 (4,474, resistors excluded) = **+863 µm²
  gate once** ⇒ +2.2–3.5 layout at the 2.5–4× multiplier [E],
  before crediting deletion of the Rnb/Rpb pair (4–8 at
  ppolyf_u_1k, 25–50 at 350 Ω/sq [E]). Whether R0's bias row
  (nominal 11.0, range 2–20) already contains this increment is
  the recorded ambiguity (offline2 §3): do not add the delta and
  the resistor saving to R0 until the owner records the baseline
  reading (resistor type + bias contents + overlap A/B/C).

## 1. Offset reduction — what layout can and cannot buy

### 1.1 Which σ = 0.72, and what "needed" actually is

Two different 0.72 mV numbers exist; do not merge them:
comparator probit σ_offset 0.72 mV [M, C3 contract] and **OTA
(C05) MC offset σ_tt = 0.720 mV vs the ≤0.70 mV gate — FAIL**,
cold σ ≈0.95 mV [M, cold-exec Phase4]. This section is the OTA.

"Needed" has three tiers, and they differ by orders of magnitude:

| Tier | Requirement | σ needed | Verdict for layout sizing |
|---|---|---|---|
| T1 contract tt | σ_tt ≤ 0.70 mV [M gate] | 0.70 | Cheap: WL ×1.06 (below) |
| T2 margin | σ_tt ≤ 0.61 mV [M margin-miss threshold] | 0.61 | WL ×1.39 total-dominated |
| T3 cold MC as written | cold SC max60 ≤500 µV **and** mean+3σ ≤500 µV [M gate; observed 1640 / 1814 µV] | **≈0.034 mV** [P model] | **Impossible by sizing** — contract/architecture decision |

T3 derivation [P, folded-normal model in `offset_scaling.py`]:
cold SC error is offset-dominated, dx ≈ 666 µV per mV |Vos|
(660–672 [M]), on top of a deterministic systematic 432.5 µV [M].
Model dx = |432.5 + N(0, 666·σ_Vos)| µV (model mean/sd at
σ=0.95: 619/453 vs observed 593/407 — neighbourhood, not exact).
Mean+3σ ≤ 500 then requires σ_dx ≤ 22.5 µV ⇒ σ_Vos ≤ 0.034 mV.
Pelgrom area factor vs cold 0.95: (0.95/0.034)² ≈ **780×** the
input-pair WL — pair gate 468 µm² → ~365 kµm² *per OTA*. Absurd;
no dummy/guard/CC technique changes random Pelgrom σ. Even with
the systematic fully removed (µ=0), mean+3σ ≤500 needs
σ_dx ≤191.8 µV ⇒ **σ_Vos ≤0.288 mV**, WL ×6.25 vs tt / ×10.9 vs
cold. Conclusion, stated plainly: **the cold MC contract as
written cannot be closed by device sizing.** The owner options
are the ones already on record — offset-removed settling
extraction, a separate Vos budget, AZ/CDS/chopping (flicker-gated,
+9–15 area [E]), or trim — each a contract/architecture decision,
none taken here. Layout work below targets T1/T2 and *not making
σ worse than schematic MC*; it must not be sold as T3 closure.

### 1.2 Input-pair area scaling (Pelgrom, σ ∝ 1/√WL)

Input pair mp1/mp2: 130/1.8 µm, m13×10 µm fingers, gate 234 µm²
each, 468/pair [M decks]. WL multiplier to reach a target,
*if the scaled devices dominate total σ variance*:

| σ target (mV) | 0.70 | 0.61 | 0.565 (F5 class) | 0.50 | 0.40 | 0.288 (T3 µ=0) |
|---|---:|---:|---:|---:|---:|---:|
| WL factor | 1.06 | 1.39 | 1.62 | 2.07 | 3.24 | 6.25 |
| Δgate, 6 OTAs (kµm²) | 0.16 | 1.11 | 1.75 | 3.02 | 6.29 | 14.75 |
| Δlayout sensitivity ×2.5–4 on Δgate [P] | 0.4–0.7 | 2.8–4.4 | 4.4–7.0 | 7.5–12.1 | 15.7–25.2 | 36.9–59.0 |

The Δlayout row is an upper-bound sensitivity, not a ledger entry:
the 2.5–4× multiplier already houses dummies/wells/spacing, and
re-applying it to the delta double-counts part of that. Even so,
T2 costs only ~3–4 kµm² against a 66.9 gap — offset margin is
*not* the area problem at T1/T2; at T3-µ=0 it becomes one
(37–59, i.e. most of the gap, before routing).

**Contributor-split caveat [U]:** total σ is not input-pair-only.
The fold pair mnf1/mnf2 (110/7.9, gate 869 each [M]) is recorded
flicker+offset dominant. If the input pair carries only fraction
*f* of σ variance, scaling it alone needs:

| f \ target | 0.70 | 0.61 | 0.50 | 0.40 |
|---|---:|---:|---:|---:|
| 1.0 | 1.06 | 1.39 | 2.07 | 3.24 |
| 0.8 | 1.07 | 1.55 | 2.84 | 7.37 |
| 0.6 | 1.10 | 1.89 | 7.32 | unreachable |
| 0.5 | 1.12 | 2.30 | unreachable | unreachable |

So before any resizing, the σ variance split (input / fold /
mirror / cascode) must be extracted from the existing MC decks
offline or a future approved MC — otherwise a 2× input pair may
buy almost nothing. Scaling input+fold together at constant
ratio is the fallback; fold gate is 1,738/pair, so ×1.39 on both
pairs = Δgate (468+1,738)×0.39×6 ≈ 5.2 kµm², Δlayout ~13–21 [P].

**How to scale matters electrically, not just geometrically:**
- Keep W/L (scale W and L by √a): gm, Vov, bias unchanged to
  first order; Cin and Cgd grow ~a — n1 summing-node Cp budget
  (733 fF baseline [M]) and SC charge transfer must be re-checked,
  PM/GBW re-verified. This is a schematic change, owner-visible,
  re-verify OP/SC/PM/SNDR — not a layout-only edit.
- W-only: gm↑, Vov↓, flicker/offset per area worse than Pelgrom
  ideal, Cin↑ fastest. L-only: gm↓, rout↑, PM/GBW move.
  Neither is free; √a/√a is the default proposal [P].
- Finger quantisation at the drawn 10 µm unit [M]: T2 (×1.39)
  ≈ m13→m15 with L 1.8→2.2 (WL ×1.41) or m16/L2.0 (×1.37);
  0.50 mV (×2.07) ≈ m19/L2.6 (×2.11). Odd/even finger counts must
  still CC-pair symmetrically (below) — prefer counts that split
  into equal interdigitated halves per member.

### 1.3 Common-centroid, dummy, guard — implications

CC/dummy/guard do **not** reduce random σ below schematic MC;
they prevent layout from *adding* systematic/gradient offset on
top of it. Their job is to make extracted σ ≈ schematic σ:

- **CC array:** input+fold pairs common-centroid, same
  orientation, no rotation/mirroring between members, centroid
  axis aligned to the expected thermal gradient (SRAM/digital
  north [E]); scripted centroid/orientation/environment audits
  (PRIMITIVE_QUAL_MATRIX M-P1, M-N1/N2 negative tests) — DRC
  cannot see matching intent.
- **Dummies:** dummy fingers both ends of each array (M-P1),
  tied to quiet rails, never floating (D-P4/D-N2). Footprint
  overhead falls as arrays grow: m13 pair +2 dummies = 28/26 =
  +7.7% finger count; m19 pair +2 = 40/38 = +5.3% [P arithmetic]
  — a small offsetting credit against §1.2, not a saving to book.
  The known 11 µm vs 10 µm fold-ref finger defect [M] must be
  unified first or every replica-matching claim is void (M-N3).
- **Guard/wells:** PMOS pair in one n-well tied to AVDD, equal
  well-edge distance both members (M-P1/M-P4); NMOS fold array
  substrate guard ring + separate analog ground return [P];
  well separation OTA/comparator/bandgap and latch-up spacing
  are [U] until PDK layout manual extraction — guard area is
  inside the routing/guard line (79.4 nominal) and the OTA
  multiplier simultaneously in the historical roll-up, which is
  exactly the overlap ambiguity (offline2 §2, ceiling 50.8).
  Do not book guard sharing (O5) and the full multiplier both.
- **Routing:** n1/n2 shortest, shielded, no phi crossings
  (M-P5/M-N5); larger pair ⇒ larger gate straps ⇒ strap-R
  asymmetry and ΔCp(n1) reported from PEX vs the 733 fF baseline
  before any σ claim. nb/pb star + per-OTA decap unchanged;
  REG replica devices share finger width/orientation/dummies
  with OTA devices (M-P3) or nb mismatch evidence is void.
- **Evidence order:** primitive qual (MOS template + dummy tie
  first) → OTA cell DRC/LVS/PEX → extracted offset MC vs
  schematic σ identical-condition. Extracted MC is a live budget
  (owner gate); nothing here authorises it.

## 2. POR > LDO > RTC — contract sketches (priority order)

All three are P1 product-completion IP, undesigned today [M,
IP_BACKLOG 8/10, P5 table]; supply spec, PSU interface and
whether they sit inside the AFE keepout are [U]. Priority
rationale: POR gates every other block's valid operation and the
D-24 power-fail save; LDO defines the supply every PSRR/noise
number hangs on (D-31 spectrum [U]); RTC is self-contained and
can be contracted last without blocking AFE closure. **Area
warning:** if any of these lands inside the keepout, each
10 kµm² of block adds ~12.5 to the R0 total at nominal 25%
routing [P arithmetic] — i.e. widens the 66.9 gap directly.
Floorplan intent (inside/outside) is an owner decision to record
before freeze, not after layout. Spec values below are contract
*slots* with [U]/[P] status — no invented thresholds.

### 2.1 POR / brown-out (first)

- **Function:** hold digital + AFE in reset until supplies and
  reference are valid; assert power-fail early enough for the
  D-24 save (energy/timestamp to NVM) before collapse; fail-safe
  relay/LCD state on brown-out.
- **Interfaces [P]:** `por_n` (async assert, sync release),
  `pfail_n` (early-warning, separate threshold), supply-valid
  inputs per domain (analog/digital/RTC-backup), bandgap-valid
  handshake — release must wait for Vref/bias valid, given the
  recorded chV startup overshoot / bandgap-startup root cause
  [M, cold-exec G0(i)]; POR must not mask that defect, it must
  sequence around it until fixed.
- **Contract slots:** rising/falling thresholds + hysteresis per
  domain [U — supply spec]; ramp-rate range (slow PSU ramp,
  hot-plug, dip/recovery) [U]; `pfail_n` lead time budget
  t_hold ≈ C_hold·ΔV/I_load vs D-24 save time [P form, values U];
  glitch immunity vs false-reset (metrology interruption cost);
  current consumption in backup/sleep; test override for
  production test [U].
- **Failing-first tests [P]:** ramp sweeps (µs→s), brown-out
  dips of graded depth/duration, supply sequencing permutations,
  threshold MC (σ vs hysteresis margin), extracted re-sim.
  Negative test: release before bandgap-valid must be impossible
  by construction, verified, not assumed.
- **Layout notes:** comparator/reference core CC + dummies as
  §1.3; keep sense dividers away from phi/digital; guard ring
  shared with bandgap only if substrate-noise evidence allows.

### 2.2 LDO / PSU interface (second)

- **Function:** regulate PSU input [U range] to analog/digital
  rails; the AFE's PSRR numbers (e.g. C05 109/98/58 dB at
  100 Hz/10 kHz/1 MHz [M]) are only as good as this rail plus
  the D-31 supply spectrum [U].
- **Interfaces [P]:** VIN, VOUT_A / VOUT_D (separate or shared —
  owner/architecture), enable from POR sequence, power-good to
  POR, current-limit/foldback behaviour into short, external vs
  on-chip output cap (stability/ESR window) [U].
- **Contract slots:** dropout at max load [U load table];
  PSRR(f) budget derived *backwards* from AFE error budget +
  D-31 spectrum assumption register [P method]; output noise
  density integrated over ADC band vs SNDR budget; load/line
  transient deviation + recovery vs SC sampling instants;
  quiescent current vs meter power budget [U]; pass-device area
  driver (I_max, dropout, SOA) — likely the largest single
  device on die, floorplan-first, EM/IR on rails.
- **Failing-first tests [P]:** stability across cap/ESR/load
  corners (phase margin at min/max load), PSRR(f) identical-
  condition vs spectrum register, transient + POR interaction
  (no reset chatter), short-circuit thermal [U package].
- **AEIC registry:** PSRR(f)/noise/transient equation sets join
  GAP-BG class specs (REGISTRY_GAPS) with blind holdouts;
  registration blocked on D-31 spectrum, as recorded.

### 2.3 RTC crystal oscillator + backup domain (third)

- **Function:** 32.768 kHz crystal oscillator [M backlog] +
  backup supply domain for timekeeping/tamper timestamps through
  mains loss.
- **Interfaces [P]:** XTAL in/out pads (ESD/IO ring dependency,
  P1 item 11), backup supply pin/domain isolation, 1 Hz / alarm
  / timestamp interface to digital, calibration/trim register
  (load-cap trim), tamper-event latch in backup domain.
- **Contract slots:** startup time + negative-resistance margin
  vs crystal ESR range [U crystal choice]; frequency accuracy
  ppm budget (crystal + load-cap trim step/range + tempco)
  [U — standards D-06 limits blocked on licensed texts];
  backup current budget ⇒ battery/supercap life
  t = Q/I_backup [P form, values U]; amplitude limiting for
  low-power vs startup reliability; leakage of domain isolation
  switches at temperature.
- **Failing-first tests [P]:** startup across ESR/cap corners
  and slow backup-supply ramp, MC on gm/ESR margin, injection
  pulling from phi/digital clocks (layout separation evidence),
  domain-crossing retention tests.
- **Layout notes:** guard ring + maximum separation from phi
  trunks and comparator latch; load caps CC-matched; crystal
  pads at die edge — floorplan ECO risk if contracted after
  freeze (recorded in critical path).

**Common contract template (all three):** pins/domains frozen in
writing → failing-first test list → identical-condition PVT/MC
(live budget, owner) → layout DRC/LVS/PEX (Magic ≠ foundry
signoff, KLayout A3 blocked) → PPA table → PASS/FAIL/BLOCKED
with FAILs retained → owner adoption gate. Sequence sketch [P]:
`PSU ramp → POR assert → LDO regulate → bandgap/bias valid →
por_n release → AFE/digital run`; on collapse the reverse with
`pfail_n` first. RTC backup domain is independent of this chain
by design.

## 3. AFE floorplan — next levers, quantified against R0

Gap to close: **66.9** (keepout) / **99.9** (reserve) at R0
nominal. Documented saving stacks [E, AFE_AREA_REDUCTION §3]
against that gap — note they were sized against the old stated
mid (~360), so against R0 they close less than their labels
suggest:

| Stack [E] | Saving | Residual vs keepout | Residual vs reserve |
|---|---:|---:|---:|
| Conservative (O1-1k+O2 25%+O3+O5 3pt, haircut) | 22–31 | **+35.9 to +44.9** | +68.9 to +77.9 |
| Moderate (O2 40%, O5 5pt) | 35–48 | **+18.9 to +31.9** | +51.9 to +64.9 |
| Aggressive (O1-350Ω/sq+O2 50%+O5 8pt+O4) | 60–95 | +6.9 to −28.1 | +39.9 to +4.9 |

Even the aggressive stack — which rests on the 350 Ω/sq resistor
baseline being real and takes the highest matching/latch-up
risks — does not reach the reserve frame. Adders not in R0 make
it worse: AZ/CDS +9–15 [E] (flicker-gated), ping-pong +30–50
(mutually exclusive), offset T2 scaling +2.8–4.4 [P §1.2],
POR/LDO/RTC inside keepout [U, ×1.25 with routing], ESD/trim/
phi-generation [U]. **No stack + adder combination above is a
fit claim.**

Ranked next levers (evidence order, owner gates noted):

1. **Baseline record (paperwork, now, no budget):** resistor
   type, bias-row contents (C05 delta §0), overlap reading A/B/C.
   Swing at stake ≤50 (offline2 §3) — larger than the
   conservative stack. Nothing may be subtracted before this.
2. **O6 retire [U] by layout when gate opens:** bandgap 75.0
   point [U] — sensitivity ±50% moves R0 total to 350.0/443.8
   [P, offline2 §1]; even half-size bandgap leaves gap +20.0.
   Comparator (15 nom) + switches D-27 (20 nom) likewise.
   Cheapest uncertainty retirement, in either direction.
3. **O2 cap dummy sharing:** 12.7 / 20.3 / 25.4 at 25/40/50%
   recovery of the ~50.8 dummy overhead [E]; highest matching
   risk, needs ratio PEX + mismatch MC A/B vs unshared, dummy-
   tie mesh R extracted first (D-P1). Centre-shared floorplan
   (star max 1246→841 µm [M geometry]) *spends* one O2 boundary
   — decide jointly, west-shared remains planning default.
4. **O5 guard/routing discipline:** 8–11 / 13–19 / 21–30 at
   3/5/8 points of subtotal [E]; void if PDK rules force
   per-block rings — PDK rule extraction (guard/well/latch-up/
   triple-well) is the offline predecessor, no budget.
5. **O3 decap sharing/under-routing:** 5.4–15.0 [E]; overlaps
   O5, count once; Cnb 2 pF is part of the REG noise result
   [M], not free to delete.
6. **O4 OTA multiplier 4.0→3.5×:** ≈11.3 [E]; only real if the
   cell would otherwise land at 4.0×; two-row folding must
   preserve CC pairs (§1.3) and the 180 µm strip height.
7. **O1 REG/C05 resistor deletion:** +1.5–6.4 (1k baseline) or
   +22.5–48.4 (350 baseline) [E], minus C05 delta +2.2–3.5
   layout [E §0] if not already in the bias row; bookable only
   after lever 1 + A1 adoption. Electrical value (tolerance/
   supply-tracking classes deleted [M]) stands regardless.
8. **O7 keepout renegotiation (owner + freeze gate):** nominal
   needs +554.9 µm width (+33.6%) or +60.5 µm height (usable
   180→240.5) [M arithmetic, offline2 §5]; height is more
   area-efficient (429.9 vs 441.0 new keepout) but eats digital/
   SRAM and changes slice aspect. Size it to a named baseline +
   named adders (AZ? POR/LDO/RTC inside?) at the freeze
   decision — sizing to R0 low re-opens on any [U] row landing
   above low.

**Decision coupling, one line each:** flicker policy (A4) sets
the AZ adder and RTL timing; offset contract (T3) sets whether
§1.2 sizing is margin or futility; POR/LDO/RTC placement sets
whether §2 area hits the keepout; baseline record (lever 1)
sets whether any saving above is real. Floorplan freeze before
those four records exist would freeze arithmetic, not silicon.

## 4. What this slice does / does not settle

Settled (paperwork): T1/T2 offset sizing cost is small (×1.06/
×1.39 WL, ~0.4–4.4 layout) *if* contributor split cooperates;
T3 cold MC is not closable by sizing (σ_needed ≈0.034 mV,
~780× area) — owner contract decision required; C05 area is
+863 gate once, not ×6; POR>LDO>RTC contract slots + sequence;
stacks vs R0 residual gaps (moderate still +18.9–31.9 over).
Not settled: σ variance split [U]; any [U] block area; PDK
guard/well rules; supply/PSU/D-31 specs; POR/LDO/RTC placement;
fit — **not claimed at any scenario above**.
Next offline-safe steps: σ-split extraction from existing MC
output files; PDK rule-extraction checklist; baseline-record
draft for owner signature; D-31 spectrum assumption register.
