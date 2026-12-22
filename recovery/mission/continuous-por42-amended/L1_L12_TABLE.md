# POR42 L1–L12 limits table — AMENDED, owner review, NO EXECUTION

**Decision recorded 2026-12-22: AMEND before approval.** 42 runs are
**diagnostic only**; temperature qualification remains open; a diagnostic
PASS is not PVT, metering, or production qualification. Production NOT
approved. Target-MCU cap-2 build is a **separate** approval, not bundled.
Labels: [M] measured/recorded · [P] proposed · [U] unknown/owner-fill ·
[F] frozen by owner amendment.

Two verdicts, never conflated: **R = raw node** (unchanged acceptance,
FAILs today) and **G = gated validity** (what gating can deliver).
Passing G does not pass R.

| # | Limit | Amended value / definition | Basis / status |
|---|---|---|---|
| L1 | Raw nb overshoot, each of 6 channels, ramps 1 µs/100 µs/10 ms | **≤50 mV** above settled final. Current @1 µs: typ 332.2 mV (**6.64×**), ss 406.7 mV (**8.13×**), ff 374.6 mV (**7.49×**) — exceedance **6.6–8.1×**, FAIL retained | [F] retained by owner; [M] CHV26 |
| L2 | Raw nb final window / latch | Final within **±50 mV** of deck settled value; no latch; no sustained oscillation >50 mV pk-pk after VALID | [M] unchanged; oscillation bound [P] |
| L3 | Raw vref overshoot | Report peak (2.32–2.73 V vs 1.216 V final [M]); **no raw pass claimed**. Owner sets raw vref limit or accepts report-only | [U] owner-fill |
| L4 | Gated validity | `bias_valid` asserts **only if** vref in L5 band AND every monitored nb within **50 mV** of settled AND L6 dwell complete; **zero** valid-while-out-of-band samples in any deck | [P], threshold = L1 |
| L5 | vref qualification band | **1.156–1.276 V** accepted as **provisional startup check only — NOT a metering accuracy specification**. Metering reference accuracy/tempco/drift remain separate specs [U]; no accuracy claim may be derived from this band. Comparator reference must NOT derive from vref | [F] status amended; band [P] |
| L6 | Dwell | **≥20 µs uninterrupted validity** before VALID. Timer **resets to zero whenever bias (any monitored nb) or reference (vref) becomes invalid**; no partial credit, no accumulation across excursions, no averaging. VALID asserts only at the end of one continuous ≥20 µs all-valid interval | [F] amended by owner |
| L7 | Comparator budget | Assert threshold = 50 − \|offset\| − hyst/2 − \|ref err\| mV; brackets offset/hyst **0/5/10 mV** [P]; ss ideal-feed margin only 2.3 mV [M], naive 50 mV threshold prohibited | [M]/[P] |
| L8 | Time-to-valid + timing origin | **t0 = start of supply ramp** (instant stimulus leaves its initial value). Limits measured **from t0**: **≤1 ms** @1 µs and 100 µs ramps, **≤20 ms** @10 ms ramp. Also report t_ramp_end (VDD reaches nominal final) and time-to-valid from t_ramp_end for transparency; the t0 figure is the gated one. Brownout: origin = dip start, also report from recovery crossing | [F] origin amended; values [P] |
| L9 | Brownout | Async deassert on any invalid excursion (L6 timer resets); re-qualify via WAIT_VREF+full L6 dwell, never BROWNOUT→VALID; relay freeze + save-once; dip depths shallow/deep voltages [U] owner-fill (6E) | [P]/[U] |
| L10 | Hold / no premature action | While ¬bias_valid: **zero conversion triggers, zero conversion_valid samples, zero accumulated metrology samples, zero relay activation** (relay_coil_en=0, no drive pulse), DLMS mutation denied, cal/trim denied, test_en=0. Checker timestamps every conversion/relay event vs t_VALID; **any event before t_VALID, or after a deassert before re-VALID, = G FAIL**, zero tolerance | [F] strengthened by owner |
| L11 | Temperature / scope | **42 runs diagnostic only.** Process typ/ss/ff only; temperature **not in cap**, temperature qualification **open**. Deck temperature recorded, not varied. Diagnostic PASS ≠ PVT-complete, ≠ metering qualification, ≠ production approval | [F] amended by owner |
| L12 | Anchor | Gated decks run only if anchor reproduces CHV26 332.2/406.7/374.6 mV @1 µs within **±5 mV** [P]; mismatch stops campaign, no tuning | [M]/[P] |

## Remaining owner fills before execution can be approved
L3 raw vref limit or report-only acceptance · L9/6E dip voltages and relay
safe-state · topology T production pick (chV-only vs all-six; both in
matrix) · acceptance interpretation (a) gating + analog fix so R can pass
vs (b) signed re-definition to G · checker sampling interval for L6/L10
event detection (must be stated pre-run so a sub-interval excursion cannot
hide). Silence = HOLD.

## Separate approvals (not bundled)
- POR42 diagnostic: "Approve POR42 diagnostic cap 42 with L1–L12 as
  amended [fills attached], stop rules as written, verdicts R/G separate,
  temperature qualification open."
- Target-MCU cap-2: separate wording with 6A/6B/6C picks and reserve
  disposition. Approving one does not approve the other.
Screen14 / foundry / Phase B147 / adoption / freeze remain HOLD regardless.
