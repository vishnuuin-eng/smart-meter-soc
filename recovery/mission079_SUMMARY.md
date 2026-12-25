# Mission 079 — Executed bytes == verified bytes

Status: CONDITIONAL_PASS evidence, baseline UNFROZEN,
production HOLD. Prototype pass only, not secure-boot pass:
signature stub still does not check version/image coverage,
algorithm unselected, eFuse behavioural/unqualified.

Owner requirement adopted before scheme selection: no XIP
from external flash; execute only the on-chip copy verified
at load; every overlay (re)load re-verifies against a signed
per-slot hash-table manifest; fetch bounded to exact
verified lengths.

Gap found in Mission 069 candidate and fixed: fetch gate
checked overlay window, not verified length — stale tail of
a previous longer overlay/resident remained executable.
boot_verify now latches resident_len/overlay_len only on tag
match (cleared on load start/error); soc_full8 fetch goes
through new exec_window_guard (also closes cold resident
during loads, hot bank0 keeps running, corrupt lengths
fail closed).

Deliverables: mission079_exec_verified/
EXECUTED_EQUALS_VERIFIED.md (requirement, TOCTOU table,
manifest format, signature criteria — Ed25519 working
candidate, not selected), rtl/exec_window_guard.v,
tb/tb_exec_window_guard.v, tools/manifest.py +
test_manifest.py; DESIGN.md cross-reference updated.

Tests [M]: guard TB 20/20 PASS (first run caught 13-bit
IMEM_BYTES truncation, fixed); manifest Python 8/8 PASS
(flash swap, slot substitution, entry/length, version in
signed bytes); tb_soc_full8 MODE=0 and MODE=5 PASS with
guard integrated (modes 1-4 not rerun).

Still open: signature selection/implementation, SRAM
readback-hash decision, imem data-read range audit,
manifest retention, OTP qualification, DLMS/device keys,
licensed IS 16444/15959 + tender, independent security +
ROM review, 5+3 partitioned production ELF guards.

Correction (owner review, Mission 080): the status above
overstated integration. Accurate record for Mission 079:
"No XIP and exact-length fetch implemented; per-load tag
check uses the interim MAC; signed manifest specified, not
integrated." Mission 080 implemented the manifest gate in
RTL (candidate, not yet wired into soc_full8); see
mission080_SUMMARY.md.
