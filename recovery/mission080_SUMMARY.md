# Mission 080 — Signed manifest connected to loader (candidate)

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass: signature
algorithm unselected (stub), eFuse behavioural/unqualified.

## Corrected status line (owner review of Mission 079)

Before this mission: "No XIP and exact-length fetch
implemented; per-load tag check uses the interim MAC; signed
manifest specified, not integrated." boot_verify checked an
AES-CBC-MAC tag from each image's own header under a
symmetric otp_key; the per-slot SHA-256 manifest was
Python-only and rom_verifier did not gate the loader, so an
older overlay with a valid tag, same ABI and same slot ID
would still load.

After this mission (candidate): signed-manifest gate
implemented in RTL and connected to rom_verifier and to
boot_verify's success path; NOT yet wired into soc_full8
(manifest fetch from flash + SRAM readback port arbitration
open, REQUIRE_MANIFEST defaults 0 = interim MAC in SoC).

CORRECTION (owner integration probe, Mission081): the
record for this mission is "gate passes standalone; loader
handshake fails integration", NOT "old overlay rejected"
for the loader path. boot_verify's hook comments specified
manifest_load_ok = ld_valid&&ld_ok (level), but ld_valid/
ld_ok hold the previous verdict until the gate samples
load_check_req, and the loader samples manifest_load_* one
cycle before that clear -- so after one good load an old
overlay raised overlay_valid while the gate was still
hashing and stayed valid after gate rejection. The gate
TB never connected loader+gate. Mission081 fixes the
handshake to ld_done&&ld_ok / ld_done&&!ld_ok
(manifest_loader_glue.v) with loader+gate regression
tests; REQUIRE_MANIFEST remains 0 in soc_full8.

## What was built

- `mission080_manifest_loader/rtl/sha256_stream.v` —
  streaming multi-block SHA-256, byte interface, 1
  round/cycle (~2 cycles/byte sustained; 3 KB readback hash
  ~6k cycles ~0.6 ms @10 MHz vs ~16 ms SPI+AES load).
  sha256_1block (55 B cap) could not hash manifest/payloads.
- `rtl/manifest_gate.v` — parses Mission079 manifest
  (12 B header + 38 B entries), retains resident + up to 8
  overlay entries on-chip, hashes exact manifest bytes,
  starts rom_verifier with image_sec_version = manifest
  sec_version, forwards signature stub with
  sig_digest = SHA-256(manifest). One signature therefore
  covers manifest incl. security version; future verifier
  must check (sig_digest, sig_image_sec_version,
  sig_pubkey). Only rom boot_allow raises
  manifest_verified; new ingest / power fault drops it.
  Per-load: exact kind/slot/length/entry lookup, then
  SHA-256 over SRAM READBACK of exactly len bytes vs signed
  entry hash; ld_ok requires hash AND interim MAC (MAC
  necessary, never sufficient). Readback catches SRAM write
  faults, not just flash swaps.
- `mission069_rtlfw/rtl/boot_verify.v` — REQUIRE_MANIFEST
  parameter + S_WAIT_MANIFEST: on MAC match pulses
  load_check_req (kind/slot/len/entry) and raises
  boot_done/overlay_valid only on manifest_load_ok;
  manifest_load_fail takes the MAC-mismatch disposition
  (fallback/retry/fail-closed). Default 0 preserves
  Mission069/079 behaviour; soc_full8 ties gate inputs 0
  with an explicit not-yet-wired comment.

Bugs found by TB and fixed: SHA block-boundary byte stale
(nonblocking blk write read by begin_comp same cycle);
gate trusted stale rom_boot_allow from previous
verification on re-ingest (now waits for it to drop).

## Tests [M]

- tb_manifest_gate 22/22 PASS (standalone gate only; no
  loader connected -- see Mission081 correction above):
  SHA vectors len 0/1/55/56/64/119/128/300 vs hashlib;
  load before manifest rejected; manifest verified
  (digest/version/abi); rollback pending then burned to 2
  after boot_success; resident + overlay readback OK; old
  overlay with valid MAC tag, same slot/length/entry
  rejected on hash at the GATE (ld_error=4); good hash +
  bad MAC rejected; SRAM write-fault byte caught by
  readback; unknown slot / length / entry rejected;
  tampered manifest digest rejected by sig stub, loads
  then rejected.
- Regression: tb_otp_rom ALL PASS (19 cases);
  manifest.py 8/8 unittest; tb_soc_full8 MODE=0 PASS and
  MODE=5 PASS with boot_verify hook at default
  REQUIRE_MANIFEST=0 (modes 1-4 not rerun).

## Still open

Signature selection/implementation (stub checks nothing
in RTL; TB stub checks digest+version+key), manifest fetch
from flash + A/B manifest slots, SRAM readback port
arbitration vs CPU fetch/bus in soc_full8, REQUIRE_MANIFEST
enablement in SoC, imem data-read range audit, OTP
qualification (5 V), DLMS/device keys, licensed
IS 16444/15959 + tender, independent security + ROM
review, 5+3 partitioned production ELF guards.
