# Mission 068R slice 3 — Production gates: traceability / gap register

Date: 2026-12-25. Status: **CONDITIONAL_PASS as a register only.
Production: HOLD. No compliance claim. No security verdict.**

## Plain answer to the owner's architecture question

The feature set as built is recognisably a single-phase direct-connected
smart-meter SoC (metrology + DLMS/COSEM + load-switch interface + LCD/RTC),
but it **cannot yet be checked clause-by-clause against IS 16444 /
IS 15959 or any utility tender**, because the licensed numeric limits,
object tables and tender clauses are not in the workspace. This slice
therefore does not invent them. It produces the exact shopping/input list
and the checks to run once those documents arrive, plus the independent
security-review gate that must pass before production.

Provisional product point (owner target, **not verified, not a claim**):
single-phase, 230 V / 50 Hz / 10(60) A to evaluate, Class 1 intended,
active-energy billing, reactive informational, DLMS/COSEM, internal
load-switch interface, GF180MCU, 3.3×3.3 mm die, 16 KB imem + external
SPI flash overlay. Sources: `recovery/cp007_product/CP007_STANDARDS_MATRIX.md`,
`recovery/cp005_product/PRODUCT_SECURITY_MATRIX_CP005.md`,
`recovery/cp003/spec/CP003_PRODUCT_DEFINITION.md`, `SOC_PLAN.md`
(all paths relative to `project/meter/`).

## What was reused (not recreated)

- CP007 standards matrix: 28 rows R1–R28, every numeric limit
  `TBD-licensed-text`, clause map from the accessible BIS Product Manual
  PM/IS 16444 (Part 1)/6 (Oct 2026), edition-chain warning
  (IS 16444 Pt1 Amdt 1–4; IS 13779:2020; IS 15884:2024;
  IS 15959 Pt1 Amdt 1–6 / Pt2 Amdt 1–3). This slice carries R1–R28
  forward unchanged in substance and adds tender/security/production rows.
- CP005 product/security matrix: ROM-vs-eFuse, Ed25519 memory shortfall,
  CRC32-only boot FAIL.
- CP003 product definition: owner decisions D1–D8 (direct vs transformer,
  1φ vs 3φ, class, ratings, sensor, PSU/clock/cal, reactive claim,
  contractual SNDR) — still the decision list; none is closed by this slice.
- Firmware/RTL evidence files under `fw/*_RESULTS.md` and `rtl/*.v`
  (cited per feature in `FEATURE_SPEC_LIST.md`).

## Deliverables in this folder

| File | Content |
|---|---|
| `FEATURE_SPEC_LIST.md` | Final feature/spec list as built: implemented / partial / missing, evidence path per feature |
| `TRACEABILITY_GAP_REGISTER.md` + `.csv` | Requirement area → exact source document to obtain → check to perform → current evidence → gap → owner input needed |
| `SECURITY_REVIEW_GATE.md` | Independent security review scope, threat areas, evidence-pack checklist, pass-criteria *process* (no fake verdict) |
| `SUMMARY.md` | This file: production gate list |

## Explicit production gate list — NO production until ALL pass

Production = tapeout-for-product / BIS licence application / customer
commitment / datasheet class or security claim. First-silicon
engineering samples explicitly labelled non-production are a separate
owner decision and do not waive any gate below.

| Gate | Gate statement | Current state | Evidence / register row |
|---|---|---|---|
| G1 Spec freeze vs licensed standards | Licensed texts procured (P1 list in register), every R1–R20/R22 row filled with clause + numeric limit + test method copied from licensed text, feature list re-checked, deviations dispositioned, spec frozen and signed by owner | **BLOCKED** — no licensed text in workspace; all limits TBD | Register T01–T22 |
| G2 Spec freeze vs tender | Target utility/DISCOM/AMISP tender (or explicit "no tender, BIS-only" owner decision) obtained; comms, prepaid location, events, display, SNDR/THD contractual check, SLA features frozen against it | **BLOCKED** — no tender in workspace | Register T27–T30 |
| G3 Independent security review | Independent reviewer (not the design author/agent) reviews evidence pack in `SECURITY_REVIEW_GATE.md`; all critical/high findings closed or owner-risk-accepted in writing; re-review of fixes | **NOT STARTED; known FAILs open** (below) | `SECURITY_REVIEW_GATE.md` |
| G4 Security FAIL closure (precondition for G3 pass) | CRC32 overlay/boot authentication, plaintext keys in external NOR, absent-flash legacy-public fallback, authz/audit firmware-size fit, POR/bias_valid, DFT/test interlock — each fixed in design or explicitly scoped out of production claim by owner | **FAIL / open** | Register T31–T36 |
| G5 POR42 | Owner fills completed + separate execution approval + 42-run plan executed and passed (raw overshoot, bias_valid gating, no conversion/relay before bias_valid) | **Reserved, not executed** | Register T35 |
| G6 Flicker / foundry | fnoicor/flicker model question resolved via foundry channel (screen14/foundry send separately approved) or chopped-noise qualification proves the internal SNDR target with the pessimistic model; 20 mV / low-current path dispositioned | **Open; fnoicor=1 FAIL retained** | Register T37 |
| G7 RTL freeze | RTL freeze candidate signed by owner (incl. security RTL changes from G4, POR/bias_valid interface, DFT interlock), then routing convergence to zero violations + post-route STA/DRC/LVS | **Unsigned; routing not converged** (259 violations at iter4 preserved; later figure unverified — do not cite) | Register T38 |
| G8 Analog/AFE closure | Mux single-chain AFE drawn layout DRC/LVS/RC-PEX + post-layout sim, CGA redesign, crosstalk proof, BG trim MC, tran-noise — specs met at ≤105 °C (owner temp cap) | **Open** (Missions 063–067 retained FAILs) | Register T39 |
| G9 Meter-level type test | Finished meter (board, sensor, PSU, enclosure, comms module) passes BIS Scheme-I type tests + DLMS protocol test at recognised lab; QCO 2023 licence route via manufacturer | **Not started; no meter hardware** | Register T01, T25 |
| G10 Owner product decisions | D1–D8 (CP003) + comms architecture, prepaid in-meter vs HES/MDM, BIS-only vs BIS+IEC, sensor/isolation, ratings freeze — recorded decisions, not defaults | **Open** | Register T40 |

No gate may be waived by schedule pressure, by a CONDITIONAL_PASS
checkpoint label, or by simulation-only evidence where the gate requires
licensed text, independent review, or meter-level test.

## Known security FAILs carried into G3/G4 (not re-litigated here)

1. CRC32 boot A/B + overlay payloads: corruption detection, **not
   authentication** (`fw/BOOT_RESULTS.md`, `fw/OVERLAY_RESULTS.md`,
   CP005 §2).
2. DLMS keys / cal / energy state in external NOR; plaintext-key exposure
   if flash is read out (`fw/SEC_STORE_RESULTS.md`, CP005 D-20).
3. Absent/unprovisioned-flash path must never fall back to legacy public
   client in production; fail-closed behaviour evidenced for
   present-but-unprovisioned flash, absent-flash case to be re-proven
   (`fw/SEC_STORE_RESULTS.md`, `fw/SET_RESULTS.md` legacy-public note).
4. Authorization/audit firmware does not fit reserve as measured
   (authz+audit ≈838 B vs reserve; integrated build reserve-gate FAIL —
   see MEMORY/host-build records; re-measure on frozen build).
5. POR / bias_valid: bandgap startup overshoot contained by gating
   proposal only; no bias_valid in FW/RTL as last recorded; POR42 reserved.
6. DFT/test interlock: test/scan/debug access must be interlocked with
   production lock state; no evidence pack yet.

## What this slice did NOT do

- Did not invent any numeric limit, clause text, or tender clause.
- Did not perform or simulate an independent security review, and gives
  no security verdict.
- Did not purchase standards, contact a lab/foundry, push, or zip.
- Did not change any spec, rating, or architecture decision.

## Next owner inputs (batched, in priority order)

1. Approve P1 licensed procurement (IS 16444 Pt1 + Amdt 1–4,
   IS 13779:2020, IS 15959 Pt1 + Amdt 1–6, IS 15959 Pt2 + Amdt 1–3) —
   exact titles in register.
2. Name target tender route: specific DISCOM/AMISP RFP, other utility
   tender, or explicit BIS-only/no-tender decision.
3. Decide comms (WAN cellular / NAN RF-PLC / plug-in CPCM), prepaid
   location, BIS-only vs BIS+IEC, sensor/isolation, ratings freeze.
4. Decide security scope for first production intent: ROM root-of-trust
   (+ eFuse complement?) vs explicitly integrity-only non-production
   silicon; appoint independent security reviewer.
5. POR42 owner fills + execution approval when ready (separate gate).
