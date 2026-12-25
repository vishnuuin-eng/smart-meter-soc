# Mission 082 — SoC integration design (before RTL)

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass.
Record (owner): **"loader handshake fixed; signed gate
not yet in SoC; REQUIRE_MANIFEST off."** No soc_full8
RTL change this mission; design first per owner.

## Deliverable

mission082_soc_integration/DESIGN_SOC_INTEGRATION_082.md:
- Manifest A/B flash slots (0x040000/0x041000, 4 KB
  sectors), untrusted length/pubkey handling, selection
  only after signature+rollback verification (never by
  unauthenticated header), update atomicity, mixed
  manifest/image fail-closed with second-manifest retry.
- Boot order: pwr_seq -> OTP read -> manifest fetch/
  verify -> resident load MAC+gate hash -> CPU release
  -> boot_success rollback burn. No execution before
  manifest+resident verified; resident never parses
  manifest.
- SRAM readback port sharing: boot phase exclusive;
  overlay phase cycle-steal (gate port use ~12.5%,
  SHA-bound), fetch re-presentation after steal
  (Mission073 stale-Q rule), full CPU stall rejected
  (bank0 metrology ISR), bank-parallelism not assumed.
- Worst-case latency @10 MHz [E]: manifest 0.65 ms +
  signature TBD (alg unselected); resident load+hash
  28.2 ms; overlay load+hash 17.0 ms (readback adds
  0.63 ms, +3.9%); boot worst ~57 ms+sig. DLMS deadline
  still unspecified in-tree [U] — overlay scheduling
  rule / deadline input required before enablement.
- REQUIRE_MANIFEST enablement checklist (7 items).

## Self-contained bundle fix (owner)

Mission081 ZIP lacked pack_image2.py and aes128.v, so
tb_loader_gate could not run from ZIP alone. Now:
- mission080_manifest_loader/deps/aes128.v: byte-
  identical copy of meter/rtl/aes128.v (cmp verified).
- run_loader_gate_tb.sh falls back to deps/aes128.v
  when ../rtl/aes128.v absent.
- Bundle includes pack_image2.py (make_flash081.py
  relative path), rom_verifier/sha256_1block, gate/glue/
  sha256_stream, boot_verify, both TBs + runners.
- Verified: extracted ZIP alone in /tmp, ran
  run_loader_gate_tb.sh (8/8 ALL PASS) and run_tb.sh
  (gate 28/28) with no in-tree files.

## Still open

Signature selection/implementation, manifest fetch RTL,
readback arbiter RTL, REQUIRE_MANIFEST enablement
(owner-gated, off), OTP qualification, DLMS deadline +
device keys, licensed IS 16444/15959 + tender,
independent security + ROM review, 5+3 partitioned
production ELF guards.
