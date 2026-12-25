# Mission 078 — Mission 077 verifier gaps fixed (owner probes)

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN, production HOLD.
Mission 077 is not treated as passed until these fixes; signature
stub, behavioural fuse model and foundry OTP qualification remain
open exactly as in Mission 077.

## Owner probes reproduced as regressions, now fixed

1. Key swap after hash check: pubkey and image_sec_version are
   latched when start is accepted (including restart from
   WAIT_SUCCESS); only latched copies are hashed/compared, handed
   to the signature verifier via new sig_pubkey /
   sig_image_sec_version outputs, and used as rollback target.
   DESIGN.md now requires the signature to cover the latched
   version (and image digest) in its signed payload -- a
   requirement on the future verifier, not implemented by the stub.
2. Rollback exhaustion: mutating image_sec_version to 32 after
   boot no longer affects the burn; counter advances only to the
   latched version.
3. Half-burned pair: rollback_pending is set when rb_partial_r is
   true even if latched version equals the effective level, and
   boot_success completes the pair, so the level never rests on
   a single bit (matches DESIGN.md resume rule).

## Tests [M]

- TB case count corrected: Mission 077 had 16 cases (not 15);
  with the 3 owner-probe regressions now 19/19 PASS, iverilog
  -Wall clean. New cases: key swap during sig pending, version
  mutation no exhaustion, half-burned pair completed (partial
  created by power loss on bit B, reboot same version).
- Python provision tests: 24/24 OK (unittest).

## Still open

Signature algorithm/key format unselected (stub), image hashing
not implemented, behavioural eFuse model (no PVT/sense-margin/
retention/program current), GF180 macro 5V-domain/unqualified,
real 5V rail/pump + level shifters absent, DLMS/device keys
separate decision, foundry/ChipIN OTP qualification, tender,
licensed IS 16444/15959, independent security + ROM review,
5+3 until partitioned production ELF guards.
