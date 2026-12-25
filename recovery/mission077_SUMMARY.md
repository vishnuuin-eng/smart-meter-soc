# Mission 077 — eFuse OTP + ROM verifier prototype (Option 1)

Status: CONDITIONAL_PASS prototype evidence. WORKING BASELINE
UNFROZEN, production HOLD. Owner go-ahead 2026-12-25 for
Option 1 development; freeze gates unchanged (foundry/ChipIN
OTP qualification incl. 5 V boot reads + in-field programming,
tender key requirements, licensed IS 16444/15959, independent
security + ROM verifier review).

## Built (mission077_otp_rom/)
- rtl/sha256_1block.v — iterative SHA-256 <=55 B, hashlib-matched.
- rtl/efuse_model.v — BEHAVIORAL 1024b fuse model (not the
  macro): full-pulse burn, power/vpp loss mid-pulse -> marginal
  bit reads 0 + flag, re-pulse completes, no unburn.
- rtl/pwr_seq.v — 3.3V -> pump -> 5V stable -> level shifters ->
  OTP read enable; brownout/rail loss latches fault, CPU held,
  fail-closed, reset-only recovery.
- rtl/otp_controller.v — READ_MAP / BURN_BIT / REVOKE_SLOT /
  INCREMENT_ROLLBACK, verify-after-burn + retry, provision_lock
  blocks hash/valid burns, revoke/rollback remain allowed.
- rtl/rom_verifier.v — seq -> read map -> SHA-256(pubkey) ->
  compare vs valid non-revoked slots (2 hash slots) -> image
  security version >= rollback level -> signature interface
  (algorithm UNSELECTED, stub) -> boot_allow else held.
  Rollback burn only after boot_success, upward only.
- tools/provision.py + 24 unittests — fuse-map make/verify/
  simulate-burn, hash-only guard, locks-last burn order,
  power-loss resume.
- DESIGN.md, PROVISIONING_FLOW.md — fuse map, boot sequence,
  5V sequencing/brownout, mid-burn power-loss table, threat
  model/residuals, factory + field revocation/rollback flows.

Fuse map 1024b: slot0 hash [255:0], slot1 [511:256],
valid/revoke 512-515, rollback unary pairs [579:516] (32x2),
provision/test/debug locks 580/581/582.

## Rollback power-loss semantics (aligned RTL+tool+docs)
Effective level = complete prefix pairs + partial NEXT pair
(any bit burned) counts as new level: burn starts only after
the new image booted successfully, so partial counts fail-
closed (old image blocked, new unaffected). Interruption
during bit A leaves marginal bit reading 0 = nothing counted,
retried next boot (residual window). Non-prefix burns =
corruption, boot fails. Completing a counted partial pair
does not advance the level; verifier accounts for that.

## Tests [M]
- tb/run_tb.sh: 15/15 cases PASS (sha256 vectors, slot0/slot1
  boot, revoked-only + wrong key fail, rollback </=/> counter,
  power loss mid-burn bit A resume, bit B fail-closed partial,
  brownout fail-closed, 5V never good no boot, provision_lock,
  marginal bit, sig-stub reject). iverilog -g2012 -Wall clean.
- python3 -m unittest discover -s tools: 24 tests OK.

## Honest limits
- Signature algorithm/key format unselected; sig verify is an
  interface stub, image hashing not implemented. SHA-256 here
  hashes the presented public key only.
- eFuse model is behavioral: no PVT/sense-margin/retention/
  programming-current; marginal re-burn is a modeling
  assumption. GF180 macro 5V-domain/unqualified; real 5V rail/
  pump + level shifters do not exist yet (TB ties vpp_ok to
  ls_enable). pwr_seq cpu_hold drops at seq_ok; integrator
  must AND release with boot_allow.
- DLMS/device keys separate decision (rotation/physical
  readout; secure element may still justify). 2 slots / 32
  rollback levels are prototype choices, not requirements.
- provision_lock must permit field revoke/rollback; if macro
  offers only global write-disable, semantics change.
- Area ~169,925 um2 = 1024b macro class estimate only
  (Mission075 LEF), excl. pump/level shifters/ROM/crypto.

Next: foundry/ChipIN pack send (owner fills), signature
algorithm selection, integrate verifier with boot_verify
candidate, partitioned production ELF guards (5+3 open).
