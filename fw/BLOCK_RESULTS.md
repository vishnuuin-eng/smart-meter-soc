# DLMS block transfer GET for profile buffer (5bf, 2026-12-20)

Queued item "SPI overlay + SET/block/event": SET done (5be),
block transfer done here; event log remains queued. Dual
reporting unchanged: R-EN budget ~0.40% worst-case vs proposed
0.5% (5ba-5bc), R-SNDR still FAIL as-built (4.9% of trials
>=85 dB/500 Hz, 5aw) -- no spec changed, Option C (chopping +
loop redesign) still the fallback. PPA unchanged: die
3.3x3.3 mm, logic ~1.03 mm2, SRAM 3.109 mm2, AFE keepout
0.33 mm2, AFE 4.77 mW tt. No RTL change this step.

## What was built

- GET-normal on load-profile buffer (1.0.99.1.0.255 class 7
  attr 2), plain or selective-access (range/entry), now
  returns the whole matching array: GET-response-normal
  (C4 01) if it fits one APDU, else GET-response-with-
  datablock (C4 02 invoke last-block block-number-u32
  00 raw-data) block 1, streamed on GET-request-next
  (C0 02 invoke block-number-u32). Raw-data fragments
  concatenate to the A-XDR array encoding, split at entry
  boundaries (fixed entry size => exact block fill: 4
  all-column entries/block plain, 3 under glo-GET's smaller
  cap by arithmetic; glo path shares process_get but was not
  separately host-tested this step).
- Plain buffer GET now reads the flash log when ready
  (previously SRAM newest-4; full history needed selective
  access). GET-with-list keeps one-frame truncation (no
  datablock variant in with-list form): plain = newest <=4,
  selective = oldest-first truncated, as before.
- Errors: GET-next with no transfer in progress ->
  datablock data-access-result 16 (no-long-get-in-progress);
  wrong block number -> 19 (data-block-number-invalid) and
  the transfer survives for retry of the expected number.
  A new GET, SNRM/DISC or RLRQ abandons a transfer.
  Conformance block now advertises block-transfer-with-get
  (bit 10) in addition to multiple-references/get/
  selective-access/action.
- Streaming state in dlms_hdlc_t (~56 B bss): pf_iter cursor
  + one peeked entry + bounds/columns; no result buffering.
  Exact entry count is measured with a first scan pass
  (pf_count can overstate by torn slots, so it is not used
  for the array header), then a second pass encodes block 1;
  later blocks are O(block). First-block latency on a full
  21,760-entry flash log is therefore ~2 log scans of SPI
  record reads (order seconds at 1 MHz SPI; estimate, not
  measured on hardware) -- clients should narrow with
  range/entry selective access, as before. A capture flushed
  between blocks cannot extend the transfer past its array
  header (last-block decided by the exact count); a sector
  erase wrapping onto the sector being read during a very
  long transfer can corrupt later blocks (documented limit;
  capture cadence is 30 min, full-log transfer at 9600 baud
  is minutes -- narrow the range).

## Funding in imem (measured)

Block code net +1,187 B against 33 B spare. Funded by moving
two more rare paths to new overlay slots (sector
0x0C5000-0x0C6000; event/billing logs move above 0x0C6000):

- pf_append -> FLUSH slot @0x0C5000, kind 4, payload exactly
  1024/1024 B (zero margin -- any pf_append growth needs a
  slot split). Single source via profile_flash.c include +
  PF_APPEND_IN_OVERLAY. Overlay absent: entry stays in SRAM
  ring, MB_PF_STAT=3, not retried (existing failure semantics).
- build_aare -> AARE slot @0x0C5800, kind 5, payload 648 B.
  Extracted to fw/dlms_aare.c/h; dlms_hdlc calls it via
  aare_hook (main trampoline loads the overlay; host assoc
  test installs it directly). Overlay absent: AARQ dropped,
  association unavailable, fail-closed.
- sec_init was measured for the same treatment and rejected:
  payload 1,620 B > 1 KB window (AES expand + IC recovery).

Net firmware 16,351 -> 16,182 B clang rv32imc -Oz -flto
HW-AES (202 B spare). gcc build overflows by 736 B (was
~770 B); standardising on clang or a bigger imem remains an
open decision. bss 2,008 -> 2,092 B (block state + hooks);
linker stack ASSERT still passes.

## Verification

- dlms_host_test PASS incl. new block checks: 64-entry SRAM
  buffer streams in 16 blocks, array header 64, energies
  20006..20069 oldest..newest; wrong block number -> 19 and
  transfer survives; GET-next after last -> 16; new GET
  abandons transfer; flash plain buffer (5 entries, SRAM
  empty) datablocks 100..104. Small results still answer
  normal (existing checks unchanged).
- All host regressions PASS: dlms_host, dlms_assoc (AARE via
  direct hook), dlms_crypto, meter_cal, overlay_dlms,
  overlay, profile_flash, sec_store.
- All four overlay payloads build+pack (fw/build_overlay.sh):
  DLMS 984 B, BOOT 990 B, FLUSH 1024 B, AARE 648 B. Images
  are binary, not pushed (text-only rule); factory must
  provision all four slots.
- tb/soc_fw.hex regenerated from the 16,182 B clang image.
  tb_soc_fw NOT rerun: no iverilog/verilator on the VM this
  run; RTL unchanged and the sim boot path (no flash) never
  enters the overlay, but main.c flush/AARE trampolines are
  new imem code -- rerun tb_soc_fw when a simulator is back.
- DRT: 5be resume had died after iter0 (10,355 violations,
  iter1 start, VM restart); relaunched detached
  (pnr/run_5bf_drt.log), alive iter0 10% / 0 violations at
  report, same trajectory. Convergence still unproven;
  netlist predates droop_comp / overlay fetch mux.

## Next

Event log, DRT convergence -> post-route STA ss/ff +
DRC/LVS, EM/IR+DFM; sensor selection + IS 16444 /
IEC 62053-21 class-1 table (Option A conditions b, c);
phase-cal persistence decision; clang-vs-gcc / imem-size
decision; tb_soc_fw rerun when simulator available.
