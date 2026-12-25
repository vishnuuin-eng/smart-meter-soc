# Mission 084 — recovery gaps (before RTL)

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass.
Record: **"loader handshake fixed; signed gate not yet
in SoC; REQUIRE_MANIFEST off."** No soc_full8 RTL change.
DLMS/HDLC + metrology ISR deadlines still unknown [U].

Owner recovery gaps, in
mission084_recovery_design/DESIGN_RECOVERY_084.md:
1. Burn only sec_version of manifest that ACTUALLY
   booted, bound at boot-commit — not rom_verifier
   last-start latch (newer B verified, A booted, burn
   to B sec would brick). After security update, FW
   refreshes inactive side at same sec_version to
   restore fallback; until then corrupt active set is
   fail-closed.
2. Bad overlay fallback via boot full-set check:
   resident + every overlay hash verified before set
   declared booted / before burn. No mutable bad-mark
   (forgeable downgrade lever; protecting it needs
   unsolved device-key storage). Runtime corruption ->
   load fail -> reboot -> boot check falls back.
   Cost ~38 ms worst-case stream hash [E]; boot
   ~88-168 ms worst case, signature still largest.
3. update_seq flash-restore of older same-sec release
   ACCEPTED explicitly: fused sec still blocks
   pre-security-fix rollback; signer must bump sec for
   any security-relevant fix. Revisit with secure
   element monotonic counter if adopted for DLMS keys.

Prototype tools/recovery_model.py (on 083 model, HMAC
stub) + test_recovery_model.py 9/9 PASS incl. both
owner probes and brick negative control.

Still open: signature selection/implementation +
verify latency, manifest fetch/arbiter/gate-v2 RTL,
booted-sec binding + full-set check RTL, update writer
+ refresh FW, REQUIRE_MANIFEST enablement (off), OTP
qualification, DLMS/ISR deadlines + device keys,
licensed IS 16444/15959 + tender, independent
security/ROM review, 5+3 partitioned production ELF.
