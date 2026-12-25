# Mission 081 — Loader/gate handshake stale verdict + power-fault abort

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype, not secure-boot pass: signature
algorithm unselected (stub), eFuse behavioural/unqualified,
REQUIRE_MANIFEST still 0 in soc_full8 (owner: do not enable
yet -- gate not wired into SoC).

## Corrected Mission080 record

"Gate passes standalone; loader handshake fails
integration" -- not "old overlay rejected" for the loader
path. Mission080's hook comments specified
manifest_load_ok = ld_valid&&ld_ok / manifest_load_fail =
ld_valid&&!ld_ok. ld_valid/ld_ok are levels holding the
PREVIOUS load's verdict until the gate samples
load_check_req (ld_start) and clears them; boot_verify
enters S_WAIT_MANIFEST on the same edge it pulses
load_check_req and samples manifest_load_* one cycle
before that clear. Owner probe (loader+gate wired as the
comments described): after one good load, old overlay
bytes raised overlay_valid while the gate was still
hashing and stayed high after gate hash rejection.
Symmetrically a previous failure could reject the next
good load. tb_manifest_gate never connected the loader.

## Fixes

- `mission080_manifest_loader/rtl/manifest_loader_glue.v`
  (new): canonical boot_verify<->manifest_gate wiring.
  manifest_load_ok = ld_done&&ld_ok, manifest_load_fail =
  ld_done&&!ld_ok. ld_done pulses once per check with
  ld_ok already updated, so no stale verdict is possible.
  ld_mac_ok tied 1 (loader pulses req only on interim-MAC
  match; MAC necessary, never sufficient), rb_base =
  resident 0 / overlay OVERLAY_BASE.
- `mission069_rtlfw/rtl/boot_verify.v`: hook comments
  corrected to ld_done-qualified drive, stale-verdict
  mechanism documented. No logic change.
- `mission069_rtlfw/rtl/soc_full8.v`: comment corrected;
  REQUIRE_MANIFEST remains 0, gate inputs tied 0, load
  check outputs explicitly unconnected. NOT enabled.
- Power fault mid-hash (`manifest_gate.v`): pwr_fault
  while a per-load readback hash is in flight aborts the
  hash, fails THAT load via ld_done with ld_error=6
  (new), drops manifest_verified (re-ingest required).
  Abort branch overrides L_HASH_WAIT, so pwr_fault on the
  sha_done cycle still fails the load; pwr_fault on the
  ld_start cycle never begins a hash. pwr_fault during
  manifest ingest/hash likewise aborts to idle. Before:
  hash ran to completion and could raise ld_ok=1 after a
  power fault.
- `sha256_stream.v`: new abort input (FSM to idle, busy
  drops, done does not pulse). Without it an aborted
  message wedges the SHA in S_RECV ignoring the next
  start (start is idle-only), breaking re-ingest.

## Tests [M]

- tb_loader_gate 8/8 PASS (new, run_loader_gate_tb.sh):
  boot_verify REQUIRE_MANIFEST=1 + glue + gate, real SPI
  flash model + real aes128 interim MAC, manifest
  ingested/verified before loader reset release
  (manifest-first ordering). Cases: manifest verified
  pre-boot; resident boot via gate; good overlay loads;
  good -> OLD overlay (valid MAC, same ABI/slot/len/entry)
  rejected with overlay_valid NEVER rising during load
  (monitor armed after valid drops); failed -> good
  overlay loads; pwr_fault mid gate-hash fails load
  (valid never rises, ld_error=6, manifest dropped);
  manifest re-ingest; good overlay after recovery.
- Negative control (throwaway, not committed): glue
  rewired to ld_valid&&ld_ok level per old comments ->
  old overlay accepted (FAIL), next good overlay rejected
  (FAIL), pwr case FAIL; 3 errors. TB catches the probe.
- tb_manifest_gate 28/28 PASS (was 22): + sha abort idle/
  no-done, sha restart after abort, pwr_fault mid-hash
  fails load err6, no late ld_ok after abort, manifest
  re-ingest after fault, load ok after recovery.
- Regression: tb_soc_full8 MODE=0 PASS, MODE=5 PASS
  (REQUIRE_MANIFEST=0 path unchanged; modes 1-4 not rerun).

## Still open

Signature selection/implementation (stub), manifest
fetch from flash + A/B manifest slots + manifest-first
boot ordering in SoC, SRAM readback port arbitration vs
CPU fetch/bus, REQUIRE_MANIFEST enablement in soc_full8
(owner-gated, keep off), imem data-read audit, OTP
qualification (5 V), DLMS/device keys, licensed
IS 16444/15959 + tender, independent security + ROM
review, 5+3 partitioned production ELF guards.
