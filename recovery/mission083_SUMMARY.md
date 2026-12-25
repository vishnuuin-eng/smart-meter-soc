# Mission 083 — update design fixes (before RTL)

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass.
Record: **"loader handshake fixed; signed gate not yet
in SoC; REQUIRE_MANIFEST off."** No soc_full8 RTL change.
DLMS/HDLC + metrology ISR deadlines still unknown [U] —
17 ms overlay load cannot be passed/failed.

Owner fixes to Mission082, in
mission083_update_design/DESIGN_UPDATE_083.md:
1. Signed update_seq (manifest fmt v2, +set_id) separate
   from fused sec_version; selection max(sec_version,
   update_seq) after verifying both, tie -> A; routine
   same-sec update on B now picked. Writes alternate to
   inactive side; tampered seq fails signature;
   sec<fused rejected regardless of seq.
2. Each manifest owns complete image set: overlay sets
   A 0x050000 / B 0x060000 (8x4 KB), location derived
   from manifest side. Update: erase inactive manifest,
   write full inactive set, readback-verify, manifest
   sector last = commit. Power loss anywhere -> old
   complete or new complete, never mixed.
3. ISR fetch budget 25% during readback hash (steal +
   re-presentation), WCET x1.33, until simulation
   shows otherwise (was 12.5%).
4. Boot latency recount: 082 could take 3 signature
   checks; digest-bound ingest caps at 2. Normal boot
   49.5-129.5 ms, resident fallback 77.7-157.7 ms
   @10 MHz [E] with sig 10-50 ms UNMEASURED — signature
   is largest term; alg selection must measure it.

Prototype tools/update_model.py (HMAC stub, not crypto,
not RTL) + test_update_model.py 11/11 PASS incl.
same-sec_version update selected and power loss at
every write step between overlay writes.

Bundle self-contained: model tests run from ZIP alone;
082 loader+gate deps included unchanged.

Still open: signature selection/implementation + verify
latency, manifest fetch/arbiter/gate-v2 RTL, update
writer FW, REQUIRE_MANIFEST enablement (off), OTP
qualification, DLMS/ISR deadlines + device keys,
licensed IS 16444/15959 + tender, independent
security/ROM review, 5+3 partitioned production ELF.
