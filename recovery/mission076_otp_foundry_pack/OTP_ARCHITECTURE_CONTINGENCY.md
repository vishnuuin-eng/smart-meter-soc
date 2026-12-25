# Mission 076 — OTP architecture contingency (owner additions)

Status: WORKING BASELINE, NOT frozen for tapeout. Production HOLD.
Question pack prepared, **not sent** (no recipient/approval).

## Owner additions recorded 2026-12-25

1. 5 V affects more than in-field programming. With Liberty
   corners at 4.5-5.5 V, boot-time reads are not characterised at
   3.3 V either. The ROM verifier would depend on the 5 V rail and
   level shifters at **every boot**; their sequencing and brownout
   behaviour are part of the freeze gate.
2. In-field programming carries **key revocation as well as** the
   anti-rollback counter. If it cannot be qualified, factory-only
   fusing could still hold the public-key hashes, but both field
   functions are lost and need another answer.
3. Send the foundry/ChipIN questions now (pack ready; sending
   itself still needs recipient + explicit owner approval), because
   a "no" could change the architecture.

## Freeze gate (all must pass before baseline freezes)

- [ ] Qualified OTP macro/IP confirmed for exact process option,
      -40 to +105 C, with datasheet + reliability data.
- [ ] Boot read characterised at available supply; if 5 V rail
      needed: rail generation, level shifters, sequencing, ramp,
      brownout, missing-rail behaviour designed and verified to
      fail closed (no false-valid fuse pattern, no boot on
      unsequenced read).
- [ ] In-field programming qualified (V/I/pulse/temp, interrupted
      burn behaviour), or contingency below formally adopted.
- [ ] Revocation + rollback burn protocol power-loss safe:
      burn after successful boot, verify-after-burn, redundant /
      unary encoding, interrupted burn neither bricks nor reopens
      rollback/revocation.
- [ ] Utility tender key requirements checked (tender absent).
- [ ] ROM verifier independently reviewed.
- [ ] Licensed IS 16444 / IS 15959 check; independent security
      review before production (unchanged gates).
- [ ] DLMS/device secrets decided separately (rotation, physical
      eFuse readout; secure element may still be justified there).

## Contingency matrix

### A. Qualified OTP + in-field programming + boot read solved
Baseline stands: fuse >=2 public-key hash slots, revocation bits,
unary rollback counter; ROM verifier; field burns for revocation
and security-fix rollback only. Price 5 V generation/level
shifters in area/power if required.

### B. Factory-only fusing (in-field NOT qualified), boot read OK
Key hashes can be factory-fused, but field revocation and
field rollback bumps are lost. Another answer is required, e.g.:
- external secure element holding monotonic counter + revocation
  state (adds cost/interface; also candidate for DLMS secrets), or
- pre-provisioned successor key slots with signed transition
  policy (limited, finite; compromised current key can forge
  transitions unless transition authority is a separate,
  never-field-used root), or
- server-side policy / short-lived authorisations (does not stop
  offline rollback on a physically attacked meter).
None is equivalent to field-burnable fuses; choosing one is an
owner architecture decision, not a silent substitution. Signed
revocation lists in external flash alone are replayable and do
not close rollback.

### C. Boot read needs 5 V rail every boot
Add qualified 5 V generation (pump/regulator) or external 5 V
supply, level shifters/isolation, power-good interlock in ROM
boot path, brownout fail-closed verification. Re-price die area,
boot time, power, package pins, ESD, and reliability. If that
cost is unacceptable, treat as case D.

### D. No qualified OTP for our option
Do not freeze eFuse baseline. Options: licensed OTP IP, different
process option, ROM-anchored verifier + external secure element
for revocation/rollback/secrets, or delay freeze. ROM-only key
remains rejected as sole anchor (no per-unit provisioning/
revocation, no anti-rollback).

### E. Fuse contents physically readable
Acceptable for public-key hashes only. No device/DLMS secrets in
fuses under any case; secrets decision stays separate.

## Silence fallback

No answer != qualified. Until answers arrive, design work may
proceed on the baseline only as unfrozen candidate; no tapeout
freeze, no claim of revocation/rollback capability, and the
secure-element contingency stays costed.
