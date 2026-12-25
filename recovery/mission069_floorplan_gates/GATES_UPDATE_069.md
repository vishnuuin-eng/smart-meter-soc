# Mission 069 slice C — compliance/security gates update: parallel AFE + 8 KB imem overlay

Date: 2026-12-25. Production: **HOLD**. No compliance claim, no security
verdict, **no numeric standard limit invented** — licensed IS 16444 /
IS 13779 / IS 15959 texts and any utility tender are still not in the
workspace (Mission 068 gates, unchanged). This file is a delta on
`../mission068_gates/` (48-feature list, 40-row register T01–T40,
security gate S1–S12, production gates G1–G10), which remains the base.

## Architecture delta being gated (owner choice)

| | Mission 068 base | Mission 069 architecture |
|---|---|---|
| AFE | Mux single-chain, 0.33 mm² keepout, sequential V/I/N + digital phase comp, CGA settling FAIL retained | Parallel 3-channel V/I/N, simultaneous sampling, 1.50 mm² south-strip keepout (2540×591 µm), nothing drawn yet |
| imem | 16 KB, resident FW 14,718 B (10.2% reserve) | 8 KB (8 macros; 12 SRAM total), ≥~6.5 KB of today's resident FW must move to SPI-flash overlay via 1 KB dmem window / 1 KB-payload slots |
| AFE power | 1.2–2.0 mW (estimate, not measured) | 4.77 mW tt measured sim on superseded parallel design (corrected range 4.0–4.3 mW); Δ ≈ +2.8–3.6 mW estimate |
| Overlay role | Rare DLMS SET/block/event paths only; metering/GET overlay-independent | Overlay becomes load-bearing for a large fraction of firmware; resident-set definition is now a security + availability decision |
| Floorplan | GPL density 47%, GRT congestion 0, DRT 259 violations @iter4 (231@iter5 unverified) | GPL 0.460 measured, GRT congestion 3, WL −11.6% (Mission 068R trial); DRT bounded attempt this slice — see SUMMARY.md |

What this delta does **not** change: G1 (licensed texts), G2 (tender),
G5 (POR42 reserved), G6 (flicker/foundry), G9 (meter type test),
G10 (owner product decisions D1–D8) are untouched and still blocking.
Parallel sampling removes the mux/CGA slot-settling question; it does
not retire flicker, 20 mV/low-current, BG trim MC, or tran-noise FAILs.

## 1. Overlay / authentication security review items (new + sharpened)

Base FAILs carried forward unchanged: CRC32-only boot/overlay
(not authentication), plaintext keys/state in external NOR,
legacy-public fallback to re-prove absent-flash, authz/audit size,
POR/bias_valid, DFT interlock (068 §3). The 8 KB overlay architecture
adds or sharpens the following review items — each must be dispositioned
in the independent review (068 SECURITY_REVIEW_GATE S1–S12), none is
closed by this document:

- **O1 Resident-set definition.** Exactly which code stays in 8 KB
  resident imem must be frozen and justified: boot/overlay verifier,
  DLMS association + authorization, crypto key handling, metrology/
  energy accumulation, relay safety, watchdog/POR gating. Anything
  security-deciding that lives in overlay inherits overlay authenticity
  — if overlay is CRC32-only, that decision is attacker-controlled.
  Review item: resident/overlay partition table with per-module trust
  classification, signed off before RTL/FW freeze.
- **O2 Verifier chicken-and-egg.** The image verifier (and any
  Ed25519/signature code, 3–6 KB estimate vs reserve, CP005) must
  itself be resident or ROM-anchored; a verifier loaded from the
  overlay it verifies is a FAIL by construction. 8 KB resident makes
  this materially harder than 16 KB — verifier size is now on the
  critical path of the ROM-vs-eFuse root-of-trust decision (G4).
- **O3 Verify-then-execute TOCTOU.** Overlay payloads execute from a
  1 KB dmem window: review must prove the bytes executed are the bytes
  verified (no re-read from flash after verify, no DMA/peripheral
  write path into the window, window not writable by overlay code
  itself or by DLMS SET paths, slot aliasing/overlap impossible).
- **O4 Cross-slot consistency and rollback.** With ≥6.5 KB split across
  1 KB slots, a mixed-version set (old slot A + new slot B) must be
  impossible or provably safe: manifest binding all slots to one
  version, monotonic rollback floor covering the whole set, torn/
  partial update (power loss mid-provisioning) fails closed and
  recovers to a known-good set, A/B semantics defined for the full set
  not per-slot.
- **O5 Metering/availability under overlay swap.** Metering, energy
  accumulation, tamper detection and relay safety must not stall,
  skip, or double-count during overlay load/swap, including under
  hostile request rates (overlay thrash as DoS / energy-accounting
  attack). Worst-case swap latency budget + behaviour when flash is
  absent/corrupt mid-operation: fail-closed for security functions,
  fail-operational (or explicitly dispositioned) for metering.
- **O6 Key/secret material in overlay.** No key, password, DRBG seed,
  or cal secret may be embedded in overlay payloads (external NOR is
  readable; chip-off readout assumed, 068 S9). Review greps the frozen
  overlay images, not just source.
- **O7 Authz/audit fit re-measurement.** Authz+audit (~838 B) already
  broke the 16 KB reserve gate as last measured; under 8 KB resident
  the fit question must be re-measured on the frozen partition (O1),
  including whether audit logging itself can be overlay-resident
  without weakening S10 (log integrity/rollback).
- **O8 Firmware-upgrade path.** IS 15959 Pt2 firmware-upgrade clauses
  (licensed, T18/T31) now cover a much larger fraction of executable
  code. Authenticated upgrade, version floors, and recovery from
  failed upgrade are production-blocking, not feature-optional.
- **O9 Debug/test interaction.** Overlay window + DFT/debug access
  (T36) reviewed together: test modes must not write the dmem window
  or bypass slot verification in production lock state.
- **O10 Provisioning rewrite.** All overlay payloads re-provisioned
  under the frozen authenticated format at manufacturing; provisioning
  tooling, signing-key custody, and per-device uniqueness reviewed
  (extends 068 S11).

## 2. Traceability updates (delta on T01–T40; see TRACEABILITY_DELTA_069.csv)

- **T08 (electrical/power consumption):** meter-level budget must now
  carry parallel-AFE power (4.77 mW tt old-design measured; re-measure
  on final AFE) + PSU + comms vs licensed limit (still TBD-licensed).
  Direction worsens by ≈+2.8–3.6 mW vs mux estimate.
- **T11 (accuracy, CORE):** simultaneous V/I/N sampling removes mux
  sequential-sampling phase-compensation as an error term; adds
  channel-to-channel gain/offset matching, crosstalk between parallel
  channels, and 3× trim/cal surface to the error budget. Licensed
  error tables still absent — no accuracy claim either way.
- **T13/T17/T18 (DLMS/15959):** object/association conformance
  unchanged in scope, but firmware-upgrade and security-profile rows
  now gate most of the firmware (O8). Push/IHD still missing.
- **T15 (functional/events/tamper):** neutral-vs-phase tamper compare
  becomes simultaneous-sample compare (stronger evidence shape, still
  unverified vs licensed event set); overlay-thrash/DoS event logging
  added to functional test matrix (O5).
- **T31–T34 (security):** expanded by O1–O10 above; T31/T34 severity
  increases under 8 KB resident. Still FAIL/open.
- **T38 (RTL freeze + physical):** freeze candidate must now include
  8 KB imem RTL (bank removal is currently PnR-trial-only, sim≠PnR),
  resident/overlay partition (O1), and the 1.50 mm²-keepout floorplan;
  routing convergence evidence updated by this slice's bounded DRT
  (see SUMMARY.md — convergence claimed only if violations = 0).
- **T39 (analog/AFE closure):** mux/CGA drawn-layout items replaced by
  parallel-AFE drawn layout in 1.50 mm² keepout: 3-channel placement,
  guard rings, PDN-over-AFE coupling review (digital PDN straps cross
  the wider south strip), DRC/LVS/RC-PEX, post-layout sim, BG trim MC,
  tran-noise, flicker — all still open, ≤105 °C owner cap.
- **New rows T41–T44** in the delta CSV: resident/overlay partition
  freeze (O1/O2), overlay set consistency/rollback (O4), metering
  continuity under overlay swap (O5), parallel-AFE channel matching/
  crosstalk budget (T11 companion).

## 3. Independent security review — scope/checklist delta

068 SECURITY_REVIEW_GATE stands (independence, S1–S12, evidence pack,
pass process). Additions for this architecture:

- Scope explicitly includes: resident/overlay partition table (O1),
  overlay image manifest + slot map, dmem-window protection design
  (O3), update/rollback state machine (O4/O8), provisioning rewrite
  procedure (O10).
- Evidence pack additions: frozen resident image + all overlay slot
  images with hashes; negative tests — forged slot, mixed-version
  slot set, torn update/power-loss mid-provisioning, overlay thrash
  during metering, absent/corrupt flash at boot and mid-operation,
  verifier-in-overlay absence proof (link map), secret-grep of overlay
  images (O6).
- Reviewer must disposition O1–O10 individually; a generic S1 pass
  does not cover them.
- Pass criteria unchanged: zero open critical/high, §3 FAILs
  dispositioned, signed report bounding limitations. This document is
  not a review and gives no verdict.

## 4. Production gate list (updated; ALL must pass, none waived)

| Gate | Statement (delta in bold) | State |
|---|---|---|
| G1 Spec vs licensed standards | As 068; **T08/T11 budgets re-baselined for parallel AFE** | BLOCKED — no licensed text |
| G2 Spec vs tender | As 068 | BLOCKED — no tender |
| G3 Independent security review | As 068 **+ O1–O10 dispositioned** | NOT STARTED; FAILs open |
| G4 Security FAIL closure | As 068 **+ resident/overlay partition, verifier anchoring, slot-set rollback, TOCTOU, metering-under-swap (O1–O8)** | FAIL / open |
| G5 POR42 | As 068, reserved | Reserved, not executed |
| G6 Flicker / foundry | As 068 (parallel AFE does not retire it) | Open; fnoicor=1 FAIL retained |
| G7 RTL freeze + physical signoff | **Freeze incl. 8 KB imem RTL + partition + 1.50 mm² floorplan; DRT convergence to 0 + post-route STA/DRC/LVS** | Unsigned; DRT evidence this slice, convergence only if 0 |
| G8 Analog/AFE closure | **Parallel 3-ch AFE drawn in 1.50 mm² keepout**, DRC/LVS/RC-PEX, post-layout, BG trim MC, tran-noise, channel matching/crosstalk, ≤105 °C | Open; nothing drawn |
| G9 Meter type test | As 068 | Not started |
| G10 Owner product decisions | As 068 **+ resident-set/overlay trust decision recorded** | Open |

Non-claims unchanged (068 §6): no "secure boot", "advanced security
profile", accuracy class, or firmware-upgrade authenticity claim until
the corresponding gates pass.
