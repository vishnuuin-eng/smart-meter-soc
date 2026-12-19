# DLMS security store + main.c association wiring (milestone 5ak, 2026-12-19)

Closes the 5aj "main.c not wired" gap: key provisioning,
reboot-safe invocation counters and the HLS challenge source are
now implemented and wired into the firmware. With a provisioned
flash, the meter boots into authenticated/ciphered DLMS; with
flash present but unprovisioned it fails **closed** (association
config present, no mechanism offered, plain GET gated) instead of
falling back to the legacy public client. No dummy keys anywhere.

## What was built

- `fw/sec_store.h/c` — transport-agnostic (pf_ops_t) security
  store in flash partition 0x0C0000..0x0C4000 (4 sectors, inside
  the >= 1 MB part already gated in main.c; event/billing logs
  move above 0x0C4000):
  - Provisioning record (128 B, commit byte last, CRC-16):
    flags (no-auth / HLS / LLS), seq, server+client system
    titles, suite-0 enc/auth keys, DRBG seed, LLS password.
    Ping-pong sectors; `sec_provision()` writes the inactive
    sector, verifies readback, then **erases the superseded
    record** (anti-rollback: corrupting the newest record fails
    closed rather than resurrecting old keys with reset
    counters, which would reuse (key, IV) pairs). A torn write
    before commit leaves the old record + its IC state intact.
  - Invocation counters: TX reserve-ahead (boot persists
    ceiling+1024 before association is enabled; a crash wastes
    the reservation, never reuses a value; extended by
    `sec_persist()` before the RAM counter reaches the ceiling;
    overflow near 2^32 refuses association — rekey, never wrap).
    RX persist-before-reply (main.c persists after
    `dlms_hdlc_feed()` accepts a counter and before transmitting;
    on failure the response is dropped, so a power cut cannot
    resurrect a replayed counter). Only tag-valid frames consume
    a record, so an unauthenticated flood cannot wear the flash.
    IC records carry the provisioning seq, so rekeying
    legitimately restarts both counters. 32 B records,
    128/sector, 2 sectors circular = one erase per 256 persisted
    frames (~51M frames at 100k erase cycles) + 1 record/boot.
  - StoC DRBG: AES-128-CTR (HW accelerator on target) keyed by
    the provisioned seed, nonce = boot_count || block_counter ||
    domain. boot_count is persisted and incremented before
    association is enabled, so challenges never repeat across
    reboots.
- `fw/pack_sec_image.py` — factory provisioning image from a JSON
  file (keys never on argv); cross-checked byte-for-byte against
  the C parser.
- `fw/main.c` wiring: sec_init after the JEDEC gate, assoc config
  filled from the store (mechanisms per provisioned flags, RNG =
  sec_rng, IC pointers into the store), persist-before-reply in
  the TX path, mailbox MB_SEC_STAT/TX_IC/RX_IC (indices 28-30).
  No flash (simulation) keeps the legacy public client,
  stat 0 — the only fail-open path, and it requires the flash to
  be physically absent.
- `fw/profile_flash.c` exports `pf_crc16` (shared with sec_store);
  byte-access helpers outlined (`noinline`) in both files.

## Verification

- `fw/sec_store_test.c` — 30 checks PASS against simulated NOR
  with true 1->0 program semantics: blank = not provisioned,
  provision/boot, TX reservation skipped after reboot, RX
  survives reboot, DRBG fresh across reboots, torn IC record
  burned with counters intact, persist failure fail-closed,
  ceiling extension, IC sector wrap (300 records), rekey resets
  counters, corrupt newest provisioning fails closed.
- pack_sec_image.py -> C parser cross-check PASS (flags, LLS,
  reserve, boot count).
- Regressions PASS: dlms_assoc_test, dlms_host_test,
  dlms_crypto_test, profile_flash_test.
- main.c compiles clean for rv32imc (clang, -Wall -Wextra).
  RTL simulation of the wired firmware still pending the
  gcc/iverilog reinstall + 16 KB imem memory-map change (below).

## PPA (firmware size is the PPA axis here)

- Whole firmware, clang rv32imc -Oz -flto, HW AES, boot+lib
  included: **text 15,997 B, bss 1,944 B**. That fits 16 KB
  imem with 387 B spare (5aj was 14,667 B before wiring; the
  store + wiring cost ~1.3 KB after slimming — first cut
  overflowed 16 KB by 307 B, recovered by outlining byte-access
  helpers in sec_store/profile_flash, sharing pf_crc16, one
  contiguous provision-block copy, merged IC scan).
- SRAM: g_sec 324 B (incl. 176 B DRBG round keys) + g_assoc
  40 B; bss 1,944 B + 128 B mailbox leaves ~2 KB stack in the
  4 KB dmem. No RTL/area change: logic stays 0.934 mm2 (5ai),
  SRAM macros 1.865 mm2, AFE ~1.71 mW (5x).
- Runtime cost: one 32 B flash program per accepted ciphered
  frame (~1 ms at 1 MHz SPI, main-loop only) + one per boot.
  CPU otherwise sleeps; no clock/power change.

## Honest limits / decisions needed

- **Keys in external NOR are readable with board access**, like
  the boot firmware. This store stops network attackers and torn
  writes, not physical extraction. Production needs keys in a
  readout-protected on-chip slot/OTP or a secure element, with
  this record holding only wrapped keys (dlms_key_wrap, 5ah) —
  a board/SoC decision for Vishnuu.
- DRBG is not a TRNG: unpredictability rests on seed secrecy
  (same physical limit). A characterised entropy source
  (ring-oscillator / ADC noise) to reseed it remains open.
- 16 KB imem now has only 387 B headroom: SET / block transfer /
  event objects will not fit without slimming (dropping LLS +
  no-auth paths if the target profile is HLS-only is the first
  lever) — joins the die + imem decision (5af/5ag), still
  needed. Note 16 KB imem at 0x0 also overlaps dmem at 0x2000:
  the memory map (SRAM/mailbox/linker/soc_full decode) must move
  when that decision lands; build_soc_fw.sh still asserts 8 KB.
- Key-change via DLMS SET (global key transfer) not yet wired;
  sec_provision() is ready for it and is gc'd out until then.
- Next: die + imem decision, pad-ring PnR, DRT convergence,
  post-route STA/DRC/LVS, EM/IR+DFM, TRNG design.
