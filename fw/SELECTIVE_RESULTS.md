# DLMS selective access (milestone 5af, 2026-12-19)

Load-profile selective access implemented and host-verified.
The firmware no longer fits the 8 KB imem -- see the size
blocker below; that decision is now on the critical path and
needs Vishnuu's call (PPA/cost trade).

## What was built

- `fw/dlms_hdlc.c`: GET on profile buffer (class 7,
  1.0.99.1.0.255, attr 2) with access selector:
  - Selector 1, range_descriptor: restricting object must be
    the clock (class 8, 0.0.1.0.0.255, attr 2), from/to
    date-time (octet-string or date-time type, unspecified
    fields widen the bound), selected_values column subset
    (empty = all 5 capture columns; unknown column -> error 4,
    wrong restricting object -> error 250).
  - Selector 2, entry_descriptor: from/to entry (1-based,
    to 0 = last), from/to selected value (column span).
  - Canonical A-XDR layout only (fixed 18 B capture-object
    definitions); unknown selectors drop the frame because
    their parameter length is unknowable. Selector on any
    other object/attribute -> error 250 (was: all selectors).
  - GET-with-list now walks variable-length descriptors, so a
    selective descriptor can be listed with plain ones.
  - Scan source: flash log when ready, else SRAM ring, oldest
    first; stops when the response frame fills (block transfer
    still pending -- clients narrow the range to page). Range
    scan also stops past to_value (chronological log).
  - entries_in_use / profile_entries now report flash totals
    when the log is ready (21,760 capacity at 128 sectors).
    Plain buffer GET still returns the SRAM ring's newest 4;
    post-reboot history is read via selective access.
- `fw/profile_flash.c/h`: `pf_iter_init/pf_iter_next` sequential
  cursor (one pass, each record read once; `pf_get` refactored
  onto it, oldest-sector scan shared with recovery). Repeated
  `pf_get(i)` would rescan from the oldest sector per entry --
  O(n^2) SPI reads over a 453-day log.
- `fw/main.c`: `g_hdlc.profile_flash = &g_pf`.
- `fw/build_soc_fw.sh`: -Oz -flto -fno-jump-tables (~300 B
  recovered; --undefined keeps lib.c memcpy/memset under LTO).

## Verification

- dlms_host_test PASS, incl. new checks: range 08:00-08:30 ->
  2 entries, empty range -> empty array, selected clock+energy
  columns, unknown column -> 4, entry 2..3, entry 4..last
  energy-only, selector on register -> 250, with-list
  selective+plain, flash-backed entries_in_use/profile_entries/
  range with SRAM ring empty (post-reboot case).
- profile_flash_test PASS, incl. iterator over the wrapped
  log: 551 valid records, chronological, ends at newest.
- No RTL change. gcc/iverilog/verilator are back (apt replay
  finished), but soc_fw.hex was NOT regenerated: the firmware
  does not link into 8 KB (below), so the on-chip DLMS TB
  still runs the 5y image. Host tests are the evidence here.

## Firmware size blocker (measured)

Text size, whole firmware: 5ae clang -Oz proxy 7,396 B
(796 B spare). With selective access: clang -Oz -flto
-fno-jump-tables 9,359 B, gcc same flags 9,848 B -- overflow
1,167 B (clang) / 1,656 B (gcc) over the 8 KB imem, after
canonical-parser slimming (generic A-XDR skipper and a
flash-newest buffer path were built, measured, and removed).
Association + security (AES-GCM) will add several KB more.
Options, PPA-ordered:

1. **16 KB imem** (+8 SRAM macros, +1.243 mm2; SRAM total
   3.108 mm2 vs logic 0.835 mm2). Simplest, no RTL risk beyond
   macro placement, larger die also eases the DRT density
   problem. Die grows from 2.6x2.6 mm toward ~2.9x2.9 mm
   (estimate, floorplan-dependent) -- direct per-die cost at
   crore scale. This reverses the 5ae rejection, which was
   made when the overflow was hypothetical.
2. **Unified 12 KB fetch** (fetch from dmem region too, boot
   loader writes both, mailbox/bss relocated): no new macros,
   but net headroom only ~1.1 KB after bss -- association/AES
   still overflow. Short-term patch, not recommended alone.
3. **SPI-flash XIP + small cache/resident SRAM**: code lives
   in the external NOR already on the board; imem SRAM could
   shrink (macro saving), firmware size unbounded. Largest
   RTL/verification effort (XIP controller, cache, ISR
   residency, fetch latency at DLMS rates is acceptable --
   metrology is hardware, firmware mostly sleeps).
4. **Flash overlays into dmem**: resident core + selective/
   association/AES overlays loaded on demand. No new macros;
   overlay manager + integrity checks + interrupt residency
   rules are the cost.

Recommendation: option 1 if die cost is acceptable (fastest
to a working, certifiable meter; DRT gets easier), option 3
if per-die cost dominates at volume. Decision needed before
association/security work, since both assume a code budget.

## PnR status

The 5ae DRT resume died again (log ends iteration 0, 20%,
0 violations at that point; no process). Three resumes have
now died to VM restarts, each replaying ~30 min of iteration
0. Not resumed this step: it cannot finish inside one run
window at ~31 min/iteration with a 2,374-violation tail.
Convergence needs either a longer continuous window, a
floorplan/density lever that cuts iteration-0 violations
drastically, or accepting a capped-iteration DEF for
post-route STA. SRAM macro PDN still unproven (PSM/LVS).

PPA unchanged in logic: 0.835 mm2, die 2.6x2.6 mm, STA tt
+59.94/+0.27 ns pre-route. Next: imem-size decision, then
association/security within that budget, DRT convergence,
post-route STA/DRC/LVS, EM/IR+DFM, pad ring/ESD.
