# Load-profile flash storage (milestone 5ae, 2026-12-19)

Power-fail-safe SPI NOR log for the 5ad load profile, implemented
while the 5ac detailed-routing run was resumed again (the 5ad
resume died at iteration 0, 30%, with no process left; resumed
detached 00:29 IST, pnr/run_5ae_drt_resume.log, replaying from
iteration 0 -- convergence still unproven).

## Flash partition decision

Same CS0 NOR as the 5aa boot loader: boot slot A @0x000000 and
slot B @0x020000 (128 KB reserved each), load profile
@0x040000, 128 x 4 KB sectors = 512 KB (ends 0x0C0000, needs a
>= 1 MB part, JEDEC capacity byte >= 0x14). Event/billing logs
take space above 0x0C0000 later. main.c gates pf_init on a
plausible JEDEC ID + capacity, so absent flash (simulation)
never gets formatted; the SRAM ring stays the profile store
and mailbox word 27 reports 2 (absent/small) vs 1 (ready) /
3 (error), word 26 the flash entry count.

## What was built

- `fw/profile_flash.c/h`: append-only circular log. Sector
  header 16 B (magic PROF, sector_seq, version, record size,
  CRC-16, commit byte), then 170 records/sector of 24 B
  (seq + 16 B entry + CRC-16/CCITT + commit byte + pad).
  Record programmed with commit=0xFF, commit programmed to
  0x00 last: a power cut mid-record leaves a torn slot that
  recovery burns/skips and never returns. Head sector full ->
  next sector round the circle erased (oldest data) with
  sector_seq+1. Capacity 21,760 entries, retained >= 21,590
  (one sector granularity) = ~453 days at 30 min, ~226 days
  at 15 min, before overwrite -- well past IS 15959 profile
  expectations. Wear: one erase per sector per full cycle
  (~15 months), negligible vs 100k-cycle NOR endurance.
- Boot recovery reads only sector headers + head sector +
  oldest sector head, not the whole 512 KB (seconds at 1 MHz
  SPI otherwise). pf_count is the seq span; torn records
  consume a seq, so count can overstate valid records by
  <= 1 per power cut. pf_get(i) walks physical circular
  order counting only valid committed records (exact
  indexing; O(i) reads, cursor cache is selective-access work).
- `fw/spi_flash.c/h`: Winbond-style NOR driver on the 5s SPI
  master (READ/PAGE PROGRAM split at 256 B pages/SECTOR
  ERASE/WREN/RDSR WIP poll ~1.6 s budget). Ops struct filled
  at runtime, not a const table (ROM not data-readable, 5t).
- `fw/main.c`: capture stays in the window ISR (SRAM ring);
  the main loop flushes unflushed captures to flash after WFI
  wake (sector erase blocks 45-400 ms, never in ISR). WFI
  guard also checks flush state, but not when flash is absent
  (that would busy-loop and burn the sleep power budget).
  `fw/build_soc_fw.sh` builds the new files and now uses
  -ffunction-sections/--gc-sections.

## Verification

- `fw/profile_flash_test.c` (new) against a simulated NOR with
  true 1->0 program semantics, 4-sector geometry: 19 checks
  PASS -- blank format, append/get order, reboot recovery,
  torn-write slot burned and skipped, CRC-corrupt record
  skipped, wrap past capacity erases oldest sectors in order
  (erases 2/1/1/1), newest/oldest consistency, recovery after
  wrap. dlms_host_test regression PASS.
- Firmware size: clang rv32imc proxy -Oz --gc-sections text
  7,396 B, bss 1,512 B -- fits the 8 KB imem with 796 B spare
  (-Os overflowed by 172 B; growing imem to 16 KB would cost
  8 more 1 KB SRAM macros ~1.24 mm2, rejected on PPA; code
  size is now a tracked budget for association/security).
  gcc/iverilog still wiped by the VM restart: gcc rebuild +
  RTL regression + soc_fw.hex regeneration still pending,
  as at 5ad. SPI flash driver itself is host-untested against
  a flash model (tb_spi slave is JEDEC-exchange only); a NOR
  model testbench is the next verification step.

## PPA

Firmware only, no new logic: chip_top logic 0.835 mm2 (5ac),
die 2.6x2.6 mm, STA tt +59.94/+0.27 ns pre-route, unchanged.
Flash append energy: one 24 B page program per capture
(30 min) plus one sector erase per 170 captures -- negligible
average power; the 1 MHz SPI clock only runs during flush.
Next: DRT convergence, selective access (range/entry) reading
from flash via pf_get + cursor, DLMS association/security,
NOR-model testbench, post-route STA/DRC/LVS, EM/IR+DFM,
pad ring/ESD.
