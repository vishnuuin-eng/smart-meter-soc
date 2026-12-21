# Offline slice 4 — area levers vs R0, POR contract v0.2, dxmax triple-gate

**Offline only. No live sim/MC/ngspice, no layout drawn, no DRC/LVS/PEX,
no install, no freeze signing, no push, NO FIT CLAIM, no registration
claim, no adoption claim.** Inputs: `../continuous-offline3-layout/`
(R0 restatement, σ split, PDK guard/well rules, baseline draft),
`../continuous-offline3-aeic/` (UNREGISTERED dxmax evaluator),
`../continuous-offline3-smart/` (D-31/chV/cal), plus
`../continuous-next-physical/AFE_AREA_REDUCTION.md` (O1–O7) and
`../continuous-offline2-aeic/IP_CONTRACTS_LDO_POR_RTC.md`.
Labels: [M] measured/file-verified · [E] estimate · [P] proposal/
sensitivity · [U] unknown · [S] synthetic arithmetic. Units kµm²
unless stated. Deliverables: this report · `area_levers.py` ·
`por_contract.py` · `dxmax_triple_gate.py` · `test_offline4.py`
(17 tests, all pass, plain python3) · `run_offline4.py` →
`results.json` (generated) · `MANIFEST.sha256`.

**FAILs retained, unchanged:** REG C05 MC FAIL (offset-dominated;
tt σ 0.720 > 0.70 mV, cold composed max60 1640 µV); fnoicor=1
SNDR ≈78.8 dB FAIL; 20 mV FAIL; chV overshoot reported; DRT not
converged (259 @iter4 [M], 231 unverified not cited); AFE fit
unproven; F5 preferred research, candB fallback, adoption HOLD;
flicker / RTL freeze / KLayout / RD-012 / 3-hourly gates untouched.
CPA unknown (human time unrecorded — no CPA number stated).

## 1. AFE area gap levers — quantified against R0, compatibility-checked

The advance over prior slices: published saving stacks were stated
against the historical ~360 mid, which offline2/3 showed is not
identifiable (readings A/B/C). Here every stack is applied **only**
to a named, compatible baseline variant, with interval pairing
discipline (low total = low baseline − high saving = optimistic
corner, not a forecast). R0 nominal **396.89** vs keepout **330.0**
(gap **+66.89**, 20.3% of keepout) and vs usable/reserve **297.0**
(gap **+99.89**) [M arithmetic, offline2]. Required gross saving
from R0: 66.89 to keepout, 99.89 to reserve — before any adder.

### 1.1 Lever pools [E, AFE_AREA_REDUCTION O1–O7] and their conditions

| Lever | Saving | Bookable only if | Main risk / evidence still needed |
|---|---:|---|---|
| O1 REG deletes Rnb/Rpb, vs 1k pair | 1.5–6.4 | baseline signed 1k + pair-included; REG adopted (A1) | replica matching, MC σ, extracted nb noise |
| O1 REG, vs 350 Ω/sq pair | 22.5–48.4 | baseline signed 350 Ω/sq (D1) | same; pool does not exist on a 1k baseline |
| O2 cap-dummy sharing 25/40/50% | 12.7 / 20.3 / 25.4 | shared-array A/B layout + ratio PEX + mismatch MC | **highest matching risk**; dummy-tie R [U] |
| O3 decap sharing/under-routing | 5.4–15.0 | extracted nb noise/PSRR at reduced Cnb (2 pF is part of REG result [M]) | D-31 spectrum [U]; overlaps O5 — count once |
| O4 OTA multiplier 4.0→3.5× | 0–11.3 | cell would otherwise land at 4.0× | 0 if cell lands 2.5×; CC/finger discipline |
| O5 guard/routing 3/5/8 pts | 8–11 / 13–19 / 21–30 | PDK rules permit shared rings (offline3: equipotential merge 0.6 µm cheap; split-potential 1.4–1.7, DNWELL split 5.42 µm/crossing [M deck]) | latch-up manual rules [U]; substrate crosstalk |
| O6 lay out bandgap/comp/switches first | **0 by construction** | layout gate opens | retires [U] (bandgap 75.0 point [U] > whole gap), either direction |
| O7 keepout renegotiation | **not a saving** | owner + freeze decision | nominal +554.9 µm width / +60.5 µm height [M arith.] |

### 1.2 Stacks on compatible baselines (generated, `results.json`)

| Baseline + stack | Total | Gap vs 330 | Gap vs 297 |
|---|---:|---:|---:|
| R0 + conservative (22–31) | 365.89–374.89 | +35.89…+44.89 | +68.89…+77.89 |
| R0 + moderate (35–48) | 348.89–361.89 | +18.89…+31.89 | +51.89…+64.89 |
| R0 (350 pair-included reading) + aggressive (60–95) | 301.89–336.89 | −28.11…+6.89 | **+4.89…+39.89** |
| Pair-excluded 350 (421.89–446.89) + aggressive | 326.89–386.89 | −3.11…+56.89 | +29.89…+89.89 |
| OVL-45 (361.17) + moderate-without-O5 (23.20–30.96) | 330.21–337.97 | **+0.21…+7.97** | +33.21…+40.97 |
| OVL-50 (357.20) + moderate-without-O5 | 326.24–334.00 | −3.76…+4.00 | +29.24…+37.00 |
| R0 + AZ/CDS adder (9–15) + moderate | 357.89–376.89 | +27.89…+46.89 | +60.89…+79.89 |
| R0 + ping-pong adder (30–50) + moderate | 378.89–411.89 | +48.89…+81.89 | +81.89…+114.89 |

Readings, stated plainly:

1. **No compatible stack reaches the 297 reserve frame** — not even
   aggressive at its optimistic corner (+4.89). Reserve closure
   needs O7, [U] rows landing low (O6 evidence), or scope change.
2. Keepout crossing appears only in optimistic-corner pairings
   that require the 350 Ω/sq baseline to be real *and* the highest
   matching/latch-up-risk levers at full value. That is an
   arithmetic corner, **not a fit claim**.
3. **Double-count trap quantified:** overlap accounting (OVL-45/50)
   and O5 draw on the same routing/guard pool. Removing O5 from
   moderate gives 23.20–30.96 [E arithmetic]; OVL-45 + that stack
   still lands at 330.21 best-corner — over keepout. Anyone
   stacking OVL-45 + full moderate (→313–326) is double-counting
   ~11–17 of routing pool.
4. Flicker adders are first-order: AZ/CDS raises required saving
   to 75.89–81.89 (keepout) / 108.89–114.89 (reserve);
   ping-pong to 96.89–116.89 / 129.89–149.89. Area and flicker
   architecture remain one owner decision.
5. **Offset-resizing couples back into area** [P sensitivity]:
   offline3 σ split repriced T2 (σ→0.61) at WL ×1.51
   (input+fold) / ×1.92 (input only) / ×1.39 (all three). If the
   resized devices are 10/20/30% of the 73.44 OTA row [U share],
   layout adder = 3.75/7.49/11.24 (×1.51) up to 6.76/13.51/20.27
   (×1.92) — i.e. σ closure can consume the entire conservative
   stack. Gate-share must be extracted from decks before any
   resize is area-booked; schematic change + re-verification
   under a future approved budget in any case.
6. Excluded [U] rows remain excluded, not zero: POR/LDO/RTC
   inside-keepout undecided (each 10 inside ≈ +12.5 at 25%
   routing [P]), ESD/pad/IO, test/trim/OTP, phi generation,
   input mux/protection, Vref buffers.

Forbidden pairings are encoded in `area_levers.py` and tested:
aggressive on 1k, full O5 on OVL baselines, O3+full O5, AZ/CDS +
ping-pong together, O6/O7 as savings, any stack on the unsigned
0.31–0.42 roll-up. Next step is unchanged and owner-side: sign
baseline D1–D4 (`continuous-offline3-layout/BASELINE_RECORD_DRAFT.md`);
until then no saving is bookable.

## 2. IP contract advance — POR / brown-out v0.2 (one of POR/LDO/RTC)

POR was priority 1 in offline2 (cheapest, blocks startup/D-24/
freeze scope); LDO and RTC are **not** advanced in this slice.
v0.2 turns the sketch into a checkable contract. **No supply spec
is invented:** AVDD 3.3 V nom, 3.0–3.6 V stress corners [M];
`vmin_op`, ripple, bias-valid voltage, D-24 save budget remain
[U]/owner-[P], and the code returns `None` for the bias-valid row
rather than faking a number.

- **Interface [P]:** `por_n` async-assert/sync-release,
  `brownout_warn` (D-24 early warning), gates default OFF whenever
  `por_n=0` (switches contract), reset must not release before
  Vref/bias valid (bandgap startup <30 µs [M] is a predecessor,
  not a substitute), re-assert on any dip that invalidates bias.
- **State machine (contract, not RTL)** — `OFF → ASSERTED →
  WAIT_BIAS → RELEASED`, `RELEASED ⇄ RELEASED_WARN` on warn/
  recover, any state → `ASSERTED` on below-fall, → `OFF` on rail
  absent. Illegal transitions (e.g. release without `bias_valid`)
  abstain in code; outputs per state are tabulated in
  `por_contract.OUTPUTS`. Brown-out lands in `ASSERTED`, not
  `OFF`, so D-24 save state stays distinguishable from cold start.
- **Equations (UNREGISTERED candidates [E]):**
  `Vth=(Vref+Vos)(1+Rtop/Rbot)`; hysteresis `ΔV=Vrise−Vfall`;
  `t_lead≈C_hold·ΔV_warn/I_load`; inverse
  `C_hold≥I_load·t_save/ΔV_allow`; divider Iq `VDD/(Rtop+Rbot)`;
  threshold error RSS + worst-case (independence must be declared
  by caller — systematic terms listed separately).
- **Parametric acceptance [P, owner freezes numbers]:**
  hysteresis > ripple + 2·err; worst-case release
  `Vrise−err ≥ vmin_op`; assert-before-bias-invalid [U until
  bias-valid voltage is contracted]; no chatter on slow ramp;
  warn lead time vs firmware save budget [U].
- **Synthetic arithmetic [S] only** (`results.json`): 1.2 V ref
  1:1 divider → Vth 2.4 V; 3.3 V/2 MΩ → 1.65 µA; hold-up for
  10 mA × 5 ms / 0.3 V → 166.7 µF (external-cap class — shows
  D-24 energy cannot be assumed on-chip); error terms
  1.0/0.5/0.4/0.6% → RSS 31.9 mV, worst-case 60.0 mV at 2.4 V.
  None of these is a spec, a sizing, or a PPA claim; Iq/area
  budgets stay owner-[P] placeholders.
- **Failing-first holdout (proposal, NOT approved):** predict
  assert/release/warn voltages + lead time from divider/reference
  model, hash before decks; holdout = slow-ramp + brown-out-dip
  profiles disjoint from fit; MC threshold σ with n/seeds and
  sample-vs-CI policy pre-stated (cf. §3). Bounded deck count to
  be proposed only after supply spec + D-24 budget exist —
  proposing a number now would spend against [U] inputs.
- **Freeze coupling:** POR interface (thresholds form, warn
  contract, RTC-rail supervision scope [U]) is freeze-visible;
  decide scope before signing or pay re-freeze. LDO spec still
  follows PSU decision and feeds D-31; RTC still waits on
  crystal/backup decisions.

## 3. AEIC dxmax triple-gate extension — UNREGISTERED spec + synthetic tests

Extends the offline3 evaluator with the three separately-gated
quantities of `AEIC_SMART_NEXT.md` §1. **UNREGISTERED: no registry
mutation, no registration claim, RD-012 HOLD.** Model form and
fences inherit offline3 (`K=[1/(1+r)]·[A/(A+1+r)]`, r=0.5±0.01,
gain 60–80 dB explicit-dB, |Vos,sys|≤2.5 mV, dyn ≤50 µV,
unchopped/legacy-extraction only); r/gain dependences remain
unidentified candidate forms [E] at one validated point.

Gate rows (each limit caller-supplied [P]; **no defaults** — a
missing limit abstains, there is no partial pass):

| Gate | Value | Extra pre-stated inputs |
|---|---|---|
| (a) systematic | `K·|Vos,sys| + drift` | corner label mandatory; `cal_state` declared — post-cal residual **must** carry a separate drift row (offline3 cal: tt→cold drift −0.602 mV [M] class) |
| (b) random | `K·k_σ·σ_eff` | `k_σ` explicit; σ n≥2, basis sample/population, policy sample/CI-upper all pre-stated; CI-upper < point σ abstains as inconsistent |
| (c) dynamic | offset-removed residual | provenance `measured_fixture`/`synthetic`; `unknown` abstains |
| composed (derived) | (a)+(b)+(c) | reported always, gated only if caller supplies a limit; **can never mask a gate FAIL** (tested) |

Abstention (`NONFINITE|MISSING|DIMENSION|OUT_OF_FENCE|REGIME`):
all offline3 fences plus missing corner/cal-state/drift, missing
σ n/basis/policy, unknown dyn provenance, bare/mV-as-volts
quantities, chopped/AZ/CDS/multibit regime. Overall PASS requires
every gated row PASS.

Synthetic verification [S] (17 tests total across slice):
historical-class inputs (Vos,sys −0.662 mV, σ 0.954 mV n=60,
k=3, dyn 15 µV, limits 500/500/50) → sys 441.1 PASS, rand
1907.0 FAIL, dyn 15 PASS, composed 2363.2 µV, overall FAIL —
the composed historical FAIL is retained and now attributed to
the random row alone, which is the contract defect offline3
diagnosed. Masking test: composed PASS + sys FAIL ⇒ overall
FAIL. CI-upper policy and cal-drift addition verified
arithmetically. Registration would still require a blind
holdout under a separately approved budget (none approved).

## 4. What this slice does / does not settle

Settled (paperwork/arithmetic): lever pools with bookability
conditions; stacks only on compatible baselines — reserve frame
unreachable by levers alone, keepout crossing only at
350-baseline optimistic corners, OVL+O5 double-count quantified
(OVL-45 best corner 330.21, still over); flicker-adder and
σ-resize area couplings priced; POR contract advanced to a
state machine + parametric acceptance with [U] rows explicit;
triple-gate evaluator specified and synthetic-tested with
masking-proof composition. Not settled: signed baseline (D1–D4),
any [U] block area, fit — **not claimed**; POR numbers (supply/
D-24 [U]); LDO/RTC (not advanced); dxmax registration (blind
holdout, owner budget). Owner queue unchanged: baseline record,
flicker/architecture, MC-contract disposition, D31-1/CHV-1,
freeze/KLayout/RD-012. No live budget spent or proposed as
approved in this slice.
