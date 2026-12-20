# DLMS SET as first overlay payload (5be, 2026-12-20)

Queued item "SPI overlay + SET/block/event": SET is done;
block transfer and event log remain queued. Dual reporting
unchanged: R-EN budget ~0.40% worst-case vs proposed 0.5%
(5ba-5bc), R-SNDR still FAIL as-built (4.9% of trials
>=85 dB/500 Hz, 5aw) -- no spec changed, Option C (chopping +
loop redesign) still the fallback. PPA unchanged: die
3.3x3.3 mm, logic ~1.03 mm2, SRAM 3.109 mm2, AFE keepout
0.33 mm2, AFE 4.77 mW tt. No RTL change this step.

## What was built

- SET-request normal (C1 01) dispatched from dlms_hdlc.c via a
  new `set_hook` callback, with the same association gating as
  plain GET: established non-ciphering association, or legacy
  public mode when no association is configured. Ciphering
  associations must use glo-SET (not implemented, frame
  dropped); SET-with-list also dropped. Both documented limits.
- The SET handler itself is the first real overlay payload
  (fw/overlay_dlms.c, DLMS slot @ flash 0x0C4000, 984/1024 B):
  - 0.0.1.0.0.255 class 8 attr 2 clock: octet-string
    date-time, fully validated (2024-2087, real calendar dates
    incl. leap years, no 0xFF wildcards) before the RTC write
    callback runs. Weekday/deviation/status ignored on write;
    hundredths not settable (RTC subsec is RO).
  - 1.0.99.1.0.255 class 7 attr 4 capture_period:
    double-long-unsigned seconds, must be whole minutes
    dividing a day (capture alignment is minute-of-day based).
  - Errors mirror GET codes: 3 read-write-denied, 4
    object-undefined, 9 object-class-inconsistent, 12
    type-unmatched, 250 other-reason (invalid value / selective
    access). Response C5 01 invoke result.
  - Overlay image absent/corrupt: imem trampoline answers
    temporary-failure (2) instead of dropping, so the client
    can tell a provisioning fault from a protocol error.
- Phase-cal persistence via SET was considered and deferred:
  there is no standard OBIS for it, and inventing a
  manufacturer-specific object is a product decision for
  Vishnuu (sec_store record extension is the likely home).

## Funding the loader in imem (measured)

Firmware was 16,373 B with 11 B spare (5bc/5bd). Loader +
SET hook + trampolines + clock-set cost ~560 B. Funded by
moving rare/boot code into the overlay, all with existing
failure paths as the degradation mode:

- TRNG boot collect+reseed and LCD readout draw -> DLMS slot
  kinds 1/2 (with SET; 984 B total).
- pf_init -> BOOT slot @ flash 0x0C4800 (990 B; pf_init +
  helpers alone are 976 B). Single source: overlay_boot.c
  includes profile_flash.c, imem build defines
  PF_INIT_IN_OVERLAY (fw/build_soc_fw.sh), host tests compile
  pf_init normally.
- Overlay loader compacted 360 -> ~186 B (u32 header words,
  overlay_call removed; callers load+call themselves).
- Two 2 KB slots in the one overlay sector 0x0C4000-0x0C5000;
  event/billing logs move above 0x0C5000.

Net: firmware 16,351 B clang rv32imc -Oz -flto HW-AES
(33 B spare). gcc build still overflows (~770 B at 5bc, not
re-measured: riscv gcc unavailable on VM); standardising on
clang or a bigger imem remains an open decision.

Degradation without overlay images (factory must provision
both, fw/build_overlay.sh): SET answers temporary-failure,
DRBG stays on provisioned seed (MB_TRNG_STAT=2), LCD blank,
profile flash not-ready (MB_PF_STAT=3, SRAM ring only).
Metering and GET never depend on the overlay. Overlay load
per SET costs one SPI read of ~1 KB (~8 ms at 1 MHz), fine at
DLMS frame rates; no caching, so a corrupted-in-RAM payload
cannot persist.

## Verification

- fw/overlay_dlms_test.c host PASS (27 checks): clock SET
  exact date-time handoff, Feb 30 / month 13 / hour 24 /
  wildcard / year 2088 rejected with clock untouched,
  2024-02-29 accepted, type/attr/class/object errors,
  capture_period 900 s accepted and 0/59/90/1000/86401/
  172800 rejected, with-list/truncated dropped, end-to-end
  HDLC frame dispatch + C5 response on the wire, SET dropped
  when association not established and when no hook installed.
- Host regressions PASS: dlms_host, dlms_assoc, dlms_crypto,
  meter_cal, overlay (loader), profile_flash, sec_store.
- Both payloads build and pack: DLMS 984 B crc32 69be9a9b,
  BOOT 990 B crc32 d538845e (fw/build_overlay.sh). Images are
  binary and not pushed (text-only rule); rebuild from source.
- tb_soc_fw NOT rerun: iverilog install on the VM is broken
  (missing ivl backend) and no verilator. RTL is unchanged
  and the sim boot path (no flash) never enters the overlay
  (ops vtable uninitialised -> immediate -1), so tb_soc_fw
  behaviour is unchanged by construction; tb/soc_fw.hex
  regenerated from the new 16,351 B image for the next run.
- DRT: 5bd resume had died iter0 60% / 3,931 violations (VM
  restart); relaunched detached (pnr/run_5be_drt.log), alive
  at iter0 50% / 1,933 violations at report, same trajectory.
  Convergence still unproven; netlist predates droop_comp /
  overlay fetch mux / this step (firmware-only).

## Next

Block transfer GET for profile (overlay candidate), event
log, DRT convergence -> post-route STA ss/ff + DRC/LVS,
EM/IR+DFM; sensor selection + IS 16444 / IEC 62053-21
class-1 table (Option A conditions b, c); phase-cal
persistence decision; clang-vs-gcc / imem-size decision.
